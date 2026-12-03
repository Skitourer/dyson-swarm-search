"""Mie extinction of spherical grains and the BP/RP dimming ratio they produce (pure).

The pre-registered grey test only uses two bounds: 1 for opaque elements and 1.7 for
interstellar dust (pre-registration, Decision rule). This module computes the ratio for a
grain size and composition, to find the smallest grains that Gaia colours cannot tell from
opaque elements (research plan, Expected outcome).
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.sed import BOLTZMANN_CONSTANT, PLANCK_CONSTANT, SPEED_OF_LIGHT

FloatArray = NDArray[np.float64]

# Second radiation constant hc/k in micron kelvin, from the exact SI constants of sed.py.
SECOND_RADIATION_CONSTANT_MICRON_K: Final = (
    PLANCK_CONSTANT * SPEED_OF_LIGHT / BOLTZMANN_CONSTANT * 1e6
)


def extinction_efficiency(size_parameter: float, refractive_index: complex) -> float:
    """Return Q_ext of a homogeneous sphere, by the series of Bohren & Huffman 1983.

    size_parameter is x = 2 pi a / lambda; refractive_index is m = n + ik with k >= 0 for
    an absorbing grain, relative to the surrounding vacuum. The logarithmic derivative is
    computed by downward recurrence and the Riccati-Bessel functions upward, as in BHMIE
    (Bohren & Huffman 1983, Absorption and Scattering of Light by Small Particles, Wiley,
    appendix A, pp. 477-481).
    """
    if size_parameter <= 0:
        raise ValueError("size_parameter must be positive")
    if refractive_index.imag < 0:
        raise ValueError("the imaginary part of the refractive index must be >= 0")
    x = size_parameter
    mx = refractive_index * x
    n_stop = series_terms(x)
    # Downward recurrence from max(NSTOP, |mx|) + 15, starting at 0 (p. 478).
    n_start = max(n_stop, int(abs(mx))) + 15
    log_derivative = np.zeros(n_start + 1, dtype=np.complex128)
    for n in range(n_start, 0, -1):
        log_derivative[n - 1] = n / mx - 1.0 / (log_derivative[n] + n / mx)

    psi_previous, psi = math.cos(x), math.sin(x)  # psi_{-1}, psi_0
    chi_previous, chi = -math.sin(x), math.cos(x)  # chi_{-1}, chi_0
    total = 0.0
    for n in range(1, n_stop + 1):
        psi_n = (2 * n - 1) / x * psi - psi_previous
        chi_n = (2 * n - 1) / x * chi - chi_previous
        xi_n = complex(psi_n, -chi_n)
        xi = complex(psi, -chi)
        d_n = log_derivative[n]
        a_factor = d_n / refractive_index + n / x
        b_factor = refractive_index * d_n + n / x
        a_n = (a_factor * psi_n - psi) / (a_factor * xi_n - xi)
        b_n = (b_factor * psi_n - psi) / (b_factor * xi_n - xi)
        # Q_ext = 2/x^2 sum (2n+1) Re(a_n + b_n) (Wiscombe 1980, Applied Optics 19, 1505,
        # eq. 1a); BHMIE computes the same as 4/x^2 Re S1(0) (listing line 164).
        total += (2 * n + 1) * (a_n + b_n).real
        psi_previous, psi = psi, psi_n
        chi_previous, chi = chi, chi_n
    return 2.0 / x**2 * total


def series_terms(size_parameter: float) -> int:
    """Return the number of Mie series terms, by the fit of Wiscombe 1980 (section V).

    Wiscombe (Applied Optics 19, 1505) fitted it for 0.02 <= x <= 20,000; Bohren & Huffman
    1983 (p. 477) use the last branch everywhere. Beyond the fitted range the series is
    refused rather than extrapolated.
    """
    x = size_parameter
    if x > 20_000:
        raise ValueError("size parameters above 20,000 are outside Wiscombe's criterion")
    if x <= 8:
        terms = x + 4.0 * x ** (1.0 / 3.0) + 1.0
    elif x < 4200:
        terms = x + 4.05 * x ** (1.0 / 3.0) + 2.0
    else:
        terms = x + 4.0 * x ** (1.0 / 3.0) + 2.0
    return max(1, round(terms))


def planck_photon_weight(wavelength_micron: ArrayLike, temperature_k: float) -> FloatArray:
    """Return lambda * B_lambda(T) up to a constant: the photon rate per unit wavelength.

    Gaia counts photons, so a passband is weighted by lambda F_lambda (Riello et al. 2021,
    A&A 649, A3, eq. 7). The star is approximated by a black body.
    """
    if temperature_k <= 0:
        raise ValueError("temperature_k must be positive")
    wavelength = np.asarray(wavelength_micron, dtype=np.float64)
    exponent = SECOND_RADIATION_CONSTANT_MICRON_K / (wavelength * temperature_k)
    return wavelength**-4 / np.expm1(exponent)


@dataclass(frozen=True)
class Passband:
    """A Gaia passband: wavelengths in micron and the photon response at each."""

    wavelength_micron: FloatArray
    response: FloatArray


def band_extinction(
    radius_micron: float,
    refractive_index: Callable[[float], complex],
    band: Passband,
    temperature_k: float,
) -> float:
    """Return the photon-weighted mean Q_ext of grains of one radius over a passband.

    For a dip much shallower than the star, the magnitude drop in a band is proportional
    to this mean, so the ratio of two bands is the dip colour slope Delta BP / Delta RP.
    Extinction includes scattering out of the line of sight, as for interstellar dust.
    """
    if radius_micron <= 0:
        raise ValueError("radius_micron must be positive")
    weights = band.response * planck_photon_weight(band.wavelength_micron, temperature_k)
    efficiencies = np.array(
        [
            extinction_efficiency(
                2 * math.pi * radius_micron / wavelength, refractive_index(float(wavelength))
            )
            for wavelength in band.wavelength_micron
        ]
    )
    return float(np.sum(weights * efficiencies) / np.sum(weights))


def color_slope(
    radius_micron: float,
    refractive_index: Callable[[float], complex],
    bp: Passband,
    rp: Passband,
    temperature_k: float,
) -> float:
    """Return the BP/RP dimming ratio of grains of one radius in front of a black body."""
    return band_extinction(radius_micron, refractive_index, bp, temperature_k) / band_extinction(
        radius_micron, refractive_index, rp, temperature_k
    )


# Column order of the Gaia passband tables, defined for EDR3 (Riello et al. 2021, A&A 649,
# A3; VizieR J/A+A/649/A3 ReadMe) and kept by the DR4 file ExtPhotSystemDR4_v3.5.txt
# (Evans et al. 2026, A&A; Montegriffo et al. 2026, A&A): wavelength (nm), then response
# and error for G, BP and RP; 99.99 marks wavelengths outside a band.
_PASSBAND_COLUMNS = {"G": 1, "BP": 3, "RP": 5}
_UNDEFINED_RESPONSE = 99.99


def parse_gaia_passbands(text: str) -> dict[str, Passband]:
    """Read the G, BP and RP passbands from a Gaia passband table (DR4 or EDR3 layout)."""
    table = np.loadtxt(text.splitlines(), dtype=np.float64)
    if table.ndim != 2 or table.shape[1] < 7:
        raise ValueError("passband table must have 7 columns")
    wavelength_micron = table[:, 0] / 1000.0
    passbands: dict[str, Passband] = {}
    for name, column in _PASSBAND_COLUMNS.items():
        response = table[:, column]
        defined = (response != _UNDEFINED_RESPONSE) & (response > 0)
        passbands[name] = Passband(wavelength_micron[defined], response[defined])
    return passbands


def parse_draine_refractive_index(text: str) -> tuple[FloatArray, NDArray[np.complex128]]:
    """Read wavelengths (micron) and refractive indices from a Draine callindex.out file.

    Data rows hold wavelength, eps_1 - 1, eps_2, Re(m) - 1 and Im(m) (Draine 2003, ApJ 598,
    1026, files of https://www.astro.princeton.edu/~draine/dust/dust.diel.html).
    """
    rows: list[tuple[float, complex]] = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 5:
            continue
        try:
            values = [float(field) for field in fields]
        except ValueError:
            continue  # header line
        rows.append((values[0], complex(1.0 + values[3], values[4])))
    if not rows:
        raise ValueError("no refractive index rows found")
    rows.sort()
    wavelengths = np.array([row[0] for row in rows])
    indices = np.array([row[1] for row in rows], dtype=np.complex128)
    return wavelengths, indices


def interpolated_index(
    wavelength_micron: FloatArray, refractive_index: NDArray[np.complex128]
) -> Callable[[float], complex]:
    """Return m(lambda) interpolated linearly in log wavelength between tabulated values."""
    log_wavelength = np.log(wavelength_micron)

    def index_at(wavelength: float) -> complex:
        if not wavelength_micron[0] <= wavelength <= wavelength_micron[-1]:
            raise ValueError(f"{wavelength} micron is outside the tabulated range")
        log_value = math.log(wavelength)
        real = np.interp(log_value, log_wavelength, refractive_index.real)
        imaginary = np.interp(log_value, log_wavelength, refractive_index.imag)
        return complex(float(real), float(imaginary))

    return index_at


def resampled(band: Passband, step_micron: float) -> Passband:
    """Return the passband sampled every step_micron, to bound the Mie computing time."""
    grid = np.arange(band.wavelength_micron[0], band.wavelength_micron[-1], step_micron)
    return Passband(grid, np.interp(grid, band.wavelength_micron, band.response))


# Interstellar grain size distribution of Mathis, Rumpl & Nordsieck 1977 (MRN): dn/da
# proportional to a^-3.5 between 50 angstrom and 0.25 micron, as restated by Weingartner &
# Draine 2001 (ApJ 548, 296, eq. 1).
MRN_POWER_LAW_INDEX: Final = 3.5
MRN_MIN_RADIUS_MICRON: Final = 0.005
MRN_MAX_RADIUS_MICRON: Final = 0.25


def size_distribution_color_slopes(
    max_radii_micron: Sequence[float],
    refractive_index: Callable[[float], complex],
    bp: Passband,
    rp: Passband,
    temperature_k: float,
    power_law_index: float = MRN_POWER_LAW_INDEX,
    min_radius_micron: float = MRN_MIN_RADIUS_MICRON,
    points_per_decade: int = 48,
) -> list[float]:
    """Return the BP/RP dimming ratio of a power-law size distribution, per maximum radius.

    Grains follow dn/da proportional to a^-p from the minimum radius to each maximum
    radius. The extinction in a band is the size integral of pi a^2 Q_ext weighted by dn/da;
    band averaging and size integration commute, so each radius is band-averaged once and
    the integral runs on a logarithmic grid (da = a d ln a).
    """
    if not max_radii_micron or min(max_radii_micron) <= min_radius_micron:
        raise ValueError("every maximum radius must exceed the minimum radius")
    if points_per_decade < 1:
        raise ValueError("points_per_decade must be positive")
    decades = math.log10(max(max_radii_micron) / min_radius_micron)
    steps = max(2, math.ceil(decades * points_per_decade) + 1)
    # Each maximum radius is a grid node, so that truncation does not depend on the grid.
    radii = np.union1d(
        np.geomspace(min_radius_micron, max(max_radii_micron), steps), np.asarray(max_radii_micron)
    )
    weights = radii ** (3.0 - power_law_index)
    bp_extinction = np.array(
        [band_extinction(a, refractive_index, bp, temperature_k) for a in radii]
    )
    rp_extinction = np.array(
        [band_extinction(a, refractive_index, rp, temperature_k) for a in radii]
    )
    slopes: list[float] = []
    for max_radius in max_radii_micron:
        inside = radii <= max_radius * (1 + 1e-9)
        slopes.append(
            float(
                np.trapezoid(weights[inside] * bp_extinction[inside], np.log(radii[inside]))
                / np.trapezoid(weights[inside] * rp_extinction[inside], np.log(radii[inside]))
            )
        )
    return slopes
