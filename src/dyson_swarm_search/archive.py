"""Access to the Gaia ESA archive, with an on-disk Parquet cache of query results."""

import hashlib
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, cast

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from astropy.table import MaskedColumn, Table
from numpy.typing import NDArray

QueryRunner = Callable[[str], Table]
EpochFetcher = Callable[[list[int], str], dict[int, Table]]
Columns = dict[str, NDArray[Any]]


class DownloadLimitError(RuntimeError):
    """A request would download more light curves than allowed."""


def run_gaia_query(adql: str) -> Table:
    """Run an asynchronous ADQL job on the Gaia archive and return its result table."""
    from astroquery.gaia import Gaia  # Deferred: importing astroquery is slow.

    result = Gaia.launch_job_async(adql).get_results()
    if result is None:
        raise RuntimeError("The Gaia archive returned no result table")
    return result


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
    from astroquery.gaia import Gaia

    products = Gaia.load_data(
        ids=source_ids,
        data_release=data_release,
        retrieval_type="EPOCH_PHOTOMETRY",
        data_structure="INDIVIDUAL",
        format="votable",
    )
    tables: dict[int, Table] = {}
    for product_tables in products.values():
        for votable in cast(list[Any], product_tables):
            table = cast(Table, votable.to_table())
            if len(table) > 0:
                tables[int(table_columns(table)["source_id"][0])] = table
    return tables


def cached_epoch_photometry(
    source_ids: Iterable[int],
    data_release: str,
    cache_dir: Path,
    fetch: EpochFetcher | None = None,
    max_downloads: int | None = None,
) -> dict[int, Path]:
    """Return Parquet files of epoch photometry per source, downloading only missing ones.

    Refuses to start when more than ``max_downloads`` light curves are missing, so that a
    mistaken query never turns into a bulk download.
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
        for source_id, table in fetcher(missing, data_release).items():
            write_parquet(table, paths[source_id], {"data_release": data_release})
    return {source_id: path for source_id, path in paths.items() if path.exists()}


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
