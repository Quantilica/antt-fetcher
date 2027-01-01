"""Leitura em streaming do texto tabular (CSV e JSON) e a granularidade do arquivo.

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import os
import re
import tempfile
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import polars as pl
from quantilica.analytics.lake_comum import membro_em_utf8, nome_simples

from antt_fetcher.lake_comum import _ENCODINGS, logger
from antt_fetcher.lake_nomes import _FIRST_OF_MONTH, _MONTH_VALUE, MONTHLY_SHARE


# --- Leitura em streaming ---------------------------------------------------
@contextmanager
def _member_as_text(path: Path, name: str | None) -> Iterator[Path]:
    """Texto tabular do membro: CSV em UTF-8 ou, para ``.json``, NDJSON."""
    if name is None and path.suffix.lower() == ".json":
        with _json_as_ndjson(path) as ndjson:
            yield ndjson
    else:
        with membro_em_utf8(path, name, _ENCODINGS) as csv_path:
            yield csv_path


@contextmanager
def _json_as_ndjson(path: Path) -> Iterator[Path]:
    """Converte ``{"chave":[{...},\\n{...}]}`` (um registro por linha; o arquivo
    pode juntar varios documentos, um por concessionaria) em NDJSON num
    temporario. Linha fora desse formato e erro, nunca descartada."""
    wrapper = re.compile(r'^\{"[^"]+":\[')
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
    ) as tmp:
        dest = Path(tmp) / "membro.ndjson"
        with (
            open(path, encoding="utf-8-sig", newline="") as src,
            open(dest, "w", encoding="utf-8", newline="\n") as out,
        ):
            for number, line in enumerate(src, 1):
                text = wrapper.sub("", line.strip(), count=1)
                if text.endswith("]}"):
                    text = text[:-2]
                text = text.rstrip().rstrip(",")
                if not text:
                    continue
                if not (text.startswith("{") and text.endswith("}")):
                    raise ValueError(
                        f"JSON fora do formato 'um registro por linha' na linha "
                        f"{number}"
                    )
                out.write(text + "\n")
        yield dest


def _detect_separator(csv_path: Path) -> str:
    """``;`` se o cabecalho (primeira linha) o contem, senao ``,``."""
    with open(csv_path, encoding="utf-8", newline="") as fh:
        header = fh.readline()
    return ";" if ";" in header else ","


# Conjuntos com arquivos publicados sem a linha de cabecalho (alguns
# ``volume-radar`` de concessionarias): o cabecalho dos demais arquivos do
# conjunto e aplicado quando a primeira linha e dado, nao nome de coluna.
HEADERLESS_COLUMNS: dict[str, tuple[str, ...]] = {
    "volume-radar": (
        "concessionaria",
        "identificador",
        "rodovia",
        "uf",
        "km_m",
        "municipio",
        "tipo_de_pista",
        "latitude",
        "longitude",
        "data_da_passagem",
        "sentido_da_passagem",
        "faixa_da_passagem",
        "velocidade",
        "tipo_de_veiculo",
        "volume_total",
    ),
}


def _has_quoted_fields(lines: list[str], sep: str) -> bool:
    """Algum campo das primeiras linhas comeca com aspas (CSV com quoting)."""
    return any(line.startswith('"') or f'{sep}"' in line for line in lines)


def _escape_stray_quotes(line: str, sep: str) -> str:
    """Escapa (``""``) a aspa que nao abre nem fecha campo numa linha com aspas
    impares: ``"barreira ou "submarino";0`` -> ``"barreira ou ""submarino";0``.
    """
    out = []
    last = len(line) - 1
    for i, ch in enumerate(line):
        boundary = i == 0 or i == last or line[i - 1] == sep or line[i + 1] == sep
        out.append('""' if ch == '"' and not boundary else ch)
    return "".join(out)


def _repair_stray_quotes(csv_path: Path, sep: str) -> tuple[int, bool]:
    """Reescreve o CSV (temporario, UTF-8) reparando aspas que o leitor rejeita.

    Aspa solta no dado: so linhas com numero impar de aspas mudam (campo com
    quebra de linha tem as aspas nas bordas e aspa ja escapada, ``""``, nao
    torna a linha impar); a aspa que nao abre nem fecha campo e escapada.

    Arquivo cortado no meio de um campo (download incompleto): depois do
    reparo, o total de aspas ainda e impar quando o texto termina dentro de um
    campo aberto (``...;"51 - 80 K`` sem aspa final). A aspa de fechamento e
    acrescentada ao fim da ultima linha, que entra com o que tem (os campos que
    faltam ficam nulos) em vez de o arquivo inteiro ser recusado.

    Devolve ``(linhas_escapadas, campo_fechado)``.
    """
    fixed = 0
    quotes = 0
    pending = ""  # ultima linha lida, ainda nao gravada (pode ganhar o fechamento)
    tmp = csv_path.with_name(csv_path.name + ".reparo")
    with (
        csv_path.open(encoding="utf8", newline="") as src,
        tmp.open("w", encoding="utf8", newline="") as dst,
    ):
        for line in src:
            body = line.rstrip("\r\n")
            if body.count('"') % 2:
                new = _escape_stray_quotes(body, sep)
                if new != body:
                    fixed += 1
                    line = new + line[len(body) :]
            quotes += line.count('"')
            dst.write(pending)
            pending = line
        closed = bool(quotes % 2)
        if closed:
            body = pending.rstrip("\r\n")
            pending = body + '"' + pending[len(body) :]
        dst.write(pending)
    if fixed or closed:
        os.replace(tmp, csv_path)
    else:
        tmp.unlink()
    return fixed, closed


def _is_headerless(first_line: str, sep: str, header: tuple[str, ...]) -> bool:
    """A primeira linha tem o numero de campos do cabecalho mas nao os nomes."""
    fields = [f.strip().strip('"') for f in first_line.split(sep)]
    return len(fields) == len(header) and nome_simples(fields[0]) != header[0]


def _granularity_hint(*names: str) -> str | None:
    """``mes`` ou ``dia`` pelo nome do recurso (URL do manifesto, nome local):
    ``mensal`` / ``diario``; ``None`` se nenhum ou se os dois aparecem."""
    found: set[str] = set()
    for name in names:
        text = unicodedata.normalize("NFKD", name.lower())
        text = text.encode("ascii", "ignore").decode("ascii")
        if "mensal" in text:
            found.add("mes")
        if "diario" in text:
            found.add("dia")
        if found:
            break
    return found.pop() if len(found) == 1 else None


def _file_granularity(
    lf: pl.LazyFrame, date_column: str | None, *hints: str
) -> str | None:
    """Granularidade do arquivo: ``mes``, ``dia`` ou ``None`` (sem coluna de data).

    O nome do recurso manda; sem ele, ``mes`` se ao menos ``MONTHLY_SHARE`` das
    linhas tem data de mes (``mm/aaaa``) ou dia 01, ``dia`` no resto. Uma leitura
    de uma coluna so, em streaming.
    """
    if date_column is None:
        return None
    if (hint := _granularity_hint(*hints)) is not None:
        return hint
    value = pl.col(date_column)
    monthly = value.str.contains(_MONTH_VALUE) | value.str.contains(_FIRST_OF_MONTH)
    total, month_like = lf.select(pl.len(), monthly.sum().fill_null(0)).collect().row(0)
    if total == 0:
        return None
    return "mes" if month_like / total >= MONTHLY_SHARE else "dia"


def _scan_text(
    csv_path: Path, ds_id: str, label: str
) -> tuple[pl.LazyFrame, list[str]]:
    """Leitura preguicosa do texto tabular (CSV em UTF-8 ou NDJSON) como texto,
    com os nomes de coluna normalizados. Devolve o quadro e os nomes."""
    # Tudo como texto (convencao do lake): o esquema nao depende de quantas
    # linhas a inferencia viu e codigos nao perdem zeros a esquerda.
    if csv_path.suffix == ".ndjson":
        lf = pl.scan_ndjson(csv_path, infer_schema_length=None).select(
            pl.all().cast(pl.String)
        )
    else:
        sep = _detect_separator(csv_path)
        with csv_path.open(encoding="utf8", errors="replace") as fh:
            sample = [fh.readline().rstrip("\r\n") for _ in range(200)]
        first = sample[0]
        header = HEADERLESS_COLUMNS.get(ds_id)
        if header and _is_headerless(first, sep, header):
            lf = pl.scan_csv(
                csv_path,
                separator=sep,
                has_header=False,
                new_columns=list(header),
                infer_schema=False,
                encoding="utf8",
            )
        else:
            # Arquivo sem campo entre aspas: uma aspa solta no dado (`D"AVILA`
            # no rntrc antigo) abriria um campo e engoliria as linhas seguintes.
            # Com aspas, a aspa interna sem escape e escapada antes da leitura.
            quoted = _has_quoted_fields(sample, sep)
            if quoted:
                n, closed = _repair_stray_quotes(csv_path, sep)
                if n:
                    logger.warning(
                        "ANTT %s: %d linha(s) com aspa sem escape reparada(s)",
                        label,
                        n,
                    )
                if closed:
                    logger.warning(
                        "ANTT %s: arquivo cortado no meio de um campo (aspa aberta "
                        "no fim; download incompleto?); campo fechado e ultima "
                        "linha mantida como esta",
                        label,
                    )
            lf = pl.scan_csv(
                csv_path,
                separator=sep,
                infer_schema=False,
                encoding="utf8",
                quote_char='"' if quoted else None,
            )
    columns = lf.collect_schema().names()
    lf = lf.rename({c: nome_simples(c) for c in columns})
    return lf, [nome_simples(c) for c in columns]
