import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from astropy.table import Table

from dyson_swarm_search import archive, cli
from dyson_swarm_search.adql import nilipour_sample_query
from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    DR3_END_GAIA_TIME,
    DR3_START_GAIA_TIME,
    LIGHT_YEARS_PER_PARSEC,
    angular_separation_rad,
    crossing_delay_year,
)
from dyson_swarm_search.replication import (
    NILIPOUR_EVENTS,
    NILIPOUR_TOLERANCE_YEAR,
    NILIPOUR_TOTAL,
    delay_bounds_year,
    nilipour_selection,
    published_source_ids,
)
from tests.test_ellipsoid import evaluate_adql

# Fictitious positions returned by the fake name resolver.
FAKE_POSITIONS = {"SN 1987A": (83.9, -69.3), "SN 1604": (262.7, -21.5), "SN 1572": (6.3, 64.1)}
FAKE_POSITIONS["SN 1054"] = (83.6, 22.0)
SN_1987A_EVENT = NILIPOUR_EVENTS[0].source_event(*FAKE_POSITIONS["SN 1987A"])


def test_published_counts_add_up_to_465() -> None:
    assert sum(event.published_count for event in NILIPOUR_EVENTS) == NILIPOUR_TOTAL == 465


def test_event_epochs_are_midnight_utc() -> None:
    # 23 February 1987 00:00 UTC is JD 2446849.5.
    assert SN_1987A_EVENT.earth_epoch_jd == pytest.approx(2_446_849.5)
    assert SN_1987A_EVENT.distance_pc == 51_400.0


def test_delay_bounds_widen_the_dr3_window_by_the_tolerance() -> None:
    lower, upper = delay_bounds_year(SN_1987A_EVENT)
    window_year = (DR3_END_GAIA_TIME - DR3_START_GAIA_TIME) / DAYS_PER_JULIAN_YEAR
    assert upper - lower == pytest.approx(window_year + 2 * NILIPOUR_TOLERANCE_YEAR)
    assert lower == pytest.approx(27.42 - NILIPOUR_TOLERANCE_YEAR, abs=0.01)


def test_nilipour_selection_uses_the_distance_half_width_as_time_error() -> None:
    bounds = (27.3, 30.4)
    # Half-widths of 0.1 pc are 0.326 ly, used as years.
    kept = nilipour_selection(
        [28.0, 27.5, 30.3, 28.0], [99.9, 99.9, 99.9, 90.0], [100.1, 100.1, 100.1, 110.0], bounds
    )
    assert kept.tolist() == [True, False, False, False]


def test_published_ids_drop_seto_targets() -> None:
    columns = {"GaiaDR3": np.array([5, 6, 7]), "Seto": np.array(["False", "True", "False"])}
    assert published_source_ids(columns).tolist() == [5, 7]
    assert published_source_ids({"source_id": np.array([1, 2])}).tolist() == [1, 2]


@pytest.mark.parametrize(
    "columns",
    [
        {"RA": np.array([1.0])},
        {"GaiaDR3": np.array([1]), "Seto": np.array([1]), "SetoFlag": np.array([1])},
    ],
)
def test_published_ids_need_unambiguous_columns(columns: dict[str, np.ndarray]) -> None:
    with pytest.raises(ValueError, match="column"):
        published_source_ids(columns)


def test_nilipour_query_joins_their_sample_and_computes_the_delay() -> None:
    query = nilipour_sample_query(SN_1987A_EVENT, 27.0, 31.0)
    assert "FROM gaiadr3.vari_summary AS var" in query
    assert "JOIN external.gaiaedr3_distance AS dist" in query
    assert "JOIN gaiadr3.vari_classifier_result AS vclass" in query
    assert "g.has_epoch_photometry = 'true'" in query
    expression = re.search(r"best_class_name, (\(.*\)) AS crossing_delay_year", query)
    assert expression is not None
    ra, dec, distance_pc = 100.0, -50.0, 120.0
    separation = angular_separation_rad(ra, dec, SN_1987A_EVENT.ra_deg, SN_1987A_EVENT.dec_deg)
    expected = crossing_delay_year(
        distance_pc * LIGHT_YEARS_PER_PARSEC,
        separation,
        SN_1987A_EVENT.distance_pc * LIGHT_YEARS_PER_PARSEC,
    )
    value = evaluate_adql(
        expression.group(1), ra, dec, dist=SimpleNamespace(r_med_photogeo=distance_pc)
    )
    assert value == pytest.approx(float(expected), rel=1e-12)


@pytest.mark.parametrize(("first", "last", "top"), [(31.0, 27.0, 1), (27.0, 31.0, 0)])
def test_nilipour_query_rejects_invalid_arguments(first: float, last: float, top: int) -> None:
    with pytest.raises(ValueError, match=r"delay range|top"):
        nilipour_sample_query(SN_1987A_EVENT, first, last, top)


def _distance_for_delay(delay_year: float, ra: float, dec: float) -> float:
    """Distance (pc) of a fictitious star at a given SN 1987A delay, by bisection."""
    separation = angular_separation_rad(ra, dec, SN_1987A_EVENT.ra_deg, SN_1987A_EVENT.dec_deg)
    event_ly = SN_1987A_EVENT.distance_pc * LIGHT_YEARS_PER_PARSEC
    low, high = 1.0, 100_000.0
    for _ in range(200):
        middle = (low + high) / 2
        if crossing_delay_year(middle, separation, event_ly) < delay_year:
            low = middle
        else:
            high = middle
    return low / LIGHT_YEARS_PER_PARSEC


@pytest.mark.parametrize(("published_ids", "exit_code"), [([42], 0), ([42, 77], 4)])
def test_cli_replication_compares_with_the_published_table(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    published_ids: list[int],
    exit_code: int,
) -> None:
    distance = _distance_for_delay(29.0, 100.0, -50.0)

    def fake_run(adql: str) -> Table:
        return Table(
            {
                "source_id": [42, 43],
                "ra": [100.0, 100.0],
                "dec": [-50.0, -50.0],
                "r_med_photogeo": [distance, distance],
                "r_lo_photogeo": [distance - 0.01, distance - 30.0],
                "r_hi_photogeo": [distance + 0.01, distance + 30.0],
            }
        )

    def fake_vizier(catalog: str) -> Table:
        assert catalog == "J/AJ/166/79"
        ids = [*published_ids, 99]
        return Table({"GaiaDR3": ids, "Seto": ["False"] * len(published_ids) + ["True"]})

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "resolve_name", FAKE_POSITIONS.__getitem__)
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_vizier_table", fake_vizier)
    assert cli.main(["replicate-nilipour"]) == exit_code
    output = capsys.readouterr().out
    assert "SN 1987A     1 targets (published 217)" in output
    assert "SN 1054      0 targets (published 8)" in output
    assert f"{len(published_ids) - 1} only published" in output
    (saved,) = (tmp_path / "results").glob("replicate-nilipour-*.csv")
    assert saved.read_text(encoding="utf-8").splitlines()[1].startswith("SN 1987A,42,")


def test_cli_replication_needs_dr3(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_GAIA_SCHEMA", "gaiadr4")
    assert cli.main(["replicate-nilipour"]) == 1
    assert "gaiadr3" in capsys.readouterr().err


def test_vizier_table_is_cached(tmp_path: Path) -> None:
    calls: list[str] = []

    def fetch(catalog: str) -> Table:
        calls.append(catalog)
        return Table({"GaiaDR3": [1]})

    first = archive.cached_vizier_table("J/AJ/166/79", tmp_path, fetch)
    second = archive.cached_vizier_table("J/AJ/166/79", tmp_path, fetch)
    assert first == second
    assert calls == ["J/AJ/166/79"]
