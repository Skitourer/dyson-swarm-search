"""Spectral energy distribution of a star partly covered by a Dyson swarm (pure functions).

Model of Wright et al. 2014 (ApJ 792, 27) as used by Suazo et al. 2022 and 2024: the swarm
intercepts a fraction ``covering_fraction`` of the stellar luminosity and re-emits it as a
blackbody at ``swarm_temperature_k``; the rest of the starlight escapes unchanged.
"""

from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

# CODATA 2018 exact values (SI).
PLANCK_CONSTANT: Final = 6.62607015e-34
SPEED_OF_LIGHT: Final = 299_792_458.0
BOLTZMANN_CONSTANT: Final = 1.380649e-23
# Derived from the three exact constants above: 2 pi^5 k^4 / (15 h^3 c^2).
STEFAN_BOLTZMANN_CONSTANT: Final = (
    2 * np.pi**5 * BOLTZMANN_CONSTANT**4 / (15 * PLANCK_CONSTANT**3 * SPEED_OF_LIGHT**2)
)

FloatArray = NDArray[np.float64]


def planck_radiance(wavelength_m: ArrayLike, temperature_k: float) -> FloatArray:
    """Return the blackbody spectral radiance B_lambda in W m^-3 sr^-1."""
    if temperature_k <= 0:
        raise ValueError("temperature_k must be positive")
    wavelength = np.asarray(wavelength_m, dtype=np.float64)
    if np.any(wavelength <= 0):
        raise ValueError("wavelength_m must be positive")
    exponent = PLANCK_CONSTANT * SPEED_OF_LIGHT / (wavelength * BOLTZMANN_CONSTANT * temperature_k)
    # At short wavelengths expm1 overflows to infinity, which correctly gives zero radiance.
    with np.errstate(over="ignore"):
        return (2 * PLANCK_CONSTANT * SPEED_OF_LIGHT**2 / wavelength**5) / np.expm1(exponent)


def blackbody_luminosity_density(wavelength_m: ArrayLike, temperature_k: float) -> FloatArray:
    """Return L_lambda / L for a blackbody, in m^-1; it integrates to 1 over wavelength."""
    return (
        np.pi
        * planck_radiance(wavelength_m, temperature_k)
        / (STEFAN_BOLTZMANN_CONSTANT * temperature_k**4)
    )


def swarm_luminosity_density(
    wavelength_m: ArrayLike,
    star_temperature_k: float,
    swarm_temperature_k: float,
    covering_fraction: float,
) -> FloatArray:
    """Return L_lambda / L_star of a star whose light is partly reprocessed by a swarm."""
    if not 0 <= covering_fraction <= 1:
        raise ValueError("covering_fraction must be between 0 and 1")
    escaping_starlight = (1 - covering_fraction) * blackbody_luminosity_density(
        wavelength_m, star_temperature_k
    )
    reprocessed_light = covering_fraction * blackbody_luminosity_density(
        wavelength_m, swarm_temperature_k
    )
    return escaping_starlight + reprocessed_light


def magnitude_excess(
    wavelength_m: ArrayLike,
    star_temperature_k: float,
    swarm_temperature_k: float,
    covering_fraction: float,
) -> FloatArray:
    """Return the magnitude change caused by the swarm; negative means brighter (IR excess)."""
    with_swarm = swarm_luminosity_density(
        wavelength_m, star_temperature_k, swarm_temperature_k, covering_fraction
    )
    bare_star = blackbody_luminosity_density(wavelength_m, star_temperature_k)
    return -2.5 * np.log10(with_swarm / bare_star)
