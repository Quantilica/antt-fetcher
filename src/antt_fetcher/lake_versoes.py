"""Identidade do recurso, versão vigente do bruto e o que dele já está no lake.

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast
from urllib.parse import urlsplit

from quantilica.analytics.lake import LakeWriter, sha256_file
from quantilica.core.exceptions import StorageError
from quantilica.core.lake import file_key, select_current

from antt_fetcher.lake_comum import contrato, logger
from antt_fetcher.lake_nomes import _NON_TABULAR_SUFFIXES, _dataset_of, _slug_of

# --- Identidade do recurso e versao vigente ---------------------------------
# O nome local ``<slug>@AAAAMMDD`` nao identifica o recurso: versoes antigas do
# fetcher davam o mesmo nome nu a recursos diferentes do pacote (um por mes, ano
# ou concessionaria). O que identifica o recurso e a URL do manifesto; versoes do
# mesmo recurso se substituem (vale o carimbo mais novo) e recursos diferentes
# coexistem. Arquivo sem manifesto (ou sem URL) so tem o nome como identidade.
_RESOURCE_UUID = re.compile(
    r"/resource/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/",
    re.IGNORECASE,
)
_VERSION_STAMP = re.compile(r"@(\d{8})(?:T(\d{6}))?(?:\.[A-Za-z0-9]+)+$")


@dataclass(frozen=True)
class _Resource:
    """Recurso da fonte de um arquivo bruto, lido da URL do manifesto."""

    ident: str  # id do recurso no CKAN, ou a URL sem consulta
    id8: str  # os 8 caracteres que o fetcher poe no fim do nome local
    fetched_at: str


def _read_manifest(raw_file: Path) -> dict[str, object]:
    manifest = raw_file.with_name(raw_file.name + ".manifest.json")
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _normalize_url(url: str) -> str:
    """URL sem consulta nem fragmento, com esquema e host em minusculas e sem a
    barra final: ``HTTPS://Host/a/`` e ``https://host/a`` sao o mesmo recurso."""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/")
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}{path}"


def _resource_of(raw_file: Path) -> _Resource | None:
    """Recurso do arquivo (URL do manifesto ao lado); ``None`` sem URL."""
    data = _read_manifest(raw_file)
    raw_url = str(data.get("url") or "").strip()
    if not raw_url:
        return None
    match = _RESOURCE_UUID.search(raw_url)
    if match:
        ident = match[1].lower()
        id8 = ident[:8]
    else:
        ident = _normalize_url(raw_url)
        id8 = hashlib.sha1(ident.encode("utf-8")).hexdigest()[:8]  # noqa: S324
    return _Resource(ident, id8, str(data.get("fetched_at") or ""))


def _version_stamp(filename: str) -> str:
    """Carimbo ``@AAAAMMDD[THHMMSS]`` do nome local (``''`` se nao houver)."""
    match = _VERSION_STAMP.search(Path(filename.replace("\\", "/")).name)
    return f"{match[1]}{match[2] or '000000'}" if match else ""


def _base_key(raw_file: Path) -> str:
    return file_key(raw_file).lower()


def _is_keyed(raw_file: Path, resource: _Resource) -> bool:
    """O nome local ja traz a chave do recurso (``<slug>_<nome>-<id8>``)?"""
    return _base_key(raw_file).endswith(f"-{resource.id8}")


@dataclass(frozen=True)
class _Current:
    """Versoes vigentes de uma pasta do bruto.

    ``selected`` guarda cada arquivo vigente com a chave-base do seu Parquet;
    ``twins`` os arquivos que repetem o conteudo de um vigente (mesmo recurso,
    mesmo carimbo) sob outro nome; ``superseded`` as versoes antigas;
    ``colliding`` os arquivos que ficaram de fora porque outro arquivo do mesmo
    conjunto daria a mesma chave de Parquet (arquivo -> motivo).
    """

    selected: dict[Path, str]
    twins: frozenset[Path]
    superseded: frozenset[Path]
    colliding: dict[Path, str] = field(default_factory=dict)


def _current_versions(files: Sequence[Path]) -> _Current:
    """Escolhe a versao vigente de cada arquivo bruto.

    Antes de tudo, o arquivo de nome nu que repete (mesmo carimbo e conteudo) um
    arquivo de nome com chave de recurso e gemeo e sai da disputa: nao e uma
    versao independente. Arquivo com recurso conhecido (URL no manifesto) e
    agrupado por pasta e recurso: vale o carimbo mais novo; se ha mais de um
    arquivo no mesmo carimbo (o mesmo recurso sob o nome nu e sob o nome com
    chave), fica um so: o baixado por ultimo, com preferencia para o nome com
    chave. A chave do Parquet e a do nome com chave do recurso; um nome nu ganha
    o sufixo ``_<id8>`` do recurso, para que recursos diferentes de mesmo nome nu
    nao compartilhem o Parquet. Arquivo sem URL segue a regra do nome
    (``select_current``).
    """
    twins = _same_content_twins(files)
    by_resource: dict[tuple[str, str], list[tuple[Path, _Resource]]] = {}
    by_name: list[Path] = []
    for f in files:
        if f in twins:
            continue
        resource = _resource_of(f)
        if resource is None:
            by_name.append(f)
        else:
            by_resource.setdefault((f.parent.as_posix(), resource.ident), []).append(
                (f, resource)
            )

    selected: dict[Path, str] = {}
    superseded: set[Path] = set()
    owner_of: dict[Path, str] = {}
    # ``select_current`` devolve o mesmo tipo que recebe; o TypeVar restrito a
    # ``PurePath`` faz o pyright ler ``PurePath`` (ver ``sigtap``/``loterias``).
    for f in cast("list[Path]", select_current(by_name)):
        selected[f] = _base_key(f)
    superseded.update(set(by_name) - set(selected))

    for versions in by_resource.values():
        newest = max(_version_stamp(f.name) for f, _ in versions)
        current = [fr for fr in versions if _version_stamp(fr[0].name) == newest]
        superseded.update(f for f, _ in versions if _version_stamp(f.name) != newest)
        # Mesmo carimbo: o baixado por ultimo primeiro, depois o nome com chave
        # (o do fetcher atual) antes do nome nu; o nome desempata.
        current.sort(key=lambda fr: fr[0].name)
        current.sort(key=lambda fr: fr[1].fetched_at, reverse=True)
        current.sort(key=lambda fr: not _is_keyed(*fr))
        winner, resource = current[0]
        # A chave do Parquet vem so do recurso (``<slug>_<id8>``), nunca do nome
        # do arquivo: o mesmo recurso que passa de nome nu a nome com chave (ou
        # troca de nome na fonte) continua no mesmo Parquet.
        base = (
            _slug_of(winner.name)
            or _dataset_of(winner.name, winner.name)
            or file_key(winner).lower()
        )
        selected[winner] = f"{base}_{resource.id8}".lower()
        owner_of[winner] = resource.ident
        twins.update(f for f, _ in current[1:])

    # Dois arquivos vigentes do mesmo conjunto com a mesma chave de Parquet (id8
    # repetido, JSON e CSV de nome nu, mesmo nome em duas pastas) escreveriam um
    # sobre o outro: nenhum dos dois e convertido e cada um vira um erro.
    owners: dict[tuple[str, str], dict[str, list[Path]]] = {}
    for f, key in selected.items():
        dataset = _dataset_of(f.name, f.name) or ""
        owner = owner_of.get(f, f.as_posix())
        owners.setdefault((dataset, key), {}).setdefault(owner, []).append(f)
    colliding: dict[Path, str] = {}
    for (_, key), by_owner in owners.items():
        if len(by_owner) > 1:
            names = ", ".join(sorted(f.name for fs in by_owner.values() for f in fs))
            for fs in by_owner.values():
                for f in fs:
                    colliding[f] = f"colisao de chave de Parquet {key!r} entre {names}"
    for f in colliding:
        del selected[f]
    return _Current(selected, frozenset(twins), frozenset(superseded), colliding)


def _same_content_twins(files: Sequence[Path]) -> set[Path]:
    """Arquivos de nome nu que repetem, no mesmo carimbo, o conteudo de um arquivo
    de nome com chave de recurso do mesmo conjunto (o bruto sem manifesto nao diz
    que sao o mesmo recurso). O nome com chave fica.

    So arquivos do mesmo tamanho sao comparados; o hash vem do manifesto ou do
    arquivo. Dois nomes com chave de conteudo igual sao recursos diferentes da
    fonte e ficam os dois.
    """
    buckets: dict[tuple[Path, str, str, int], list[Path]] = {}
    for f in files:
        if f.suffix.lower() in _NON_TABULAR_SUFFIXES:
            continue
        try:
            size = f.stat().st_size
        except OSError:
            continue
        key = (f.parent, _slug_of(f.name), _version_stamp(f.name), size)
        buckets.setdefault(key, []).append(f)
    twins: set[Path] = set()
    for group in buckets.values():
        if len(group) < 2:
            continue
        nus = [f for f in group if _base_key(f) == _slug_of(f.name)]
        keyed = [f for f in group if f not in nus]
        if not nus or not keyed:
            continue
        try:
            digests = {_digest(f) for f in keyed}
            twins.update(f for f in nus if _digest(f) in digests)
        except (OSError, StorageError) as exc:  # arquivo ilegivel: nao e gemeo
            logger.warning("ANTT %s: hash ilegivel (%s); sem comparar", group[0], exc)
    return twins


def _digest(raw_file: Path) -> str:
    """``sha256`` do manifesto ao lado, ou do proprio arquivo."""
    return str(_read_manifest(raw_file).get("sha256") or "").lower() or sha256_file(
        raw_file
    )


def _chaves_das_saidas(saidas: Iterable[str]) -> set[str]:
    """Chaves de arquivo das saidas declaradas (``ano=AAAA/<chave>``)."""
    return {saida.partition("/")[2] for saida in saidas}


def _chaves_do_bruto(chaves: Iterable[str | None], base: str) -> bool:
    """Todas as chaves registradas sao as que o conversor daria hoje a este bruto
    (``base`` ou ``base__<membro>``). Chave diferente (a regra de chaves mudou,
    ou o rodape nao a traz) pede a conversao, como antes."""
    return all(
        k is not None and (k == base or k.startswith(f"{base}__")) for k in chaves
    )


def _saidas_em_dia(writer: LakeWriter, raw_file: Path, ds_id: str) -> list[str] | None:
    """Saidas declaradas do bruto quando ele esta COMPLETO no lake (todas as saidas
    que declarou existem, mesmo sha256, mesma versao do contrato de colunas),
    senao ``None``. So rodapes e sidecar."""
    version = contrato(ds_id).version
    if not writer.origin_complete(raw_file, contract_version=version):
        return None
    return writer.origin_outputs(raw_file, contract_version=version) or None
