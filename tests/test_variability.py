import math

import numpy as np
import pytest

from dyson_swarm_search.variability import (
    LightCurve,
    dimming_asymmetry,
    dip_color_slope,
    dip_fraction,
    normalized_excess_variance,
    robust_scatter,
    score_light_curve,
)
from tests.conftest import make_light_curve


def test_robust_scatter_estimates_gaussian_sigma(rng: np.random.Generator) -> None:
    assert robust_scatter(rng.normal(0.0, 2.0, 100_000)) == pytest.approx(2.0, rel=0.02)


def test_quiet_star_scores_as_noise(rng: np.random.Generator) -> None:
    score = score_light_curve(make_light_curve(rng))
    assert abs(score.excess_variance) < 1e-5
    assert abs(score.dimming_asymmetry) < 0.2
    assert score.dip_fraction < 0.02


def test_occultations_make_dimming_asymmetric(rng: np.random.Generator) -> None:
    score = score_light_curve(make_light_curve(rng, dip_depth=0.05, dip_every=3))
    assert score.dimming_asymmetry < -0.1
    assert score.dip_fraction == pytest.approx(1 / 3, abs=0.02)
    assert score.excess_variance > 1e-4


def test_grey_dips_have_unit_color_slope(rng: np.random.Generator) -> None:
    light_curve = make_light_curve(rng, dip_depth=0.1, dip_every=5)
    assert dip_color_slope(light_curve.bp_flux, light_curve.rp_flux) == pytest.approx(1.0, abs=0.1)


def test_dusty_dips_are_redder(rng: np.random.Generator) -> None:
    light_curve = make_light_curve(rng, dip_depth=0.1, dip_every=5, bp_over_rp_dimming=1.7)
    assert dip_color_slope(light_curve.bp_flux, light_curve.rp_flux) == pytest.approx(1.7, abs=0.15)


def test_periodic_star_has_high_periodicity_power(rng: np.random.Generator) -> None:
    periodic = score_light_curve(make_light_curve(rng, sinusoid_amplitude=0.05))
    quiet = score_light_curve(make_light_curve(rng))
    assert periodic.periodicity_power > 0.8
    assert quiet.periodicity_power < periodic.periodicity_power


def test_constant_flux_edge_cases() -> None:
    flat = np.ones(20)
    assert dimming_asymmetry(flat) == 0.0
    assert dip_fraction(flat) == 0.0
    assert math.isnan(dip_color_slope(flat, flat))
    assert normalized_excess_variance(flat, np.zeros(20)) == 0.0


def test_light_curve_rejects_mismatched_arrays() -> None:
    with pytest.raises(ValueError, match="same length"):
        LightCurve(np.zeros(20), np.ones(20), np.ones(20), np.ones(19), np.ones(20))


def test_light_curve_rejects_too_few_epochs() -> None:
    with pytest.raises(ValueError, match="at least"):
        LightCurve(np.zeros(5), np.ones(5), np.ones(5), np.ones(5), np.ones(5))


def test_color_slope_ignores_fully_hidden_epochs(rng: np.random.Generator) -> None:
    light_curve = make_light_curve(rng, dip_depth=0.2, dip_every=5)
    bp_flux = light_curve.bp_flux.copy()
    rp_flux = light_curve.rp_flux.copy()
    bp_flux[1] = rp_flux[1] = 0.0  # star fully hidden at one epoch
    assert dip_color_slope(bp_flux, rp_flux) == pytest.approx(1.0, abs=0.05)
