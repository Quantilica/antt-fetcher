"""Tests for antt-fetcher Typer plugin."""

from __future__ import annotations

import re

import pytest
from typer.testing import CliRunner

from antt_fetcher import catalog
from antt_fetcher.plugin import app


@pytest.fixture(autouse=True)
def fake_ckan(monkeypatch: pytest.MonkeyPatch) -> None:
    """Evita rede: injeta um recurso no cache do catálogo."""
    monkeypatch.setattr(
        catalog,
        "_CACHE",
        {
            "rodovias": [
                {
                    "id": "volume-trafego-praca-pedagio-volume-2024",
                    "base_id": "volume-trafego-praca-pedagio",
                    "name": "Volume de Tráfego 2024",
                    "url": "https://x/volume-2024.csv",
                    "ext": "csv",
                    "group": "rodovias",
                    "slug": "volume-trafego-praca-pedagio",
                }
            ],
            "cargas": [],
            "passageiros": [],
            "ferrovias": [],
            "fiscalizacao": [],
            "govbr": [],
        },
    )
    monkeypatch.setattr(catalog, "_FAILURES", {})


def test_cli_list() -> None:
    """Test quantilica antt list."""
    runner = CliRunner()
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "rodovias" in result.output


def test_cli_convert_help() -> None:
    """Test quantilica antt convert --help."""
    runner = CliRunner()
    result = runner.invoke(app, ["convert", "--help"])
    assert result.exit_code == 0
    assert "--lake" in re.sub(r"\x1b\[[0-9;]*m", "", result.output)


def test_aliases_resolve_to_group_not_characters() -> None:
    """Regressão: alias string virava lista de caracteres no FetcherApp."""
    from antt_fetcher.catalog import GROUP_ALIASES, GROUPS
    from antt_fetcher.plugin import fetcher

    for alias, canon in GROUP_ALIASES.items():
        assert fetcher.resolve_groups([alias]) == canon
        assert all(group in GROUPS for group in canon)


def test_discover_com_fonte_fora_sai_1_com_mensagem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Falha do CKAN no ``discover`` é saída 1 e mensagem no erro, sem traceback."""
    from antt_fetcher import discover as discover_mod

    def falha(*args: object, **kwargs: object) -> None:
        raise discover_mod.DiscoverError("CKAN da ANTT não respondeu ao package_search")

    monkeypatch.setattr(discover_mod, "discover", falha)
    result = CliRunner().invoke(app, ["discover", "--json"])
    assert result.exit_code == 1
    assert "CKAN da ANTT não respondeu" in result.output
    assert "Traceback" not in result.output
