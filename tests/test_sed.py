import numpy as np
import pytest

from dyson_swarm_search.sed import (
    STEFAN_BOLTZMANN_CONSTANT,
    blackbody_luminosity_density,
    magnitude_excess,
    planck_radiance,
    swarm_luminosity_density,
)

WAVELENGTHS_M = np.geomspace(1e-8, 1e-2, 200_000)
G_BAND_M = 0.64e-6
W4_BAND_M = 22e-6


def test_stefan_boltzmann_constant_matches_codata() -> None:
    assert pytest.approx(5.670374419e-8, rel=1e-9) == STEFAN_BOLTZMANN_CONSTANT


def test_wien_peak_of_a_sun_like_star() -> None:
    radiance = planck_radiance(WAVELENGTHS_M, 5772.0)
    peak_m = WAVELENGTHS_M[np.argmax(radiance)]
    # Wien displacement constant b = 2.897771955e-3 m K (CODATA 2018).
    assert peak_m == pytest.approx(2.897771955e-3 / 5772.0, rel=1e-3)


@pytest.mark.parametrize("covering_fraction", [0.0, 0.1, 0.5, 1.0])
def test_swarm_conserves_stellar_luminosity(covering_fraction: float) -> None:
    density = swarm_luminosity_density(WAVELENGTHS_M, 3500.0, 200.0, covering_fraction)
    assert np.trapezoid(density, WAVELENGTHS_M) == pytest.approx(1.0, rel=1e-3)


def test_blackbody_luminosity_density_integrates_to_one() -> None:
    density = blackbody_luminosity_density(WAVELENGTHS_M, 300.0)
    assert np.trapezoid(density, WAVELENGTHS_M) == pytest.approx(1.0, rel=1e-3)


def test_no_swarm_means_no_excess() -> None:
    excess = magnitude_excess([G_BAND_M, W4_BAND_M], 3500.0, 200.0, 0.0)
    assert excess == pytest.approx([0.0, 0.0], abs=1e-12)


def test_swarm_dims_optical_and_brightens_mid_infrared() -> None:
    optical, mid_infrared = magnitude_excess([G_BAND_M, W4_BAND_M], 3500.0, 200.0, 0.1)
    # In the optical the 200 K component is negligible: dimming is -2.5 log10(1 - 0.1).
    assert optical == pytest.approx(-2.5 * np.log10(0.9), rel=1e-6)
    assert mid_infrared < -1.0


@pytest.mark.parametrize(
    ("wavelength", "temperature"), [([1e-6], 0.0), ([0.0], 300.0), ([-1e-6], 300.0)]
)
def test_planck_rejects_non_physical_inputs(wavelength: list[float], temperature: float) -> None:
    with pytest.raises(ValueError, match="positive"):
        planck_radiance(wavelength, temperature)


def test_covering_fraction_must_be_a_fraction() -> None:
    with pytest.raises(ValueError, match="covering_fraction"):
        swarm_luminosity_density([1e-6], 3500.0, 200.0, 1.5)
