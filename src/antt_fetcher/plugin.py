"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
import functools
import json
import logging
import threading
from pathlib import Path
from typing import Any, cast

import typer
from quantilica.cli.discovery import DiscoveryFailure, DiscoverySpec
from quantilica.cli.sdk import (
    CheckPlanItem,
    FetcherApp,
    make_resolve_groups,
)
from quantilica.cli.ui import get_console
from quantilica.core.http import HttpClient
from quantilica.core.lazy_convert import lazy_lake_convert
from quantilica.core.manifests import manifest_sidecar_path
from quantilica.core.registry import FetcherInfo
from quantilica.core.storage import expected_format_for_path
from quantilica.core.sync import FreshnessPolicy
from rich.console import Console

from .catalog import (
    GROUP_ALIASES,
    GROUPS,
    catalog_rows,
    expand_group,
    group_failure_records,
    list_datasets,
)
from .dedup import discard_if_repeated, verified_at
from .storage import DataRepository

console = get_console()
err_console = Console(stderr=True)
logger = logging.getLogger(__name__)

# Grupos só de catálogo (sem pacote para baixar): vazios por desenho. ``govbr`` e os
# grupos que baixam ficam de fora: se esvaziarem, é falha da fonte.
EXPECTED_EMPTY_GROUPS = ("ouvidoria", "tecnologia", "visualizacoes")

# Motivo do item do resumo do ``sync`` cuja cópia repetida foi descartada.
REPEATED_REASON = "same-content"


def _out(text: str) -> None:
    """Imprime texto literal no console Rich compartilhado (sem markup/quebra)."""
    console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)


# O SDK espera ``alias -> lista de grupos`` (string crua viraria ``list("x")``).
ALIASES: dict[str, list[str]] = GROUP_ALIASES
resolve_groups = make_resolve_groups(GROUPS, ALIASES)


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


class AnttApp(FetcherApp):
    """``FetcherApp`` da ANTT.

    Confere o tamanho do CKAN no download e descarta a cópia repetida. A falha de
    descoberta vai ao ``sync`` e ao ``check`` pelo gancho do host (ver
    ``_falhas_de_descoberta``).
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        #: versão guardada -> nome da cópia repetida que acabou de ser descartada.
        self._repeated: dict[Path, str] = {}
        self._repeated_lock = threading.Lock()
        #: tamanho do CKAN da entrada que a thread está baixando (url, bytes).
        self._esperado = threading.local()

    def download_entry(
        self,
        entry: dict[str, Any],
        output_dir: Path,
        *,
        dry_run: bool = False,
        progress: Any = None,
        force: bool = False,
    ) -> Path:
        """Baixa a entrada tendo à mão o tamanho que o CKAN lista para o recurso.

        O servidor do portal responde em partes (``Transfer-Encoding: chunked``),
        sem ``Content-Length``, e um corte da conexão no meio do arquivo não se
        distingue de um fim normal. O tamanho do CKAN (``remote_size``) é então o
        único tamanho que se conhece: o ``_download_file`` o repassa ao cliente,
        que recusa o download menor e não dá o arquivo local de outro tamanho por
        em dia. Só vale para a URL principal da entrada, não para as de reserva.
        """
        tamanho = _tamanho_ckan(entry)
        esperado = (str(entry.get("url")), tamanho) if tamanho else None
        self._esperado.valor = esperado
        try:
            return super().download_entry(
                entry, output_dir, dry_run=dry_run, progress=progress, force=force
            )
        finally:
            self._esperado.valor = None

    def _tamanho_esperado(self, url: str) -> int | None:
        """Tamanho do CKAN da entrada em download, se ``url`` é a principal dela."""
        atual = getattr(self._esperado, "valor", None)
        return atual[1] if atual is not None and atual[0] == url else None

    def _baixar_com_tamanho(
        self,
        url: str,
        output: Path,
        esperado: int,
        progress: Any = None,
        *,
        force: bool = False,
        dataset_id: str | None = None,
        expected_format: str | None = None,
        source_modified: dt.datetime | None = None,
        modified_source: str | None = None,
        **kwargs: Any,
    ) -> Path:
        """``FetcherApp._download_file`` com o tamanho esperado repassado ao cliente.

        O host não encaminha ``remote_size`` ao cliente, então a chamada é feita
        aqui, com as mesmas regras de dataset, formato e procedência dele. Um
        argumento que o host venha a acrescentar segue direto ao cliente, exceto
        os que esta função já define (``source_id``, ``producer``,
        ``expected_size``), que seriam passados duas vezes.
        """
        for chave in ("source_id", "producer", "expected_size"):
            kwargs.pop(chave, None)
        fmt = (
            expected_format
            if expected_format is not None
            else expected_format_for_path(output.name)
        )
        origin = modified_source
        if source_modified is None and origin is None:
            origin = getattr(self, "default_modified_source", None)
        if source_modified is None and origin != "coleta":
            origin = None
        extra: dict[str, Any] = {}
        if force:
            extra["force"] = True
        if fmt:
            extra["expected_format"] = fmt
        if source_modified is not None:
            extra["source_modified"] = source_modified
        if origin is not None:
            extra["modified_source"] = origin
        return cast(HttpClient, self.client).download_with_manifest(
            url,
            output,
            source_id=self.source_id,
            dataset_id=dataset_id or output.parent.name or self.source_id,
            producer=self.name,
            progress=progress,
            expected_size=esperado,
            **{**extra, **kwargs},
        )

    @functools.wraps(FetcherApp._download_file, assigned=(), updated=())
    def _download_file(self, url: str, output: Path, *args: Any, **kwargs: Any) -> Path:
        """Baixa e descarta a cópia nova se repete a versão mais recente.

        A fonte não tem validador confiável, então o mesmo conteúdo é rebaixado
        e ganharia um carimbo novo. Se o ``sha256`` do que acabou de chegar é o
        da versão mais recente do mesmo recurso, só a cópia nova é descartada, a
        conferência fica no manifesto da versão antiga e devolve-se o caminho
        dela. Um destino que já existia (nome e carimbo iguais) não é tocado.

        Com o tamanho do CKAN na entrada, o download que termina menor que ele
        falha sem gravar o arquivo nem o manifesto, e o arquivo local de tamanho
        diferente é baixado de novo (ver :meth:`download_entry`).
        """
        existia = output.exists() or manifest_sidecar_path(output).exists()
        esperado = self._tamanho_esperado(url)
        if esperado is None:
            saved = super()._download_file(url, output, *args, **kwargs)
        else:
            saved = self._baixar_com_tamanho(url, output, esperado, *args, **kwargs)
        if existia or Path(saved) != output:
            return saved
        existing = discard_if_repeated(output)
        if existing is None:
            return saved
        with self._repeated_lock:
            self._repeated[existing] = output.name
        return existing

    def download_skip_reason(self, entry: dict[str, Any], path: Path) -> str | None:
        """Cópia repetida descartada não conta como baixada (nem é erro)."""
        with self._repeated_lock:
            descartada = self._repeated.pop(Path(path), None)
        if descartada is None:
            # O gancho nasce no quantilica-cli 0.33.0; numa base sem ele, nada a dizer.
            base = getattr(super(), "download_skip_reason", None)
            return base(entry, path) if base is not None else None
        return REPEATED_REASON


fetcher = AnttApp(
    name="antt",
    help="Coletor e conversor Lake Hive de dados abertos da ANTT",
    info=FetcherInfo(
        id="antt",
        nome="ANTT - Dados Abertos",
        orgao="Agência Nacional de Transportes Terrestres (ANTT)",
        licenca="Creative Commons Atribuição (CC BY)",
        homepage="https://dados.antt.gov.br",
        cadencia="monthly",
        dominio="transporte",
    ),
    groups_dict=GROUPS,
    aliases_dict=ALIASES,
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/antt"),
    freshness_policy=FreshnessPolicy.HEAD_FALLBACK_GET,
    expected_empty_groups=EXPECTED_EMPTY_GROUPS,
)


def _tamanho_ckan(entry: dict[str, Any]) -> int | None:
    """Tamanho do recurso no CKAN (``remote_size``), ou ``None`` se não for válido."""
    try:
        size = int(entry.get("remote_size"))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return size if size > 0 else None


def _ckan_validators(entry: dict[str, Any]) -> tuple[int, dt.datetime] | None:
    """Tamanho e ``last_modified`` do recurso no CKAN (UTC), ou ``None``."""
    try:
        size = int(entry.get("remote_size"))  # type: ignore[arg-type]
        moment = dt.datetime.fromisoformat(str(entry.get("remote_modified")))
    except (TypeError, ValueError):
        return None
    if size <= 0:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.UTC)
    return size, moment.astimezone(dt.UTC)


def _tamanho_no_disco(path: Path) -> int | None:
    """Tamanho do arquivo, ou ``None`` se ele não existe (o ingest o removeu)."""
    try:
        return path.stat().st_size
    except OSError:
        return None


_index_lock = threading.Lock()
_IndexEntry = tuple[int, Path, dt.datetime | None]
_index_cache: dict[tuple[str, str], dict[str, _IndexEntry]] = {}


def _local_index(output_dir: Path, group: str) -> dict[str, _IndexEntry]:
    """``url -> (tamanho, caminho do bruto, momento da última conferência)``.

    Um manifesto por arquivo baixado; o bruto pode já ter sido removido pelo
    ingest, mas o manifesto fica (o SDK trata como "manifest-fresh"). O momento
    é o do download (``fetched_at``) ou, se maior, o da última conferência que
    achou os mesmos bytes (``metadata.last_checked``, gravado quando o ``sync``
    descarta uma cópia repetida); ``None`` se nenhum é legível. Montado uma vez
    por (pasta, grupo) e processo: o ``check`` roda em um processo só.
    """
    key = (str(output_dir), group)
    with _index_lock:
        index = _index_cache.get(key)
        if index is None:
            index = {}
            for sidecar in sorted((output_dir / group).glob("*.manifest.json")):
                try:
                    data = json.loads(sidecar.read_text(encoding="utf-8"))
                    url, size = str(data["url"]), int(data["size_bytes"])
                except (OSError, ValueError, KeyError, TypeError):
                    continue
                index[url] = (
                    size,
                    sidecar.with_name(sidecar.name[: -len(".manifest.json")]),
                    verified_at(data),
                )
            _index_cache[key] = index
        return index


def _antt_check_entry(entry: dict[str, Any], output_dir: Path) -> CheckPlanItem:
    """Veredito de frescor sem HEAD quando o CKAN traz tamanho e data.

    O HEAD do portal leva ~20 s por recurso em horário de carga (1453 entradas
    por rodada). Com ``remote_size`` e ``remote_modified`` na entrada, vale o
    manifesto local da mesma URL: tamanho igual **e** ``last_modified`` do CKAN
    não posterior ao download é ``skip-up-to-date``; senão é ``download``, e o
    caminho usa a data do CKAN (o download recalcula o carimbo pelo
    ``Last-Modified``). Só o tamanho não basta: um arquivo corrigido com o mesmo
    número de bytes mudaria o ``last_modified`` do recurso e nunca seria
    rebaixado. Sem ``fetched_at`` no manifesto a data não pode ser comparada e
    vale o tamanho. Se o bruto ainda está no disco e o tamanho dele difere do
    do CKAN (cortado ou trocado depois do download, com o manifesto intacto), o
    veredito é ``download``/``size-mismatch``: o ``sync`` não o dá por em dia
    (o cliente confere o tamanho do arquivo com o do CKAN). Sem validadores,
    cai no check do SDK (HEAD).
    """
    validators = _ckan_validators(entry)
    if validators is None:
        return FetcherApp.check_entry(fetcher, entry, output_dir)
    size, moment = validators
    group = str(entry.get("group") or "default")
    known = _local_index(output_dir, group).get(str(entry["url"]))
    modified_after_download = (
        known is not None and known[2] is not None and moment > known[2]
    )
    # O manifesto diz o tamanho baixado; o arquivo no disco pode ter ficado de outro
    # tamanho depois (cortado, substituído). Sem o bruto (o ingest o removeu) só o
    # manifesto vale.
    on_disk = _tamanho_no_disco(known[1]) if known is not None else None
    size_mismatch = on_disk is not None and on_disk != size
    if (
        known is not None
        and known[0] == size
        and not modified_after_download
        and not size_mismatch
    ):
        local, action, reason, exists = known[1], "skip-up-to-date", "ckan-fresh", True
    else:
        local = path_builder(output_dir, entry, moment.date())
        exists = known is not None
        action = "download"
        if not exists:
            reason = "ckan-not-present"
        elif known is not None and known[0] != size:
            reason = "ckan-changed"
        elif size_mismatch:
            reason = "size-mismatch"
        else:
            reason = "ckan-modified-after-download"
    return CheckPlanItem(
        dataset=str(entry.get("group") or entry.get("id") or "datasets"),
        id=str(entry.get("id", "unknown")),
        url=str(entry["url"]),
        partition=None,
        local_path=str(local),
        remote_etag=None,
        # Só quando este ``check`` concluiu ``ckan-modified-after-download``: aí o
        # momento do CKAN (UTC) segue no plano para a regra do reclassificador que
        # compara o tamanho com o da versão guardada não desfazer um reenvio de mesmo
        # tamanho. Nos demais casos fica ``None``: o ``Last-Modified`` HTTP guardado
        # tem precisão de segundos e a data do CKAN, de microssegundos, e uns décimos
        # de diferença (ou uma edição de metadados no CKAN depois do envio) fariam um
        # recurso inalterado ser rebaixado todo dia.
        remote_last_modified=(
            moment.isoformat() if reason == "ckan-modified-after-download" else None
        ),
        remote_size=size,
        local_exists=exists,
        action=action,
        reason=reason,
        entry=dict(entry),
    )


fetcher.check_entry = _antt_check_entry  # type: ignore[method-assign]


def _falhas_de_descoberta(grupo: str) -> list[DiscoveryFailure]:
    """Falhas da última listagem do grupo, no formato do gancho do host.

    ``package_show`` que falha, página do gov.br fora do ar ou sem o link: sem o
    gancho o pacote sumia da lista só com um aviso e o ``sync`` saía 0.
    """
    return [
        DiscoveryFailure(
            group=grupo,
            item=f.item,
            error=f.error,
            url=f.url,
            error_class=f.error_class,
        )
        for f in group_failure_records(grupo)
    ]


fetcher.discovery_report(
    DiscoverySpec(failures=_falhas_de_descoberta, groups=expand_group)
)


convert = lazy_lake_convert(
    "antt_fetcher",
    install_name="antt",
    doc="Converte arquivos brutos de antt para o lake Hive (Parquet).",
)


# O conversor escolhe a versão vigente pelo recurso do manifesto, não pelo nome:
# o quantilica-cli deve entregar a pasta do bruto, sem montar a visão por nome.
convert.selects_versions = True  # type: ignore[attr-defined]


def catalogo(
    grupo: str | None = typer.Argument(None, help="Grupo, alias ou macro-alias"),
    tier: str | None = typer.Option(None, help="r1 (baixa hoje) ou listed"),
    as_json: bool = typer.Option(False, "--json", help="Saída em JSON"),
) -> None:
    """Mostra o catálogo completo de pacotes (R1 e listados, sem rede)."""
    rows = catalog_rows(grupo, tier)
    if as_json:
        _out(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for row in rows:
        _out(
            f"{row['group']:<13} {row['tier']:<6} csv={row['n_csv']:<4} "
            f"json={row['n_json']:<4} {row['slug']}"
        )
    n_r1 = sum(1 for r in rows if r["tier"] == "r1")
    _out(f"\n{len(rows)} conjunto(s): {n_r1} R1, {len(rows) - n_r1} listados.")


def discover_cmd(
    as_json: bool = typer.Option(False, "--json", help="Saída em JSON"),
    fail_on_change: bool = typer.Option(
        False, "--fail-on-change", help="Sai com código 1 se houver novidade"
    ),
) -> None:
    """Detecta pacotes novos, removidos ou crescidos no CKAN da ANTT."""
    from .discover import DiscoverError, discover

    try:
        report = discover()
    except DiscoverError as exc:
        err_console.print(f"[red]ERRO:[/] {exc}")
        raise typer.Exit(1) from exc
    if as_json:
        _out(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        _out(f"{report.known} pacote(s) do catálogo encontrados no CKAN.")
        for pkg in report.new_packages:
            _out(f"NOVO     {pkg['slug']}: {pkg['title']}")
        for slug in report.removed_packages:
            _out(f"REMOVIDO NA FONTE {slug} (bruto mantido)")
        for slug, info in report.grown_packages.items():
            _out(
                f"CRESCEU  {slug}: csv {info['n_csv_catalogo']} -> "
                f"{info['n_csv_atual']}, json {info['n_json_catalogo']} -> "
                f"{info['n_json_atual']}"
            )
        if not report.has_changes:
            _out("Sem novidades em relação ao catálogo.")
    if fail_on_change and report.has_changes:
        raise typer.Exit(1)


fetcher.attach_command(catalogo, name="catalogo")
fetcher.attach_command(discover_cmd, name="discover")
fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
