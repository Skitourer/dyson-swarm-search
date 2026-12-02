"""Control samples: stars matched to a candidate but without infrared excess (pure functions).

A variability statistic means nothing on its own: Gaia noise, sampling and stellar activity
depend on magnitude, colour, distance and sky position. Each candidate statistic is therefore
reported as a percentile of the same statistic measured on matched stars without infrared
excess (research plan, step 2).

The tolerances below are design choices of this project, fixed in the pre-registration of
the research plan (scientific validation, step 2) before any DR4 candidate light curve is
scored; their physical motivation is given next to each value.
"""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.variability import VariabilityScore, robust_scatter

FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]

# Photon noise on a flux scales as 10^(0.2 * delta_G), so +-0.5 mag keeps the per-transit
# noise of control stars within about 26 % of the candidate's in the photon-limited regime
# of faint sources (Riello et al. 2021, A&A 649, A3).
DEFAULT_G_TOLERANCE_MAG: Final = 0.5
# +-0.2 mag in BP-RP keeps stars of neighbouring spectral subclasses on the main-sequence
# colour sequence (Pecaut & Mamajek 2013, ApJS 208, 9), hence similar activity and spots.
DEFAULT_BP_RP_TOLERANCE_MAG: Final = 0.2
# +-20 % in distance keeps a similar absolute magnitude and WISE beam size in au.
DEFAULT_DISTANCE_TOLERANCE_FRACTION: Final = 0.2
# The number and spacing of Gaia transits follow the scanning law and depend on sky position,
# mostly ecliptic latitude (Gaia Collaboration, Prusti et al. 2016, A&A 595, A1); a 10 degree
# cone keeps a similar time sampling.
DEFAULT_SKY_RADIUS_DEG: Final = 10.0
# Three robust sigmas above the matched stars' median W1-W3 or W1-W4 colour flags an
# infrared excess; at 3 sigma a Gaussian population loses only 0.13 % of its stars per colour.
EXCESS_THRESHOLD_SIGMA: Final = 3.0
# One hundred stars give percentiles with a resolution of one per cent.
DEFAULT_CONTROL_SIZE: Final = 100

POOL_COLUMNS: Final = (
    "source_id",
    "ra",
    "dec",
    "parallax",
    "phot_g_mean_mag",
    "phot_bp_mean_mag",
    "phot_rp_mean_mag",
    "w1mpro",
    "w3mpro",
    "w4mpro",
)


@dataclass(frozen=True, slots=True)
class StarProperties:
    """Quantities a control star must match: magnitude, colour, distance and position."""

    source_id: int
    g_mag: float
    bp_rp: float
    distance_pc: float
    ra_deg: float
    dec_deg: float

    def __post_init__(self) -> None:
        """Reject missing values: an unmatched quantity would silently widen the sample."""
        values = (self.g_mag, self.bp_rp, self.distance_pc, self.ra_deg, self.dec_deg)
        if not all(np.isfinite(values)):
            raise ValueError(f"source {self.source_id} lacks magnitude, colour or astrometry")
        if self.distance_pc <= 0:
            raise ValueError("distance_pc must be positive")


@dataclass(frozen=True, slots=True)
class MatchTolerance:
    """Largest allowed difference between a candidate and a control star."""

    g_mag: float = DEFAULT_G_TOLERANCE_MAG
    bp_rp: float = DEFAULT_BP_RP_TOLERANCE_MAG
    distance_fraction: float = DEFAULT_DISTANCE_TOLERANCE_FRACTION
    sky_radius_deg: float = DEFAULT_SKY_RADIUS_DEG

    def __post_init__(self) -> None:
        """Reject tolerances that would select nothing or everything."""
        if min(self.g_mag, self.bp_rp, self.distance_fraction, self.sky_radius_deg) <= 0:
            raise ValueError("tolerances must be positive")
        if self.distance_fraction >= 1 or self.sky_radius_deg > 180:
            raise ValueError("distance_fraction must be below 1 and sky_radius_deg at most 180")


def star_properties(columns: Mapping[str, ArrayLike], index: int) -> StarProperties:
    """Return the matching quantities of one row of a Gaia query result."""
    row = {name: np.asarray(columns[name])[index] for name in POOL_COLUMNS[:7]}
    return StarProperties(
        source_id=int(row["source_id"]),
        g_mag=float(row["phot_g_mean_mag"]),
        bp_rp=float(row["phot_bp_mean_mag"]) - float(row["phot_rp_mean_mag"]),
        distance_pc=1000.0 / float(row["parallax"]),
        ra_deg=float(row["ra"]),
        dec_deg=float(row["dec"]),
    )


def angular_separation_deg(
    ra1_deg: ArrayLike, dec1_deg: ArrayLike, ra2_deg: ArrayLike, dec2_deg: ArrayLike
) -> FloatArray:
    """Return great-circle separations in degrees (haversine formula, stable at small angles)."""
    ra1, dec1, ra2, dec2 = (
        np.radians(np.asarray(value, dtype=np.float64))
        for value in (ra1_deg, dec1_deg, ra2_deg, dec2_deg)
    )
    haversine = (
        np.sin((dec2 - dec1) / 2) ** 2 + np.cos(dec1) * np.cos(dec2) * np.sin((ra2 - ra1) / 2) ** 2
    )
    return np.degrees(2 * np.arcsin(np.sqrt(np.clip(haversine, 0.0, 1.0))))


def without_infrared_excess(
    columns: Mapping[str, ArrayLike], threshold_sigma: float = EXCESS_THRESHOLD_SIGMA
) -> BoolArray:
    """Return True for stars whose W1-W3 and W1-W4 colours are typical of the given stars.

    The reference is the stars themselves (median and robust scatter), so it adapts to the
    photospheric colours of any spectral type; stars lacking a WISE magnitude are excluded
    because their excess cannot be ruled out.
    """
    w1 = np.asarray(columns["w1mpro"], dtype=np.float64)
    keep = np.isfinite(w1)
    for band in ("w3mpro", "w4mpro"):
        colour = w1 - np.asarray(columns[band], dtype=np.float64)
        finite = np.isfinite(colour)
        keep &= finite
        if not np.any(finite):
            continue
        reference = float(np.median(colour[finite]))
        limit = reference + threshold_sigma * robust_scatter(colour[finite])
        keep &= np.where(finite, colour <= limit, False)
    return keep


def select_control_sample(
    target: StarProperties,
    pool: Mapping[str, ArrayLike],
    size: int = DEFAULT_CONTROL_SIZE,
    tolerance: MatchTolerance | None = None,
) -> list[int]:
    """Return up to ``size`` source ids of pool stars closest to the target, without excess.

    Closeness is the quadratic sum of each difference divided by its tolerance, so that every
    matched quantity weighs the same; ties keep the pool order.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    limits = tolerance if tolerance is not None else MatchTolerance()
    missing = [name for name in POOL_COLUMNS if name not in pool]
    if missing:
        raise ValueError(f"pool lacks columns: {', '.join(missing)}")
    source_id = np.asarray(pool["source_id"], dtype=np.int64)
    normalized = _normalized_differences(target, pool, limits)
    distance = np.sqrt(np.sum(np.square(normalized), axis=0))
    within = np.all(np.abs(normalized) <= 1, axis=0)
    eligible = within & without_infrared_excess(pool) & (source_id != target.source_id)
    order = np.argsort(np.where(eligible, distance, np.inf), kind="stable")
    return [int(source_id[i]) for i in order[: int(np.sum(eligible))][:size]]


def percentile_rank(value: float, control_values: Sequence[float] | ArrayLike) -> float:
    """Return the percentage of finite control values at or below ``value``; NaN if undefined."""
    controls = np.asarray(control_values, dtype=np.float64)
    controls = controls[np.isfinite(controls)]
    if not np.isfinite(value) or len(controls) == 0:
        return float("nan")
    return float(100.0 * np.mean(controls <= value))


def score_percentiles(
    candidate: VariabilityScore, controls: Sequence[VariabilityScore]
) -> dict[str, float]:
    """Return each statistic of the candidate as a percentile of the control sample."""
    control_rows: list[dict[str, Any]] = [asdict(score) for score in controls]
    return {
        name: percentile_rank(value, [row[name] for row in control_rows])
        for name, value in asdict(candidate).items()
    }


def _normalized_differences(
    target: StarProperties, pool: Mapping[str, ArrayLike], limits: MatchTolerance
) -> FloatArray:
    """Return candidate-minus-pool differences in units of their tolerance, one row each."""

    def column(name: str) -> FloatArray:
        return np.asarray(pool[name], dtype=np.float64)

    bp_rp = column("phot_bp_mean_mag") - column("phot_rp_mean_mag")
    with np.errstate(divide="ignore", invalid="ignore"):
        distance_pc = 1000.0 / column("parallax")
    separation = angular_separation_deg(target.ra_deg, target.dec_deg, column("ra"), column("dec"))
    rows = (
        (column("phot_g_mean_mag") - target.g_mag) / limits.g_mag,
        (bp_rp - target.bp_rp) / limits.bp_rp,
        (distance_pc - target.distance_pc) / (target.distance_pc * limits.distance_fraction),
        separation / limits.sky_radius_deg,
    )
    # Missing values become infinite differences so the star is never selected.
    return np.nan_to_num(np.vstack(rows), nan=np.inf, posinf=np.inf, neginf=-np.inf)
