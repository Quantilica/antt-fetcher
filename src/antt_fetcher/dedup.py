"""Descarta a cópia nova de um recurso cujo conteúdo não mudou.

A ANTT não entrega validadores confiáveis (o gov.br não manda ``Last-Modified``;
a data do CKAN muda sem o arquivo mudar), então o ``sync`` rebaixa os mesmos
bytes e, com o carimbo ``@AAAAMMDD`` novo, gravava uma versão a mais de um
arquivo idêntico. Aqui, depois do download, o ``sha256`` da cópia nova é
comparado ao da versão mais recente já guardada do mesmo recurso (mesmo nome-base,
mesma extensão e mesma URL): se for igual, a cópia nova (e só ela) é descartada
e a conferência fica registrada no manifesto da versão que já existia.

Versões antigas nunca são apagadas, nem alteradas além do campo de conferência
``metadata.last_checked`` do manifesto (``sha256``, ``size_bytes``, ``fetched_at``
e o nome ficam como estão).
"""

from __future__ import annotations

import contextlib
import datetime as dt
import glob
import json
import logging
import os
from pathlib import Path
from typing import Any

from quantilica.core.files import write_text_atomic
from quantilica.core.manifests import manifest_sidecar_path

logger = logging.getLogger(__name__)

#: Chave de ``metadata`` do manifesto com o momento (UTC) da última conferência
#: em que a fonte devolveu os mesmos bytes da versão guardada.
LAST_CHECKED_KEY = "last_checked"


def parse_moment(raw: Any) -> dt.datetime | None:
    """ISO 8601 em UTC (sem fuso vale UTC), ou ``None`` se ausente ou ilegível."""
    try:
        moment = dt.datetime.fromisoformat(str(raw))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.UTC)
    return moment.astimezone(dt.UTC)


def verified_at(manifest: dict[str, Any]) -> dt.datetime | None:
    """Último momento em que o conteúdo foi conferido com a fonte.

    O maior entre ``fetched_at`` (o download que gravou a versão) e
    ``metadata.last_checked`` (uma conferência posterior que achou os mesmos
    bytes); ``None`` se nenhum é legível.
    """
    moments = [parse_moment(manifest.get("fetched_at"))]
    metadata = manifest.get("metadata")
    if isinstance(metadata, dict) and metadata.get(LAST_CHECKED_KEY) is not None:
        moments.append(parse_moment(metadata[LAST_CHECKED_KEY]))
    known = [m for m in moments if m is not None]
    return max(known) if known else None


def _split_name(name: str) -> tuple[str, str, str] | None:
    """``(nome-base, carimbo, extensão)`` de ``<base>@<carimbo><ext>``, ou ``None``."""
    base, sep, rest = name.rpartition("@")
    if not sep or not base:
        return None
    stamp, dot, ext = rest.partition(".")
    if not stamp or not dot:
        return None
    return base, stamp, f".{ext}"


def _read_manifest(sidecar: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def latest_same_resource(new: Path, manifest: dict[str, Any]) -> Path | None:
    """Versão mais recente, diferente de ``new``, do mesmo recurso.

    Mesmo nome-base, mesma extensão e mesma URL no manifesto. O recurso se
    identifica pela URL porque um mesmo nome nu já serviu a recursos diferentes
    (um por ano, um por mês) que podem ter bytes iguais sem serem repetição. Só
    contam as versões com manifesto legível: o arquivo sem manifesto não tem como
    provar a URL. A versão pode já ter perdido o arquivo bruto (só o manifesto).
    """
    parts = _split_name(new.name)
    if parts is None:
        return None
    base, _stamp, ext = parts
    url = manifest.get("url")
    if not url:
        return None
    found: list[tuple[str, str, Path]] = []
    pattern = f"{glob.escape(base)}@*{glob.escape(ext)}.manifest.json"
    for sidecar in new.parent.glob(pattern):
        raw = sidecar.with_name(sidecar.name[: -len(".manifest.json")])
        if raw.name == new.name:
            continue
        other = _split_name(raw.name)
        if other is None or other[0] != base or other[2] != ext:
            continue
        data = _read_manifest(sidecar)
        if data is None or data.get("url") != url or not data.get("sha256"):
            continue
        found.append((other[1], raw.name, raw))
    return max(found)[2] if found else None


def mark_checked(existing: Path, moment: dt.datetime | None = None) -> bool:
    """Grava ``metadata.last_checked`` no manifesto de ``existing``.

    Só esse campo muda: o resto do JSON, o mtime e as permissões do manifesto
    ficam como estavam (a idade do manifesto é evidência para o resto da
    pilha; uma conferência não é uma captura nova). Devolve ``False`` se o
    manifesto não pôde ser lido ou gravado (a coleta não falha por isso).
    """
    sidecar = manifest_sidecar_path(existing)
    payload = _read_manifest(sidecar)
    if payload is None:
        return False
    metadata = payload.get("metadata")
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        return False
    stamp = (moment or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    metadata[LAST_CHECKED_KEY] = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    payload["metadata"] = metadata
    try:
        original = sidecar.stat()
    except OSError:
        original = None
    try:
        write_text_atomic(
            sidecar, json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        )
    except Exception as exc:  # noqa: BLE001 - conferência é só registro
        logger.warning(
            "ANTT: não registrei a conferência de %s: %s", existing.name, exc
        )
        return False
    if original is not None:
        with contextlib.suppress(OSError):
            os.utime(sidecar, ns=(original.st_atime_ns, original.st_mtime_ns))
            os.chmod(sidecar, original.st_mode & 0o7777)
    return True


def discard_if_repeated(new: Path) -> Path | None:
    """Descarta ``new`` se repete a versão mais recente do mesmo recurso.

    Chamar só com um arquivo que esta chamada acabou de baixar (nunca com uma
    versão que já existia). Se o ``sha256`` e o tamanho do manifesto de ``new``
    são os da versão mais recente do mesmo recurso, apaga ``new`` e o manifesto
    dele, registra a conferência na versão antiga e devolve o caminho dela.
    Devolve ``None`` (e não toca em nada) se não há versão anterior, se o
    conteúdo é outro ou se falta ``sha256`` num dos lados.
    """
    manifest = _read_manifest(manifest_sidecar_path(new))
    if manifest is None or not manifest.get("sha256"):
        return None
    existing = latest_same_resource(new, manifest)
    if existing is None:
        return None
    previous = _read_manifest(manifest_sidecar_path(existing))
    if (
        previous is None
        or previous.get("sha256") != manifest["sha256"]
        or previous.get("size_bytes") != manifest.get("size_bytes")
    ):
        return None
    for path in (new, manifest_sidecar_path(new)):
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
    mark_checked(existing)
    logger.info(
        "ANTT: %s repete o conteúdo de %s (sha256 igual); versão nova descartada.",
        new.name,
        existing.name,
    )
    return existing
