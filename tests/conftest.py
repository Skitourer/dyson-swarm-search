import numpy as np
import pytest
from astropy.table import Table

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


def make_epoch_table(source_id: int, rng: np.random.Generator) -> Table:
    """Return fictitious long-format epoch photometry like Gaia DataLink serves it."""
    light_curve = make_light_curve(rng, dip_depth=0.05, dip_every=4)
    rows: dict[str, list[object]] = {
        name: []
        for name in (
            "source_id",
            "transit_id",
            "band",
            "time",
            "flux",
            "flux_error",
            "rejected_by_photometry",
        )
    }
    for index, time in enumerate(light_curve.times_day):
        for band, flux in (
            ("G", light_curve.g_flux[index]),
            ("BP", light_curve.bp_flux[index]),
            ("RP", light_curve.rp_flux[index]),
        ):
            rows["source_id"].append(source_id)
            rows["transit_id"].append(index)
            rows["band"].append(band)
            rows["time"].append(time)
            rows["flux"].append(flux)
            rows["flux_error"].append(0.002)
            rows["rejected_by_photometry"].append(False)
    return Table(rows)
