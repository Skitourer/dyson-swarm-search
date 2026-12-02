"""Tests of the pre-registered decision rule, on fictitious scores and light curves only."""

import math

import numpy as np
import pytest

from dyson_swarm_search.control_sample import swarm_like_p_values
from dyson_swarm_search.variability import VariabilityScore
from dyson_swarm_search.verdict import (
    MIN_CONTROL_STARS,
    Verdict,
    classify,
    color_slope_interval,
    false_positive_limit,
    false_positive_rate,
    is_grey,
    is_robust,
    is_variable,
)
from tests.conftest import make_light_curve

GREY = (0.9, 1.1)


def random_scores(rng: np.random.Generator, count: int) -> list[VariabilityScore]:
    """Return scores of fictitious quiet stars."""
    return [
        VariabilityScore(
            excess_variance=float(rng.normal(0.0, 1e-5)),
            dimming_asymmetry=float(rng.normal(0.0, 0.1)),
            dip_fraction=float(rng.uniform(0.0, 0.02)),
            dip_color_slope=float(rng.normal(1.3, 0.3)),
            periodicity_power=float(rng.uniform(0.2, 0.5)),
        )
        for _ in range(count)
    ]


def test_variable_needs_one_p_value_at_alpha_over_five() -> None:
    assert is_variable({"a": 0.002, "b": 0.9})
    assert not is_variable({"a": 0.0021, "b": float("nan")})
    assert is_variable({"a": 0.009}, alpha=0.05)


def test_grey_dips_have_a_grey_slope_interval() -> None:
    curve = make_light_curve(np.random.default_rng(1), dip_depth=0.05, dip_every=4)
    interval = color_slope_interval(curve.bp_flux, curve.rp_flux)
    assert interval[0] <= 1.0 <= interval[1]
    assert is_grey(interval)
    # The bootstrap seed is fixed, so the interval is reproducible.
    assert color_slope_interval(curve.bp_flux, curve.rp_flux) == interval


def test_dust_dips_are_not_grey() -> None:
    curve = make_light_curve(
        np.random.default_rng(1), dip_depth=0.05, dip_every=4, bp_over_rp_dimming=1.7
    )
    assert not is_grey(color_slope_interval(curve.bp_flux, curve.rp_flux))


def test_without_dimming_the_interval_is_undefined() -> None:
    flux = np.ones(40)
    low, high = color_slope_interval(flux, flux)
    assert math.isnan(low)
    assert math.isnan(high)
    assert not is_grey((low, high))


def test_classification_follows_the_pre_registered_rule(rng: np.random.Generator) -> None:
    controls = random_scores(rng, MIN_CONTROL_STARS)
    swarm_like = VariabilityScore(1e-3, -0.8, 0.1, 1.0, 0.1)
    assert classify(swarm_like, controls, GREY) is Verdict.GREY_DIMMING
    assert classify(swarm_like, controls, (1.5, 2.0)) is Verdict.VARIABLE
    periodic = VariabilityScore(1e-3, -0.8, 0.1, 1.0, 0.9)
    assert classify(periodic, controls, GREY) is Verdict.VARIABLE
    symmetric = VariabilityScore(1e-3, 0.0, 0.01, 1.0, 0.3)
    assert classify(symmetric, controls, GREY) is Verdict.VARIABLE
    assert classify(controls[0], controls[1:], GREY) is Verdict.NOT_TESTED
    quiet = VariabilityScore(0.0, 0.0, 0.01, 1.3, 0.35)
    assert classify(quiet, controls, GREY) is Verdict.QUIET


def test_false_positive_rate_matches_one_test_per_star(rng: np.random.Generator) -> None:
    scores = random_scores(rng, 200)
    scores[3] = VariabilityScore(float("nan"), 0.0, 0.0, float("nan"), 0.3)
    alpha = 0.1
    expected = np.mean(
        [
            is_variable(swarm_like_p_values(score, [*scores[:i], *scores[i + 1 :]]), alpha)
            for i, score in enumerate(scores)
        ]
    )
    assert false_positive_rate(scores, alpha) == pytest.approx(expected)
    assert 0 < expected <= false_positive_limit(len(scores), alpha)
    with pytest.raises(ValueError, match="two stars"):
        false_positive_rate(scores[:1])


def test_false_positive_limit_adds_three_binomial_sigmas() -> None:
    assert false_positive_limit(1000, 0.01) == pytest.approx(0.01 + 3 * math.sqrt(0.0099 / 1000))


def test_robust_verdicts_are_identical_at_every_scale() -> None:
    assert is_robust([Verdict.QUIET] * 3)
    assert not is_robust([Verdict.QUIET, Verdict.VARIABLE, Verdict.QUIET])
