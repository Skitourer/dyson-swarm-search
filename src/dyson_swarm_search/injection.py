"""Injection of simulated swarm occultations into light curves, and detection efficiency (pure).

Research plan, step 3. The swarm model is a design choice of this project, kept minimal:

- opaque elements, each hiding a fraction ``element_area_ratio`` of the stellar disc
  (element projected area over disc area; capped at the whole disc), so the dimming is grey
  in G, BP and RP;
- elements cross the line of sight independently, each staying ``crossing_time_day`` in
  front of the disc; the number in front at any time is then Poisson distributed with mean
  ``covering_fraction / element_area_ratio`` (an M/G/infinity process), so that the mean
  hidden fraction matches the covering fraction for small elements;
- limb darkening is neglected.

Small elements give a steady dimming with little scatter; large, rare elements give deep,
rare dips. Detection follows the control-sample rule: a star is detected when one of its
statistics is more swarm-like than all but a fraction ``alpha`` of uninjected stars.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import NDArray

from dyson_swarm_search.control_sample import SWARM_LIKENESS, swarm_like_p_values
from dyson_swarm_search.variability import LightCurve, VariabilityScore, score_light_curve
from dyson_swarm_search.verdict import DEFAULT_ALPHA, is_variable

FloatArray = NDArray[np.float64]

# IAU 2015 Resolution B3 nominal solar values and IAU 2012 Resolution B2 astronomical unit.
SOLAR_MASS_PARAMETER_M3_S2: Final = 1.3271244e20
SOLAR_RADIUS_M: Final = 6.957e8
ASTRONOMICAL_UNIT_M: Final = 149_597_870_700.0
SECONDS_PER_DAY: Final = 86_400.0

# Pass criteria of the injection test and exclusion level of the upper limits, fixed by the
# pre-registration (docs/technical/pre-registration.md).
EFFICIENCY_TOLERANCE: Final = 0.05
EXCLUSION_EFFICIENCY: Final = 0.95

Scorer = Callable[[LightCurve], VariabilityScore]
EfficiencyGrid = Sequence[Sequence[float]]
# Same signature as the built-in map, so a process pool's map can score in parallel.
Mapper = Callable[[Scorer, Iterable[LightCurve]], Iterable[VariabilityScore]]


@dataclass(frozen=True, slots=True)
class Swarm:
    """Parameters of a simulated swarm as seen along the line of sight."""

    covering_fraction: float
    element_area_ratio: float
    crossing_time_day: float

    def __post_init__(self) -> None:
        """Reject unphysical parameters."""
        if not 0 <= self.covering_fraction < 1:
            raise ValueError("covering_fraction must be in [0, 1)")
        if self.element_area_ratio <= 0 or self.crossing_time_day <= 0:
            raise ValueError("element_area_ratio and crossing_time_day must be positive")

    @property
    def mean_elements_in_front(self) -> float:
        """Return the Poisson mean of elements in front of the disc."""
        return self.covering_fraction / min(self.element_area_ratio, 1.0)


def crossing_time_day(
    star_radius_rsun: float, star_mass_msun: float, orbit_au: float, element_area_ratio: float
) -> float:
    """Return the time an element on a circular orbit takes to cross the stellar disc.

    The element travels the star diameter plus its own size at the Keplerian speed.
    """
    if min(star_radius_rsun, star_mass_msun, orbit_au, element_area_ratio) <= 0:
        raise ValueError("all arguments must be positive")
    speed = math.sqrt(
        star_mass_msun * SOLAR_MASS_PARAMETER_M3_S2 / (orbit_au * ASTRONOMICAL_UNIT_M)
    )
    star_diameter = 2 * star_radius_rsun * SOLAR_RADIUS_M
    element_size = star_diameter * math.sqrt(element_area_ratio)
    return (star_diameter + element_size) / speed / SECONDS_PER_DAY


def elements_in_front(
    times_day: Sequence[float] | FloatArray, swarm: Swarm, rng: np.random.Generator
) -> NDArray[np.int64]:
    """Return the number of elements in front of the disc at each time (M/G/infinity).

    Times further apart than the crossing time are independent; closer ones share the
    elements whose remaining crossing outlasts the gap, plus new arrivals.
    """
    times = np.asarray(times_day, dtype=np.float64)
    order = np.argsort(times)
    mean = swarm.mean_elements_in_front
    counts = np.zeros(len(times), dtype=np.int64)
    previous_time = -math.inf
    previous_count = 0
    for index in order:
        gap = times[index] - previous_time
        if gap >= swarm.crossing_time_day:
            count = int(rng.poisson(mean))
        else:
            staying = rng.binomial(previous_count, 1 - gap / swarm.crossing_time_day)
            count = int(staying + rng.poisson(mean * gap / swarm.crossing_time_day))
        counts[index] = count
        previous_time, previous_count = times[index], count
    return counts


def hidden_fraction(counts: NDArray[np.int64], element_area_ratio: float) -> FloatArray:
    """Return the fraction of the disc hidden by ``counts`` randomly placed elements."""
    if element_area_ratio >= 1:
        return (counts > 0).astype(np.float64)
    return 1 - (1 - element_area_ratio) ** counts.astype(np.float64)


def inject(light_curve: LightCurve, swarm: Swarm, rng: np.random.Generator) -> LightCurve:
    """Return the light curve dimmed by the swarm, equally in every band (opaque elements)."""
    counts = elements_in_front(light_curve.times_day, swarm, rng)
    transmitted = 1 - hidden_fraction(counts, swarm.element_area_ratio)
    return LightCurve(
        times_day=light_curve.times_day,
        g_flux=light_curve.g_flux * transmitted,
        g_flux_error=light_curve.g_flux_error,
        bp_flux=light_curve.bp_flux * transmitted,
        rp_flux=light_curve.rp_flux * transmitted,
    )


def is_detected(
    score: VariabilityScore, reference: Sequence[VariabilityScore], alpha: float = DEFAULT_ALPHA
) -> bool:
    """Return True when the score is variable, as pre-registered, against the reference."""
    return is_variable(swarm_like_p_values(score, reference), alpha)


def detection_efficiency(
    light_curves: Sequence[LightCurve],
    swarm: Swarm,
    rng: np.random.Generator,
    alpha: float = DEFAULT_ALPHA,
    score: Scorer = score_light_curve,
    reference: Sequence[VariabilityScore] | None = None,
    mapper: Mapper = map,
) -> float:
    """Return the fraction of light curves detected once the swarm is injected.

    Each injected curve is compared with the uninjected scores of the other curves, so a
    star is never its own reference. ``score`` can be replaced to skip costly statistics;
    ``reference``, the uninjected scores in the same order, saves recomputing them for
    every swarm of a grid. ``mapper`` scores the curves, in parallel if it is a process
    pool's map; the injections are drawn beforehand, so the result does not depend on it.
    """
    # The smallest empirical p-value is 1 / len(reference); below alpha / 5 references,
    # nothing could ever be detected and the efficiency would be meaningless.
    minimum_curves = math.ceil(len(SWARM_LIKENESS) / alpha)
    if len(light_curves) - 1 < minimum_curves:
        raise ValueError(f"alpha = {alpha} needs at least {minimum_curves + 1} light curves")
    if reference is None:
        reference = list(mapper(score, light_curves))
    elif len(reference) != len(light_curves):
        raise ValueError("reference must hold one score per light curve")
    injected = [inject(curve, swarm, rng) for curve in light_curves]
    detected = 0
    for index, injected_score in enumerate(mapper(score, injected)):
        others = [*reference[:index], *reference[index + 1 :]]
        detected += is_detected(injected_score, others, alpha)
    return detected / len(light_curves)


def seed_difference(first: EfficiencyGrid, second: EfficiencyGrid) -> float:
    """Return the largest efficiency difference between two grids drawn with other seeds."""
    return float(np.max(np.abs(np.asarray(first) - np.asarray(second))))


def largest_drop(grid: EfficiencyGrid) -> float:
    """Return the largest efficiency fall between consecutive covering fractions.

    Rows are increasing covering fractions and columns element sizes; a larger covering
    fraction should never be harder to detect, so a drop beyond noise flags a problem.
    """
    efficiencies = np.asarray(grid, dtype=np.float64)
    if len(efficiencies) < 2:
        return 0.0
    return float(max(0.0, np.max(efficiencies[:-1] - efficiencies[1:])))
