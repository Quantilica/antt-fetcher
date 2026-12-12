"""Cópia repetida (mesmos bytes, carimbo novo) não vira versão nova (sem rede)."""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import httpx2
import pytest
from quantilica.core.http import HttpClient

from antt_fetcher import dedup, plugin
from antt_fetcher.plugin import REPEATED_REASON, fetcher

URL = "https://dados.antt.gov.br/dataset/x/resource/a/download/radar-a.csv"
OUTRA_URL = "https://dados.antt.gov.br/dataset/x/resource/b/download/radar-b.csv"
CSV_A = b"col1;col2\n1;2\n3;4\n"
CSV_B = b"col1;col2\n1;2\n3;5\n"


def _entry(url: str = URL, **extra: Any) -> dict[str, Any]:
    return {
        "id": "volume-radar-a",
        "base_id": "volume-radar",
        "name": "Radar A",
        "url": url,
        "ext": "csv",
        "group": "rodovias",
        "slug": "volume-radar",
        **extra,
    }


class _Fonte:
    """A fonte simulada: o corpo e a data de hoje do teste mudam à vontade."""

    def __init__(self) -> None:
        self.body = CSV_A
        self.date = dt.date(2026, 11, 10)
        self.gets = 0

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            self.gets += 1
        return httpx2.Response(200, content=self.body)


@pytest.fixture
def fonte(monkeypatch: pytest.MonkeyPatch) -> _Fonte:
    src = _Fonte()
    client = HttpClient(
        attempts=1, retry_base_delay=0.0, transport=httpx2.MockTransport(src.handler)
    )
    monkeypatch.setattr(fetcher, "client", client)
    # O carimbo vem do HEAD do sync: aqui é o "dia" da fonte simulada.
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: src.date)
    return src


def _baixa(out: Path, url: str = URL) -> Path:
    return fetcher.download_entry(_entry(url), out)


def _versoes(out: Path) -> list[str]:
    return sorted(
        p.name for p in (out / "rodovias").glob("*@*") if "manifest" not in p.name
    )


def _manifestos(out: Path) -> list[str]:
    return sorted(p.name for p in (out / "rodovias").glob("*.manifest.json"))


def _manifest(path: Path) -> dict[str, Any]:
    return json.loads(Path(f"{path}.manifest.json").read_text(encoding="utf-8"))


def test_sem_a_correcao_o_sdk_cria_uma_versao_por_carimbo(
    tmp_path: Path, fonte: _Fonte
) -> None:
    """O comportamento do SDK (e o de hoje, sem a correção): uma versão por dia."""
    base = plugin.FetcherApp._download_file
    for dia in (10, 11):
        fonte.date = dt.date(2026, 11, dia)
        destino = plugin.path_builder(tmp_path, _entry(), fonte.date)
        base(fetcher, URL, destino, dataset_id="rodovias")
    assert _versoes(tmp_path) == [
        "volume-radar@20261110.csv",
        "volume-radar@20261111.csv",
    ]


def test_mesmos_bytes_com_carimbo_novo_nao_criam_versao(
    tmp_path: Path, fonte: _Fonte
) -> None:
    primeira = _baixa(tmp_path)
    antes = _manifest(primeira)
    mtime = Path(f"{primeira}.manifest.json").stat().st_mtime_ns
    fonte.date = dt.date(2026, 11, 11)

    segunda = _baixa(tmp_path)

    assert segunda == primeira
    assert _versoes(tmp_path) == ["volume-radar@20261110.csv"]
    assert _manifestos(tmp_path) == ["volume-radar@20261110.csv.manifest.json"]
    assert primeira.read_bytes() == CSV_A
    depois = _manifest(primeira)
    assert fonte.gets == 2  # a conferência continua baixando: não há validador
    # Só o registro da conferência muda; o resto do manifesto é o de antes.
    assert depois["metadata"].pop(dedup.LAST_CHECKED_KEY).endswith("Z")
    assert depois == antes
    assert Path(f"{primeira}.manifest.json").stat().st_mtime_ns == mtime


def test_o_resumo_do_sync_trata_a_copia_descartada_como_pulada(
    tmp_path: Path, fonte: _Fonte
) -> None:
    primeira = _baixa(tmp_path)
    assert fetcher.download_skip_reason(_entry(), primeira) is None
    fonte.date = dt.date(2026, 11, 11)
    segunda = _baixa(tmp_path)
    assert fetcher.download_skip_reason(_entry(), segunda) == REPEATED_REASON
    # Uma vez só: o mesmo caminho depois, sem nova cópia repetida, volta ao normal.
    assert fetcher.download_skip_reason(_entry(), segunda) is None


def test_base_sem_o_gancho_nao_levanta_e_a_copia_repetida_segue_descartada(
    tmp_path: Path, fonte: _Fonte, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Num quantilica-cli sem `download_skip_reason` (anterior à 0.33.0), o gancho
    do plugin não levanta ``AttributeError`` e a cópia repetida segue descartada."""
    base = plugin.AnttApp.__mro__[1]
    if hasattr(base, "download_skip_reason"):
        monkeypatch.delattr(base, "download_skip_reason")
    assert not hasattr(super(plugin.AnttApp, fetcher), "download_skip_reason")
    primeira = _baixa(tmp_path)
    assert fetcher.download_skip_reason(_entry(), primeira) is None
    fonte.date = dt.date(2026, 11, 11)
    segunda = _baixa(tmp_path)
    assert segunda == primeira
    assert _versoes(tmp_path) == ["volume-radar@20261110.csv"]
    assert fetcher.download_skip_reason(_entry(), segunda) == REPEATED_REASON
    assert fetcher.download_skip_reason(_entry(), segunda) is None


def test_conteudo_diferente_cria_versao_nova_como_antes(
    tmp_path: Path, fonte: _Fonte
) -> None:
    _baixa(tmp_path)
    fonte.date, fonte.body = dt.date(2026, 11, 11), CSV_B
    nova = _baixa(tmp_path)
    assert nova.name == "volume-radar@20261111.csv"
    assert nova.read_bytes() == CSV_B
    assert _versoes(tmp_path) == [
        "volume-radar@20261110.csv",
        "volume-radar@20261111.csv",
    ]
    assert dedup.LAST_CHECKED_KEY not in _manifest(nova)["metadata"]
    assert fetcher.download_skip_reason(_entry(), nova) is None


def test_so_a_versao_mais_recente_conta(tmp_path: Path, fonte: _Fonte) -> None:
    """A, B, A: o A de volta é a versão vigente e fica registrado como versão."""
    _baixa(tmp_path)
    fonte.date, fonte.body = dt.date(2026, 11, 11), CSV_B
    _baixa(tmp_path)
    fonte.date, fonte.body = dt.date(2026, 11, 12), CSV_A
    volta = _baixa(tmp_path)
    assert volta.name == "volume-radar@20261112.csv"
    assert len(_versoes(tmp_path)) == 3
    # Repetir o A novamente agora é repetição da mais recente.
    fonte.date = dt.date(2026, 11, 13)
    assert _baixa(tmp_path) == volta
    assert len(_versoes(tmp_path)) == 3


def test_outra_url_com_os_mesmos_bytes_e_outro_recurso(
    tmp_path: Path, fonte: _Fonte
) -> None:
    """Nome nu compartilhado por recursos diferentes: bytes iguais não bastam."""
    _baixa(tmp_path)
    fonte.date = dt.date(2026, 11, 11)
    outro = _baixa(tmp_path, OUTRA_URL)
    assert outro.name == "volume-radar@20261111.csv"
    assert len(_versoes(tmp_path)) == 2


def test_versao_so_com_manifesto_tambem_vale(tmp_path: Path, fonte: _Fonte) -> None:
    """O ingest remove o bruto e deixa o manifesto: a repetição ainda é detectada."""
    primeira = _baixa(tmp_path)
    primeira.unlink()
    fonte.date = dt.date(2026, 11, 11)
    segunda = _baixa(tmp_path)
    assert segunda == primeira
    assert not segunda.exists()
    assert _versoes(tmp_path) == []
    assert _manifestos(tmp_path) == ["volume-radar@20261110.csv.manifest.json"]
    assert dedup.LAST_CHECKED_KEY in _manifest(primeira)["metadata"]


def test_arquivo_sem_manifesto_e_tratado_como_diferente(
    tmp_path: Path, fonte: _Fonte
) -> None:
    legado = tmp_path / "rodovias" / "volume-radar@20261109.csv"
    legado.parent.mkdir(parents=True)
    legado.write_bytes(CSV_A)
    nova = _baixa(tmp_path)
    assert nova.name == "volume-radar@20261110.csv"
    assert legado.exists()
    assert nova.exists()


def test_destino_que_ja_existia_nao_e_tocado(tmp_path: Path, fonte: _Fonte) -> None:
    primeira = _baixa(tmp_path)
    antes = _manifest(primeira)
    again = _baixa(tmp_path)  # mesmo carimbo: a versão existente segue sendo a dela
    assert again == primeira
    assert primeira.read_bytes() == CSV_A
    assert dedup.LAST_CHECKED_KEY not in _manifest(primeira)["metadata"]
    assert _manifest(primeira)["sha256"] == antes["sha256"]


def test_versoes_antigas_nao_sao_apagadas(tmp_path: Path, fonte: _Fonte) -> None:
    _baixa(tmp_path)
    fonte.date, fonte.body = dt.date(2026, 11, 11), CSV_B
    _baixa(tmp_path)
    fonte.date = dt.date(2026, 11, 12)  # B de novo: repete a de 11, a mais recente
    _baixa(tmp_path)
    assert _versoes(tmp_path) == [
        "volume-radar@20261110.csv",
        "volume-radar@20261111.csv",
    ]
    assert (
        dedup.LAST_CHECKED_KEY
        not in _manifest(tmp_path / "rodovias" / "volume-radar@20261110.csv")[
            "metadata"
        ]
    )


def test_o_check_seguinte_nao_rebaixa_de_novo(tmp_path: Path, fonte: _Fonte) -> None:
    """A data do CKAN é posterior ao download, mas o conteúdo já foi conferido."""
    primeira = _baixa(tmp_path)
    side = Path(f"{primeira}.manifest.json")
    payload = json.loads(side.read_text(encoding="utf-8"))
    payload["fetched_at"] = "2026-11-10T08:00:00Z"
    side.write_text(json.dumps(payload), encoding="utf-8")
    entry = _entry(remote_size=len(CSV_A), remote_modified="2026-11-11T09:30:00.000000")

    plano = fetcher.check_entry(entry, tmp_path)
    assert (plano.action, plano.reason) == ("download", "ckan-modified-after-download")

    plugin._index_cache.clear()
    fonte.date = dt.date(2026, 11, 11)
    _baixa(tmp_path)  # mesmos bytes: descartada e conferida agora
    assert _versoes(tmp_path) == ["volume-radar@20261110.csv"]

    plugin._index_cache.clear()
    plano = fetcher.check_entry(entry, tmp_path)
    assert (plano.action, plano.reason) == ("skip-up-to-date", "ckan-fresh")
    assert plano.local_path == str(primeira)

    # Uma edição posterior da fonte volta a ser conferida.
    plugin._index_cache.clear()
    novo = _entry(remote_size=len(CSV_A), remote_modified="2999-01-01T00:00:00")
    plano = fetcher.check_entry(novo, tmp_path)
    assert (plano.action, plano.reason) == ("download", "ckan-modified-after-download")


def test_verified_at_usa_o_maior_momento() -> None:
    base = {"fetched_at": "2026-11-10T08:00:00Z"}
    assert dedup.verified_at(base) == dt.datetime(2026, 11, 10, 8, tzinfo=dt.UTC)
    com = {**base, "metadata": {dedup.LAST_CHECKED_KEY: "2026-12-01T00:00:00Z"}}
    assert dedup.verified_at(com) == dt.datetime(2026, 12, 1, tzinfo=dt.UTC)
    antigo = {**base, "metadata": {dedup.LAST_CHECKED_KEY: "2026-01-01T00:00:00Z"}}
    assert dedup.verified_at(antigo) == dt.datetime(2026, 11, 10, 8, tzinfo=dt.UTC)
    assert dedup.verified_at({"fetched_at": "lixo", "metadata": []}) is None


def test_mark_checked_preserva_permissoes(tmp_path: Path) -> None:
    alvo = tmp_path / "a@20261110.csv"
    side = Path(f"{alvo}.manifest.json")
    side.write_text(json.dumps({"sha256": "x", "metadata": {}}), encoding="utf-8")
    os.chmod(side, 0o600)
    assert dedup.mark_checked(alvo, dt.datetime(2026, 12, 1, 3, 4, 5, tzinfo=dt.UTC))
    assert side.stat().st_mode & 0o777 == 0o600
    assert json.loads(side.read_text())["metadata"] == {
        dedup.LAST_CHECKED_KEY: "2026-12-01T03:04:05Z"
    }
    assert dedup.mark_checked(tmp_path / "ausente@20261110.csv") is False
