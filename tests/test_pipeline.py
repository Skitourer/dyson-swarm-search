"""Integration tests of the archive cache and the CLI, with the network replaced by fakes."""

import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar, cast

import numpy as np
import pyarrow.parquet as pq
import pytest
from astropy.table import Table, vstack

from dyson_swarm_search import archive, change_point, cli, seti_commands
from dyson_swarm_search.candidates import candidate_by_label
from dyson_swarm_search.ellipsoid import (
    GAIA_TIME_ZERO_JD,
    LIGHT_YEARS_PER_PARSEC,
    SN_1987A,
    angular_separation_rad,
    crossing_delay_year,
)
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from dyson_swarm_search.wow_signal import WOW_FIELDS, WOW_SOURCE_EVENTS, wow_target_distance
from tests.conftest import make_dr3_epoch_table, make_epoch_table, make_long_epoch_table, star_rows


def test_standard_structure_drops_rejected_transits(rng: np.random.Generator) -> None:
    table = make_epoch_table(7, rng)
    table["g_n_obs"][0] = 0  # every AF flux discarded
    table["phot_ccd_proc_flags_10"][1] = 1 << 6  # BP excluded by pre-filtering
    table["rp_flux"][2] = np.nan
    table["phot_ccd_proc_flags_11"][3] = 1 << 7  # outlier rejection only: kept
    light_curve = light_curve_from_epoch_rows(archive.table_columns(table))
    assert len(light_curve.times_day) == 117
    assert np.all(np.diff(light_curve.times_day) >= 0)


def test_dr3_structure_drops_rejected_transits(rng: np.random.Generator) -> None:
    table = make_dr3_epoch_table(7, rng)
    table["rejected_by_photometry"][0] = True
    table["g_transit_flux"][0] = np.nan  # the archive blanks the G flux it rejects
    table["bp_flux"][1] = np.nan  # BP rejected or unavailable
    table["variability_flag_g_reject"][2] = True  # variability outlier only: kept
    light_curve = light_curve_from_epoch_rows(archive.table_columns(table))
    assert len(light_curve.times_day) == 118
    assert light_curve.times_day[0] == table["g_transit_time"][2]


def test_flatten_splits_per_ccd_flags() -> None:
    table = Table({"g_flux": [1.0, 2.0], "flags": [[1, 2, 3], [4, 5, 6]]})
    flat = archive.flatten_array_columns(table)
    assert flat.colnames == ["g_flux", "flags_0", "flags_1", "flags_2"]
    assert archive.table_columns(flat)["flags_2"].tolist() == [3, 6]


def test_fetch_reads_source_id_parameter(
    monkeypatch: pytest.MonkeyPatch, rng: np.random.Generator
) -> None:
    served = make_epoch_table(0, rng)
    served.remove_column("source_id")

    class FakeVotable:
        params: ClassVar = [SimpleNamespace(name="source_id", value=123)]

        def to_table(self) -> Table:
            return served

    class FakeGaia:
        def load_data(self, **options: object) -> dict[str, list[FakeVotable]]:
            assert options["data_structure"] == "DATAMODEL_STANDARD"
            return {"EPOCH_PHOTOMETRY-Gaia DR4 123.xml": [FakeVotable()]}

    monkeypatch.setattr(archive, "_gaia_client", FakeGaia)
    tables = archive.fetch_gaia_epoch_photometry([123], "Gaia DR4")
    assert list(tables) == [123]
    assert set(archive.table_columns(tables[123])["source_id"].tolist()) == {123}


def test_long_structure_drops_rejected_and_incomplete_transits(
    rng: np.random.Generator,
) -> None:
    table = make_long_epoch_table(7, rng)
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
        return {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}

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
    assert [line[0] for line in lines] == list("AFHIJ")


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
            return star_rows([candidate_id], rng)
        return star_rows(list(range(100, 130)), rng)

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        # Source 101 has too few epochs to be scored and must be skipped.
        tables = {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}
        if 101 in tables:
            tables[101] = Table(tables[101][:5])
        return tables

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)

    command = ["control", "D", "--size", "20", "--tolerance-scale", "2", "--workers", "1"]
    assert cli.main(command) == 0
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert len(lines) == 4
    assert lines[1].split()[:2] == ["D", "19"]
    assert lines[1].endswith("not_tested")  # fewer than 500 control stars
    assert "negative control" in lines[2]
    saved = Path(lines[3].removeprefix("Results saved to "))
    rows = saved.read_text(encoding="utf-8").splitlines()
    assert saved.parent == tmp_path / "results"
    assert rows[0].startswith("label,source_id,tolerance_scale,control_count,p_excess_variance")
    assert rows[1].startswith("D,2660349163149053824,2.0,19,")
    assert len(queries) == 2


def test_cli_control_reports_missing_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    def fake_run(adql: str) -> Table:
        return star_rows([5], rng)

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    assert cli.main(["control", "D", "I"]) == 1
    assert "not in the Gaia query result" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        cli.main(["control", "--size", "0"])
    with pytest.raises(SystemExit):
        cli.main(["control", "--tolerance-scale", "nan"])


def test_cli_robustness_compares_verdicts_across_tolerance_scales(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    from tests.test_injection import quick_score

    def fake_run(adql: str) -> Table:
        ids = [2660349163149053824] if "IN (" in adql else list(range(100, 112))
        return star_rows(ids, rng)

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        return {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)
    monkeypatch.setattr(cli, "score_light_curve", quick_score)
    assert cli.main(["robustness", "D", "--size", "11", "--workers", "1"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].split() == ["D", "not_tested", "not_tested", "not_tested", "yes"]
    saved = Path(lines[2].removeprefix("Results saved to "))
    assert len(saved.read_text(encoding="utf-8").splitlines()) == 1 + 3


def test_cli_maps_candidates_to_dr4_sources(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    candidate_d = 2660349163149053824
    candidate_i = candidate_by_label("I").gaia_dr3_source_id
    queries: list[str] = []

    def fake_run(adql: str) -> Table:
        queries.append(adql)
        if "dr3_neighbourhood AS n\nWHERE" in adql:
            # D is renamed to 77 in DR4, I is split into 88 and 89.
            return Table(
                {
                    "source_id": [77, 88, 89],
                    "dr3_source_id": [candidate_d, candidate_i, candidate_i],
                    "probable_match": [True, True, True],
                }
            )
        return star_rows([77], rng)

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_GAIA_SCHEMA", "gaiadr4")
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)

    assert cli.main(["identifiers", "D", "I"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].split() == ["D", str(candidate_d), "77", "renamed"]
    assert lines[2].split() == ["I", str(candidate_i), "split"]

    assert cli.main(["query", "D", "I"]) == 0
    captured = capsys.readouterr()
    assert "I      not scored: DR4 source split" in captured.err
    assert queries[-1].endswith("WHERE g.source_id IN (77)")


def test_cli_negative_control_never_fetches_the_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    candidate_id = 2660349163149053824  # candidate D
    fetched: set[int] = set()

    def fake_run(adql: str) -> Table:
        if "IN (" in adql:
            return star_rows([candidate_id], rng)
        return star_rows(list(range(100, 130)), rng)

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        fetched.update(source_ids)
        return {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)

    exit_code = cli.main(["negative-control", "D", "--size", "20", "--workers", "1"])
    lines = capsys.readouterr().out.splitlines()
    assert candidate_id not in fetched
    assert len(fetched) > 0
    assert lines[1].split()[:2] == ["D", str(len(fetched))]
    assert lines[1].split()[-1] in {"PASS", "FAIL"}
    assert exit_code == (0 if lines[1].endswith("PASS") else 1)
    saved = Path(lines[2].removeprefix("Results saved to ")).read_text(encoding="utf-8")
    assert saved.splitlines()[0].startswith("label,source_id,control_count,false_positive_rate")


def _parallax_for_delay(delay_year: float, ra: float, dec: float) -> float:
    """Parallax (mas) putting a fictitious star at a given SN 1987A crossing delay."""
    separation = angular_separation_rad(ra, dec, SN_1987A.ra_deg, SN_1987A.dec_deg)
    event_ly = SN_1987A.distance_pc * LIGHT_YEARS_PER_PARSEC
    low, high = 1.0, 100_000.0
    for _ in range(200):
        middle = (low + high) / 2
        if crossing_delay_year(middle, separation, event_ly) < delay_year:
            low = middle
        else:
            high = middle
    return 1_000.0 * LIGHT_YEARS_PER_PARSEC / low


def test_cli_selects_ellipsoid_targets_inside_the_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    parallax = _parallax_for_delay(30.0, 100.0, -50.0)
    queries: list[str] = []

    def fake_run(adql: str) -> Table:
        queries.append(adql)
        return Table(
            {
                "source_id": [11, 22],
                "ra": [100.0, 100.0],
                "dec": [-50.0, -50.0],
                "parallax": [parallax, parallax],
                "parallax_error": [parallax / 1_000.0, parallax / 10.0],
                "phot_g_mean_mag": [12.0, 13.0],
            }
        )

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_GAIA_SCHEMA", "gaiadr4")
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    assert cli.main(["ellipsoid-targets"]) == 0
    assert "FROM gaiadr4.gaia_source" in queries[0]
    assert "2 stars cross the SN 1987A ellipsoid during Gaia DR4; 1 keep" in (
        capsys.readouterr().out
    )
    (saved,) = (tmp_path / "results").glob("ellipsoid-targets-dr4-*.csv")
    lines = saved.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[1].startswith("11,")
    epoch = float(lines[1].split(",")[8])
    assert epoch == pytest.approx(1987.146 + 30.0, abs=0.01)


def _fake_wow_tap(queries: list[str]) -> Callable[[str], Table]:
    """Serve fictitious Wow! field stars, XP parameters and a Bayestar profile."""
    east, _west = WOW_FIELDS
    sn_1006 = next(item for item in WOW_SOURCE_EVENTS if item.event.name == "SN 1006")
    target = wow_target_distance(sn_1006, east).distance_pc

    def run(adql: str) -> Table:
        queries.append(adql)
        if "prdust.map_union" in adql:
            columns: dict[str, object] = {"dm_reliable_min": [8.0], "dm_reliable_max": [15.0]}
            columns.update({f"best_fit_{index}": [0.004 * index] for index in range(31)})
            return Table(columns)
        if "xpparams2.main" in adql:
            return Table({"source_id": [1], "teff": [5_800.0], "logg": [4.4]})
        in_east = f"{east.ra_deg!r}" in adql
        return Table(
            {
                "source_id": [1, 2],
                "ra": [east.ra_deg] * 2,
                "dec": [east.dec_deg] * 2,
                "parallax": [1_000.0 / target, 1.0] if in_east else [0.1, 0.1],
                "parallax_error": [0.01, 0.5],
                "ruwe": [1.0, 1.0],
                "phot_g_mean_mag": [12.0, 18.0],
                "r_med_geo": [target, 1_000.0] if in_east else [9_000.0, 9_000.0],
                "r_lo_geo": [target - 2.0, 700.0] if in_east else [8_000.0, 8_000.0],
                "r_hi_geo": [target + 2.0, 1_500.0] if in_east else [10_000.0, 10_000.0],
            }
        )

    return run


@pytest.mark.parametrize(
    ("service", "table"), [("esa", "gaiadr3.gaia_source"), ("gavo", "gaia.dr3lite")]
)
def test_cli_reports_wow_field_targets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    service: str,
    table: str,
) -> None:
    gaia_queries: list[str] = []
    gavo_queries: list[str] = []
    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_GAIA_TAP", service)
    monkeypatch.setattr(archive, "run_gaia_query", _fake_wow_tap(gaia_queries))
    monkeypatch.setattr(archive, "run_gavo_query", _fake_wow_tap(gavo_queries))
    assert cli.main(["wow-fields"]) == 0
    star_queries = [query for query in gaia_queries + gavo_queries if "AS g" in query]
    assert len(star_queries) == 2
    assert all(f"FROM {table}" in query for query in star_queries)
    assert (len(gaia_queries) == 0) == (service == "gavo")
    output = capsys.readouterr().out
    assert "Field east: 2 sources, 1 with precise distances, 1 solar-type" in output
    assert "largest rise 0.004" in output
    (saved,) = (tmp_path / "results").glob("wow-fields-*.csv")
    lines = saved.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 + 2 * len(WOW_SOURCE_EVENTS)
    sn_1006_east = next(line for line in lines if line.startswith("SN 1006,east"))
    fields = sn_1006_east.split(",")
    # matched stars, solar-type stars, matched source ids
    assert (fields[4], fields[5], fields[7]) == ("1", "1", "1")


def test_gavo_query_flattens_arrays_and_reports_refusals(monkeypatch: pytest.MonkeyPatch) -> None:
    accepted = (
        b'<?xml version="1.0"?><VOTABLE version="1.3" '
        b'xmlns="http://www.ivoa.net/xml/VOTable/v1.3">'
        b'<RESOURCE type="results"><INFO name="QUERY_STATUS" value="OK"/><TABLE>'
        b'<FIELD name="healpix" datatype="long"/>'
        b'<FIELD name="best_fit" datatype="float" arraysize="2"/>'
        b"<DATA><TABLEDATA><TR><TD>7</TD><TD>0.1 0.2</TD></TR></TABLEDATA></DATA>"
        b"</TABLE></RESOURCE></VOTABLE>"
    )
    refused = (
        b'<VOTABLE><RESOURCE><INFO name="QUERY_STATUS" value="ERROR">bad</INFO>'
        b"</RESOURCE></VOTABLE>"
    )
    bodies = [accepted, refused]
    sent: list[bytes] = []

    class FakeResponse:
        def __init__(self, body: bytes) -> None:
            self.body = body

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            return self.body

    def fake_urlopen(request: urllib.request.Request, timeout: float) -> FakeResponse:
        assert timeout > 0
        sent.append(cast(bytes, request.data))
        return FakeResponse(bodies.pop(0))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    table = archive.run_gavo_query("SELECT 1")
    assert table.colnames == ["healpix", "best_fit_0", "best_fit_1"]
    assert b"QUERY=SELECT+1" in sent[0]
    with pytest.raises(archive.ArchiveUnavailableError, match="refused"):
        archive.run_gavo_query("SELECT 2")


def _seti_rows(source_ids: list[int], delay_year: float, ruwe: float = 1.0) -> Table:
    """Fictitious Gaia DR4 rows of stars that all match each other, at one crossing delay."""
    size = len(source_ids)
    parallax = _parallax_for_delay(delay_year, 100.0, -50.0)
    return Table(
        {
            "source_id": source_ids,
            "ra": np.full(size, 100.0),
            "dec": np.full(size, -50.0),
            "parallax": np.full(size, parallax),
            "parallax_error": np.full(size, parallax / 5_000.0),
            "parallax_over_error": np.full(size, 5_000.0),
            "ruwe": np.full(size, ruwe),
            "phot_g_mean_mag": np.full(size, 15.0),
            "phot_bp_mean_mag": np.full(size, 17.0),
            "phot_rp_mean_mag": np.full(size, 14.5),
            "bp_rp": np.full(size, 2.5),
            "phot_g_n_obs": np.full(size, 400.0),
            "ecl_lat": np.full(size, -30.0),
            "phot_bp_rp_excess_factor": np.full(size, 1.4066),
        }
    )


def test_cli_seti_pool_never_fetches_a_target(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    # Fictitious epochs span Gaia times 0 to 2000 days; a crossing about 1750 days after
    # the Gaia time zero lies in the DR4 window with enough epochs on each side.
    crossing_delay = (1750.0 - (SN_1987A.earth_epoch_jd - GAIA_TIME_ZERO_JD)) / 365.25
    targets = [11, 12]
    candidates = list(range(100, 130))
    fetched: list[int] = []

    def fake_run(adql: str) -> Table:
        if "random_index" in adql:
            return _seti_rows(candidates, crossing_delay + 40.0)
        return vstack(
            [_seti_rows(targets, crossing_delay), _seti_rows([13], crossing_delay, ruwe=2.0)]
        )

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        fetched.extend(source_ids)
        return {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_GAIA_SCHEMA", "gaiadr4")
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)

    # The periodogram dominates the run time and plays no part in what is tested here.
    def no_periodicity(_times: object, _flux: object) -> float:
        return 0.0

    monkeypatch.setattr(change_point, "periodicity_power", no_periodicity)
    # Worker processes would not see the patch; threads share it.
    monkeypatch.setattr(seti_commands, "ProcessPoolExecutor", ThreadPoolExecutor)
    exit_code = cli.main(["seti-pool", "--null-rate"])
    output = capsys.readouterr().out
    assert "2 sampled targets; matched pool of 8 stars (0 targets with fewer than 4)" in output
    assert "Null-rate criterion on" in output
    assert exit_code in {0, 4}
    assert not set(fetched) & {11, 12, 13}
    # Candidates whose random epochs leave too few after the crossing are fetched, then rejected.
    assert len(set(fetched)) >= 8
    (saved,) = (tmp_path / "results").glob("seti-pool-*.csv")
    assert (
        saved.read_text(encoding="utf-8")
        .splitlines()[0]
        .startswith("target_id,crossing_gaia_time,half_width_day,pool_ids,rejected")
    )
