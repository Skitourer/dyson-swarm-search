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
    """Return fictitious epoch photometry as the archive module caches it.

    Same layout as the Gaia DataLink DATAMODEL_STANDARD structure, with the per-CCD flags
    already split into one column per CCD.
    """
    light_curve = make_light_curve(rng, dip_depth=0.05, dip_every=4)
    size = len(light_curve.times_day)
    columns: dict[str, object] = {
        "transit_id": np.arange(size, dtype=np.int64),
        "g_n_obs": np.full(size, 9),
        "g_obs_time": light_curve.times_day,
        "g_flux": light_curve.g_flux,
        "g_flux_error": light_curve.g_flux_error,
        "bp_obs_time": light_curve.times_day,
        "bp_flux": light_curve.bp_flux,
        "rp_obs_time": light_curve.times_day,
        "rp_flux": light_curve.rp_flux,
    }
    for index in range(12):
        columns[f"phot_ccd_proc_flags_{index}"] = np.zeros(size, dtype=np.int16)
    columns["source_id"] = np.full(size, source_id, dtype=np.int64)
    return Table(columns)


def make_dr3_epoch_table(source_id: int, rng: np.random.Generator) -> Table:
    """Return fictitious Gaia DR3 epoch photometry as DataLink serves it since DR4.

    One row per transit, DR3 column names (Gaia DR3 documentation, section 20.7.1).
    """
    light_curve = make_light_curve(rng, dip_depth=0.05, dip_every=4)
    size = len(light_curve.times_day)
    return Table(
        {
            "transit_id": np.arange(size, dtype=np.int64),
            "g_transit_time": light_curve.times_day,
            "g_transit_flux": light_curve.g_flux,
            "g_transit_flux_error": light_curve.g_flux_error,
            "bp_obs_time": light_curve.times_day,
            "bp_flux": light_curve.bp_flux,
            "rp_obs_time": light_curve.times_day,
            "rp_flux": light_curve.rp_flux,
            "variability_flag_g_reject": np.zeros(size, dtype=bool),
            "variability_flag_bp_reject": np.zeros(size, dtype=bool),
            "variability_flag_rp_reject": np.zeros(size, dtype=bool),
            "rejected_by_photometry": np.zeros(size, dtype=bool),
            "source_id": np.full(size, source_id, dtype=np.int64),
        }
    )


def make_long_epoch_table(source_id: int, rng: np.random.Generator) -> Table:
    """Return fictitious epoch photometry in the retired INDIVIDUAL structure (long format)."""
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


def star_rows(source_ids: list[int], rng: np.random.Generator) -> Table:
    """Return fictitious Gaia + AllWISE rows of stars that all match each other."""
    size = len(source_ids)
    w1 = rng.normal(11.0, 0.3, size)
    return Table(
        {
            "source_id": source_ids,
            "parallax": np.full(size, 10.0),
            "parallax_over_error": np.full(size, 50.0),
            "ruwe": np.full(size, 1.0),
            "ecl_lat": -30.0 + rng.uniform(-1, 1, size),
            "phot_g_n_obs": 400.0 + rng.uniform(-20, 20, size),
            "phot_g_mean_mag": 15.0 + rng.uniform(-0.3, 0.3, size),
            "phot_bp_mean_mag": np.full(size, 17.0),
            "phot_rp_mean_mag": np.full(size, 14.5),
            # Isolated-star value of the BP/RP excess factor at BP-RP = 2.5.
            "phot_bp_rp_excess_factor": np.full(size, 1.4066),
            "w1mpro": w1,
            "w1mpro_error": np.full(size, 0.02),
            "w3mpro": w1 - 0.2 + rng.normal(0, 0.03, size),
            "w3mpro_error": np.full(size, 0.03),
            "w4mpro": w1 - 0.3 + rng.normal(0, 0.05, size),
            "w4mpro_error": np.full(size, 0.05),
            "cc_flags": ["0000"] * size,
            "ext_flag": np.zeros(size, dtype=np.int64),
        }
    )
