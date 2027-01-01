"""Cobertura do JSON pelos CSV diários (concessionária, dia) e o cache dos pares.

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from collections.abc import Collection, Iterable
from datetime import date
from functools import lru_cache
from pathlib import Path

import polars as pl
from quantilica.analytics.lake import sha256_file
from quantilica.core.lake import dataset_lock

from antt_fetcher.lake_comum import logger
from antt_fetcher.lake_leitura import _file_granularity, _member_as_text, _scan_text
from antt_fetcher.lake_nomes import YEAR_COLUMNS, _slug_of, _source_url_name

# --- Cobertura do JSON pelos CSV diarios (concessionaria, dia) ----------------
Pair = tuple[str, str]  # (concessionaria normalizada, ``AAAA-MM-DD``)
_UNKNOWN: Pair = ("", "")  # registro do JSON sem concessionaria ou sem dia

_DMY = r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})(?:\D|$)"
_YMD = r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:\D|$)"
_SA_SUFFIX = re.compile(r"\bs\s*[./]\s*a\b\.?|\bsa\s*$")


def _norm_conc(name: str) -> str:
    """Nome de concessionaria comparavel: sem acento, minusculas, sem ``S.A.`` /
    ``S/A`` / ``SA`` no fim e com espacos e pontuacao reduzidos a ``_``."""
    text = unicodedata.normalize("NFKD", name.strip().lower())
    text = text.encode("ascii", "ignore").decode("ascii")
    text = _SA_SUFFIX.sub(" ", text)
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _day_of(value: str) -> str | None:
    """``AAAA-MM-DD`` de uma data ``dd/mm/aaaa`` ou ``aaaa-mm-dd``."""
    for pattern, order in ((_DMY, "dmY"), (_YMD, "Ymd")):
        if match := re.match(pattern, value):
            parts = dict(zip(order, match.groups(), strict=True))
            try:
                parsed = date(int(parts["Y"]), int(parts["m"]), int(parts["d"]))
            except ValueError:
                return None
            return parsed.isoformat()
    return None


def _day_expr(column: str) -> pl.Expr:
    """``_day_of`` como expressao do Polars."""
    value = pl.col(column).cast(pl.String)
    year = pl.coalesce(
        value.str.extract(_DMY, 3),
        value.str.extract(_YMD, 1),
    ).cast(pl.Int32, strict=False)
    month = pl.coalesce(
        value.str.extract(_DMY, 2),
        value.str.extract(_YMD, 2),
    ).cast(pl.Int32, strict=False)
    day = pl.coalesce(
        value.str.extract(_DMY, 1),
        value.str.extract(_YMD, 3),
    ).cast(pl.Int32, strict=False)
    iso = pl.format(
        "{}-{}-{}",
        year.cast(pl.String).str.zfill(4),
        month.cast(pl.String).str.zfill(2),
        day.cast(pl.String).str.zfill(2),
    )
    return (
        pl.when(year.is_between(1, 9999))
        .then(iso.str.to_date("%Y-%m-%d", strict=False).dt.to_string("%Y-%m-%d"))
        .otherwise(None)
    )


def _json_pairs(json_file: Path, ds_id: str) -> frozenset[Pair]:
    """Pares (concessionaria, dia) do JSON, lidos linha a linha. Registro sem
    concessionaria ou sem dia valido entra como ``_UNKNOWN``: nunca esta
    coberto."""
    conc = re.compile(r'"concessionaria"\s*:\s*"((?:[^"\\]|\\.)*)"')
    date_re = re.compile(
        r'"(?:' + "|".join(YEAR_COLUMNS[ds_id]) + r')"\s*:\s*"((?:[^"\\]|\\.)*)"'
    )
    found: set[Pair] = set()
    with open(json_file, encoding="utf-8-sig") as fh:
        for line in fh:
            if not line.strip():
                continue
            c, d = conc.search(line), date_re.search(line)
            day = _day_of(json.loads(f'"{d[1]}"')) if d else None
            if c and day:
                found.add((_norm_conc(json.loads(f'"{c[1]}"')), day))
            else:
                found.add(_UNKNOWN)
    return frozenset(found)


@lru_cache(maxsize=512)
def _csv_pairs_cached(
    path: str, size: int, mtime_ns: int, ds_id: str
) -> frozenset[Pair]:
    raw_csv = Path(path)
    with _member_as_text(raw_csv, None) as text_path:
        lf, names = _scan_text(text_path, ds_id, raw_csv.name)
        date_col = next((c for c in YEAR_COLUMNS[ds_id] if c in names), None)
        if "concessionaria" not in names or date_col is None:
            return frozenset()
        granularity = _file_granularity(
            lf, date_col, _source_url_name(raw_csv), raw_csv.name
        )
        if granularity != "dia":  # o mensal consolidado nao cobre o JSON diario
            return frozenset()
        distinct = lf.select("concessionaria", date_col).unique().collect()
    return frozenset(
        (_norm_conc(c), day)
        for c, d in distinct.iter_rows()
        if c is not None and d is not None and (day := _day_of(d)) is not None
    )


CACHE_DIR_ENV = "QUANTILICA_LAKE_CACHE_DIR"
_LEGACY_CACHE_NAME = ".cobertura-pares.json"


def lake_cache_dir() -> Path:
    """Diretorio de cache do build, FORA do lake.

    ``QUANTILICA_LAKE_CACHE_DIR`` quando definida; senao
    ``$XDG_CACHE_HOME/quantilica/lake`` (se absoluto) ou ``~/.cache/quantilica/lake``.
    """
    explicit = os.environ.get(CACHE_DIR_ENV, "").strip()
    if explicit:
        return Path(explicit).expanduser()
    xdg = os.environ.get("XDG_CACHE_HOME", "").strip()
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / "quantilica" / "lake"
    return Path.home() / ".cache" / "quantilica" / "lake"


class _PairsCache:
    """Cache persistente dos pares (concessionaria, dia) por arquivo bruto.

    A cobertura do JSON pelos CSV diarios (``_json_coverage``) pede os pares de
    TODOS os CSV diarios vigentes e os do proprio JSON, lidos do arquivo inteiro:
    sem cache, todo build os leria de novo mesmo sem nada ter mudado. O cache mora
    FORA do lake (``<cache>/antt/<conjunto>/cobertura-pares.json``, ver
    :func:`lake_cache_dir`): o lake pode ser uma camada temporaria descartada
    depois da publicacao, e um cache dentro dele sumiria a cada build. Vale por
    ``(nome, sha256 do arquivo, nome na URL de origem)``: o sha256 vem do sidecar
    quando confiavel (nao le o arquivo), e muda se o conteudo mudar; o nome e a
    URL entram porque a granularidade depende deles. Sem sidecar o sha256 sai da
    leitura do arquivo (so perde a economia). Cache ausente, ilegivel, de outra
    versao ou com entrada estranha e ignorado e refeito.
    """

    FILENAME = "cobertura-pares.json"
    # Mudou ``_csv_pairs``/``_json_pairs`` (o que entra nos pares)? Incremente.
    VERSION = 2

    def __init__(self, ds_id: str, legacy_dataset_dir: Path | None = None) -> None:
        self.path = lake_cache_dir() / "antt" / ds_id / self.FILENAME
        self._data: dict[str, dict[str, list[list[str]]]] = {"csv": {}, "json": {}}
        self._used: dict[str, set[str]] = {"csv": set(), "json": set()}
        self._dirty = False
        if legacy_dataset_dir is not None:
            # Versoes anteriores gravavam o cache dentro do dataset do lake.
            try:
                (legacy_dataset_dir / _LEGACY_CACHE_NAME).unlink(missing_ok=True)
            except OSError as exc:
                logger.warning("ANTT: cache antigo nao removido (%s)", exc)
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if raw.get("version") == self.VERSION:
                for kind in ("csv", "json"):
                    entries = raw.get(kind) or {}
                    if isinstance(entries, dict):
                        self._data[kind] = {
                            k: v for k, v in entries.items() if isinstance(v, list)
                        }
        except (OSError, ValueError, AttributeError):
            pass

    @staticmethod
    def key(raw_file: Path) -> str:
        return f"{raw_file.name}|{sha256_file(raw_file)}|{_source_url_name(raw_file)}"

    def get(self, kind: str, raw_file: Path) -> frozenset[Pair] | None:
        key = self.key(raw_file)
        self._used[kind].add(key)
        pairs = self._data[kind].get(key)
        if pairs is None:
            return None
        try:
            return frozenset((str(c), str(m)) for c, m in pairs)
        except (TypeError, ValueError):
            return None

    def put(self, kind: str, raw_file: Path, pairs: frozenset[Pair]) -> None:
        key = self.key(raw_file)
        self._used[kind].add(key)
        self._data[kind][key] = [[c, m] for c, m in sorted(pairs)]
        self._dirty = True

    def save(self, *, prune_csv: bool = False) -> None:
        """Grava (tmp + rename) o que mudou. ``prune_csv`` tira as entradas de CSV
        que a consulta nao usou (arquivo que saiu do bruto vigente)."""
        if prune_csv:
            stale = set(self._data["csv"]) - self._used["csv"]
            for key in stale:
                del self._data["csv"][key]
            self._dirty = self._dirty or bool(stale)
        if not self._dirty:
            return
        payload = {"version": self.VERSION, **self._data}
        tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
            os.replace(tmp, self.path)
            self._dirty = False
        except OSError as exc:  # cache e so economia: nunca derruba o build
            logger.warning("ANTT: cache de cobertura nao gravado (%s)", exc)
            tmp.unlink(missing_ok=True)


def _csv_pairs(
    raw_csv: Path, ds_id: str, cache: _PairsCache | None = None
) -> frozenset[Pair]:
    """Pares (concessionaria, dia) que um CSV DIARIO traz, lidos do arquivo inteiro
    (so as duas colunas, em streaming); vazio para o mensal consolidado. Com
    ``cache``, o arquivo so e lido quando o sha256 dele nao esta no cache."""
    if cache is not None:
        hit = cache.get("csv", raw_csv)
        if hit is not None:
            return hit
    st = raw_csv.stat()
    pairs = _csv_pairs_cached(str(raw_csv), st.st_size, st.st_mtime_ns, ds_id)
    if cache is not None:
        cache.put("csv", raw_csv, pairs)
    return pairs


def _json_coverage(
    json_file: Path,
    ds_id: str,
    selected: Iterable[Path],
    cache: _PairsCache | None = None,
) -> tuple[frozenset[Pair], bool]:
    """Pares do JSON que ja entram pelos CSV diarios vigentes, e se o JSON ficou
    todo coberto (nada dele precisa ser escrito). Com ``cache``, nenhum bruto e
    lido quando todos ja estao nele (por sha256)."""
    covered: set[Pair] = set()
    for f in selected:
        if f.suffix.lower() == ".csv" and _slug_of(f.name) == ds_id:
            covered |= _csv_pairs(f, ds_id, cache)
    pairs = cache.get("json", json_file) if cache is not None else None
    if pairs is None:
        pairs = _json_pairs(json_file, ds_id)
        if cache is not None:
            cache.put("json", json_file, pairs)
    if cache is not None:
        cache.save(prune_csv=True)
    return frozenset(pairs & covered), bool(pairs) and pairs <= covered


def _json_key(base: str, skipped: frozenset[Pair]) -> str:
    """Chave do Parquet do JSON: a base mais um hash do que sai dele, de modo que
    a mesma entrada com outra cobertura nao seja pulada como ja convertida."""
    if not skipped:
        return base
    text = "\n".join(f"{c}|{m}" for c, m in sorted(skipped))
    return f"{base}_cov{hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]}"  # noqa: S324


def _footer_file_key(path: Path) -> str | None:
    """Chave de arquivo gravada no rodape do Parquet (``None`` se ilegivel)."""
    try:
        import pyarrow.parquet as pq

        value = (pq.ParquetFile(path).metadata.metadata or {}).get(
            b"quantilica.file_key"
        )
    except Exception:  # noqa: BLE001 - rodape ilegivel: nao e nosso para apagar
        return None
    return value.decode() if value else None


def _purge_json_parquets(
    dataset_dir: Path,
    base: str,
    keep: str | None,
    protected: Collection[str] = (),
) -> list[Path]:
    """Remove, de todas as particoes, os Parquets da chave do JSON (``base`` e
    ``base_cov<hash>``, com ou sem ``-NNN``) que nao sao ``keep``.

    Nunca apaga um Parquet de outro arquivo: a chave por nome tem de ser a do JSON
    (nao uma das ``protected``, chaves dos outros arquivos vigentes) e o rodape
    (``quantilica.file_key``) tem de dizer a mesma chave.
    """
    pattern = re.compile(
        rf"^({re.escape(base)}(?:_cov[0-9a-f]{{8}})?)(?:-\d{{3}})?\.parquet$"
    )
    removed: list[Path] = []
    if not dataset_dir.is_dir():
        return removed
    with dataset_lock(dataset_dir):
        for path in sorted(dataset_dir.glob("ano=*/*.parquet")):
            match = pattern.match(path.name)
            if not match or match[1] == keep or match[1] in protected:
                continue
            if _footer_file_key(path) != match[1]:
                logger.warning(
                    "ANTT %s: nao e Parquet do JSON (rodape diz %r); mantido",
                    path,
                    _footer_file_key(path),
                )
                continue
            path.unlink()
            removed.append(path)
    return removed


def _without_pairs(
    lf: pl.LazyFrame, names: list[str], ds_id: str, pairs: frozenset[Pair]
) -> pl.LazyFrame:
    """Tira as linhas cuja (concessionaria normalizada, dia) esta em ``pairs``.
    Linha sem concessionaria ou sem dia valido fica."""
    date_col = next((c for c in YEAR_COLUMNS[ds_id] if c in names), None)
    if "concessionaria" not in names or date_col is None:
        return lf
    distinct = lf.select("concessionaria").unique().collect()
    mapping = pl.DataFrame(
        {
            "concessionaria": distinct["concessionaria"],
            "_c": [
                _norm_conc(c) if c is not None else None
                for c in distinct["concessionaria"]
            ],
        }
    )
    covered = pl.DataFrame(
        {
            "_c": [c for c, _ in sorted(pairs)],
            "_d": [d for _, d in sorted(pairs)],
            "_cobertura": [True] * len(pairs),
        }
    )
    return (
        lf.join(mapping.lazy(), on="concessionaria", how="left")
        .with_columns(_day_expr(date_col).alias("_d"))
        .join(covered.lazy(), on=["_c", "_d"], how="left")
        .filter(pl.col("_cobertura").is_null())
        .drop("_c", "_d", "_cobertura")
    )
