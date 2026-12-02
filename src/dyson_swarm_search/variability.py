"""Light-curve statistics that separate swarm occultations from natural variability (pure).

Working hypothesis: opaque swarm elements crossing the line of sight cause dimming-only,
aperiodic and achromatic dips, while starspots, pulsations and binaries are symmetric or
periodic, and circumstellar dust dims blue light more than red light.
"""

from dataclasses import dataclass
from typing import Final

import numpy as np
from astropy.timeseries import LombScargle
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]

# Scale factor making the median absolute deviation a consistent estimator of the standard
# deviation for Gaussian noise: 1 / Phi^-1(3/4).
MAD_TO_SIGMA: Final = 1.4826

# Below this many epochs the quartile and periodogram statistics are meaningless. Gaia DR3
# averaged about 40 field-of-view transits per source over 34 months; DR4 covers 66 months.
MINIMUM_EPOCHS: Final = 10

# Highest frequency searched by the periodogram: Gaia observes a source in its two fields of
# view 106.5 minutes apart (Gaia Collaboration, Prusti et al. 2016, A&A 595, A1), so periods
# down to about 2 hours are sampled; the default average-Nyquist limit would miss them.
MAXIMUM_FREQUENCY_PER_DAY: Final = 12.0


@dataclass(frozen=True, slots=True)
class LightCurve:
    """Simultaneous G, BP and RP fluxes from Gaia field-of-view transits, times in days."""

    times_day: FloatArray
    g_flux: FloatArray
    g_flux_error: FloatArray
    bp_flux: FloatArray
    rp_flux: FloatArray

    def __post_init__(self) -> None:
        """Reject inconsistent or too short light curves at the boundary."""
        lengths = {
            len(self.times_day),
            len(self.g_flux),
            len(self.g_flux_error),
            len(self.bp_flux),
            len(self.rp_flux),
        }
        if len(lengths) != 1:
            raise ValueError("all light-curve arrays must have the same length")
        if len(self.times_day) < MINIMUM_EPOCHS:
            raise ValueError(f"a light curve needs at least {MINIMUM_EPOCHS} epochs")


@dataclass(frozen=True, slots=True)
class VariabilityScore:
    """Statistics describing how swarm-like the variability of one source is."""

    excess_variance: float
    dimming_asymmetry: float
    dip_fraction: float
    dip_color_slope: float
    periodicity_power: float


def robust_scatter(values: ArrayLike) -> float:
    """Return the standard deviation estimated from the median absolute deviation."""
    array = np.asarray(values, dtype=np.float64)
    return float(MAD_TO_SIGMA * np.median(np.abs(array - np.median(array))))


def normalized_excess_variance(flux: ArrayLike, flux_error: ArrayLike) -> float:
    """Return the variance beyond measurement noise, relative to the squared mean flux.

    Definition of Nandra et al. 1997 (ApJ 476, 70) and Vaughan et al. 2003 (MNRAS 345, 1271).
    """
    flux_array = np.asarray(flux, dtype=np.float64)
    error_array = np.asarray(flux_error, dtype=np.float64)
    mean_flux = float(np.mean(flux_array))
    variance = float(np.var(flux_array, ddof=1))
    noise_variance = float(np.mean(error_array**2))
    return (variance - noise_variance) / mean_flux**2


def dimming_asymmetry(flux: ArrayLike) -> float:
    """Return the quartile skewness of the flux, in [-1, 1]; negative means dip-dominated.

    Bowley's quartile skewness is used instead of the moment skewness because a few dips
    must not be outweighed by outliers in the other direction.
    """
    first_quartile, median, third_quartile = np.percentile(
        np.asarray(flux, dtype=np.float64), [25, 50, 75]
    )
    spread = third_quartile - first_quartile
    if spread == 0:
        return 0.0
    return float((third_quartile + first_quartile - 2 * median) / spread)


def dip_fraction(flux: ArrayLike, threshold_sigma: float = 3.0) -> float:
    """Return the fraction of epochs fainter than the median by threshold_sigma robust sigmas."""
    array = np.asarray(flux, dtype=np.float64)
    scatter = robust_scatter(array)
    if scatter == 0:
        return 0.0
    return float(np.mean(array < np.median(array) - threshold_sigma * scatter))


def dip_color_slope(bp_flux: ArrayLike, rp_flux: ArrayLike) -> float:
    """Return the BP-over-RP dimming slope in magnitudes, fitted through the origin.

    A slope near 1 means grey (achromatic) dimming, expected from opaque structures. Small
    dust grains give a slope well above 1: for interstellar dust A_BP / A_V = 1.002 and
    A_RP / A_V = 0.589, so A_BP / A_RP is about 1.7 (Wang & Chen 2019, ApJ 877, 116).
    Returns NaN when there is no dimming to fit.
    """
    bp_dimming = _dimming_magnitudes(bp_flux)
    rp_dimming = _dimming_magnitudes(rp_flux)
    # A fully hidden star has no finite magnitude; such epochs carry no colour information.
    dimmed = np.isfinite(bp_dimming) & np.isfinite(rp_dimming)
    dimmed &= (bp_dimming > 0) & (rp_dimming > 0)
    if not np.any(dimmed):
        return float("nan")
    return float(np.sum(bp_dimming[dimmed] * rp_dimming[dimmed]) / np.sum(rp_dimming[dimmed] ** 2))


def periodicity_power(times_day: ArrayLike, flux: ArrayLike) -> float:
    """Return the highest normalized Lomb-Scargle power, in [0, 1]; low means aperiodic.

    The compiled direct sum is exact and, with a few dozen epochs over a hundred thousand
    frequencies, faster than the default approximate FFT method.
    """
    frequency, power = LombScargle(
        np.asarray(times_day, dtype=np.float64), np.asarray(flux, dtype=np.float64)
    ).autopower(maximum_frequency=MAXIMUM_FREQUENCY_PER_DAY, method="cython")
    if len(frequency) == 0:
        return 0.0
    return float(np.max(power))


def score_light_curve(light_curve: LightCurve) -> VariabilityScore:
    """Compute every variability statistic for one light curve."""
    return VariabilityScore(
        excess_variance=normalized_excess_variance(light_curve.g_flux, light_curve.g_flux_error),
        dimming_asymmetry=dimming_asymmetry(light_curve.g_flux),
        dip_fraction=dip_fraction(light_curve.g_flux),
        dip_color_slope=dip_color_slope(light_curve.bp_flux, light_curve.rp_flux),
        periodicity_power=periodicity_power(light_curve.times_day, light_curve.g_flux),
    )


def _dimming_magnitudes(flux: ArrayLike) -> FloatArray:
    """Return how much fainter each epoch is than the median, in magnitudes (positive = dimmer)."""
    array = np.asarray(flux, dtype=np.float64)
    with np.errstate(divide="ignore"):
        return 2.5 * np.log10(np.median(array) / array)
