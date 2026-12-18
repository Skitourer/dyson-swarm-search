import numpy as np
import pytest

from dyson_swarm_search.change_point import (
    MINIMUM_EPOCHS_PER_SIDE,
    STATISTIC_NAMES,
    candidate_splits,
    has_usable_split,
    inject_profile,
    inject_pulse,
    inject_step,
    inject_template,
    matched_star_p_values,
    placebo_centers,
    placebo_p_values,
    recovery_fraction,
    split_statistics,
    window_statistics,
)
from dyson_swarm_search.variability import LightCurve

CROSSING_DAY = 100.0
HALF_WIDTH_DAY = 5.0


def _quiet_star(rng: np.random.Generator, epochs: int = 40, noise: float = 0.002) -> LightCurve:
    """Fictitious constant star sampled irregularly over 200 days.

    A short baseline keeps the periodograms fast.
    """
    times = np.sort(rng.uniform(0.0, 200.0, epochs))
    g_flux = 1.0 + rng.normal(0.0, noise, epochs)
    return LightCurve(
        times_day=times,
        g_flux=g_flux,
        g_flux_error=np.full(epochs, noise),
        bp_flux=0.6 * (1.0 + rng.normal(0.0, noise, epochs)),
        rp_flux=0.9 * (1.0 + rng.normal(0.0, noise, epochs)),
    )


def test_candidate_splits_leave_enough_epochs_on_each_side() -> None:
    times = np.arange(30.0)
    splits = candidate_splits(times)
    assert len(splits) == 30 - 2 * MINIMUM_EPOCHS_PER_SIDE + 1
    for split in splits:
        after = int(np.sum(times >= split))
        assert min(after, 30 - after) >= MINIMUM_EPOCHS_PER_SIDE


def test_split_statistics_measure_a_step(rng: np.random.Generator) -> None:
    stepped = inject_step(_quiet_star(rng), CROSSING_DAY, 0.05)
    change = split_statistics(stepped, CROSSING_DAY)
    assert change.mean_flux == pytest.approx(0.05, abs=0.005)
    # A grey step leaves the colour unchanged.
    assert change.color < 0.005


def test_split_statistics_measure_a_colour_change(rng: np.random.Generator) -> None:
    star = _quiet_star(rng)
    redder = LightCurve(
        times_day=star.times_day,
        g_flux=star.g_flux,
        g_flux_error=star.g_flux_error,
        bp_flux=np.where(star.times_day >= CROSSING_DAY, 0.9, 1.0) * star.bp_flux,
        rp_flux=star.rp_flux,
    )
    # -2.5 log10(0.9) = 0.114 mag redder after the split.
    assert split_statistics(redder, CROSSING_DAY).color == pytest.approx(0.114, abs=0.005)


def test_split_statistics_need_epochs_on_both_sides(rng: np.random.Generator) -> None:
    with pytest.raises(ValueError, match="each side"):
        split_statistics(_quiet_star(rng), 1.0)


def test_window_statistics_take_the_largest_change(rng: np.random.Generator) -> None:
    stepped = inject_step(_quiet_star(rng), CROSSING_DAY, 0.05)
    narrow = window_statistics(stepped, CROSSING_DAY + 20.0, 0.0)
    wide = window_statistics(stepped, CROSSING_DAY + 20.0, 25.0)
    assert wide.mean_flux >= narrow.mean_flux
    assert wide.mean_flux == pytest.approx(0.05, abs=0.005)


def test_window_statistics_without_valid_split_are_nan(rng: np.random.Generator) -> None:
    change = window_statistics(_quiet_star(rng), -100.0, 1.0)
    assert all(np.isnan(getattr(change, name)) for name in STATISTIC_NAMES)
    with pytest.raises(ValueError, match="non-negative"):
        window_statistics(_quiet_star(rng), CROSSING_DAY, -1.0)


def test_placebo_centers_never_overlap_the_crossing_window(rng: np.random.Generator) -> None:
    star = _quiet_star(rng)
    centers = placebo_centers(star.times_day, CROSSING_DAY, HALF_WIDTH_DAY)
    assert len(centers) > 10
    target = {
        int(np.sum(star.times_day >= split))
        for split in (CROSSING_DAY - HALF_WIDTH_DAY, CROSSING_DAY + HALF_WIDTH_DAY)
    }
    for center in centers:
        for edge in (center - HALF_WIDTH_DAY, center + HALF_WIDTH_DAY):
            after = int(np.sum(star.times_day >= edge))
            assert not min(target) <= after <= max(target)


def test_placebo_p_value_flags_a_step_at_the_crossing_date(rng: np.random.Generator) -> None:
    star = _quiet_star(rng)
    quiet = placebo_p_values(star, CROSSING_DAY, HALF_WIDTH_DAY)
    stepped = placebo_p_values(inject_step(star, CROSSING_DAY, 0.02), CROSSING_DAY, HALF_WIDTH_DAY)
    centers = placebo_centers(star.times_day, CROSSING_DAY, HALF_WIDTH_DAY)
    assert stepped["mean_flux"] == pytest.approx(1 / (len(centers) + 1))
    assert quiet["mean_flux"] > 0.05
    assert set(stepped) == set(STATISTIC_NAMES)


def test_matched_stars_absorb_a_calendar_systematic(rng: np.random.Generator) -> None:
    def calendar_step(curve: LightCurve) -> LightCurve:
        return inject_step(curve, CROSSING_DAY, -0.03)

    target = _quiet_star(rng)
    matched = [_quiet_star(rng) for _ in range(19)]
    shared = matched_star_p_values(
        calendar_step(target), [calendar_step(curve) for curve in matched], CROSSING_DAY, 0.0
    )
    own = matched_star_p_values(calendar_step(target), matched, CROSSING_DAY, 0.0)
    assert shared["mean_flux"] > 0.05
    assert own["mean_flux"] == pytest.approx(1 / 20)


def test_injected_pulse_and_template_are_grey_and_local(rng: np.random.Generator) -> None:
    star = _quiet_star(rng)
    pulse = inject_pulse(star, 50.0, 50.0, 0.1)
    inside = (star.times_day >= 50.0) & (star.times_day < 100.0)
    assert np.allclose(pulse.g_flux[inside], 1.1 * star.g_flux[inside])
    assert np.allclose(pulse.bp_flux[~inside], star.bp_flux[~inside])
    assert np.allclose(pulse.rp_flux / star.rp_flux, pulse.bp_flux / star.bp_flux)
    template = inject_template(star, 100.0, [0.0, 10.0, 20.0], [0.0, 1.0, 0.0], 0.2)
    ratio = template.g_flux / star.g_flux
    assert ratio.max() <= 1.2 + 1e-12
    assert np.allclose(ratio[(star.times_day < 100.0) | (star.times_day > 120.0)], 1.0)


@pytest.mark.parametrize(
    ("days", "values"),
    [([0.0], [1.0]), ([0.0, 0.0], [1.0, 1.0]), ([0.0, 1.0], [1.0])],
)
def test_template_must_be_increasing_and_consistent(
    rng: np.random.Generator, days: list[float], values: list[float]
) -> None:
    with pytest.raises(ValueError, match="template"):
        inject_template(_quiet_star(rng), 0.0, days, values, 1.0)


def test_injection_rejects_negative_flux_and_empty_pulse(rng: np.random.Generator) -> None:
    star = _quiet_star(rng)
    with pytest.raises(ValueError, match="negative"):
        inject_profile(star, lambda times: np.full(len(times), -2.0))
    with pytest.raises(ValueError, match="duration"):
        inject_pulse(star, 0.0, 0.0, 0.1)


def test_recovery_fraction_of_strong_and_null_steps(rng: np.random.Generator) -> None:
    stars = [_quiet_star(rng) for _ in range(4)]

    def strong(curve: LightCurve) -> LightCurve:
        return inject_step(curve, CROSSING_DAY, 0.03)

    def null(curve: LightCurve) -> LightCurve:
        return inject_step(curve, CROSSING_DAY, 0.0)

    alpha = 0.05
    assert recovery_fraction(stars, strong, CROSSING_DAY, 0.0, "mean_flux", alpha) == 1.0
    assert recovery_fraction(stars, null, CROSSING_DAY, 0.0, "mean_flux", alpha) < 0.5
    with pytest.raises(ValueError, match="unknown statistic"):
        recovery_fraction(stars, null, CROSSING_DAY, 0.0, "flux", alpha)
    with pytest.raises(ValueError, match="alpha"):
        recovery_fraction(stars, null, CROSSING_DAY, 0.0, "mean_flux", 1.5)


def test_has_usable_split_needs_enough_epochs_on_each_side() -> None:
    times = np.arange(30.0)
    star = LightCurve(times, np.ones(30), np.full(30, 0.01), np.ones(30), np.ones(30))
    assert has_usable_split(star, 15.0, 1.0)
    # Near an edge, every split in the window leaves fewer than 10 epochs on one side.
    assert not has_usable_split(star, 3.0, 2.0)
    with pytest.raises(ValueError, match="non-negative"):
        has_usable_split(star, 15.0, -1.0)
