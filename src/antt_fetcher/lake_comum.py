"""Constantes, logger e contratos de colunas.

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import logging

from quantilica.analytics.lake_comum import load_packaged_contract
from quantilica.analytics.schema import DataContract

from antt_fetcher import __version__

logger = logging.getLogger("antt_fetcher.lake")

SOURCE_ID = "antt"
# Codificacoes do CSV, na ordem: UTF-8 (com ou sem BOM) e, se nao for, Windows-1252.
_ENCODINGS = ("utf-8-sig", "cp1252")
DATASETS = [
    "volume-trafego-praca-pedagio",
    "acidentes-rodovias",
    "rntrc",
    "monitriip-servico-regular-paradas",
    "relatorio-acompanhamento-acidentes-ferroviarios-raaf",
    "ciot",
    "vale-pedagio-obrigatorio",
    "investimentos",
    "praca-de-pedagio",
    "quantidade-possiveis-infratores",
    "volume-radar",
    "volume-sat",
]


CONTRACTS_PACKAGE = "antt_fetcher"
CONVERTER_TAG = f"antt-fetcher {__version__}"


def contrato(dataset_id: str) -> DataContract:
    """Contrato de colunas empacotado de ``dataset_id`` (em cache).

    O contrato é ``contratos/<dataset_id>.columns.toml`` dentro do pacote, lido por
    :mod:`importlib.resources` para valer também a partir de uma wheel.

    Raises:
        FileNotFoundError: O dataset não tem contrato empacotado.
        ContratoInvalido: O contrato quebra as regras de um contrato tipado.
    """
    return load_packaged_contract(CONTRACTS_PACKAGE, dataset_id)


#: Corte, em caracteres, da mensagem de erro no relatório da conversão.
ERROR_LIMIT = 900
