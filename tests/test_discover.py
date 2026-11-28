"""Testes do ``discover`` da ANTT com amostra gravada do package_search."""

from __future__ import annotations

import json
from pathlib import Path

import httpx2
import pytest
from quantilica.core.http import HttpClient

from antt_fetcher.client import AnttClient
from antt_fetcher.constants import DISCOVER_ATTEMPTS
from antt_fetcher.discover import DiscoverError, discover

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


def _http(handler) -> HttpClient:
    """Cliente no padrão do host (180 s x 5), sem pausa entre tentativas."""
    return HttpClient(
        timeout=180.0,
        attempts=5,
        retry_base_delay=0.0,
        transport=httpx2.MockTransport(handler),
    )


def test_discover_consulta_o_package_search_uma_vez() -> None:
    """Uma chamada só, no endereço certo, com ``rows=1000`` (sem rede)."""
    pacotes = _packages()
    vistos: list[httpx2.URL] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        vistos.append(request.url)
        corpo = {"success": True, "result": {"count": len(pacotes), "results": pacotes}}
        return httpx2.Response(200, json=corpo)

    report = discover(client=AnttClient.for_discovery(_http(handler)))
    assert [str(u).split("?")[0] for u in vistos] == [
        "https://dados.antt.gov.br/api/3/action/package_search"
    ]
    assert vistos[0].params["rows"] == "1000"
    assert report.known == 7


def test_fonte_fora_falha_depressa_com_mensagem_clara() -> None:
    """Fonte que não responde: poucas tentativas e erro que diz o que houve."""
    chamadas: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        chamadas.append(1)
        raise httpx2.ReadTimeout("sem resposta", request=request)

    with pytest.raises(DiscoverError) as info:
        discover(client=AnttClient.for_discovery(_http(handler)))
    assert len(chamadas) == DISCOVER_ATTEMPTS  # e não as 5 do cliente padrão
    mensagem = str(info.value)
    assert "package_search" in mensagem
    assert "dados.antt.gov.br" in mensagem
    assert "150 s" in mensagem


def test_pagina_de_bloqueio_do_waf_e_erro_nao_lista_vazia() -> None:
    """HTML de bloqueio com HTTP 200 vira erro, nunca "tudo removido"."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            content=b"<html>The requested URL was rejected</html>",
            headers={"Content-Type": "text/html"},
        )

    with pytest.raises(DiscoverError):
        discover(client=AnttClient.for_discovery(_http(handler)))
