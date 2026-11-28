"""Testes do ``discover`` da ANTT com amostra gravada do package_search."""

from __future__ import annotations

import json
from pathlib import Path

import httpx2
import pytest
from quantilica.core.http import HttpClient

from antt_fetcher.client import AnttClient
from antt_fetcher.constants import DISCOVER_ATTEMPTS, DISCOVER_PAUSE_MAX
from antt_fetcher.discover import DiscoverError, discover, fetch_packages

FIXTURE = Path(__file__).parent / "fixtures" / "package_search_amostra.json"


def _packages() -> list[dict]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["packages"]


def test_amostra_conhecida_sem_pacotes_novos() -> None:
    report = discover(_packages())
    assert report.new_packages == []
    assert report.known == 7
    # o resto do catálogo não está na amostra: aparece como removido
    assert "rntrc" not in report.removed_packages
    assert "area-escape" in report.removed_packages


def test_detecta_novo_e_crescimento() -> None:
    packages = _packages()
    rntrc = next(p for p in packages if p["name"] == "rntrc")
    rntrc["resources"] = rntrc["resources"] * 40  # muito mais CSV que o snapshot
    packages.append(
        {
            "name": "pacote-inedito",
            "title": "Pacote inédito",
            "groups": [{"name": "rodovias"}],
            "resources": [{"name": "x", "format": "CSV", "url": "https://x/x.csv"}],
        }
    )
    report = discover(packages)
    assert [p["slug"] for p in report.new_packages] == ["pacote-inedito"]
    assert report.new_packages[0]["n_csv"] == 1
    assert report.grown_packages["rntrc"]["n_csv_atual"] == 80
    assert report.has_changes


def test_resposta_vazia_do_waf_nao_vira_tudo_removido() -> None:
    with pytest.raises(RuntimeError, match="não devolveu pacotes"):
        discover([])


class Relogio:
    """Relógio e ``sleep`` falsos: a pausa avança o relógio, sem dormir."""

    def __init__(self) -> None:
        self.agora = 0.0
        self.pausas: list[float] = []

    def __call__(self) -> float:
        return self.agora

    def sleep(self, segundos: float) -> None:
        self.pausas.append(segundos)
        self.agora += segundos


def _http(handler, *, attempts: int = 5) -> HttpClient:
    """Cliente no padrão do host (180 s x 5), sem pausa entre tentativas."""
    return HttpClient(
        timeout=180.0,
        attempts=attempts,
        retry_base_delay=0.0,
        transport=httpx2.MockTransport(handler),
    )


def _pagina(pacotes: list[dict], count: int | None = None) -> httpx2.Response:
    corpo = {
        "success": True,
        "result": {
            "count": len(pacotes) if count is None else count,
            "results": pacotes,
        },
    }
    return httpx2.Response(200, json=corpo)


def _discover(handler, relogio: Relogio, *, attempts: int | None = None):
    http = AnttClient.for_discovery(_http(handler))
    if attempts is not None:
        http.client.attempts = attempts
    return discover(client=http, clock=relogio, sleep=relogio.sleep)


def test_discover_consulta_o_package_search_uma_vez() -> None:
    """Uma chamada só, no endereço certo, com ``rows=1000`` (sem rede)."""
    pacotes = _packages()
    vistos: list[httpx2.URL] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        vistos.append(request.url)
        return _pagina(pacotes)

    report = _discover(handler, Relogio())
    assert [str(u).split("?")[0] for u in vistos] == [
        "https://dados.antt.gov.br/api/3/action/package_search"
    ]
    assert vistos[0].params["rows"] == "1000"
    assert vistos[0].params["start"] == "0"
    assert report.known == 7


def test_paginas_de_100_leem_todos_os_pacotes() -> None:
    """Servidor que limita a 100 por página: pagina até o fim, sem perder nada."""
    todos = [{"name": f"pacote-{n:03d}", "resources": []} for n in range(250)]
    inicios: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        inicio = int(request.url.params["start"])
        inicios.append(inicio)
        return _pagina(todos[inicio : inicio + 100], count=len(todos))

    packages = fetch_packages(AnttClient.for_discovery(_http(handler)), clock=Relogio())
    assert inicios == [0, 100, 200]
    assert [p["name"] for p in packages] == [p["name"] for p in todos]


def test_prazo_total_vale_para_todas_as_paginas() -> None:
    """Cada página custa 120 s: o prazo de 300 s corta na terceira, não renova."""
    relogio = Relogio()
    todos = [{"name": f"pacote-{n:04d}", "resources": []} for n in range(1000)]
    inicios: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        inicio = int(request.url.params["start"])
        inicios.append(inicio)
        relogio.agora += 120.0
        return _pagina(todos[inicio : inicio + 100], count=len(todos))

    with pytest.raises(DiscoverError, match="prazo total de 300 s") as info:
        fetch_packages(AnttClient.for_discovery(_http(handler)), clock=relogio)
    assert inicios == [0, 100, 200]  # e não as 10 páginas
    assert "2 página(s)" in str(info.value)


def test_retry_after_enorme_nao_dorme_mais_que_o_teto() -> None:
    """503 com ``Retry-After: 3600`` dorme no máximo 30 s e tenta de novo."""
    relogio = Relogio()
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        if len(chamadas) == 1:
            return httpx2.Response(503, headers={"Retry-After": "3600"})
        return _pagina(_packages())

    report = _discover(handler, relogio, attempts=2)
    assert relogio.pausas == [DISCOVER_PAUSE_MAX]
    assert len(chamadas) == 2
    assert report.known == 7


def test_pausa_nunca_passa_do_que_resta_do_prazo() -> None:
    """Restam 20 s e a pausa pedida é maior: falha por prazo, sem dormir."""
    relogio = Relogio()

    def handler(request: httpx2.Request) -> httpx2.Response:
        relogio.agora += 280.0  # a chamada consome quase todo o prazo
        return httpx2.Response(503, headers={"Retry-After": "3600"})

    with pytest.raises(DiscoverError, match="prazo total de 300 s"):
        _discover(handler, relogio, attempts=2)
    assert relogio.pausas == []


def test_prazo_esgota_no_meio_das_tentativas() -> None:
    """Cada tentativa custa 160 s: a 3ª já não começa, mesmo com 5 permitidas."""
    relogio = Relogio()
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        relogio.agora += 160.0
        raise httpx2.ReadTimeout("sem resposta", request=request)

    with pytest.raises(DiscoverError, match="prazo total de 300 s") as info:
        _discover(handler, relogio, attempts=5)
    assert len(chamadas) == 2
    assert "2 tentativa(s)" in str(info.value)


def test_resposta_que_pinga_devagar_estoura_o_prazo_no_corpo() -> None:
    """O corpo é lido em fluxo: pedaços lentos não passam do prazo total."""
    relogio = Relogio()

    class Pinga(httpx2.SyncByteStream):
        def __iter__(self):
            for _ in range(10):
                relogio.agora += 100.0
                yield b" "

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, stream=Pinga())

    with pytest.raises(DiscoverError, match="prazo total de 300 s"):
        _discover(handler, relogio)
    assert relogio.agora <= 400.0  # parou no 4º pedaço, não leu os 10


def test_mensagem_nao_respondeu_para_tempo_e_conexao() -> None:
    """Tempo esgotado ou conexão falha: "não respondeu", com a causa e as tentativas."""
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        raise httpx2.ReadTimeout("sem resposta", request=request)

    with pytest.raises(DiscoverError) as info:
        _discover(handler, Relogio())
    assert len(chamadas) == DISCOVER_ATTEMPTS  # e não as 5 do cliente padrão
    mensagem = str(info.value)
    assert "não respondeu ao package_search" in mensagem
    assert "dados.antt.gov.br" in mensagem
    assert "120 s" in mensagem
    assert "ReadTimeout" in mensagem
    assert "inválida" not in mensagem


@pytest.mark.parametrize(
    ("resposta", "trecho"),
    [
        (
            httpx2.Response(
                200,
                content=b"<html>The requested URL was rejected</html>",
                headers={"Content-Type": "text/html"},
            ),
            "não é JSON",
        ),
        (
            httpx2.Response(200, json={"success": False, "error": {"message": "x"}}),
            "success=false",
        ),
        (
            httpx2.Response(
                200, json={"success": True, "result": {"count": 0, "results": []}}
            ),
            "não devolveu pacotes",
        ),
    ],
    ids=["html", "success-false", "vazio"],
)
def test_mensagem_resposta_invalida(resposta: httpx2.Response, trecho: str) -> None:
    """HTML, ``success: false`` e resultado vazio: "resposta inválida", sem repetir."""
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        return resposta

    with pytest.raises(DiscoverError) as info:
        _discover(handler, Relogio())
    assert "resposta inválida" in str(info.value)
    assert trecho in str(info.value)
    assert "não respondeu" not in str(info.value)
    assert len(chamadas) == 1


def test_mensagem_prazo_esgotado_nao_diz_nao_respondeu() -> None:
    relogio = Relogio()

    def handler(request: httpx2.Request) -> httpx2.Response:
        relogio.agora += 400.0
        raise httpx2.ReadTimeout("sem resposta", request=request)

    with pytest.raises(DiscoverError) as info:
        _discover(handler, relogio)
    assert "prazo total" in str(info.value)
    assert "resposta inválida" not in str(info.value)


def test_http_403_e_recusa_nao_repete() -> None:
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        return httpx2.Response(403, content=b"blocked")

    with pytest.raises(DiscoverError, match="recusou o package_search .HTTP 403"):
        _discover(handler, Relogio())
    assert len(chamadas) == 1


@pytest.mark.parametrize("count", [None, "muitos", [1], {}], ids=str)
def test_count_malformado_e_resposta_invalida(count: object) -> None:
    """``count`` nulo ou não numérico não vira ``TypeError`` com traceback."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        corpo = {
            "success": True,
            "result": {"count": count, "results": [{"name": "x"}]},
        }
        return httpx2.Response(200, json=corpo)

    with pytest.raises(DiscoverError, match="resposta inválida.*count") as info:
        _discover(handler, Relogio())
    assert isinstance(info.value, DiscoverError)
