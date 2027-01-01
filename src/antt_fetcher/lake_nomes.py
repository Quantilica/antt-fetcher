"""Conjuntos e o que se lê do nome de um bruto: conjunto, ano e URL de origem.

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from antt_fetcher.catalog import CATALOG
from antt_fetcher.lake_comum import DATASETS

# Colunas com data/ano do registro, em ordem de preferencia, por conjunto. A
# particao ``ano`` vem da linha, nao do arquivo. Conjunto ausente de
# ``YEAR_COLUMNS`` usa a lista generica e, se nada casar, a primeira coluna com
# cara de data.
#
# Fotografias/cadastros (``SNAPSHOT_DATASETS``) nao tem data de evento: a data de
# cadastro de um transportador nao diz a qual periodo o retrato pertence. O ano
# vem do periodo declarado no nome do arquivo ou no nome original da URL guardado
# no manifesto (``transportadores_rntrc_12_2024.csv`` -> 2024). Sem periodo (ex.:
# manifesto fora do lugar) o resultado e erro explicito: nada de ano inventado;
# o manifesto precisa estar ao lado do arquivo.
#
# Unica excecao, ``STAMP_YEAR_DATASETS``: ``praca-de-pedagio`` e o cadastro das
# pracas, sem periodo no nome nem na URL; ``ano_do_pnv_snv`` e a versao do mapa
# da malha, nao o ano do registro, e ``data_da_inativacao`` quase sempre vem
# vazia. O ano e o do carimbo ``@AAAAMMDD`` (quando a fotografia foi tirada), com
# aviso no log e sem descartar linhas.
SNAPSHOT_DATASETS = frozenset({"rntrc", "ciot", "praca-de-pedagio"})
STAMP_YEAR_DATASETS = frozenset({"praca-de-pedagio"})
_GENERIC_YEAR_COLUMNS = (
    "data",
    "mes_ano",
    "data_parada",  # monitriip-servico-regular-paradas
    "data_ocorrencia",
    "data_do_acidente",
    "data_acidente",
    "data_da_ocorrencia",
    "data_viagem_progamada",  # grafia da fonte
    "data_hora",
    "data_hora_inicio",
    "data_viagem",
    "data_referencia",
    "ano_mes",
    "ano",
)
YEAR_COLUMNS: dict[str, tuple[str, ...]] = {
    # Serie mensal agregada; "Ano de Emissao" e o ano do registro.
    "vale-pedagio-obrigatorio": ("ano_de_emissao",),
    # Contagem de passagens por dia (radar): ano da data da passagem.
    "quantidade-possiveis-infratores": ("data_da_passagem",),
    # Cada concessionaria publica o seu arquivo; a data pode vir como dd/mm/aaaa
    # ou so mes/ano (02/2025), e o ano sai dos dois.
    "volume-radar": ("data_da_passagem", "mes_ano", "data"),
    # SAT: o CSV traz data_de_passagem em dd/mm/aaaa e o JSON em aaaa-mm-dd.
    "volume-sat": ("data_de_passagem", "data_da_passagem"),
}
# Ultimo recurso, quando nenhuma coluna da lista acima existe (cada concessionaria
# publica o seu CSV de acidentes, com cabecalhos ligeiramente diferentes): a
# primeira coluna cujo nome diga ser uma data. Linha sem ano valido segue para a
# quarentena; nada e inventado.
_DATE_LIKE_COLUMN = re.compile(r"^(data|dt)(_|$)|_data$|^mes_ano$")
_ANO_MIN, _ANO_MAX = 1900, 2100
_YEAR_TOKEN = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
_STAMP_YEAR = re.compile(r"@((?:19|20)\d{2})\d{4}")


def _stamp_year(filename: str) -> int | None:
    """Ano do carimbo ``@AAAAMMDD`` do nome local; ``None`` se nao houver."""
    match = _STAMP_YEAR.search(Path(filename.replace("\\", "/")).name)
    return int(match[1]) if match else None


def _declared_year(*names: str) -> int | None:
    """Ano unico declarado no nome do arquivo/membro; ``None`` se nao houver ou se
    houver mais de um (faixa ``2023-2024`` e ambigua e nao vira partição)."""
    for name in names:
        years = {int(y) for y in _YEAR_TOKEN.findall(name.replace("\\", "/"))}
        if len(years) == 1:
            return years.pop()
        if len(years) > 1:
            return None
    return None


# Conjunto do lake cujo id difere do slug do pacote no CKAN (o nome local usa o
# slug do pacote: ``relatorio-de-acompanhamento-...@AAAAMMDD.csv``).
PACKAGE_DATASETS: dict[str, str] = {
    "relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf": (
        "relatorio-acompanhamento-acidentes-ferroviarios-raaf"
    ),
}

# Conjuntos que publicam o mesmo trafego em arquivos diarios e em arquivos mensais
# consolidados (por concessionaria e ano). Os dois caem na mesma particao ``ano``
# e somar tudo conta o trafego duas vezes; a coluna ``granularidade`` (``dia`` ou
# ``mes``) separa os dois. A granularidade e do ARQUIVO, nao da linha: os arquivos
# mensais antigos das pracas (2010 a 2023) trazem o mes como ``01/MM/AAAA`` e o de
# 2023 tem poucas linhas em outros dias, e nem por isso sao diarios. Vale o que o
# nome do recurso diz (``_diario``, ``_mensal_consolidado``); sem isso, o arquivo e
# mensal quando pelo menos ``MONTHLY_SHARE`` das linhas tem data de mes (``mm/aaaa``)
# ou dia 01, e diario no resto.
GRANULARITY_DATASETS = frozenset(
    {"volume-trafego-praca-pedagio", "volume-radar", "volume-sat"}
)
MONTHLY_SHARE = 0.9
_MONTH_VALUE = r"^\s*(?:\d{1,2}/\d{4}|\d{4}-\d{1,2})\s*$"
_DAY_VALUE = r"^\s*(?:\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{1,2}-\d{1,2})(?:\D.*)?$"
_FIRST_OF_MONTH = r"^\s*(?:0?1/\d{1,2}/\d{4}|\d{4}-\d{1,2}-0?1)(?:\D.*)?$"

_KNOWN_SLUGS = frozenset(DATASETS) | frozenset(CATALOG)
_KNOWN_SLUGS_BY_LENGTH = sorted(_KNOWN_SLUGS, key=len, reverse=True)


def _slug_of(filename: str) -> str:
    """Slug do catalogo no nome local ``<slug>@AAAAMMDD.<ext>`` ('' se nao seguir).

    O nome pode trazer, depois do slug, um identificador (``_``/``-``) do recurso
    ou da particao (``<slug>_<recurso>-<id8>@AAAAMMDD``); vale o maior slug
    conhecido (conjunto do lake ou do catalogo) que seja prefixo seguido de ``_``
    ou ``-``. Sem slug conhecido, devolve o texto antes do ``@``.
    """
    base = Path(filename.replace("\\", "/")).name
    if "@" not in base:
        return ""
    head = base.split("@", 1)[0].lower()
    if head in _KNOWN_SLUGS:
        return head
    for known in _KNOWN_SLUGS_BY_LENGTH:
        if head.startswith(known) and head[len(known)] in "_-":
            return known
    return head


def _detect_dataset_id(filename: str) -> str | None:
    """Conjunto do lake para um arquivo/membro.

    O slug do nome local (``<slug>@AAAAMMDD``) manda: slug de um conjunto do lake
    vale por igualdade; slug catalogado sem conversor (``vale-pedagio-obrigatorio``,
    ``praca-de-pedagio``, ``volume-radar``...) devolve ``None`` em vez de cair na
    heuristica por substring. So nomes sem slug conhecido (membros de ZIP, nomes
    originais da fonte) usam a heuristica.
    """
    slug = _slug_of(filename)
    slug = PACKAGE_DATASETS.get(slug, slug)
    if slug in DATASETS:
        return slug
    if slug in CATALOG:
        return None
    s = filename.lower()
    if "praca" in s or "pedagio" in s or "volume" in s:
        return "volume-trafego-praca-pedagio"
    if "acidente" in s and "ferrovi" in s or "raaf" in s:
        return "relatorio-acompanhamento-acidentes-ferroviarios-raaf"
    if "acidente" in s:
        return "acidentes-rodovias"
    if "rntrc" in s or "transportador" in s:
        return "rntrc"
    if "monitriip" in s or "parada" in s:
        return "monitriip-servico-regular-paradas"
    return None


def _dataset_of(raw_name: str, label: str) -> str | None:
    """Conjunto de um membro (``label``) do arquivo bruto ``raw_name``."""
    if _slug_of(raw_name) in CATALOG:
        return _detect_dataset_id(raw_name)
    return _detect_dataset_id(label) or _detect_dataset_id(raw_name)


# Extensoes que nunca viram tabela (documentacao, imagens, mapas).
_NON_TABULAR_SUFFIXES = frozenset(
    {".pdf", ".doc", ".docx", ".odt", ".txt", ".md", ".html", ".htm", ".png",
     ".jpg", ".jpeg", ".gif", ".kml", ".kmz"}
)  # fmt: skip
# Conjuntos publicados tambem em JSON (``{"chave":[{...}, ...]}``, um registro por
# linha, varios documentos por arquivo, um por concessionaria). O JSON repete
# concessionarias que tem CSV diario (conferido no ``volume-sat``: Nova Rota do
# Oeste, Motiva Minas SP, EPR Via Mineira e Elovias, com as mesmas contagens de
# registros) sob outro nome de recurso. O CSV manda: do JSON so entram as
# concessionarias sem CSV diario vigente, para nao contar as passagens duas vezes.
JSON_DATASETS: frozenset[str] = frozenset({"volume-sat"})


def _is_readable(raw_file: Path) -> bool:
    """Se o conversor sabe ler este arquivo solto (CSV, ou JSON de um conjunto
    JSON)."""
    suffix = raw_file.suffix.lower()
    if suffix == ".csv":
        return True
    return suffix == ".json" and _slug_of(raw_file.name) in JSON_DATASETS


def _source_url_name(raw_file: Path) -> str:
    """Nome do arquivo na URL de origem, lido do manifesto vizinho (``''`` se nao
    houver). O nome local ``<slug>@AAAAMMDD`` perde o periodo que a fonte poe no
    nome (``transportadores_rntrc_10_2020.csv``)."""
    manifest = raw_file.with_name(raw_file.name + ".manifest.json")
    try:
        url = json.loads(manifest.read_text(encoding="utf-8")).get("url") or ""
    except (OSError, ValueError, AttributeError):
        return ""
    return str(url).split("?", 1)[0].rsplit("/", 1)[-1]
