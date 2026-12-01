"""Integration tests of the archive cache and the CLI, with the network replaced by fakes."""

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest
from astropy.table import Table

from dyson_swarm_search import archive, cli
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from tests.conftest import make_light_curve


def _epoch_table(source_id: int, rng: np.random.Generator) -> Table:
    """Return fictitious long-format epoch photometry like Gaia DataLink serves it."""
    light_curve = make_light_curve(rng, dip_depth=0.05, dip_every=4)
    rows: dict[str, list[object]] = {
        name: []
        for name in (
            "source_id",
            "transit_id",
            "band",
            "time",
            "flux",
            "flux_error",
            "rejected_by_photometry",
        )
    }
    for index, time in enumerate(light_curve.times_day):
        for band, flux in (
            ("G", light_curve.g_flux[index]),
            ("BP", light_curve.bp_flux[index]),
            ("RP", light_curve.rp_flux[index]),
        ):
            rows["source_id"].append(source_id)
            rows["transit_id"].append(index)
            rows["band"].append(band)
            rows["time"].append(time)
            rows["flux"].append(flux)
            rows["flux_error"].append(0.002)
            rows["rejected_by_photometry"].append(False)
    return Table(rows)


def test_pivot_drops_rejected_and_incomplete_transits(rng: np.random.Generator) -> None:
    table = _epoch_table(7, rng)
    table["rejected_by_photometry"][0] = True  # G of transit 0
    table.remove_row(5)  # RP of transit 1
    light_curve = light_curve_from_epoch_rows(archive.table_columns(table))
    assert len(light_curve.times_day) == 118


def test_pivot_requires_gaia_columns() -> None:
    with pytest.raises(ValueError, match="missing columns"):
        light_curve_from_epoch_rows({"time": [0.0]})


def test_query_cache_runs_each_query_once(tmp_path: Path) -> None:
    calls: list[str] = []

    def fake_run(adql: str) -> Table:
        calls.append(adql)
        return Table({"source_id": [1, 2]})

    first = archive.cached_query("SELECT 1", tmp_path, run=fake_run)
    second = archive.cached_query("SELECT 1", tmp_path, run=fake_run)
    assert first == second
    assert calls == ["SELECT 1"]
    assert list(archive.read_columns(first)["source_id"]) == [1, 2]
    assert pq.read_schema(first).metadata == {b"adql": b"SELECT 1"}


def test_cli_fetches_and_scores_candidates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        assert data_release == "Gaia DR3"
        return {source_id: _epoch_table(source_id, rng) for source_id in source_ids}

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)

    assert cli.main(["fetch-light-curves", "D", "I"]) == 0
    assert cli.main(["score", "D", "I"]) == 0
    output = capsys.readouterr().out
    assert "2 of 2 light curves" in output
    assert output.count("\n") == 4


def test_cli_query_saves_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))

    def fake_run(adql: str) -> Table:
        return Table({"source_id": [1]})

    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    assert cli.main(["query", "A"]) == 0
    assert "Saved 1 rows" in capsys.readouterr().out


def test_cli_lists_viable_candidates(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["candidates", "--viable"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line[0] for line in lines] == list("ADEFHIJ")
