"""Tests of control-sample matching and percentile ranking, on fictitious stars only."""

import math

import numpy as np
import pytest
from numpy.typing import NDArray

from dyson_swarm_search.adql import control_pool_query
from dyson_swarm_search.control_sample import (
    MatchTolerance,
    StarProperties,
    angular_separation_deg,
    percentile_rank,
    score_percentiles,
    select_control_sample,
    star_properties,
    without_infrared_excess,
)
from dyson_swarm_search.variability import VariabilityScore

TARGET = StarProperties(
    source_id=1, g_mag=15.0, bp_rp=2.5, distance_pc=100.0, ra_deg=120.0, dec_deg=-30.0
)


def make_pool(rng: np.random.Generator, size: int = 400) -> dict[str, NDArray[np.float64]]:
    """Return fictitious Gaia + AllWISE rows scattered around the target."""
    w1 = rng.normal(11.0, 0.5, size)
    return {
        "source_id": np.arange(1000, 1000 + size, dtype=np.float64),
        "ra": TARGET.ra_deg + rng.uniform(-12, 12, size),
        "dec": TARGET.dec_deg + rng.uniform(-12, 12, size),
        "parallax": 1000.0 / rng.uniform(70, 130, size),
        "phot_g_mean_mag": rng.uniform(14.2, 15.8, size),
        "phot_bp_mean_mag": 17.0 + rng.normal(0, 0.15, size),
        "phot_rp_mean_mag": np.full(size, 14.5),
        "w1mpro": w1,
        "w3mpro": w1 - 0.2 + rng.normal(0, 0.03, size),
        "w4mpro": w1 - 0.3 + rng.normal(0, 0.05, size),
    }


def test_angular_separation_matches_known_values() -> None:
    assert angular_separation_deg(0, 0, 90, 0) == pytest.approx(90)
    assert angular_separation_deg(10, 89, 190, 89) == pytest.approx(2)
    assert angular_separation_deg(5, 5, 5, 5) == pytest.approx(0)


def test_infrared_excess_is_flagged_relative_to_the_sample(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    pool["w4mpro"][3] -= 1.0  # one magnitude brighter at 22 microns
    pool["w3mpro"][4] = np.nan  # excess cannot be ruled out
    keep = without_infrared_excess(pool)
    assert not keep[3]
    assert not keep[4]
    assert np.mean(keep) > 0.98


def test_selection_respects_tolerances_and_excludes_excess(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    pool["source_id"][0] = TARGET.source_id  # the candidate itself
    pool["w4mpro"][1:] -= np.where(np.arange(1, len(pool["w4mpro"])) % 50 == 0, 1.0, 0.0)
    tolerance = MatchTolerance()
    selected = select_control_sample(TARGET, pool, size=1000, tolerance=tolerance)
    index = {int(source_id): i for i, source_id in enumerate(pool["source_id"])}
    rows = [index[source_id] for source_id in selected]
    assert selected
    assert TARGET.source_id not in selected
    assert all(int(pool["source_id"][i]) % 50 != 0 for i in rows)
    assert np.all(np.abs(pool["phot_g_mean_mag"][rows] - TARGET.g_mag) <= tolerance.g_mag)
    distance = 1000.0 / pool["parallax"][rows]
    assert np.all(np.abs(distance - TARGET.distance_pc) <= 20.0 + 1e-9)
    separation = angular_separation_deg(
        TARGET.ra_deg, TARGET.dec_deg, pool["ra"][rows], pool["dec"][rows]
    )
    assert np.all(separation <= tolerance.sky_radius_deg)


def test_selection_keeps_the_closest_stars(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    pool["phot_g_mean_mag"][7] = TARGET.g_mag
    pool["phot_bp_mean_mag"][7] = TARGET.bp_rp + 14.5
    pool["parallax"][7] = 1000.0 / TARGET.distance_pc
    pool["ra"][7], pool["dec"][7] = TARGET.ra_deg, TARGET.dec_deg
    assert select_control_sample(TARGET, pool, size=1) == [int(pool["source_id"][7])]
    assert len(select_control_sample(TARGET, pool, size=5)) == 5


def test_selection_skips_missing_values(rng: np.random.Generator) -> None:
    pool = make_pool(rng, size=3)
    pool["phot_g_mean_mag"][:] = TARGET.g_mag
    pool["parallax"][:] = np.nan
    assert select_control_sample(TARGET, pool) == []


def test_selection_rejects_bad_inputs(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    with pytest.raises(ValueError, match="size"):
        select_control_sample(TARGET, pool, size=0)
    del pool["w4mpro"]
    with pytest.raises(ValueError, match="w4mpro"):
        select_control_sample(TARGET, pool)
    with pytest.raises(ValueError, match="positive"):
        MatchTolerance(g_mag=0)
    with pytest.raises(ValueError, match="below 1"):
        MatchTolerance(distance_fraction=1.0)
    with pytest.raises(ValueError, match="lacks"):
        StarProperties(2, math.nan, 1.0, 10.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="distance"):
        StarProperties(2, 10.0, 1.0, -10.0, 0.0, 0.0)


def test_star_properties_reads_a_query_row(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    star = star_properties(pool, 2)
    assert star.source_id == 1002
    assert star.distance_pc == pytest.approx(1000.0 / pool["parallax"][2])
    assert star.bp_rp == pytest.approx(pool["phot_bp_mean_mag"][2] - 14.5)


def test_percentile_rank_ignores_missing_controls() -> None:
    assert percentile_rank(2.0, [1.0, 2.0, 3.0, 4.0, math.nan]) == 50.0
    assert percentile_rank(0.0, [1.0, 2.0]) == 0.0
    assert math.isnan(percentile_rank(math.nan, [1.0]))
    assert math.isnan(percentile_rank(1.0, [math.nan]))


def test_score_percentiles_ranks_every_statistic() -> None:
    controls = [VariabilityScore(v, -v, v, 1.0 + v, v) for v in np.linspace(0, 1, 10)]
    candidate = VariabilityScore(2.0, -2.0, 0.0, math.nan, 0.5)
    ranks = score_percentiles(candidate, controls)
    assert ranks["excess_variance"] == 100.0
    assert ranks["dimming_asymmetry"] == 0.0
    assert ranks["dip_fraction"] == 10.0
    assert math.isnan(ranks["dip_color_slope"])
    assert ranks["periodicity_power"] == 50.0


def test_control_pool_query_brackets_the_target() -> None:
    query = control_pool_query(TARGET, "gaiadr3")
    assert "CIRCLE('ICRS', 120.000000, -30.000000, 10.000000)" in query
    assert "g.phot_g_mean_mag BETWEEN 14.5000 AND 15.5000" in query
    assert "g.bp_rp BETWEEN 2.3000 AND 2.7000" in query
    # 80 to 120 pc.
    assert "g.parallax BETWEEN 8.333333 AND 12.500000" in query
    assert "g.source_id <> 1" in query
    assert query.endswith("ORDER BY g.random_index")
    with pytest.raises(ValueError, match="schema"):
        control_pool_query(TARGET, "gaiadr3; DROP")
    with pytest.raises(ValueError, match="positive"):
        control_pool_query(TARGET, "gaiadr3", top=0)
