"""Tests of control-sample matching and empirical p-values, on fictitious stars only."""

import math

import numpy as np
import pytest
from numpy.typing import NDArray

from dyson_swarm_search.adql import control_pool_query
from dyson_swarm_search.control_sample import (
    MatchTolerance,
    StarProperties,
    corrected_excess_factor,
    empirical_p_value,
    excess_factor_scatter,
    passes_candidate_selection,
    select_control_sample,
    star_properties,
    swarm_like_p_values,
    within_tolerance,
    without_infrared_excess,
)
from dyson_swarm_search.variability import VariabilityScore

TARGET = StarProperties(
    source_id=1,
    g_mag=15.0,
    bp_rp=2.5,
    n_obs=400.0,
    ecliptic_latitude_deg=-30.0,
    corrected_excess_factor=0.0,
)

Pool = dict[str, NDArray[np.float64] | NDArray[np.object_]]


def make_pool(rng: np.random.Generator, size: int = 400) -> Pool:
    """Return fictitious Gaia + AllWISE rows scattered around the target."""
    bp_rp = TARGET.bp_rp + rng.normal(0, 0.12, size)
    w1 = rng.normal(11.0, 0.5, size)
    return {
        "source_id": np.arange(1000, 1000 + size, dtype=np.float64),
        "parallax": 1000.0 / rng.uniform(50, 290, size),
        "parallax_over_error": np.full(size, 50.0),
        "ruwe": np.full(size, 1.0),
        "ecl_lat": TARGET.ecliptic_latitude_deg + rng.uniform(-6, 6, size),
        "phot_g_n_obs": TARGET.n_obs * rng.uniform(0.75, 1.25, size),
        "phot_g_mean_mag": rng.uniform(14.4, 15.6, size),
        "phot_bp_mean_mag": 14.5 + bp_rp,
        "phot_rp_mean_mag": np.full(size, 14.5),
        "phot_bp_rp_excess_factor": rng.normal(0, 0.008, size) - corrected_excess_factor(0, bp_rp),
        "w1mpro": w1,
        "w1mpro_error": np.full(size, 0.02),
        "w3mpro": w1 - 0.2 + rng.normal(0, 0.03, size),
        "w3mpro_error": np.full(size, 0.03),
        "w4mpro": w1 - 0.3 + rng.normal(0, 0.05, size),
        "w4mpro_error": np.full(size, 0.05),
        "cc_flags": np.array(["0000"] * size, dtype=object),
        "ext_flag": np.zeros(size),
    }


def test_corrected_excess_factor_is_zero_on_the_isolated_star_trend() -> None:
    colours = np.array([0.2, 2.5, 4.5])
    trend = -corrected_excess_factor(0.0, colours)
    assert corrected_excess_factor(trend, colours) == pytest.approx(0.0)
    # Continuous at the polynomial boundaries within the precision of the published fits.
    assert -corrected_excess_factor(0.0, 0.4999) == pytest.approx(
        -corrected_excess_factor(0.0, 0.5), abs=0.01
    )
    assert excess_factor_scatter(18.0) > excess_factor_scatter(12.0) > 0.0059


def test_excess_factor_fits_are_used_only_in_their_validity_range() -> None:
    corrected = corrected_excess_factor(1.2, [-1.5, -1.0, 7.0, 7.5])
    assert np.isnan(corrected[[0, 3]]).all()
    assert np.isfinite(corrected[[1, 2]]).all()
    with pytest.raises(ValueError, match="G > 4"):
        excess_factor_scatter(4.0)


def test_upper_limits_are_not_taken_as_detections(rng: np.random.Generator) -> None:
    # Regression: a W4 upper limit (magnitude without error) looked like a bright detection.
    pool = make_pool(rng)
    pool["w4mpro"][3] -= 2.0
    pool["w4mpro_error"][3] = np.nan
    assert without_infrared_excess(pool)[3]


def test_detected_excess_artefacts_and_extended_sources_are_excluded(
    rng: np.random.Generator,
) -> None:
    pool = make_pool(rng)
    pool["w4mpro"][3] -= 1.0  # one magnitude brighter at 22 microns
    pool["cc_flags"][4] = "00D0"  # diffraction spike on W3
    pool["ext_flag"][5] = 1
    pool["w1mpro_error"][6] = np.nan
    keep = without_infrared_excess(pool)
    assert not keep[3:7].any()
    assert np.mean(keep) > 0.97


def test_candidate_selection_applies_volume_and_astrometric_cuts(
    rng: np.random.Generator,
) -> None:
    pool = make_pool(rng, size=4)
    pool["parallax"][:] = [10.0, 3.0, 10.0, 10.0]  # 100 pc, 333 pc
    pool["parallax_over_error"][2] = 5.0
    pool["ruwe"][3] = 2.0
    assert list(passes_candidate_selection(pool)) == [True, False, False, False]


def test_selection_respects_tolerances_and_excludes_excess(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    pool["source_id"][0] = TARGET.source_id  # the candidate itself
    pool["w4mpro"][::50] -= 1.0
    tolerance = MatchTolerance()
    selected = select_control_sample(TARGET, pool, size=1000, tolerance=tolerance)
    index = {int(source_id): i for i, source_id in enumerate(pool["source_id"])}
    rows = [index[source_id] for source_id in selected]
    assert len(selected) > 50
    assert all(row % 50 != 0 for row in rows)
    g_mag = np.asarray(pool["phot_g_mean_mag"], dtype=np.float64)[rows]
    n_obs = np.asarray(pool["phot_g_n_obs"], dtype=np.float64)[rows]
    latitude = np.asarray(pool["ecl_lat"], dtype=np.float64)[rows]
    assert np.all(np.abs(g_mag - TARGET.g_mag) <= tolerance.g_mag)
    assert np.all(np.abs(n_obs / TARGET.n_obs - 1) <= tolerance.n_obs_fraction)
    assert np.all(np.abs(latitude - TARGET.ecliptic_latitude_deg) <= 5.0)


def test_crowded_stars_are_not_matched_to_an_isolated_candidate(
    rng: np.random.Generator,
) -> None:
    pool = make_pool(rng)
    pool["phot_bp_rp_excess_factor"] += 0.1  # BP/RP contaminated by neighbours
    assert select_control_sample(TARGET, pool) == []


def test_selection_keeps_the_closest_stars(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    pool["phot_g_mean_mag"][7] = TARGET.g_mag
    pool["phot_bp_mean_mag"][7] = TARGET.bp_rp + 14.5
    pool["phot_g_n_obs"][7] = TARGET.n_obs
    pool["ecl_lat"][7] = TARGET.ecliptic_latitude_deg
    pool["phot_bp_rp_excess_factor"][7] = -corrected_excess_factor(0.0, TARGET.bp_rp)
    assert select_control_sample(TARGET, pool, size=1) == [1007]
    assert len(select_control_sample(TARGET, pool, size=5)) == 5


def test_tolerance_scaling_changes_the_sample_size(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    sizes = [
        len(select_control_sample(TARGET, pool, 1000, MatchTolerance().scaled(scale)))
        for scale in (0.5, 1.0, 2.0)
    ]
    assert sizes[0] < sizes[1] < sizes[2]
    assert MatchTolerance(n_obs_fraction=0.8).scaled(2).n_obs_fraction < 1


def test_selection_skips_missing_values(rng: np.random.Generator) -> None:
    pool = make_pool(rng, size=3)
    pool["ecl_lat"][:] = np.nan
    assert select_control_sample(TARGET, pool) == []


def test_selection_rejects_bad_inputs(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    with pytest.raises(ValueError, match="size"):
        select_control_sample(TARGET, pool, size=0)
    del pool["cc_flags"]
    with pytest.raises(ValueError, match="cc_flags"):
        select_control_sample(TARGET, pool)
    with pytest.raises(ValueError, match="positive"):
        MatchTolerance(g_mag=0)
    with pytest.raises(ValueError, match="below 1"):
        MatchTolerance(n_obs_fraction=1.0)
    with pytest.raises(ValueError, match="factor"):
        MatchTolerance().scaled(0)
    with pytest.raises(ValueError, match="lacks"):
        StarProperties(2, math.nan, 1.0, 10.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="n_obs"):
        StarProperties(2, 10.0, 1.0, 0.0, 0.0, 0.0)


def test_star_properties_reads_a_query_row(rng: np.random.Generator) -> None:
    pool = make_pool(rng)
    star = star_properties(pool, 2)
    assert star.source_id == 1002
    assert star.n_obs == pool["phot_g_n_obs"][2]
    assert star.bp_rp == pytest.approx(pool["phot_bp_mean_mag"][2] - 14.5)
    assert abs(star.corrected_excess_factor) < 0.05


def test_empirical_p_value_never_reaches_zero() -> None:
    assert empirical_p_value(5.0, [1.0, 2.0, 3.0, math.nan]) == pytest.approx(0.25)
    assert empirical_p_value(0.0, [1.0, 2.0, 3.0]) == 1.0
    assert math.isnan(empirical_p_value(math.nan, [1.0]))
    assert math.isnan(empirical_p_value(1.0, [math.nan]))


def test_p_values_use_the_swarm_like_tail_of_each_statistic() -> None:
    controls = [VariabilityScore(v, -v, v, 1.0 + v, v) for v in np.linspace(0.1, 1, 9)]
    swarm_like = VariabilityScore(2.0, -2.0, 2.0, 1.0, 0.0)
    p_values = swarm_like_p_values(swarm_like, controls)
    assert all(p == pytest.approx(0.1) for p in p_values.values())
    ordinary = VariabilityScore(0.0, 2.0, 0.0, 3.0, 2.0)
    assert all(p == 1.0 for p in swarm_like_p_values(ordinary, controls).values())


def test_control_pool_query_brackets_the_target() -> None:
    query = control_pool_query(TARGET, "gaiadr3")
    assert "g.phot_g_mean_mag BETWEEN 14.5000 AND 15.5000" in query
    assert "g.bp_rp BETWEEN 2.3000 AND 2.7000" in query
    assert "g.phot_g_n_obs BETWEEN 320.0 AND 480.0" in query
    assert "g.ecl_lat BETWEEN -35.0000 AND -25.0000" in query
    assert "g.parallax >= 3.333333" in query  # 300 pc
    assert "w.w1mpro_error IS NOT NULL" in query
    assert "w4mpro_error IS NOT NULL" not in query
    assert "g.source_id <> 1" in query
    assert query.endswith("ORDER BY g.random_index")
    with pytest.raises(ValueError, match="schema"):
        control_pool_query(TARGET, "gaiadr3; DROP")
    with pytest.raises(ValueError, match="positive"):
        control_pool_query(TARGET, "gaiadr3", top=0)


def test_within_tolerance_checks_every_quantity_without_other_cuts() -> None:
    pool = {
        "source_id": np.array([2, 3, 4, 5]),
        "phot_g_mean_mag": np.array([15.2, 15.9, 15.0, 15.0]),
        "phot_bp_mean_mag": np.array([17.0, 17.0, 17.0, float("nan")]),
        "phot_rp_mean_mag": np.array([14.5, 14.5, 14.5, 14.5]),
        "phot_g_n_obs": np.array([400.0, 400.0, 500.0, 400.0]),
        "ecl_lat": np.array([-30.0, -30.0, -30.0, -30.0]),
        "phot_bp_rp_excess_factor": np.full(4, 1.4066),
    }
    target = star_properties({**{k: v[:1] for k, v in pool.items()}, "source_id": np.array([1])}, 0)
    # Star 3 is 0.9 mag fainter, star 4 has 25 % more transits, star 5 lacks BP.
    assert within_tolerance(target, pool).tolist() == [True, False, False, False]
