"""File location management for antt-fetcher."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from quantilica.core.storage import (
    BaseDataRepository,
    build_stamped_filename,
    stamp_filename,
)


class DataRepository(BaseDataRepository):
    """Manages local storage for antt-fetcher raw files."""

    def __init__(self, root: Path | str) -> None:
        super().__init__(root)

    def path_for_entry(
        self,
        entry: Mapping[str, Any],
        *,
        last_modified: dt.date | dt.datetime | None = None,
        precision: Literal["date", "datetime"] = "date",
        subdir_by_year: bool = False,
    ) -> Path:
        """Compute the local path for a dataset entry."""
        del subdir_by_year
        group = entry.get("group", "default")
        ext = entry.get("ext", "csv")
        base_id = entry.get("base_id", entry.get("id", "dataset"))
        year = entry.get("year")
        month = entry.get("month")
        quarter = entry.get("quarter")
        slug = entry.get("slug")
        resource_key = entry.get("resource_key")

        timestamp = last_modified or dt.date.today()

        if year is None:
            # recurso unico: ``resource_key`` vazio e o nome segue como sempre foi.
            stem = f"{base_id}_{resource_key}" if resource_key else base_id
            filename = stamp_filename(stem, ext, timestamp, precision=precision)
        elif month is not None:
            partition = f"{year}-{month:02d}"
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id,
                resource_key,
                partition,
                ext=ext,
                timestamp=timestamp,
                precision=precision,
            )
        elif quarter is not None:
            partition = f"{year}-T{int(quarter)}"
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id,
                resource_key,
                partition,
                ext=ext,
                timestamp=timestamp,
                precision=precision,
            )
        else:
            partition = str(year)
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id,
                resource_key,
                partition,
                ext=ext,
                timestamp=timestamp,
                precision=precision,
            )

        return self.storage.path_for(f"{group}/{filename}")
