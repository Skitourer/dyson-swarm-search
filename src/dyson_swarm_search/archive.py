"""Access to the Gaia ESA archive, with an on-disk Parquet cache of query results."""

import hashlib
import io
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, Final, cast

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from astropy.table import Column, MaskedColumn, Table
from numpy.typing import NDArray

QueryRunner = Callable[[str], Table]
Downloader = Callable[[str], bytes]
EpochFetcher = Callable[[list[int], str], dict[int, Table]]
Columns = dict[str, NDArray[Any]]

# Polite waits before retrying an overloaded archive (HTTP 429 Too Many Requests or a 5xx
# gateway error) or a reset connection: doubling from 30 s, about 15 minutes in total.
RETRY_DELAYS_SECONDS: Final = (30.0, 60.0, 120.0, 240.0, 480.0)
# Account used for archive calls, set once per process by use_gaia_account; None means
# anonymous access. Module state because astroquery's Gaia client is itself a singleton.
_gaia_account: tuple[str, str] | None = None
_logged_in = False

# Light curves requested per DataLink call. The DataLink server has been under heavy load
# since Gaia DR4, and the archive advises "to use a single source ID and avoid parallel
# requests" (Gaia Bulletin #12, December 2026). One source per call also caches each
# light curve as soon as it arrives, so a failure loses at most the one in progress.
EPOCH_BATCH_SIZE: Final = 1
# When stderr is not a terminal (a run log), progress is printed every this many light
# curves instead of being redrawn in place.
_PROGRESS_LINE_INTERVAL: Final = 25

_OVERLOAD_STATUS = re.compile(r"\b(429|502|503|504)\b")


class DownloadLimitError(RuntimeError):
    """A request would download more light curves than allowed."""


class ArchiveUnavailableError(OSError):
    """The archive answered with something other than the requested data."""


def use_gaia_account(user: str, password: str) -> None:
    """Make later archive calls log in with this account instead of anonymously."""
    global _gaia_account, _logged_in
    _gaia_account = (user, password)
    _logged_in = False


def _gaia_client() -> Any:
    """Return astroquery's Gaia client, logged in once if an account is configured."""
    global _logged_in
    from astroquery.gaia import Gaia  # Deferred: importing astroquery is slow.

    if _gaia_account is not None and not _logged_in:
        user, password = _gaia_account
        with_retries(lambda: Gaia.login(user=user, password=password))
        _logged_in = True
    return Gaia


def with_retries[T](
    call: Callable[[], T],
    delays: Iterable[float] = RETRY_DELAYS_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Return call(), waiting and retrying while the archive is overloaded or resets.

    Other errors, and the last transient one, propagate unchanged.
    """
    for delay in delays:
        try:
            return call()
        except OSError as error:  # requests exceptions derive from OSError
            if not is_transient(error):
                raise
            print(f"Gaia archive busy ({error}); retrying in {delay:.0f} s", file=sys.stderr)
            sleep(delay)
    return call()


def is_transient(error: BaseException) -> bool:
    """Tell whether an archive error is an overload or a reset connection, worth a retry.

    The Gaia data server reset connections at login for days after the DR4 release
    (WinError 10054); requests and urllib3 wrap that ConnectionResetError in their own
    exceptions, as an argument or a cause, so the whole chain is searched.
    """
    return _OVERLOAD_STATUS.search(str(error)) is not None or _has_connection_error(error, 0)


def _has_connection_error(error: object, depth: int) -> bool:
    """Search an exception, its arguments and its causes for a ConnectionError."""
    if isinstance(error, ConnectionError):
        return True
    if not isinstance(error, BaseException) or depth > 5:
        return False
    nested = (*error.args, error.__cause__, error.__context__)
    return any(_has_connection_error(inner, depth + 1) for inner in nested)


def run_gaia_query(adql: str) -> Table:
    """Run an asynchronous ADQL job on the Gaia archive and return its result table."""
    gaia = _gaia_client()

    def run_job() -> Table | None:
        return cast(Table | None, gaia.launch_job_async(adql).get_results())

    result = with_retries(run_job)
    if result is None:
        raise RuntimeError("The Gaia archive returned no result table")
    return result


# Synchronous TAP endpoint of the Heidelberg GAVO data centre, which copies Gaia DR3 and the
# Bailer-Jones distances and alone serves the XP parameters and Bayestar map (ADR 0002).
GAVO_TAP_URL: Final = "https://dc.zah.uni-heidelberg.de/tap/sync"
# GAVO caps synchronous results at a default row limit; the Wow! fields hold under 10 000.
GAVO_MAX_RECORDS: Final = 200_000
# A TAP service reports a failed query as ERROR and a result cut at MAXREC as OVERFLOW
# in its QUERY_STATUS INFO (IVOA DALI 1.1); both must stop the command.
_TAP_ERROR = re.compile(rb'QUERY_STATUS"\s+value="(ERROR|OVERFLOW)"')


def run_gavo_query(adql: str) -> Table:
    """Run a synchronous ADQL query on the GAVO TAP service; array columns are flattened."""
    form = urllib.parse.urlencode(
        {
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "RESPONSEFORMAT": "votable",
            "MAXREC": str(GAVO_MAX_RECORDS),
            "QUERY": adql,
        }
    ).encode("ascii")
    request = urllib.request.Request(GAVO_TAP_URL, data=form, method="POST")

    def fetch() -> bytes:
        with urllib.request.urlopen(request, timeout=600) as response:  # noqa: S310 - fixed https URL
            return cast(bytes, response.read())

    body = with_retries(fetch)
    if _TAP_ERROR.search(body) is not None:
        raise ArchiveUnavailableError(f"GAVO TAP refused or truncated the query: {body[:600]!r}")
    return flatten_array_columns(Table.read(io.BytesIO(body), format="votable"))


def cached_query(adql: str, cache_dir: Path, run: QueryRunner | None = None) -> Path:
    """Return the Parquet file holding the query result, running the query only once."""
    runner = run if run is not None else run_gaia_query
    digest = hashlib.sha256(adql.encode("utf-8")).hexdigest()[:16]
    path = cache_dir / "queries" / f"{digest}.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        write_parquet(runner(adql), path, {"adql": adql})
    return path


def fetch_gaia_epoch_photometry(source_ids: list[int], data_release: str) -> dict[int, Table]:
    """Download epoch photometry of the given sources through Gaia DataLink."""
    gaia = _gaia_client()
    try:
        products = with_retries(
            lambda: gaia.load_data(
                ids=source_ids,
                data_release=data_release,
                retrieval_type="EPOCH_PHOTOMETRY",
                # The archive refuses the former INDIVIDUAL structure since Gaia DR4.
                data_structure="DATAMODEL_STANDARD",
                format="votable",
            )
        )
    except zipfile.BadZipFile as error:
        # During maintenance the data server answers with an HTML page instead of the zip.
        raise ArchiveUnavailableError(
            "The Gaia data server sent no data (an HTML page instead of a zip file); "
            "it may be down for maintenance, retry later"
        ) from error
    tables: dict[int, Table] = {}
    for product_tables in products.values():
        for votable in cast(list[Any], product_tables):
            table = flatten_array_columns(cast(Table, votable.to_table()))
            if len(table) > 0:
                source_id = _source_id_param(votable)
                table["source_id"] = np.full(len(table), source_id, dtype=np.int64)
                tables[source_id] = table
    return tables


def _source_id_param(votable: Any) -> int:
    """Return the source_id the DATAMODEL_STANDARD structure stores as a table parameter."""
    for param in votable.params:
        if param.name == "source_id":
            return int(param.value)
    raise ValueError("epoch photometry table has no source_id parameter")


def flatten_array_columns(table: Table) -> Table:
    """Split each fixed-length array column into one column per element, name_0, name_1...

    Parquet columns written here hold scalars only; per-CCD flags arrive as arrays.
    """
    flat = Table()
    for name in table.colnames:
        column = cast(Column, table[name])
        if column.ndim == 1 and column.dtype != object:
            flat[name] = column
            continue
        try:
            values = np.asarray(column.tolist())
        except ValueError as error:  # numpy refuses ragged nested lists
            raise ValueError(f"column {name} holds arrays of unequal lengths") from error
        if values.ndim != 2:
            raise ValueError(f"column {name} holds arrays of unequal lengths")
        for index in range(values.shape[1]):
            flat[f"{name}_{index}"] = values[:, index]
    return flat


def cached_epoch_photometry(
    source_ids: Iterable[int],
    data_release: str,
    cache_dir: Path,
    fetch: EpochFetcher | None = None,
    max_downloads: int | None = None,
) -> dict[int, Path]:
    """Return Parquet files of epoch photometry per source, downloading only missing ones.

    Refuses to start when more than ``max_downloads`` light curves are missing, so that a
    mistaken query never turns into a bulk download. Downloads run one batch at a time and
    each batch is cached at once, so a rerun after a failure resumes where it stopped.
    """
    fetcher = fetch if fetch is not None else fetch_gaia_epoch_photometry
    folder = cache_dir / "epoch_photometry" / data_release.replace(" ", "_").lower()
    paths = {source_id: folder / f"{source_id}.parquet" for source_id in source_ids}
    missing = [source_id for source_id, path in paths.items() if not path.exists()]
    if max_downloads is not None and len(missing) > max_downloads:
        raise DownloadLimitError(
            f"{len(missing)} light curves to download exceed the limit of {max_downloads} "
            "(DSS_MAX_EPOCH_DOWNLOADS)"
        )
    if missing:
        folder.mkdir(parents=True, exist_ok=True)
        for done in range(0, len(missing), EPOCH_BATCH_SIZE):
            batch = missing[done : done + EPOCH_BATCH_SIZE]
            for source_id, table in fetcher(batch, data_release).items():
                write_parquet(table, paths[source_id], {"data_release": data_release})
            report_progress(done + len(batch), len(missing))
    return {source_id: path for source_id, path in paths.items() if path.exists()}


def report_progress(done: int, total: int) -> None:
    """Show how many light curves were downloaded, redrawn in place on a terminal."""
    message = f"Light curves downloaded: {done}/{total}"
    if sys.stderr.isatty():
        print(f"\r{message}", end="\n" if done == total else "", file=sys.stderr, flush=True)
    elif done == total or done % _PROGRESS_LINE_INTERVAL == 0:
        print(message, file=sys.stderr, flush=True)


def cache_size_bytes(cache_dir: Path) -> int:
    """Return the total size of the files in the cache folder."""
    if not cache_dir.exists():
        return 0
    return sum(path.stat().st_size for path in cache_dir.rglob("*") if path.is_file())


def table_columns(table: Table) -> Columns:
    """Return the table's columns as numpy arrays; masked float values become NaN."""
    columns: Columns = {}
    for name in table.colnames:
        column = table[name]
        if isinstance(column, MaskedColumn) and np.issubdtype(column.dtype, np.floating):
            columns[name] = np.asarray(column.filled(np.nan))
        else:
            columns[name] = np.asarray(column)
    return columns


def write_parquet(table: Table, path: Path, metadata: dict[str, str]) -> None:
    """Write a table to Parquet with provenance metadata (pyarrow only, no pandas)."""
    arrow_table = pa.table(table_columns(table)).replace_schema_metadata(metadata)
    pq.write_table(arrow_table, path)


def read_columns(path: Path) -> Columns:
    """Read a cached Parquet file into numpy arrays keyed by column name."""
    arrow_table = pq.read_table(path)
    return {
        name: arrow_table.column(name).to_numpy(zero_copy_only=False)
        for name in arrow_table.column_names
    }


# Reference files for the Mie computation, downloaded once into the cache.
# Official Gaia DR4 passbands (https://www.cosmos.esa.int/web/gaia/dr4-passbands); the page
# links the archive over http, the same path is served over https.
GAIA_PASSBANDS_URL: Final = (
    "https://anonftp.cosmos.esa.int/pub/GAIA_PUBLIC_DATA/Gaia_DR4/gaia-dr4-passbands.zip"
)
GAIA_PASSBANDS_MEMBER: Final = (
    "gaia-dr4-passbands/GaiaDR4_G_GBP_GRP_Passbands/ExtPhotSystemDR4_v3.5.txt"
)
DRAINE_SILICATE_URL: Final = (
    "https://www.astro.princeton.edu/~draine/dust/diel/callindex.out_silD03"
)


def download(url: str) -> bytes:
    """Return the body of an HTTPS resource, retrying while the server is overloaded."""
    if not url.startswith("https://"):
        raise ValueError("only https URLs are downloaded")

    def fetch() -> bytes:
        with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 - https only
            return cast(bytes, response.read())

    return with_retries(fetch)


def cached_reference_text(
    url: str, cache_dir: Path, name: str, member: str | None = None, fetch: Downloader | None = None
) -> str:
    """Return a reference text file, downloading it (or one zip member) only once."""
    path = cache_dir / "reference" / name
    if not path.exists():
        body = (fetch if fetch is not None else download)(url)
        if member is not None:
            with zipfile.ZipFile(io.BytesIO(body)) as archive_file:
                body = archive_file.read(member)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return path.read_text(encoding="utf-8")


def resolve_name(name: str) -> tuple[float, float]:
    """ICRS right ascension and declination (degrees) of a named object (CDS Sesame).

    The resolver Nilipour et al. 2023 used through astropy ``SkyCoord.from_name``.
    """
    from astropy.coordinates import SkyCoord  # Deferred like astroquery: rarely needed.

    # astropy's stubs type the coordinates loosely; Any keeps the attribute access simple.
    coordinates: Any = with_retries(lambda: SkyCoord.from_name(name))
    return float(coordinates.ra.deg), float(coordinates.dec.deg)


def fetch_vizier_table(catalog: str) -> Table:
    """Return the first table of a VizieR catalogue, every column and row (astroquery)."""
    from astroquery.vizier import Vizier  # Deferred: importing astroquery is slow.

    def run() -> Table:
        vizier: Any = Vizier(columns=["**"], row_limit=-1)  # astroquery ships no stubs
        tables = vizier.get_catalogs(catalog)
        if len(tables) == 0:
            raise ArchiveUnavailableError(f"VizieR returned no table for {catalog}")
        return cast(Table, tables[0])

    return with_retries(run)


def cached_vizier_table(
    catalog: str, cache_dir: Path, fetch: Callable[[str], Table] | None = None
) -> Path:
    """Return the Parquet file holding a VizieR table, downloading it only once."""
    path = cache_dir / "vizier" / f"{catalog.replace('/', '_')}.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        write_parquet((fetch if fetch is not None else fetch_vizier_table)(catalog), path, {})
    return path
