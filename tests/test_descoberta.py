"""Falha de descoberta do catálogo vira erro do ``sync`` e do ``check`` (sem rede)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest
from quantilica.cli import discovery
from quantilica.cli.sdk import FetcherApp
from typer.testing import CliRunner

from antt_fetcher import catalog
from antt_fetcher.plugin import EXPECTED_EMPTY_GROUPS, app, fetcher

runner = CliRunner()

PACOTES = ["pacote-bom", "pacote-fora"]


def _recurso(slug: str) -> dict[str, Any]:
    return {
        "id": f"id-{slug}",
        "name": f"Recurso {slug}",
        "format": "CSV",
        "url": f"https://x/{slug}.csv",
        "size": "100",
        "last_modified": "2026-05-01T10:00:00",
    }


@pytest.fixture(autouse=True)
def ckan_falso(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """CKAN falso: ``pacote-fora`` falha; ``estado['fora']`` liga/desliga a falha."""
    estado: dict[str, Any] = {"fora": {"pacote-fora"}, "chamadas": []}

    def package_show(self: Any, package_id: str) -> dict[str, Any]:
        estado["chamadas"].append(package_id)
        if package_id in estado["fora"]:
            raise RuntimeError("HTTP 503 do CKAN")
        return {"resources": [_recurso(package_id)]}

    monkeypatch.setattr(catalog, "_CACHE", {})
    monkeypatch.setattr(catalog, "_FAILURES", {})
    monkeypatch.setattr(
        catalog,
        "DATASETS_BY_GROUP",
        {
            "rodovias": list(PACOTES),
            "cargas": ["pacote-fora"],
            "ouvidoria": [],
            "govbr": [],
        },
        raising=False,
    )
    monkeypatch.setattr(catalog.AnttClient, "package_show", package_show)
    monkeypatch.setattr(
        catalog.AnttClient,
        "pick_package_resources",
        lambda self, package, prefer=("CSV", "JSON", "ZIP"): package["resources"],
    )
    fetcher.discovery.pending.clear()
    return estado


@pytest.fixture(autouse=True)
def download_simulado(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Sem rede: o download de cada entrada dá certo e anota o id."""
    baixados: list[str] = []

    def baixa(self: Any, entry: dict, output_dir: Path, **kw: Any) -> Path:
        baixados.append(entry["id"])
        return output_dir / entry["id"]

    monkeypatch.setattr(FetcherApp, "download_entry", baixa)
    return baixados


def _sync(tmp_path: Path, *grupos: str):
    resumo = tmp_path / "resumo.json"
    res = runner.invoke(
        app,
        ["sync", *grupos, "-o", str(tmp_path / "bruto"), "--summary-json", str(resumo)],
    )
    dados = json.loads(resumo.read_text()) if resumo.exists() else None
    return res, dados


def test_pacote_que_falha_conta_como_falha_do_grupo() -> None:
    entries = catalog.list_datasets("rodovias")
    assert [e["slug"] for e in entries] == ["pacote-bom"]  # o outro segue baixando
    (falha,) = catalog.group_failures("rodovias")
    assert falha.startswith("pacote-fora: RuntimeError: ")
    assert "503" in falha
    assert catalog.group_failures("cargas") == []  # grupo não listado


def test_falha_nao_vai_para_o_cache(ckan_falso: dict[str, Any]) -> None:
    """A próxima listagem tenta de novo; com o CKAN de volta, a falha some."""
    catalog.list_datasets("rodovias")
    assert "rodovias" not in catalog._CACHE
    ckan_falso["fora"] = set()
    entries = catalog.list_datasets("rodovias")
    assert [e["slug"] for e in entries] == PACOTES
    assert catalog.group_failures("rodovias") == []
    assert "rodovias" in catalog._CACHE
    chamadas = len(ckan_falso["chamadas"])
    catalog.list_datasets("rodovias")  # agora do cache
    assert len(ckan_falso["chamadas"]) == chamadas


def test_falha_vai_ao_log_em_error(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        discovery.list_group(fetcher, "rodovias", tolerant=False)
    mensagens = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert any("pacote-fora" in m and "503" in m for m in mensagens)
    assert any("grupo rodovias" in m for m in mensagens)


def test_sync_com_um_pacote_fora_sai_3(
    tmp_path: Path, download_simulado: list[str]
) -> None:
    res, resumo = _sync(tmp_path, "rodovias")
    assert res.exit_code == 3
    assert download_simulado  # o pacote bom baixou
    assert resumo is not None
    assert resumo["exit_code"] == 3
    (erro,) = resumo["errors"]
    assert erro["id"] == "descoberta:rodovias"
    assert "pacote-fora" in erro["message"] and "503" in erro["message"]
    assert resumo["failed"] == 1
    assert resumo["total"] == resumo["succeeded"] + 1


def test_sync_com_todos_os_pacotes_fora_sai_1_com_a_causa(tmp_path: Path) -> None:
    res, resumo = _sync(tmp_path, "cargas")
    assert res.exit_code == 1
    assert resumo is not None
    assert resumo["exit_code"] == 1
    assert "catálogo vazio" in resumo["error"]
    assert [e["id"] for e in resumo["errors"]] == ["descoberta:cargas"]
    assert "503" in resumo["errors"][0]["message"]


def test_falha_so_vale_para_o_grupo_pedido(
    tmp_path: Path, ckan_falso: dict[str, Any]
) -> None:
    """A falha de ``rodovias`` não vaza para um ``sync`` só de ``cargas``."""
    res, resumo = _sync(tmp_path, "rodovias")
    assert res.exit_code == 3
    ckan_falso["fora"] = {"outro"}  # o CKAN volta; ``cargas`` é sadio
    catalog._CACHE.clear()
    catalog._FAILURES.clear()
    fetcher.discovery.pending.clear()
    res, resumo = _sync(tmp_path, "cargas")
    assert res.exit_code == 0
    assert resumo is not None and resumo["errors"] == []


def test_grupo_so_de_catalogo_vazio_sai_0(tmp_path: Path) -> None:
    """``ouvidoria`` é vazio por desenho: sem aviso de catálogo vazio nem erro."""
    res, resumo = _sync(tmp_path, "ouvidoria")
    assert res.exit_code == 0
    assert resumo is not None
    assert resumo["errors"] == []
    assert resumo.get("empty_groups", []) == []


def test_grupos_vazios_por_desenho() -> None:
    assert set(EXPECTED_EMPTY_GROUPS) == {"ouvidoria", "tecnologia", "visualizacoes"}
    assert fetcher.expected_empty_groups == frozenset(EXPECTED_EMPTY_GROUPS)
    # Só grupos sem pacote R1 e sem descoberta própria.
    from antt_fetcher.constants import DATASETS_BY_GROUP

    sem_pacote = {g for g, slugs in DATASETS_BY_GROUP.items() if not slugs}
    assert set(EXPECTED_EMPTY_GROUPS) <= sem_pacote
    assert sem_pacote - set(EXPECTED_EMPTY_GROUPS) == {"govbr"}


def test_falha_nao_vaza_para_o_download_seguinte(tmp_path: Path) -> None:
    discovery.list_group(fetcher, "rodovias", tolerant=False)
    assert fetcher.discovery.pending
    assert discovery.take_errors(fetcher)
    assert fetcher.discovery.pending == {}
    assert discovery.take_errors(fetcher) == []


def test_erro_cita_so_as_primeiras_causas(tmp_path: Path) -> None:
    fetcher.discovery.pending["rodovias"] = [
        discovery.DiscoveryFailure("rodovias", f"p{i}", "erro") for i in range(8)
    ]
    erros = discovery.take_errors(fetcher)
    ((eid, msg),) = erros
    assert eid == "descoberta:rodovias"
    assert "p4: erro" in msg and "p5: erro" not in msg
    assert "(+3 falha(s))" in msg


def _check(tmp_path: Path, *grupos: str):
    plano = tmp_path / "plano.json"
    res = runner.invoke(
        app,
        ["check", *grupos, "-o", str(tmp_path / "bruto"), "--out", str(plano)],
    )
    return res, plano


def _sync_do_plano(tmp_path: Path, plano: Path):
    """Segundo processo: estado limpo, sem listagem (só o plano)."""
    catalog._CACHE.clear()
    catalog._FAILURES.clear()
    fetcher.discovery.pending.clear()
    resumo = tmp_path / "resumo.json"
    res = runner.invoke(
        app,
        [
            "sync",
            "--from-plan",
            str(plano),
            "-o",
            str(tmp_path / "bruto"),
            "--summary-json",
            str(resumo),
        ],
    )
    return res, json.loads(resumo.read_text())


def test_check_com_falha_de_descoberta_sai_0_e_grava_o_item_no_plano(
    tmp_path: Path, ckan_falso: dict[str, Any]
) -> None:
    """A falha vira ``skip-unavailable``/``listing-error``; o plano dos demais fica."""
    res, plano = _check(tmp_path, "rodovias")
    assert res.exit_code == 0, res.output
    itens = json.loads(plano.read_text())["items"]
    por_acao = {i["id"]: i for i in itens}
    erro = por_acao["listing-error:rodovias:pacote-fora"]
    assert erro["action"] == "skip-unavailable"
    assert erro["reason"] == "listing-error"
    assert erro["dataset"] == "rodovias"
    assert erro["entry"]["error_class"] == "RuntimeError"
    assert "503" in erro["entry"]["error"]
    assert erro["url"].endswith("/dataset/pacote-fora")
    baixar = [i for i in itens if i["action"] == "download"]
    assert [i["entry"]["slug"] for i in baixar] == ["pacote-bom"]
    assert fetcher.discovery.pending == {}  # o check não deixa pendência


def test_check_plano_e_sync_from_plan_saem_3_com_o_erro(
    tmp_path: Path, download_simulado: list[str]
) -> None:
    res, plano = _check(tmp_path, "rodovias")
    assert res.exit_code == 0
    res, resumo = _sync_do_plano(tmp_path, plano)
    assert res.exit_code == 3, res.output
    assert len(download_simulado) == 1  # o pacote bom baixou
    (erro,) = resumo["errors"]
    assert erro["id"] == "listing-error:rodovias:pacote-fora"
    assert erro["message"].startswith("RuntimeError: ")
    assert "503" in erro["message"]
    assert resumo["failed"] == 1


def test_check_plano_e_sync_from_plan_saem_1_se_nada_baixa(tmp_path: Path) -> None:
    """``cargas`` só tem o pacote que falha: o plano tem só o item de erro."""
    res, plano = _check(tmp_path, "cargas")
    assert res.exit_code == 0, res.output
    itens = json.loads(plano.read_text())["items"]
    assert [i["action"] for i in itens] == ["skip-unavailable"]
    res, resumo = _sync_do_plano(tmp_path, plano)
    assert res.exit_code == 1, res.output
    assert [e["id"] for e in resumo["errors"]] == ["listing-error:cargas:pacote-fora"]


def test_sync_direto_continua_com_o_erro_descoberta_do_grupo(tmp_path: Path) -> None:
    """Só o ``check`` tolera: no ``sync`` direto a sentinela não é baixada."""
    res, resumo = _sync(tmp_path, "rodovias")
    assert res.exit_code == 3
    assert [e["id"] for e in resumo["errors"]] == ["descoberta:rodovias"]


def test_tolerancia_so_vale_dentro_do_check(tmp_path: Path) -> None:
    _check(tmp_path, "rodovias")
    entradas = discovery.list_group(fetcher, "rodovias", tolerant=False)
    assert all(e.get("type") != "listing-error" for e in entradas)


def test_check_sem_falha_grava_o_plano(
    tmp_path: Path, ckan_falso: dict[str, Any]
) -> None:
    ckan_falso["fora"] = set()
    plano = tmp_path / "plano.json"
    res = runner.invoke(
        app, ["check", "rodovias", "-o", str(tmp_path / "bruto"), "--out", str(plano)]
    )
    assert res.exit_code == 0
    assert plano.exists()
    itens = json.loads(plano.read_text())["items"]
    assert [i["entry"]["slug"] for i in itens] == PACOTES


def test_govbr_fora_do_ar_e_falha(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Cliente:
        def get(self, url: str) -> Any:
            raise ConnectionError("sem rota")

    monkeypatch.setattr(catalog.AnttClient, "__init__", lambda self: None)
    monkeypatch.setattr(catalog.AnttClient, "client", _Cliente(), raising=False)
    entries = catalog.list_datasets("govbr")
    assert entries == []
    (falha,) = catalog.group_failures("govbr")
    assert "ConnectionError" in falha and "sem rota" in falha
    assert "govbr" not in catalog._CACHE


def test_govbr_sem_o_link_do_xlsx_e_falha(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Resposta:
        text = "<html>pagina sem o arquivo</html>"

    class _Cliente:
        def get(self, url: str) -> Any:
            return _Resposta()

    monkeypatch.setattr(catalog.AnttClient, "__init__", lambda self: None)
    monkeypatch.setattr(catalog.AnttClient, "client", _Cliente(), raising=False)
    assert catalog.list_datasets("govbr") == []
    (falha,) = catalog.group_failures("govbr")
    assert "não encontrado" in falha


def test_govbr_saudavel_nao_tem_falha(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Resposta:
        text = '<a href="https://x/origem-destino-2026.xlsx">xlsx</a>'

    class _Cliente:
        def get(self, url: str) -> Any:
            return _Resposta()

    monkeypatch.setattr(catalog.AnttClient, "__init__", lambda self: None)
    monkeypatch.setattr(catalog.AnttClient, "client", _Cliente(), raising=False)
    entries = catalog.list_datasets("govbr")
    assert len(entries) == 1
    assert catalog.group_failures("govbr") == []


@pytest.mark.parametrize("comando", ["sync", "pipeline"])
@pytest.mark.parametrize("grupo", ["rodovias", "cargas"])  # falha parcial e total
def test_dry_run_com_falha_de_descoberta_sai_1(
    tmp_path: Path, download_simulado: list[str], comando: str, grupo: str
) -> None:
    resumo = tmp_path / "resumo.json"
    res = runner.invoke(
        app,
        [
            comando,
            grupo,
            "-o",
            str(tmp_path / "bruto"),
            "--dry-run",
            "--summary-json",
            str(resumo),
        ],
    )
    assert res.exit_code == 1, res.output
    erros = json.loads(resumo.read_text())["errors"]
    assert [e["id"] for e in erros] == [f"descoberta:{grupo}"]
    assert "pacote-fora" in erros[0]["message"]
    assert download_simulado == []
