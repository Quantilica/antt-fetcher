"""Espiada no começo de um CSV solto: há alguma linha de dados?

Parte de :mod:`antt_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

from pathlib import Path

from antt_fetcher.lake_comum import logger

_PEEK = 1 << 16  # bloco da espiada no comeco de um CSV (``_csv_has_data_row``)


def _end_of_header(buf: bytes, *, eof: bool) -> int | None:
    """Posicao do byte que fecha a linha de cabecalho em ``buf`` (``len(buf)`` se
    o arquivo, ``eof``, acaba no cabecalho); ``None`` se o cabecalho nao termina
    em ``buf`` e ha mais arquivo. Levanta ``ValueError`` na duvida.

    A aspa so abre um campo no comeco da linha ou logo depois de ``;``/``,``; e
    so o fecha quando vem antes de ``;``/``,``/fim de linha (``""`` e aspa
    escapada). Aspa solta no meio de um campo nao conta. Quebra de linha dentro
    de um campo entre aspas nao fecha o cabecalho. Duvida: numero impar de aspas
    no cabecalho, ou aspa que fecha seguida de outro byte.
    """
    field_start = True
    in_quotes = False
    closing = False  # viu uma aspa dentro de um campo entre aspas
    quotes = 0
    for i, byte in enumerate(buf):
        if byte == 0x22:
            quotes += 1
            if in_quotes:
                closing = not closing  # ``""`` volta a ficar dentro do campo
            elif field_start:
                in_quotes = True
                field_start = False
            continue
        if closing:  # a aspa anterior fechou o campo: tem que vir fim de campo
            if byte not in b";,\r\n":
                raise ValueError("aspa depois do campo")
            in_quotes = closing = False
        if in_quotes:
            continue
        if byte in b"\r\n":
            if quotes % 2:
                raise ValueError("numero impar de aspas")
            return i
        field_start = byte in b";,"
    if not eof:
        return None
    if (in_quotes and not closing) or quotes % 2:
        raise ValueError("aspa aberta ou impar no fim do arquivo")
    return len(buf)


def _csv_has_data_row(raw_file: Path) -> bool:
    """Se o CSV solto tem alguma linha de dados depois do cabecalho.

    Le so o comeco do arquivo: o cabecalho tem de caber no primeiro bloco de
    ``_PEEK`` bytes e depois dele a leitura segue em blocos, parando na primeira
    linha com conteudo. Um arquivo com dados custa um bloco; so um arquivo sem
    dados (cabecalho e, no maximo, linhas em branco) e lido ate o fim. Opera em
    bytes (``\\n``, ``\\r\\n`` e ``\\r`` fecham a linha; o BOM UTF-8 e ignorado);
    linha em branco e a que so tem espaco ou tabulacao. As aspas do cabecalho
    seguem ``_end_of_header``.

    Duvida vale como "tem dados" (``True``): arquivo de zero bytes, cabecalho
    maior que um bloco, aspa aberta que nunca fecha, aspas em numero impar ou
    fora do lugar. O conversor le o que sobra desses arquivos.
    """
    with open(raw_file, "rb") as fh:
        raw = fh.read(_PEEK)
        buf = raw.removeprefix(b"\xef\xbb\xbf")
        if not buf:
            return True
        try:
            end = _end_of_header(buf, eof=len(raw) < _PEEK)
        except ValueError:
            return True
        if end is None:  # cabecalho de mais de um bloco
            return True
        rest = buf[end:]
        while True:
            if rest.strip(b" \t\r\n"):
                return True
            if not (rest := fh.read(_PEEK)):
                return False


def _has_data_row_or_doubt(raw_file: Path) -> bool:
    """``_csv_has_data_row``, com arquivo ilegivel valendo "tem dados": o
    inventario nao cai por causa de um arquivo; o erro de leitura aparece, como
    antes, na conversao."""
    try:
        return _csv_has_data_row(raw_file)
    except OSError as exc:
        logger.warning("ANTT %s: nao deu para espiar o CSV: %s", raw_file.name, exc)
        return True
