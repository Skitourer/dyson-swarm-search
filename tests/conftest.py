import numpy as np
import pytest

from dyson_swarm_search.variability import LightCurve

EPOCHS = 120


def make_light_curve(
    rng: np.random.Generator,
    dip_depth: float = 0.0,
    dip_every: int = 0,
    bp_over_rp_dimming: float = 1.0,
    sinusoid_amplitude: float = 0.0,
) -> LightCurve:
    """Build a fictitious Gaia-like light curve with optional dips or periodic signal."""
    times = np.sort(rng.uniform(0.0, 2000.0, EPOCHS))
    noise = rng.normal(0.0, 0.002, EPOCHS)
    signal = 1.0 + noise + sinusoid_amplitude * np.sin(2 * np.pi * times / 3.7)
    dimming_rp_mag = np.zeros(EPOCHS)
    if dip_every:
        dimming_rp_mag[::dip_every] = dip_depth
    g_flux = signal * 10 ** (-0.4 * dimming_rp_mag)
    rp_flux = signal * 10 ** (-0.4 * dimming_rp_mag)
    bp_flux = signal * 10 ** (-0.4 * dimming_rp_mag * bp_over_rp_dimming)
    return LightCurve(
        times_day=times,
        g_flux=g_flux,
        g_flux_error=np.full(EPOCHS, 0.002),
        bp_flux=bp_flux,
        rp_flux=rp_flux,
    )


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(seed=20261202)
