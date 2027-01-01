"""``antt_fetcher.lake`` continua sendo a porta de entrada do conversor."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

pytest.importorskip("polars")

from lake_modulos import NOMES  # noqa: E402

from antt_fetcher import lake  # noqa: E402

_PASTA = Path(lake.__file__).parent

#: o que o módulo único definia; quem importa de
#: ``antt_fetcher.lake`` conta com eles
_DEFINIDOS = """
    AnttLakeConverter CACHE_DIR_ENV CONTRACTS_PACKAGE CONVERTER_TAG DATASETS
    ERROR_LIMIT GRANULARITY_DATASETS HEADERLESS_COLUMNS JSON_DATASETS MONTHLY_SHARE
    PACKAGE_DATASETS Pair SNAPSHOT_DATASETS SOURCE_ID STAMP_YEAR_DATASETS
    YEAR_COLUMNS _ANO_MAX _ANO_MIN _Current _DATE_LIKE_COLUMN _DAY_VALUE _DMY
    _ENCODINGS _FIRST_OF_MONTH _GENERIC_YEAR_COLUMNS _KNOWN_SLUGS
    _KNOWN_SLUGS_BY_LENGTH _LEGACY_CACHE_NAME _MONTH_VALUE _NON_TABULAR_SUFFIXES
    _PEEK _PairsCache _RESOURCE_UUID _Resource _SA_SUFFIX _STAMP_YEAR _UNKNOWN
    _VERSION_STAMP _YEAR_TOKEN _YMD _base_key _chaves_das_saidas _chaves_do_bruto
    _csv_has_data_row _csv_pairs _csv_pairs_cached _current_versions _dataset_of
    _day_expr _day_of _declared_year _detect_dataset_id _detect_separator _digest
    _end_of_header _escape_stray_quotes _file_granularity _footer_file_key
    _granularity_hint _has_data_row_or_doubt _has_quoted_fields _is_headerless
    _is_keyed _is_readable _json_as_ndjson _json_coverage _json_key _json_pairs
    _member_as_text _norm_conc _normalize_url _purge_json_parquets _read_manifest
    _repair_stray_quotes _resource_of _saidas_em_dia _same_content_twins _scan_text
    _slug_of _source_url_name _stamp_year _version_stamp _without_pairs contrato
    converter lake_cache_dir logger
""".split()


def test_fachada_tem_todos_os_nomes_do_modulo_unico() -> None:
    assert [n for n in _DEFINIDOS if not hasattr(lake, n)] == []


def test_fachada_reexporta_o_mesmo_objeto_que_os_modulos_usam() -> None:
    for nome in NOMES[1:]:
        modulo = importlib.import_module(f"antt_fetcher.{nome}")
        for definido, objeto in vars(modulo).items():
            if definido in _DEFINIDOS:
                assert getattr(lake, definido) is objeto, (nome, definido)


def test_modulos_do_lake_estao_todos_na_lista_e_abaixo_de_mil_linhas() -> None:
    arquivos = sorted(_PASTA.glob("lake*.py"))
    assert sorted(a.stem for a in arquivos) == sorted(NOMES)
    for arquivo in arquivos:
        assert len(arquivo.read_text(encoding="utf-8").splitlines()) < 1000, arquivo


def test_um_so_logger_e_o_nome_publico_da_classe() -> None:
    assert lake.logger.name == "antt_fetcher.lake"
    assert lake.AnttLakeConverter.__module__ == "antt_fetcher.lake"
    assert type(lake.converter) is lake.AnttLakeConverter


def test_modulos_nao_importam_a_fachada() -> None:
    for nome in NOMES[1:]:
        arvore = ast.parse((_PASTA / f"{nome}.py").read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom):
                assert no.module != "antt_fetcher.lake", nome
