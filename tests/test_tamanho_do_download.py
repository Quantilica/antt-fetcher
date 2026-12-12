"""Download cortado não vira bruto bom, e arquivo cortado não é fresco.

Servidor local de verdade (``http.server`` em thread), que responde chunked, sem
``Content-Length``, e corta o corpo no meio. O tamanho que o CKAN lista
(``remote_size``) é o único que se conhece.
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.http import HttpClient, IncompleteDownloadError

from antt_fetcher import plugin
from antt_fetcher.plugin import fetcher

pytestmark = pytest.mark.skipif(
    "expected_size"
    not in inspect.signature(HttpClient.download_with_manifest).parameters,
    reason="quantilica-core sem expected_size (>= 0.34.0)",
)

CABECALHO = b"data;concessionaria;n\n"
LINHAS = [b'2024-01-01;"ECOVIAS DO ARAGUAIA";%05d\n' % i for i in range(3000)]
CSV = CABECALHO + b"".join(LINHAS)
TOTAL = len(CSV)
CORTE = len(CABECALHO + b"".join(LINHAS[:700]))  # termina em \n
DIA = dt.date(2026, 12, 11)


@dataclass
class Fonte:
    body: bytes = CSV
    cut: int | None = None
    etag: str | None = None
    gets: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


def _handler(fonte: Fonte) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args: object) -> None:
            pass

        def _cabecalhos(self) -> None:
            self.send_response(200)
            if fonte.etag:
                self.send_header("ETag", fonte.etag)
            self.send_header("Content-Type", "text/csv")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()

        def do_HEAD(self) -> None:
            self._cabecalhos()

        def do_GET(self) -> None:
            with fonte.lock:
                fonte.gets += 1
            self._cabecalhos()
            enviado = fonte.body if fonte.cut is None else fonte.body[: fonte.cut]
            for i in range(0, len(enviado), 4096):
                parte = enviado[i : i + 4096]
                self.wfile.write(b"%x\r\n" % len(parte) + parte + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")  # fim limpo, mesmo cortado
            self.wfile.flush()
            self.close_connection = fonte.cut is not None

    return Handler


@pytest.fixture
def nova_fonte() -> Iterator[Callable[[], tuple[Fonte, str]]]:
    abertos: list[tuple[ThreadingHTTPServer, threading.Thread]] = []

    def abre() -> tuple[Fonte, str]:
        fonte = Fonte()
        server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(fonte))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        abertos.append((server, thread))
        return fonte, f"http://127.0.0.1:{server.server_port}/volume-sat.csv"

    yield abre
    for server, thread in abertos:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture(autouse=True)
def cliente(monkeypatch: pytest.MonkeyPatch) -> HttpClient:
    client = HttpClient(attempts=2, retry_base_delay=0.0)
    monkeypatch.setattr(fetcher, "client", client)
    # O carimbo vem do HEAD do sync: aqui é o dia fixo do CKAN.
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: DIA)
    return client


def _entry(url: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": "volume-sat-ecovias",
        "base_id": "volume-sat",
        "name": "Ecovias",
        "url": url,
        "ext": "csv",
        "group": "rodovias",
        "slug": "volume-sat",
        **extra,
    }


def _arquivos(out: Path) -> list[str]:
    return sorted(p.name for p in (out / "rodovias").glob("*")) if out.exists() else []


def test_corte_com_tamanho_do_ckan_nao_vira_bruto(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    fonte.cut = CORTE
    with pytest.raises(IncompleteDownloadError, match=rf"{CORTE} bytes.*{TOTAL}"):
        fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert fonte.gets >= 2
    assert _arquivos(tmp_path) == []


def test_download_completo_com_tamanho_do_ckan_grava(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    path = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert path.read_bytes() == CSV
    manifest = json.loads(Path(f"{path}.manifest.json").read_text())
    assert manifest["size_bytes"] == TOTAL
    assert manifest["dataset_id"] == "rodovias"
    assert manifest["producer"] == "antt"


def test_sem_tamanho_do_ckan_nada_muda(nova_fonte, tmp_path):
    """Sem ``remote_size`` (página do gov.br, CKAN sem tamanho) não há como conferir."""
    fonte, url = nova_fonte()
    fonte.cut = CORTE
    path = fetcher.download_entry(_entry(url), tmp_path)
    assert path.stat().st_size == CORTE
    fonte.cut = None
    fetcher.download_entry(_entry(url, remote_size=0), tmp_path)  # 0 = sem tamanho
    assert fonte.gets == 1


def test_arquivo_cortado_do_mesmo_nome_e_baixado_de_novo(nova_fonte, tmp_path):
    """O incidente: o nome (carimbo) e o sidecar batem, o tamanho não."""
    fonte, url = nova_fonte()
    fonte.cut = CORTE
    cortado = fetcher.download_entry(_entry(url), tmp_path)  # entrou sem conferência
    assert cortado.stat().st_size == CORTE
    fonte.cut = None
    refeito = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert refeito == cortado
    assert refeito.read_bytes() == CSV
    manifest = json.loads(Path(f"{refeito}.manifest.json").read_text())
    assert manifest["size_bytes"] == TOTAL
    assert _arquivos(tmp_path) == sorted(
        [cortado.name, f"{cortado.name}.manifest.json"]
    )


def test_arquivo_do_tamanho_do_ckan_nao_e_baixado_de_novo(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    primeiro = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert fonte.gets == 1
    segundo = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert segundo == primeiro
    assert fonte.gets == 1


def test_fonte_regrava_o_arquivo_com_outro_tamanho_e_baixa(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    primeiro = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    fonte.body = CSV + b'2024-01-02;"ECOVIAS DO ARAGUAIA";99999\n'
    novo_tamanho = len(fonte.body)
    refeito = fetcher.download_entry(_entry(url, remote_size=novo_tamanho), tmp_path)
    assert refeito == primeiro
    assert refeito.read_bytes() == fonte.body


def test_catalogo_velho_com_tamanho_menor_nao_falha(nova_fonte, tmp_path):
    """O arquivo cresceu depois que o CKAN foi lido: só o menor é erro."""
    _, url = nova_fonte()
    path = fetcher.download_entry(_entry(url, remote_size=TOTAL - 300), tmp_path)
    assert path.read_bytes() == CSV


def test_espelho_repassa_argumento_novo_do_host_ao_cliente(nova_fonte, tmp_path):
    _, url = nova_fonte()
    path = fetcher._baixar_com_tamanho(
        url, tmp_path / "rodovias" / "x.csv", TOTAL, max_bytes=10**9
    )
    assert path.read_bytes() == CSV
    # chaves que o espelho já define: ignoradas, em vez de "multiple values"
    path = fetcher._baixar_com_tamanho(
        url,
        tmp_path / "rodovias" / "z.csv",
        TOTAL,
        source_id="outra",
        producer="outro",
        expected_size=1,
    )
    assert path.read_bytes() == CSV
    with pytest.raises(Exception, match="max_bytes"):
        fetcher._baixar_com_tamanho(
            url, tmp_path / "rodovias" / "y.csv", TOTAL, max_bytes=100
        )


def test_url_de_reserva_nao_leva_o_tamanho_da_principal():
    """O tamanho é do arquivo da URL principal; a de reserva pode ser outro."""
    fetcher._esperado.valor = ("https://x.test/principal.csv", TOTAL)
    try:
        assert fetcher._tamanho_esperado("https://x.test/principal.csv") == TOTAL
        assert fetcher._tamanho_esperado("https://x.test/reserva.csv") is None
    finally:
        fetcher._esperado.valor = None
    assert fetcher._tamanho_esperado("https://x.test/principal.csv") is None


def test_tamanho_esperado_de_uma_thread_nao_vaza_para_outra(nova_fonte, tmp_path):
    fonte_ok, url_ok = nova_fonte()
    fonte_cortada, url_cortada = nova_fonte()
    fonte_cortada.cut = CORTE
    entradas = [
        _entry(url_ok, id="ok", remote_size=TOTAL, resource_key="ok"),
        _entry(url_cortada, id="cortada", remote_size=TOTAL, resource_key="cortada"),
    ]
    baixados, total, erros = fetcher.download_datasets(entradas, tmp_path, workers=2)
    assert (baixados, total) == (1, 2)
    assert [e[0] for e in erros] == ["cortada"]
    assert "received" in erros[0][1]
    nomes = _arquivos(tmp_path)
    assert len(nomes) == 2 and all("ok" in n for n in nomes)


# --------------------------------------------------------------------------- #
# Servidor real do portal: ETag "<mtime>-<tamanho>" (100% dos recursos do CKAN)
# --------------------------------------------------------------------------- #


def _etag(tamanho: int) -> str:
    return f'"1793725707.93-{tamanho}"'


@pytest.mark.parametrize("catalogo", ["menor", "maior"])
def test_so_sidecar_com_etag_de_tamanho_e_ckan_divergente_nao_rebaixa(
    nova_fonte, tmp_path, catalogo
):
    """Produção: o ingest remove o bruto, o manifesto fica com ETag igual ao
    ``size_bytes`` e o ``size`` do CKAN diverge do real. Duas rodadas, 0 GET."""
    fonte, url = nova_fonte()
    fonte.etag = _etag(TOTAL)
    path = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    path.unlink()
    assert fonte.gets == 1
    ckan = TOTAL - 40 if catalogo == "menor" else TOTAL + 40
    for _ in range(2):
        fetcher.download_entry(_entry(url, remote_size=ckan), tmp_path)
    assert fonte.gets == 1
    assert not path.exists()


def test_corte_com_etag_de_tamanho_nao_vira_bruto(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    fonte.etag = _etag(TOTAL)
    fonte.cut = CORTE
    with pytest.raises(IncompleteDownloadError):
        fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert _arquivos(tmp_path) == []


def test_arquivo_cortado_com_etag_de_tamanho_e_baixado_de_novo(nova_fonte, tmp_path):
    fonte, url = nova_fonte()
    fonte.etag = _etag(TOTAL)
    path = fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    path.write_bytes(CSV[:CORTE])  # cortado no disco, manifesto intacto
    fetcher.download_entry(_entry(url, remote_size=TOTAL), tmp_path)
    assert path.read_bytes() == CSV
    assert fonte.gets == 2


# --------------------------------------------------------------------------- #
# check: o arquivo no disco de outro tamanho não é fresco
# --------------------------------------------------------------------------- #

URL_CKAN = "https://dados.antt.gov.br/dataset/x/resource/a/download/volume-sat.csv"


def _bruto_e_manifesto(out: Path, *, no_disco: int | None, manifesto: int) -> Path:
    alvo = out / "rodovias" / "volume-sat@20261211.csv"
    alvo.parent.mkdir(parents=True, exist_ok=True)
    if no_disco is not None:
        alvo.write_bytes(b"x" * no_disco)
    Path(f"{alvo}.manifest.json").write_text(
        json.dumps({"url": URL_CKAN, "size_bytes": manifesto}), encoding="utf-8"
    )
    return alvo


def _check(out: Path):
    entry = _entry(URL_CKAN, remote_size=100, remote_modified="2026-12-01T00:00:00")
    return plugin._antt_check_entry(entry, out)


def test_check_arquivo_no_disco_de_outro_tamanho_e_size_mismatch(tmp_path):
    _bruto_e_manifesto(tmp_path, no_disco=40, manifesto=100)
    item = _check(tmp_path)
    assert (item.action, item.reason) == ("download", "size-mismatch")
    assert item.local_exists is True
    assert item.remote_size == 100


def test_check_arquivo_no_disco_do_tamanho_do_ckan_e_fresco(tmp_path):
    _bruto_e_manifesto(tmp_path, no_disco=100, manifesto=100)
    item = _check(tmp_path)
    assert (item.action, item.reason) == ("skip-up-to-date", "ckan-fresh")


def test_check_bruto_removido_pelo_ingest_segue_so_o_manifesto(tmp_path):
    _bruto_e_manifesto(tmp_path, no_disco=None, manifesto=100)
    item = _check(tmp_path)
    assert (item.action, item.reason) == ("skip-up-to-date", "ckan-fresh")


def test_check_manifesto_de_outro_tamanho_segue_ckan_changed(tmp_path):
    _bruto_e_manifesto(tmp_path, no_disco=40, manifesto=40)
    assert _check(tmp_path).reason == "ckan-changed"
