"""Decision rule of the SETI ellipsoid pre-registration, version 1 (pure).

Turns the change statistics of ``change_point`` into the pre-registered outcome: which
targets are flagged, the null flag rate measured on matched stars used as pseudo-targets,
the binomial population test, the injection efficiency and the upper limits. Every number
below is quoted from docs/technical/seti-ellipsoid-pre-registration.md (version 1, frozen
on 18 December 2026, Zenodo 10.5281/zenodo.25373846); changing one needs a new dated
version of that document.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np

from dyson_swarm_search.change_point import (
    STATISTIC_NAMES,
    SplitTable,
    inject_pulse,
    inject_step,
    matched_star_p_values,
    placebo_comparison,
    placebo_comparison_from_table,
    reference_p_values,
)
from dyson_swarm_search.variability import LightCurve

# Pre-registration v1, decision rule: matched-star p-value at most 0.01 to flag a target.
MATCHED_LEVEL: Final = 0.01
# Pre-registration v1, population test: 0.01 Bonferroni-corrected over the five statistics.
POPULATION_LEVEL: Final = 0.01 / len(STATISTIC_NAMES)
# Pre-registration v1, matched stars: up to 200 per target.
MAXIMUM_MATCHED_STARS: Final = 200
# One-sided 95 % Poisson upper limit for zero observed events (Gehrels 1986, ApJ 303, 336,
# Table 1: 2.996), rounded to 3.0 as in the pre-registration.
ZERO_EVENT_UPPER_LIMIT_95: Final = 3.0
# Pre-registration v1, pass criteria: efficiencies from two seeds differ by at most 0.05.
INJECTION_SEED_TOLERANCE: Final = 0.05
# Pre-registration v1, pass criteria: null flag rate within three binomial standard
# deviations of its expected level.
NULL_RATE_SIGMAS: Final = 3.0
# Pre-registration v1, injection: grey steps and pulses of these relative amplitudes, both
# signs, and pulses of these durations, all starting at the crossing date.
INJECTED_AMPLITUDES: Final = (0.005, 0.01, 0.02, 0.05, 0.10)
PULSE_DURATIONS_DAY: Final = (1.0, 10.0, 100.0)


@dataclass(frozen=True, slots=True)
class TargetOutcome:
    """Placebo and matched-star comparison of one star at one crossing window."""

    placebo_p_values: dict[str, float]
    largest_in_own_light_curve: dict[str, bool]
    matched_p_values: dict[str, float]
    placebo_window_count: int = 0

    def flags(self) -> dict[str, bool]:
        """Per statistic: largest change of its own light curve and matched p <= 0.01."""
        return {
            name: self.largest_in_own_light_curve[name]
            and bool(self.matched_p_values[name] <= MATCHED_LEVEL)
            for name in STATISTIC_NAMES
        }

    def is_flagged(self) -> bool:
        """Whether the star is flagged for at least one statistic."""
        return any(self.flags().values())


def evaluate(
    light_curve: LightCurve,
    references: Sequence[LightCurve],
    crossing_day: float,
    half_width_day: float,
) -> TargetOutcome:
    """Compare one star with its own placebo windows and with reference stars.

    A target uses its matched stars as references; a pseudo-target (a matched star) uses
    the other matched stars of the same target, at the target's crossing window.
    """
    comparison = placebo_comparison(light_curve, crossing_day, half_width_day)
    return TargetOutcome(
        placebo_p_values=comparison.p_values(),
        largest_in_own_light_curve=comparison.is_largest(),
        matched_p_values=matched_star_p_values(
            light_curve, references, crossing_day, half_width_day
        ),
        placebo_window_count=len(comparison.placebos),
    )


def pool_null_outcomes(
    tables: Mapping[int, SplitTable], windows: Mapping[int, tuple[float, float]]
) -> dict[int, TargetOutcome]:
    """Each pool star as a pseudo-target, at the crossing window of the target it was drawn for.

    Pre-registration v2, null rate: its own placebo windows and every other pool star as
    references. ``tables`` holds the statistics of every split of every pool star, computed
    once; ``windows`` maps each pool star to (crossing day, half width) of its target.
    """
    missing = set(windows) - set(tables)
    if missing:
        raise ValueError(f"{len(missing)} pool stars have no light curve")
    outcomes: dict[int, TargetOutcome] = {}
    for window in sorted(set(windows.values())):
        crossing_day, half_width_day = window
        statistics = {
            source_id: table.window(crossing_day, half_width_day)
            for source_id, table in tables.items()
        }
        members = sorted(star for star, star_window in windows.items() if star_window == window)
        for source_id in members:
            comparison = placebo_comparison_from_table(
                tables[source_id], crossing_day, half_width_day
            )
            others = [value for other, value in statistics.items() if other != source_id]
            outcomes[source_id] = TargetOutcome(
                placebo_p_values=comparison.p_values(),
                largest_in_own_light_curve=comparison.is_largest(),
                matched_p_values=reference_p_values(comparison.target, others),
                placebo_window_count=len(comparison.placebos),
            )
    return outcomes


def null_rates(outcomes: Sequence[TargetOutcome]) -> dict[str, float]:
    """Per statistic, the fraction of pseudo-targets flagged."""
    if not outcomes:
        raise ValueError("need at least one pseudo-target")
    return {name: count / len(outcomes) for name, count in flag_counts(outcomes).items()}


def pseudo_target_outcomes(
    matched: Sequence[LightCurve], crossing_day: float, half_width_day: float
) -> list[TargetOutcome]:
    """Each matched star evaluated as a target, the other matched stars as references."""
    return [
        evaluate(star, [*matched[:index], *matched[index + 1 :]], crossing_day, half_width_day)
        for index, star in enumerate(matched)
    ]


def flag_counts(outcomes: Sequence[TargetOutcome]) -> dict[str, int]:
    """Per statistic, the number of flagged stars."""
    return {name: sum(outcome.flags()[name] for outcome in outcomes) for name in STATISTIC_NAMES}


def binomial_upper_tail(successes: int, trials: int, probability: float) -> float:
    """Probability of at least ``successes`` in ``trials`` draws at ``probability``."""
    if not 0 <= successes <= trials or not 0.0 <= probability <= 1.0:
        raise ValueError("need 0 <= successes <= trials and 0 <= probability <= 1")
    if successes == 0:
        return 1.0
    if probability in (0.0, 1.0):
        return float(probability == 1.0)
    log_p, log_q = math.log(probability), math.log1p(-probability)
    terms = [
        math.lgamma(trials + 1)
        - math.lgamma(count + 1)
        - math.lgamma(trials - count + 1)
        + count * log_p
        + (trials - count) * log_q
        for count in range(successes, trials + 1)
    ]
    largest = max(terms)
    return min(1.0, math.exp(largest) * math.fsum(math.exp(term - largest) for term in terms))


def population_p_value(flagged: int, targets: int, null_rate: float) -> float:
    """One-sided binomial p-value of ``flagged`` targets out of ``targets`` at the null rate."""
    return binomial_upper_tail(flagged, targets, null_rate)


def null_rate_is_calibrated(flag_rate: float, placebo_window_counts: Sequence[int]) -> bool:
    """Whether the pseudo-target flag rate is not above its expected level.

    Expected level: 0.01 times the mean of 1/(N + 1) over the pseudo-targets' placebo window
    counts N, plus three binomial standard deviations (pre-registration v1, pass criteria).
    """
    counts = np.asarray(placebo_window_counts, dtype=np.float64)
    if len(counts) == 0 or np.any(counts < 1):
        raise ValueError("need at least one pseudo-target with placebo windows")
    expected = MATCHED_LEVEL * float(np.mean(1.0 / (counts + 1.0)))
    deviation = math.sqrt(expected * (1.0 - expected) / len(counts))
    return flag_rate <= expected + NULL_RATE_SIGMAS * deviation


def follow_up_order(outcomes: Mapping[int, TargetOutcome]) -> list[int]:
    """Return the flagged source ids, smallest matched-star p-value among their flags first."""

    def best_p(outcome: TargetOutcome) -> float:
        return min(
            outcome.matched_p_values[name] for name, flagged in outcome.flags().items() if flagged
        )

    flagged = [source_id for source_id, outcome in outcomes.items() if outcome.is_flagged()]
    return sorted(flagged, key=lambda source_id: (best_p(outcomes[source_id]), source_id))


@dataclass(frozen=True, slots=True)
class InjectedSignal:
    """One grey signal of the pre-registered injection grid."""

    label: str
    inject: Callable[[LightCurve, float], LightCurve]


def injection_grid() -> list[InjectedSignal]:
    """Return the steps and pulses of every amplitude and sign, starting at the crossing date."""

    def step(change: float) -> Callable[[LightCurve, float], LightCurve]:
        return lambda curve, start: inject_step(curve, start, change)

    def pulse(duration: float, change: float) -> Callable[[LightCurve, float], LightCurve]:
        return lambda curve, start: inject_pulse(curve, start, duration, change)

    changes = [sign * amplitude for amplitude in INJECTED_AMPLITUDES for sign in (-1.0, 1.0)]
    signals = [InjectedSignal(f"step {change:+.1%}", step(change)) for change in changes]
    signals += [
        InjectedSignal(f"pulse {duration:g} d {change:+.1%}", pulse(duration, change))
        for duration in PULSE_DURATIONS_DAY
        for change in changes
    ]
    return signals


def injection_start_day(
    crossing_day: float, half_width_day: float, rng: np.random.Generator
) -> float:
    """Draw the true signal date within the crossing window.

    The crossing window is the crossing date +/- 2 sigma (pre-registration v1), so the
    true date is drawn from a normal law of sigma = half_width / 2 truncated to the
    window. Without this draw the injection would be deterministic and the pre-registered
    two-seed stability check would test nothing (implementation choice approved by the
    author on 18 December 2026, recorded in the plan).
    """
    if half_width_day < 0:
        raise ValueError("half_width_day must be non-negative")
    if half_width_day == 0:
        return crossing_day
    while True:
        offset = float(rng.normal(0.0, half_width_day / 2))
        if abs(offset) <= half_width_day:
            return crossing_day + offset


def injection_efficiency(
    light_curves: Sequence[LightCurve],
    references: Sequence[Sequence[LightCurve]],
    crossing_days: Sequence[float],
    half_widths_day: Sequence[float],
    signal: InjectedSignal,
    rng: np.random.Generator,
) -> float:
    """Fraction of injected light curves flagged by the decision rule, any statistic.

    Each light curve gets the signal at a date drawn in its own crossing window and is
    compared with its own references, exactly as the real analysis compares it. A light
    curve counts as recovered when it is flagged for at least one statistic (implementation
    choice approved by the author on 18 December 2026, recorded in the plan).
    """
    if not light_curves or not (
        len(light_curves) == len(references) == len(crossing_days) == len(half_widths_day)
    ):
        raise ValueError("need one reference set, crossing date and width per light curve")
    flagged = [
        evaluate(
            signal.inject(curve, injection_start_day(crossing, half_width, rng)),
            refs,
            crossing,
            half_width,
        ).is_flagged()
        for curve, refs, crossing, half_width in zip(
            light_curves, references, crossing_days, half_widths_day, strict=True
        )
    ]
    return float(np.mean(flagged))


def injection_is_stable(first: Mapping[str, float], second: Mapping[str, float]) -> bool:
    """Whether two seeds give efficiencies within 0.05 at every grid point."""
    if first.keys() != second.keys():
        raise ValueError("the two efficiency grids must have the same points")
    return all(abs(first[key] - second[key]) <= INJECTION_SEED_TOLERANCE for key in first)


def upper_limit_fraction(efficiency: float, targets: int) -> float:
    """95 % upper limit 3.0 / (efficiency K) on the fraction of signalling targets.

    Infinite when nothing is recovered: the data then constrain nothing.
    """
    if not 0.0 <= efficiency <= 1.0 or targets <= 0:
        raise ValueError("need 0 <= efficiency <= 1 and a positive number of targets")
    if efficiency == 0.0:
        return math.inf
    return ZERO_EVENT_UPPER_LIMIT_95 / (efficiency * targets)
