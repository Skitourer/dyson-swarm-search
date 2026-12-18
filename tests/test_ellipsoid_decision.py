import math

import numpy as np
import pytest

from dyson_swarm_search.change_point import (
    STATISTIC_NAMES,
    ChangeStatistics,
    PlaceboComparison,
    SplitTable,
    inject_step,
)
from dyson_swarm_search.ellipsoid_decision import (
    MATCHED_LEVEL,
    POPULATION_LEVEL,
    TargetOutcome,
    binomial_upper_tail,
    evaluate,
    flag_counts,
    follow_up_order,
    injection_efficiency,
    injection_grid,
    injection_is_stable,
    injection_start_day,
    null_rate_is_calibrated,
    null_rates,
    pool_null_outcomes,
    population_p_value,
    pseudo_target_outcomes,
    upper_limit_fraction,
)
from dyson_swarm_search.variability import LightCurve

CROSSING_DAY = 100.0
HALF_WIDTH_DAY = 3.0
# Enough references for a matched p-value of 1/(M + 1) to reach the 0.01 level, with a
# margin for references whose window has too few epochs on one side.
REFERENCE_COUNT = 110


def _quiet_star(rng: np.random.Generator, epochs: int = 30, noise: float = 0.002) -> LightCurve:
    """Fictitious constant star sampled irregularly over 200 days."""
    times = np.sort(rng.uniform(0.0, 200.0, epochs))
    return LightCurve(
        times_day=times,
        g_flux=1.0 + rng.normal(0.0, noise, epochs),
        g_flux_error=np.full(epochs, noise),
        bp_flux=0.6 * (1.0 + rng.normal(0.0, noise, epochs)),
        rp_flux=0.9 * (1.0 + rng.normal(0.0, noise, epochs)),
    )


def _outcome(placebo_largest: bool, matched_p: float) -> TargetOutcome:
    return TargetOutcome(
        placebo_p_values=dict.fromkeys(STATISTIC_NAMES, 0.05),
        largest_in_own_light_curve=dict.fromkeys(STATISTIC_NAMES, placebo_largest),
        matched_p_values=dict.fromkeys(STATISTIC_NAMES, matched_p),
    )


def test_population_level_is_bonferroni_over_five_statistics() -> None:
    assert len(STATISTIC_NAMES) == 5
    assert pytest.approx(0.002) == POPULATION_LEVEL


def test_flag_needs_largest_change_and_rare_matched_change() -> None:
    assert _outcome(True, MATCHED_LEVEL).is_flagged()
    assert not _outcome(True, 0.02).is_flagged()
    assert not _outcome(False, 0.001).is_flagged()


def test_flag_is_per_statistic() -> None:
    outcome = TargetOutcome(
        placebo_p_values=dict.fromkeys(STATISTIC_NAMES, 0.05),
        largest_in_own_light_curve={name: name == "color" for name in STATISTIC_NAMES},
        matched_p_values=dict.fromkeys(STATISTIC_NAMES, 0.005),
    )
    assert outcome.flags() == {name: name == "color" for name in STATISTIC_NAMES}
    assert flag_counts([outcome, outcome])["color"] == 2
    assert flag_counts([outcome])["mean_flux"] == 0


def test_placebo_comparison_largest_ignores_undefined_windows() -> None:
    nan = float("nan")
    target = ChangeStatistics(0.5, nan, 0.1, 0.1, 0.1)
    placebos = (
        ChangeStatistics(0.4, 0.3, nan, 0.2, 0.1),
        ChangeStatistics(nan, 0.1, nan, 0.0, 0.0),
    )
    largest = PlaceboComparison(target, placebos).is_largest()
    assert largest == {
        "mean_flux": True,  # 0.5 above the only finite placebo, 0.4
        "scatter": False,  # undefined target
        "dip_fraction": False,  # no finite placebo
        "color": False,  # a placebo changes more
        "periodicity_power": False,  # a tie is not the largest
    }


def test_binomial_upper_tail_matches_direct_sum() -> None:
    trials, probability = 12, 0.3
    for successes in range(trials + 1):
        direct = sum(
            math.comb(trials, count) * probability**count * (1 - probability) ** (trials - count)
            for count in range(successes, trials + 1)
        )
        assert binomial_upper_tail(successes, trials, probability) == pytest.approx(direct)


def test_binomial_upper_tail_edges() -> None:
    assert binomial_upper_tail(0, 10, 0.0) == 1.0
    assert binomial_upper_tail(1, 10, 0.0) == 0.0
    assert binomial_upper_tail(10, 10, 1.0) == 1.0
    # Large samples do not overflow.
    assert 0.0 < binomial_upper_tail(30, 5000, 0.002) < 1e-3
    with pytest.raises(ValueError, match="0 <= successes"):
        binomial_upper_tail(11, 10, 0.5)
    with pytest.raises(ValueError, match="0 <= successes"):
        binomial_upper_tail(1, 10, 1.5)


def test_population_p_value_flags_an_excess() -> None:
    assert population_p_value(1, 200, 0.005) > POPULATION_LEVEL
    assert population_p_value(8, 200, 0.005) < POPULATION_LEVEL


def test_null_rate_calibration_allows_three_sigma() -> None:
    # 100 pseudo-targets with 99 placebo windows each: expected 0.01 / 100 = 1e-4,
    # standard deviation sqrt(1e-4 / 100) = 1e-3, limit 3.1e-3.
    counts = [99] * 100
    assert null_rate_is_calibrated(0.003, counts)
    assert not null_rate_is_calibrated(0.004, counts)
    with pytest.raises(ValueError, match="pseudo-target"):
        null_rate_is_calibrated(0.0, [])
    with pytest.raises(ValueError, match="pseudo-target"):
        null_rate_is_calibrated(0.0, [0])


def test_follow_up_order_lists_flagged_targets_by_matched_p_value() -> None:
    outcomes = {
        3: _outcome(True, 0.008),
        1: _outcome(True, 0.004),
        2: _outcome(False, 0.001),
        5: _outcome(True, 0.004),
    }
    assert follow_up_order(outcomes) == [1, 5, 3]


def test_injection_grid_has_every_pre_registered_signal() -> None:
    labels = [signal.label for signal in injection_grid()]
    # Five amplitudes, two signs: 10 steps and 3 durations x 10 pulses.
    assert len(labels) == 40
    assert len(set(labels)) == 40
    assert "step -0.5%" in labels
    assert "pulse 100 d +10.0%" in labels


def test_injection_is_stable_within_tolerance() -> None:
    assert injection_is_stable({"a": 0.5, "b": 0.9}, {"a": 0.54, "b": 0.86})
    assert not injection_is_stable({"a": 0.5}, {"a": 0.56})
    with pytest.raises(ValueError, match="same points"):
        injection_is_stable({"a": 0.5}, {"b": 0.5})


def test_upper_limit_fraction() -> None:
    assert upper_limit_fraction(0.5, 100) == pytest.approx(0.06)
    assert upper_limit_fraction(0.0, 100) == math.inf
    with pytest.raises(ValueError, match="efficiency"):
        upper_limit_fraction(1.2, 100)
    with pytest.raises(ValueError, match="efficiency"):
        upper_limit_fraction(0.5, 0)


@pytest.fixture(scope="module")
def references() -> list[LightCurve]:
    rng = np.random.default_rng(20261218)
    return [_quiet_star(rng) for _ in range(REFERENCE_COUNT)]


def test_a_step_at_the_crossing_date_is_flagged(references: list[LightCurve]) -> None:
    rng = np.random.default_rng(7)
    stepped = inject_step(_quiet_star(rng), CROSSING_DAY, -0.05)
    outcome = evaluate(stepped, references, CROSSING_DAY, HALF_WIDTH_DAY)
    assert outcome.flags()["mean_flux"]
    assert outcome.matched_p_values["mean_flux"] <= MATCHED_LEVEL


def test_a_quiet_star_is_not_flagged_for_its_mean(references: list[LightCurve]) -> None:
    rng = np.random.default_rng(8)
    outcome = evaluate(_quiet_star(rng), references, CROSSING_DAY, HALF_WIDTH_DAY)
    assert not outcome.flags()["mean_flux"]


def test_pseudo_targets_use_the_other_matched_stars(references: list[LightCurve]) -> None:
    outcomes = pseudo_target_outcomes(references[:4], CROSSING_DAY, HALF_WIDTH_DAY)
    assert len(outcomes) == 4
    # Three references: the smallest matched p-value is 1/4, never at the 0.01 level.
    assert all(min(outcome.matched_p_values.values()) >= 0.25 for outcome in outcomes)
    assert not any(outcome.is_flagged() for outcome in outcomes)


def test_injection_efficiency_recovers_a_large_step(references: list[LightCurve]) -> None:
    rng = np.random.default_rng(9)
    targets = [_quiet_star(rng) for _ in range(3)]
    big_step = next(signal for signal in injection_grid() if signal.label == "step -10.0%")
    efficiency = injection_efficiency(
        targets, [references] * 3, [CROSSING_DAY] * 3, [HALF_WIDTH_DAY] * 3, big_step, rng
    )
    assert efficiency == 1.0
    with pytest.raises(ValueError, match="one reference set"):
        injection_efficiency(targets, [references], [CROSSING_DAY], [HALF_WIDTH_DAY], big_step, rng)


def test_injection_start_day_stays_in_the_window() -> None:
    rng = np.random.default_rng(11)
    starts = np.array([injection_start_day(CROSSING_DAY, 4.0, rng) for _ in range(2000)])
    assert np.all(np.abs(starts - CROSSING_DAY) <= 4.0)
    # Sigma is half the half-width: about 95 % of a normal law lies within 2 sigma, so the
    # truncated draw keeps a spread close to sigma = 2 days.
    assert np.std(starts) == pytest.approx(1.76, abs=0.15)
    assert injection_start_day(CROSSING_DAY, 0.0, rng) == CROSSING_DAY
    with pytest.raises(ValueError, match="non-negative"):
        injection_start_day(CROSSING_DAY, -1.0, rng)


def test_injection_start_day_depends_on_the_seed() -> None:
    first = injection_start_day(CROSSING_DAY, 4.0, np.random.default_rng(1))
    again = injection_start_day(CROSSING_DAY, 4.0, np.random.default_rng(1))
    other = injection_start_day(CROSSING_DAY, 4.0, np.random.default_rng(2))
    assert first == again
    assert first != other


def test_pool_null_outcomes_use_each_star_window_and_the_rest_of_the_pool(
    references: list[LightCurve],
) -> None:
    tables = {star: SplitTable.of(curve) for star, curve in enumerate(references[:6])}
    windows = {star: (CROSSING_DAY if star < 3 else 150.0, HALF_WIDTH_DAY) for star in tables}
    outcomes = pool_null_outcomes(tables, windows)
    assert sorted(outcomes) == list(range(6))
    # Five other pool stars: the smallest matched p-value is 1/6.
    finite_p_values = [
        value
        for outcome in outcomes.values()
        for value in outcome.matched_p_values.values()
        if np.isfinite(value)
    ]
    assert finite_p_values
    assert min(finite_p_values) >= 1 / 6
    assert all(outcome.placebo_window_count > 0 for outcome in outcomes.values())
    assert null_rates(list(outcomes.values())) == dict.fromkeys(STATISTIC_NAMES, 0.0)
    with pytest.raises(ValueError, match="no light curve"):
        pool_null_outcomes(
            {0: SplitTable.of(references[0])}, {0: (CROSSING_DAY, 1.0), 9: (CROSSING_DAY, 1.0)}
        )
    with pytest.raises(ValueError, match="pseudo-target"):
        null_rates([])
