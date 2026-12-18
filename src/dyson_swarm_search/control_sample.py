"""Control samples: stars matched to a candidate but without infrared excess (pure functions).

A variability statistic means nothing on its own: Gaia noise, sampling and stellar activity
depend on magnitude, colour, time sampling and crowding. Each candidate statistic is
therefore compared with the same statistic on matched stars without infrared excess, which
pass the same selection as the candidates (research plan, step 2).

The tolerances below are design choices of this project, fixed in the pre-registration of
the research plan (scientific validation, step 2) and checked by rerunning with every
tolerance halved and doubled; their physical motivation is given next to each value.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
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
# The number and spacing of Gaia transits follow the scanning law, mostly through ecliptic
# latitude (Gaia Collaboration, Prusti et al. 2016, A&A 595, A1). Matching the number of G
# observations controls the epoch count; matching ecliptic latitude, their time spacing.
DEFAULT_N_OBS_TOLERANCE_FRACTION: Final = 0.2
DEFAULT_ECLIPTIC_LATITUDE_TOLERANCE_DEG: Final = 5.0
# BP and RP fluxes include neighbours that G excludes; the colour-corrected flux excess
# factor C* measures this crowding, in units of its expected scatter at the candidate's
# G magnitude (Riello et al. 2021, A&A 649, A3, section 6 and section 9.4).
DEFAULT_EXCESS_FACTOR_TOLERANCE_SIGMA: Final = 1.0
# Validity of the C* colour polynomials and of its scatter fit (Riello et al. 2021, A&A 649,
# A3, section 6 and section 9.4); M dwarfs (BP-RP of about 2 to 4) fall well inside.
MIN_EXCESS_FIT_BP_RP: Final = -1.0
MAX_EXCESS_FIT_BP_RP: Final = 7.0
MIN_EXCESS_SCATTER_G_MAG: Final = 4.0

# Candidate selection reused for control stars: the Hephaistos volume and astrometric cuts
# of Suazo et al. 2024 (MNRAS 531, 695).
MAX_DISTANCE_PC: Final = 300.0
MIN_PARALLAX_OVER_ERROR: Final = 10.0
MAX_RUWE: Final = 1.4

# Three robust sigmas above the matched stars' median W1-W3 or W1-W4 colour flags an
# infrared excess; at 3 sigma a Gaussian population loses only 0.13 % of its stars per colour.
EXCESS_THRESHOLD_SIGMA: Final = 3.0
# With 5 viable candidates and 5 statistics (25 tests), 1,000 stars allow empirical p-values down
# to 1/1001, about 0.001, which survives a Bonferroni correction at the 5 % level.
DEFAULT_CONTROL_SIZE: Final = 1000

POOL_COLUMNS: Final = (
    "source_id",
    "parallax",
    "parallax_over_error",
    "ruwe",
    "ecl_lat",
    "phot_g_n_obs",
    "phot_g_mean_mag",
    "phot_bp_mean_mag",
    "phot_rp_mean_mag",
    "phot_bp_rp_excess_factor",
    "w1mpro",
    "w1mpro_error",
    "w3mpro",
    "w3mpro_error",
    "w4mpro",
    "w4mpro_error",
    "cc_flags",
    "ext_flag",
)

# Position of each band in the four-character AllWISE cc_flags string (W1, W2, W3, W4).
_CC_FLAG_POSITION: Final = {"w3mpro": 2, "w4mpro": 3}

# Direction in which each statistic looks more swarm-like, following the working hypothesis
# of the variability module: strong, dip-dominated, frequent, grey and aperiodic dimming.
SWARM_LIKENESS: Final[dict[str, Callable[[FloatArray], FloatArray]]] = {
    "excess_variance": lambda values: values,
    "dimming_asymmetry": lambda values: -values,
    "dip_fraction": lambda values: values,
    "dip_color_slope": lambda values: -np.abs(values - 1.0),
    "periodicity_power": lambda values: -values,
}


@dataclass(frozen=True, slots=True)
class StarProperties:
    """Quantities a control star must match: brightness, colour, sampling and crowding."""

    source_id: int
    g_mag: float
    bp_rp: float
    n_obs: float
    ecliptic_latitude_deg: float
    corrected_excess_factor: float

    def __post_init__(self) -> None:
        """Reject missing values: an unmatched quantity would silently widen the sample."""
        values = (
            self.g_mag,
            self.bp_rp,
            self.n_obs,
            self.ecliptic_latitude_deg,
            self.corrected_excess_factor,
        )
        if not all(np.isfinite(values)):
            raise ValueError(f"source {self.source_id} lacks photometry or sampling data")
        if self.n_obs <= 0:
            raise ValueError("n_obs must be positive")


@dataclass(frozen=True, slots=True)
class MatchTolerance:
    """Largest allowed difference between a candidate and a control star."""

    g_mag: float = DEFAULT_G_TOLERANCE_MAG
    bp_rp: float = DEFAULT_BP_RP_TOLERANCE_MAG
    n_obs_fraction: float = DEFAULT_N_OBS_TOLERANCE_FRACTION
    ecliptic_latitude_deg: float = DEFAULT_ECLIPTIC_LATITUDE_TOLERANCE_DEG
    excess_factor_sigma: float = DEFAULT_EXCESS_FACTOR_TOLERANCE_SIGMA

    def __post_init__(self) -> None:
        """Reject tolerances that would select nothing or a meaningless range."""
        values = asdict(self).values()
        if min(values) <= 0:
            raise ValueError("tolerances must be positive")
        if self.n_obs_fraction >= 1:
            raise ValueError("n_obs_fraction must be below 1")

    def scaled(self, factor: float) -> "MatchTolerance":
        """Return every tolerance multiplied by factor, for the sensitivity test."""
        if factor <= 0:
            raise ValueError("factor must be positive")
        return replace(
            self,
            g_mag=self.g_mag * factor,
            bp_rp=self.bp_rp * factor,
            n_obs_fraction=min(self.n_obs_fraction * factor, 0.99),
            ecliptic_latitude_deg=self.ecliptic_latitude_deg * factor,
            excess_factor_sigma=self.excess_factor_sigma * factor,
        )


def corrected_excess_factor(excess_factor: ArrayLike, bp_rp: ArrayLike) -> FloatArray:
    """Return C*, the BP/RP flux excess factor minus its colour trend for isolated stars.

    C* = C - f(BP-RP), equation 9 of Riello et al. 2021 (A&A 649, A3), with the colour
    polynomials f of their table 2. The fit holds for -1 <= BP-RP <= 7 only; outside this
    range C* is NaN, so such stars are never matched.
    """
    factor = np.asarray(excess_factor, dtype=np.float64)
    colour = np.asarray(bp_rp, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        valid = (colour >= MIN_EXCESS_FIT_BP_RP) & (colour <= MAX_EXCESS_FIT_BP_RP)
    trend = np.select(
        [colour < 0.5, colour < 4.0],
        [
            1.154360 + 0.033772 * colour + 0.032277 * colour**2,
            1.162004 + 0.011464 * colour + 0.049255 * colour**2 - 0.005879 * colour**3,
        ],
        default=1.057572 + 0.140537 * colour,
    )
    return np.where(valid, factor - trend, np.nan)


def excess_factor_scatter(g_mag: float) -> float:
    """Return the expected 1-sigma scatter of C* at magnitude G.

    Equation 21 of Riello et al. 2021 (A&A 649, A3), valid for G > 4 only.
    """
    if not g_mag > MIN_EXCESS_SCATTER_G_MAG:
        raise ValueError(f"the C* scatter fit needs G > {MIN_EXCESS_SCATTER_G_MAG}")
    return 0.0059898 + 8.817481e-12 * g_mag**7.618399


def star_properties(columns: Mapping[str, ArrayLike], index: int) -> StarProperties:
    """Return the matching quantities of one row of a Gaia query result."""

    def value(name: str) -> float:
        return float(np.asarray(columns[name])[index])

    bp_rp = value("phot_bp_mean_mag") - value("phot_rp_mean_mag")
    return StarProperties(
        source_id=int(np.asarray(columns["source_id"])[index]),
        g_mag=value("phot_g_mean_mag"),
        bp_rp=bp_rp,
        n_obs=value("phot_g_n_obs"),
        ecliptic_latitude_deg=value("ecl_lat"),
        corrected_excess_factor=float(
            corrected_excess_factor(value("phot_bp_rp_excess_factor"), bp_rp)
        ),
    )


def passes_candidate_selection(columns: Mapping[str, ArrayLike]) -> BoolArray:
    """Return True for stars inside the candidates' volume with their astrometric quality."""
    with np.errstate(invalid="ignore"):
        return (
            (_floats(columns, "parallax") >= 1000.0 / MAX_DISTANCE_PC)
            & (_floats(columns, "parallax_over_error") > MIN_PARALLAX_OVER_ERROR)
            & (_floats(columns, "ruwe") <= MAX_RUWE)
        )


def without_infrared_excess(
    columns: Mapping[str, ArrayLike], threshold_sigma: float = EXCESS_THRESHOLD_SIGMA
) -> BoolArray:
    """Return True for point sources with no W3 or W4 excess over the given stars.

    A band counts as detected when AllWISE gives an error: its magnitude is otherwise a 95 %
    upper limit (Cutri et al. 2013, AllWISE explanatory supplement). Detected colours W1-W3
    and W1-W4 must not exceed the stars' median by more than threshold_sigma, combining the
    population's robust scatter with the star's own errors. A non-detection keeps the star:
    at matched magnitude it rules out an excess as bright as a detected candidate's. Stars
    without W1, extended in WISE, or with an artefact flag on a detected band are excluded.
    """
    w1 = _floats(columns, "w1mpro")
    w1_error = _floats(columns, "w1mpro_error")
    extended = _floats(columns, "ext_flag")
    keep = np.isfinite(w1) & np.isfinite(w1_error) & (extended == 0)
    for band, position in _CC_FLAG_POSITION.items():
        magnitude = _floats(columns, band)
        error = _floats(columns, f"{band}_error")
        detected = np.isfinite(magnitude) & np.isfinite(error)
        clean = detected & _artefact_free(columns["cc_flags"], position)
        keep &= ~detected | clean
        reference = clean & keep
        if not np.any(reference):
            continue
        colour = w1 - magnitude
        median = float(np.median(colour[reference]))
        scale = np.hypot(robust_scatter(colour[reference]), np.hypot(w1_error, error))
        with np.errstate(invalid="ignore", divide="ignore"):
            significance = (colour - median) / scale
        keep &= ~detected | (significance <= threshold_sigma)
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
    eligible = (
        np.all(np.abs(normalized) <= 1, axis=0)
        & passes_candidate_selection(pool)
        & without_infrared_excess(pool)
        & (source_id != target.source_id)
    )
    order = np.argsort(np.where(eligible, distance, np.inf), kind="stable")
    return [int(source_id[i]) for i in order[: int(np.sum(eligible))][:size]]


def within_tolerance(
    target: StarProperties, pool: Mapping[str, ArrayLike], tolerance: MatchTolerance | None = None
) -> BoolArray:
    """Return True for pool stars within every matching tolerance of the target.

    Missing values never match. Unlike ``select_control_sample``, no volume, infrared or
    crowding selection is applied: the SETI matched pool has its own.
    """
    limits = tolerance if tolerance is not None else MatchTolerance()
    return np.all(np.abs(_normalized_differences(target, pool, limits)) <= 1, axis=0)


def empirical_p_value(value: float, control_values: Sequence[float] | ArrayLike) -> float:
    """Return (k + 1) / (N + 1), k counting finite controls at least as large as value.

    The +1 terms keep the p-value above zero (Davison & Hinkley 1997, Bootstrap Methods and
    their Application, Cambridge University Press). NaN when the value or every control is
    undefined.
    """
    controls = np.asarray(control_values, dtype=np.float64)
    controls = controls[np.isfinite(controls)]
    if not np.isfinite(value) or len(controls) == 0:
        return float("nan")
    return float((np.sum(controls >= value) + 1) / (len(controls) + 1))


def swarm_like_p_values(
    candidate: VariabilityScore, controls: Sequence[VariabilityScore]
) -> dict[str, float]:
    """Return, per statistic, how rarely control stars look at least as swarm-like."""
    candidate_values: dict[str, Any] = asdict(candidate)
    control_rows: list[dict[str, Any]] = [asdict(score) for score in controls]
    p_values: dict[str, float] = {}
    for name, likeness in SWARM_LIKENESS.items():
        control_values = np.array([row[name] for row in control_rows], dtype=np.float64)
        candidate_value = likeness(np.array([candidate_values[name]], dtype=np.float64))[0]
        p_values[name] = empirical_p_value(float(candidate_value), likeness(control_values))
    return p_values


def _floats(columns: Mapping[str, ArrayLike], name: str) -> FloatArray:
    return np.asarray(columns[name], dtype=np.float64)


def _artefact_free(cc_flags: ArrayLike, position: int) -> BoolArray:
    """Return True where the AllWISE contamination flag of the band is '0' (no artefact)."""
    return np.array(
        [
            isinstance(flags, str) and flags[position : position + 1] == "0"
            for flags in np.asarray(cc_flags, dtype=object)
        ],
        dtype=np.bool_,
    )


def _normalized_differences(
    target: StarProperties, pool: Mapping[str, ArrayLike], limits: MatchTolerance
) -> FloatArray:
    """Return pool-minus-candidate differences in units of their tolerance, one row each."""
    bp_rp = _floats(pool, "phot_bp_mean_mag") - _floats(pool, "phot_rp_mean_mag")
    crowding = corrected_excess_factor(_floats(pool, "phot_bp_rp_excess_factor"), bp_rp)
    rows = (
        (_floats(pool, "phot_g_mean_mag") - target.g_mag) / limits.g_mag,
        (bp_rp - target.bp_rp) / limits.bp_rp,
        (_floats(pool, "phot_g_n_obs") - target.n_obs) / (target.n_obs * limits.n_obs_fraction),
        (_floats(pool, "ecl_lat") - target.ecliptic_latitude_deg) / limits.ecliptic_latitude_deg,
        (crowding - target.corrected_excess_factor)
        / (limits.excess_factor_sigma * excess_factor_scatter(target.g_mag)),
    )
    # Missing values become infinite differences so the star is never selected.
    return np.nan_to_num(np.vstack(rows), nan=np.inf, posinf=np.inf, neginf=-np.inf)


def drop_repeated_sources(columns: Mapping[str, ArrayLike]) -> dict[str, NDArray[Any]]:
    """Remove every row of a source listed more than once.

    In Gaia DR4 a source with two probable DR3 counterparts gets two AllWISE rows; its
    infrared photometry is then ambiguous, so the star is neither candidate nor control.
    """
    source_ids = np.asarray(columns["source_id"], dtype=np.int64)
    unique_ids, counts = np.unique(source_ids, return_counts=True)
    keep = np.isin(source_ids, unique_ids[counts == 1])
    return {name: np.asarray(values)[keep] for name, values in columns.items()}
