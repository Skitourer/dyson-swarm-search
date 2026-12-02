"""Pre-registered decision rule: how a source is classified against its control sample (pure).

The rule and its thresholds are those of the pre-registration (docs/technical/
pre-registration.md). A grey verdict does not single out a swarm: dust made of grains larger
than about a micron also dims almost greyly (Bredall et al. 2020, MNRAS 496, 3257), so it
only rules out the small grains that redden the dips of Boyajian's star (Boyajian et al.
2018, ApJL 853, L8).
"""

import math
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Final

import numpy as np
from numpy.typing import ArrayLike

from dyson_swarm_search.control_sample import (
    SWARM_LIKENESS,
    empirical_p_value,
    swarm_like_p_values,
)
from dyson_swarm_search.variability import VariabilityScore, dip_color_slope

# Family-wise false-positive rate of the "variable" verdict for one source: five statistics
# tested at alpha / 5 each (Bonferroni correction).
DEFAULT_ALPHA: Final = 0.01

# Below this many control stars the smallest empirical p-value, 1 / (N + 1), cannot reach
# DEFAULT_ALPHA / 5 = 0.002.
MIN_CONTROL_STARS: Final = 500

# Level at which the supporting statistics of a grey-dimming verdict must be swarm-like.
SUPPORTING_P_VALUE: Final = 0.05

# BP-over-RP dimming of opaque elements, and of interstellar dust: A_BP / A_V = 1.002 and
# A_RP / A_V = 0.589 (Wang & Chen 2019, ApJ 877, 116).
GREY_COLOR_SLOPE: Final = 1.0
INTERSTELLAR_COLOR_SLOPE: Final = 1.002 / 0.589

# Percentile bootstrap of the colour slope over transits (Efron & Tibshirani 1993, An
# Introduction to the Bootstrap, Chapman & Hall); fixed seed so a verdict is reproducible.
COLOR_SLOPE_CONFIDENCE: Final = 0.95
BOOTSTRAP_RESAMPLES: Final = 1000
BOOTSTRAP_SEED: Final = 20261202


class Verdict(StrEnum):
    """Outcome of the decision rule for one source."""

    NOT_TESTED = "not_tested"
    QUIET = "quiet"
    VARIABLE = "variable"
    GREY_DIMMING = "grey_dimming"


def is_variable(p_values: Mapping[str, float], alpha: float = DEFAULT_ALPHA) -> bool:
    """Return True when a statistic is swarm-like at alpha / 5 (Bonferroni)."""
    threshold = alpha / len(SWARM_LIKENESS)
    return any(p <= threshold for p in p_values.values() if math.isfinite(p))


def color_slope_interval(
    bp_flux: ArrayLike,
    rp_flux: ArrayLike,
    resamples: int = BOOTSTRAP_RESAMPLES,
    confidence: float = COLOR_SLOPE_CONFIDENCE,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    """Return the percentile bootstrap interval of the dip colour slope, resampling transits.

    NaN bounds when too few resamples have dimming to fit.
    """
    bp = np.asarray(bp_flux, dtype=np.float64)
    rp = np.asarray(rp_flux, dtype=np.float64)
    rng = np.random.default_rng(seed)
    slopes = np.array(
        [
            dip_color_slope(bp[indices], rp[indices])
            for indices in rng.integers(0, len(bp), size=(resamples, len(bp)))
        ]
    )
    finite = slopes[np.isfinite(slopes)]
    if len(finite) < confidence * resamples:
        return float("nan"), float("nan")
    tail = 50 * (1 - confidence)
    low, high = np.percentile(finite, [tail, 100 - tail])
    return float(low), float(high)


def is_grey(slope_interval: tuple[float, float]) -> bool:
    """Return True when the interval contains a grey slope and excludes interstellar dust."""
    low, high = slope_interval
    return low <= GREY_COLOR_SLOPE <= high and high < INTERSTELLAR_COLOR_SLOPE


def classify(
    candidate: VariabilityScore,
    controls: Sequence[VariabilityScore],
    slope_interval: tuple[float, float],
    alpha: float = DEFAULT_ALPHA,
) -> Verdict:
    """Return the pre-registered verdict of a source against its control sample.

    Grey dimming needs, beyond the variable verdict, dip-dominated and frequent dips
    (p <= 0.05), no more periodicity than 95 % of the controls and a grey colour slope.
    """
    if len(controls) < MIN_CONTROL_STARS:
        return Verdict.NOT_TESTED
    p_values = swarm_like_p_values(candidate, controls)
    if not is_variable(p_values, alpha):
        return Verdict.QUIET
    more_periodic_p = empirical_p_value(
        candidate.periodicity_power, [score.periodicity_power for score in controls]
    )
    grey_dimming = (
        p_values["dimming_asymmetry"] <= SUPPORTING_P_VALUE
        and p_values["dip_fraction"] <= SUPPORTING_P_VALUE
        and more_periodic_p > SUPPORTING_P_VALUE
        and is_grey(slope_interval)
    )
    return Verdict.GREY_DIMMING if grey_dimming else Verdict.VARIABLE


def false_positive_rate(scores: Sequence[VariabilityScore], alpha: float = DEFAULT_ALPHA) -> float:
    """Return the fraction of stars found variable against all the others (negative control).

    Equivalent to calling ``is_variable(swarm_like_p_values(score, others))`` for every star,
    but sorted once per statistic instead of once per star.
    """
    if len(scores) < 2:
        raise ValueError("the negative control needs at least two stars")
    threshold = alpha / len(SWARM_LIKENESS)
    variable = np.zeros(len(scores), dtype=bool)
    for name, likeness in SWARM_LIKENESS.items():
        values = likeness(np.array([getattr(score, name) for score in scores], dtype=np.float64))
        finite = np.isfinite(values)
        ordered = np.sort(values[finite])
        # p = (k + 1) / (N + 1) over the others is the count of finite values at least as
        # large, the star included, over the number of finite values.
        at_least = len(ordered) - np.searchsorted(ordered, values[finite], side="left")
        variable[finite] |= at_least / len(ordered) <= threshold
    return float(np.mean(variable))


def false_positive_limit(star_count: int, alpha: float = DEFAULT_ALPHA) -> float:
    """Return the pass limit of the negative control: alpha plus three binomial sigmas."""
    return alpha + 3 * math.sqrt(alpha * (1 - alpha) / star_count)


# Sensitivity test of the pre-registration: the control sample is redrawn with every
# matching tolerance halved and doubled.
ROBUSTNESS_TOLERANCE_SCALES: Final = (0.5, 1.0, 2.0)


def is_robust(verdicts: Sequence[Verdict]) -> bool:
    """Return True when the verdict is the same at every tolerance scale."""
    return len(set(verdicts)) == 1
