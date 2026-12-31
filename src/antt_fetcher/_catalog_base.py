"""Shared types for antt-fetcher catalogs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

Tier = Literal["r1", "listed"]


@dataclass(frozen=True)
class DatasetEntry:
    """Represents a single dataset entry to be downloaded."""

    id: str
    base_id: str
    name: str
    url: str
    ext: str
    group: str
    source: str = "antt"
    year: int | None = None
    quarter: int | None = None
    month: int | None = None
    slug: str | None = None
    # Validadores do recurso no CKAN (tamanho em bytes e last_modified ISO, UTC):
    # permitem o ``check`` sem um HEAD por entrada. Não entram no caminho local.
    remote_size: int | None = None
    remote_modified: str | None = None
    # Identificador estavel do recurso, so em pacotes com varios recursos: entra
    # no nome do arquivo para recursos distintos nao compartilharem o mesmo nome.
    resource_key: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert entry to dict."""
        return asdict(self)


@dataclass(frozen=True)
class GroupInfo:
    """Represents a logical group of dataset entries."""

    name: str
    entries: list[DatasetEntry]

    def to_dict(self) -> dict[str, Any]:
        """Convert group to dict."""
        return {
            "name": self.name,
            "entries": [e.to_dict() for e in self.entries],
        }


@dataclass(frozen=True)
class AnttDataset:
    """Descritor estático de um pacote do CKAN da ANTT.

    Attributes:
        slug: Nome do pacote no CKAN (``base_id`` das entradas).
        group: Grupo (domínio) canônico.
        title: Título do pacote.
        tier: ``r1`` (baixa hoje) ou ``listed`` (listado; download em release futura).
        n_csv: Recursos CSV no snapshot de 2026-11-03 (12 pacotes que cresceram
            foram atualizados em 2026-11-28). Só informativo: o ``discover`` o
            compara com a fonte; o ``sync`` e o ``check`` listam pelo CKAN.
        n_json: Recursos JSON no snapshot, como ``n_csv``.
        n_other: Arquivos de dados fora do CKAN (ex.: XLSX do gov.br).
        note: Observação (volume, ausência de CSV/JSON etc.).
    """

    slug: str
    group: str
    title: str
    tier: Tier
    n_csv: int = 0
    n_json: int = 0
    n_other: int = 0
    note: str = ""

    @property
    def downloadable(self) -> bool:
        """Indica se há CSV, JSON ou outro arquivo de dados para baixar."""
        return bool(self.n_csv or self.n_json or self.n_other)

    def to_dict(self) -> dict[str, Any]:
        """Converte o descritor em dict."""
        data = asdict(self)
        data["downloadable"] = self.downloadable
        return data
