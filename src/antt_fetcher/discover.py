"""Descoberta de pacotes novos, removidos e crescidos da ANTT frente ao catálogo.

Compara o ``package_search`` do CKAN com :data:`antt_fetcher.catalog.CATALOG`:

- pacotes novos no CKAN, ainda fora do catálogo;
- pacotes do catálogo que sumiram do CKAN ("removido na fonte"; o bruto já
  baixado é mantido);
- pacotes com mais recursos CSV/JSON que o snapshot (novos meses/anos).

O portal fica atrás de um WAF (F5 ASM): resposta HTML ("Request Rejected") não
é lista de pacotes e vira ``DiscoverError``, nunca "tudo removido".
"""

from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from typing import Any

from quantilica.core.http import DEFAULT_RETRY_EXCEPTIONS, HttpStatusError
from quantilica.core.logging import get_logger

from .catalog import CATALOG
from .client import AnttClient
from .constants import (
    ANTT_CKAN_URL,
    DISCOVER_DEADLINE,
    DISCOVER_PAUSE_MAX,
)

__all__ = ["DiscoverError", "DiscoverReport", "discover", "fetch_packages"]

logger = get_logger(__name__)


class DiscoverError(RuntimeError):
    """Falha da consulta ao CKAN da ANTT.

    A mensagem diz qual: prazo total esgotado, fonte que não respondeu (tempo ou
    conexão), consulta recusada (HTTP) ou resposta inválida (JSON ausente,
    ``success: false`` ou nenhum pacote).
    """


def _invalid(why: str) -> DiscoverError:
    return DiscoverError(
        f"CKAN da ANTT devolveu resposta inválida ao package_search: {why}"
    )


def _parse_page(body: bytes) -> dict[str, Any]:
    """Valida o corpo do ``package_search`` e devolve o ``result``."""
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise _invalid(
            f"o corpo não é JSON (página de erro ou de bloqueio?): {body[:80]!r}"
        ) from exc
    if not isinstance(data, dict):
        raise _invalid(f"o JSON não é um objeto: {type(data).__name__}")
    if not data.get("success", False):
        raise _invalid(f"success=false ({data.get('error', 'sem detalhe')})")
    result = data.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("results"), list):
        raise _invalid("o campo result não traz a lista results")
    return result


def fetch_packages(
    client: AnttClient,
    *,
    rows: int = 1000,
    deadline: float = DISCOVER_DEADLINE,
    pause_max: float = DISCOVER_PAUSE_MAX,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict[str, Any]]:
    """Lista os pacotes do CKAN (``package_search``) dentro de um prazo total.

    Faz as tentativas e a paginação aqui (o ``stream`` do cliente não repete) para
    que um único relógio valha para tudo: o que resta do ``deadline`` é conferido
    antes de cada tentativa e de cada página, e a cada pedaço do corpo lido. A
    pausa entre tentativas, inclusive a do ``Retry-After``, não passa de
    ``pause_max`` nem do que resta do prazo. O tempo limite do cliente vale por
    fase; o corpo é lido em fluxo, de modo que uma resposta que pinga devagar
    estoura o prazo entre dois pedaços. O que sobra: o prazo só é conferido entre
    leituras, e uma tentativa pode ficar parada em até três fases seguidas
    (conexão, cabeçalhos e primeira leitura do corpo), cada uma até o tempo limite
    por fase; o pior caso é o prazo mais três vezes esse tempo (~480 s com 300 s e
    120 s).

    Raises:
        DiscoverError: Prazo esgotado, fonte que não respondeu, consulta recusada
            ou resposta inválida (cada uma com a sua mensagem).
    """
    http = client.client
    url = f"{client.base_url}/api/3/action/package_search"
    phase_timeout = float(http.timeout)
    attempts = max(1, int(http.attempts))
    started = clock()
    end = started + deadline
    packages: list[dict[str, Any]] = []
    pages = 0
    tries = 0

    def expired() -> DiscoverError:
        return DiscoverError(
            f"prazo total de {deadline:.0f} s do discover esgotado "
            f"({clock() - started:.0f} s, {tries} tentativa(s), "
            f"{pages} página(s) lidas)"
        )

    start_row = 0
    while True:
        last: BaseException | None = None
        body: bytes | None = None
        for attempt in range(1, attempts + 1):
            remaining = end - clock()
            if remaining <= 0:
                raise expired()
            tries += 1
            http.timeout = min(phase_timeout, remaining)
            try:
                chunks: list[bytes] = []
                with http.stream(
                    "GET", url, params={"rows": rows, "start": start_row}
                ) as response:
                    for chunk in response.iter_bytes():
                        if clock() > end:
                            raise expired()
                        chunks.append(chunk)
                body = b"".join(chunks)
                break
            except DiscoverError:
                raise
            except DEFAULT_RETRY_EXCEPTIONS as exc:
                last = exc
                if attempt == attempts:
                    break
                retry_after = getattr(exc, "retry_after", None)
                if retry_after is not None and retry_after > 0:
                    pause = float(retry_after)
                else:
                    pause = float(http.retry_base_delay) * 2 ** (attempt - 1)
                pause = min(pause, pause_max)
                if pause >= end - clock():
                    raise expired() from exc
                sleep(pause)
            except HttpStatusError as exc:
                raise DiscoverError(
                    f"CKAN da ANTT recusou o package_search (HTTP {exc.status_code}) "
                    f"em {ANTT_CKAN_URL}"
                ) from exc
            except Exception as exc:
                raise DiscoverError(
                    f"CKAN da ANTT não respondeu ao package_search: "
                    f"{type(exc).__name__}: {exc}"
                ) from exc
            finally:
                http.timeout = phase_timeout
        if body is None:
            raise DiscoverError(
                f"CKAN da ANTT não respondeu ao package_search em "
                f"{clock() - started:.0f} s ({tries} tentativa(s) de até "
                f"{phase_timeout:.0f} s por fase, prazo total de {deadline:.0f} s) "
                f"em {ANTT_CKAN_URL}: {type(last).__name__}: {last}"
            ) from last
        result = _parse_page(body)
        results = result["results"]
        pages += 1
        if not results:
            break
        packages.extend(results)
        start_row += len(results)
        try:
            count = int(result.get("count", len(results)))
        except (TypeError, ValueError) as exc:
            raise _invalid(f"count não é um número: {result.get('count')!r}") from exc
        if start_row >= count:
            break
    return packages


@dataclass
class DiscoverReport:
    """Resultado de :func:`discover`."""

    new_packages: list[dict[str, Any]] = field(default_factory=list)
    removed_packages: list[str] = field(default_factory=list)
    grown_packages: dict[str, dict[str, int]] = field(default_factory=dict)
    regrouped_packages: dict[str, dict[str, str]] = field(default_factory=dict)
    known: int = 0

    @property
    def has_changes(self) -> bool:
        """Indica se há algo novo, removido ou crescido em relação ao catálogo."""
        return bool(
            self.new_packages
            or self.removed_packages
            or self.grown_packages
            or self.regrouped_packages
        )

    def to_dict(self) -> dict[str, Any]:
        """Converte o relatório em dict serializável."""
        data = asdict(self)
        data["has_changes"] = self.has_changes
        return data


def _formats(package: dict[str, Any]) -> Counter[str]:
    return Counter(
        str(r.get("format") or "").strip().upper()
        for r in package.get("resources") or []
    )


def discover(
    packages: Iterable[dict[str, Any]] | None = None,
    *,
    client: AnttClient | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> DiscoverReport:
    """Compara o CKAN da ANTT com o catálogo estático.

    Args:
        packages: Pacotes do ``package_search``; se ``None``, consulta o CKAN.
        client: Cliente da ANTT (usado só quando ``packages`` é ``None``).
        clock: Relógio monotônico do prazo total (injetável nos testes).
        sleep: Pausa entre tentativas (injetável nos testes).

    Returns:
        DiscoverReport: Pacotes novos/removidos/crescidos.

    Raises:
        DiscoverError: Prazo total de ``DISCOVER_DEADLINE`` s esgotado, fonte que
            não respondeu, consulta recusada ou resposta inválida (JSON ausente,
            ``success: false`` ou nenhum pacote, como a página de bloqueio do
            firewall).
    """
    if packages is None:
        client = client or AnttClient.for_discovery()
        started = clock()
        packages = fetch_packages(client, clock=clock, sleep=sleep)
        logger.info(
            "package_search da ANTT: %d pacote(s) em %.1f s",
            len(packages),
            clock() - started,
        )
    by_slug = {str(p["name"]): p for p in packages}
    if not by_slug:
        raise _invalid(
            "não devolveu pacotes (portal fora do ar ou página do firewall?)"
        )

    report = DiscoverReport()
    for slug, package in sorted(by_slug.items()):
        dataset = CATALOG.get(slug)
        fmts = _formats(package)
        if dataset is None:
            report.new_packages.append(
                {
                    "slug": slug,
                    "title": package.get("title", slug),
                    "groups": sorted({g["name"] for g in package.get("groups") or []}),
                    "n_csv": fmts.get("CSV", 0),
                    "n_json": fmts.get("JSON", 0),
                }
            )
            continue
        report.known += 1
        if fmts.get("CSV", 0) > dataset.n_csv or fmts.get("JSON", 0) > dataset.n_json:
            report.grown_packages[slug] = {
                "n_csv_catalogo": dataset.n_csv,
                "n_csv_atual": fmts.get("CSV", 0),
                "n_json_catalogo": dataset.n_json,
                "n_json_atual": fmts.get("JSON", 0),
            }
    report.removed_packages = sorted(
        ds.slug
        for ds in CATALOG.values()
        if ds.group != "govbr" and ds.slug not in by_slug
    )
    return report
