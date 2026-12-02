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


def _star_rows(source_ids: list[int], rng: np.random.Generator) -> Table:
    """Return fictitious Gaia + AllWISE rows of stars that all match each other."""
    size = len(source_ids)
    w1 = rng.normal(11.0, 0.3, size)
    return Table(
        {
            "source_id": source_ids,
            "parallax": np.full(size, 10.0),
            "parallax_over_error": np.full(size, 50.0),
            "ruwe": np.full(size, 1.0),
            "ecl_lat": -30.0 + rng.uniform(-1, 1, size),
            "phot_g_n_obs": 400.0 + rng.uniform(-20, 20, size),
            "phot_g_mean_mag": 15.0 + rng.uniform(-0.3, 0.3, size),
            "phot_bp_mean_mag": np.full(size, 17.0),
            "phot_rp_mean_mag": np.full(size, 14.5),
            # Isolated-star value of the BP/RP excess factor at BP-RP = 2.5.
            "phot_bp_rp_excess_factor": np.full(size, 1.4066),
            "w1mpro": w1,
            "w1mpro_error": np.full(size, 0.02),
            "w3mpro": w1 - 0.2 + rng.normal(0, 0.03, size),
            "w3mpro_error": np.full(size, 0.03),
            "w4mpro": w1 - 0.3 + rng.normal(0, 0.05, size),
            "w4mpro_error": np.full(size, 0.05),
            "cc_flags": ["0000"] * size,
            "ext_flag": np.zeros(size, dtype=np.int64),
        }
    )


def test_cli_ranks_candidates_against_control_sample(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    candidate_id = 2660349163149053824  # candidate D
    queries: list[str] = []

    def fake_run(adql: str) -> Table:
        queries.append(adql)
        if "IN (" in adql:
            return _star_rows([candidate_id], rng)
        return _star_rows(list(range(100, 130)), rng)

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        # Source 101 has too few epochs to be scored and must be skipped.
        tables = {source_id: _epoch_table(source_id, rng) for source_id in source_ids}
        tables[101] = Table(tables[101][:15])
        return tables

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)

    assert cli.main(["control", "D", "--size", "20", "--tolerance-scale", "2"]) == 0
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert len(lines) == 2
    assert lines[1].split()[:2] == ["D", "19"]
    assert len(queries) == 2


def test_cli_control_reports_missing_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    def fake_run(adql: str) -> Table:
        return _star_rows([5], rng)

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    assert cli.main(["control", "D", "I"]) == 1
    assert "not in the Gaia query result" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        cli.main(["control", "--size", "0"])
    with pytest.raises(SystemExit):
        cli.main(["control", "--tolerance-scale", "nan"])
