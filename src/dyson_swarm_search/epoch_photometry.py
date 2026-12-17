"""Conversion of Gaia epoch photometry tables into light curves (pure).

Gaia DataLink serves the ``EPOCH_PHOTOMETRY`` product in the ``DATAMODEL_STANDARD``
structure: one row per transit with G, BP and RP side by side (Gaia DR4 documentation,
release 1.0, section 25.12.1). Gaia DR3 light curves come in the same structure but with
the DR3 column names (Gaia DR3 documentation, section 20.7.1). Light curves cached earlier
came in the retired ``INDIVIDUAL`` structure: one row per band and transit (same DR3
section). All three are read.
"""

from collections.abc import Mapping
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.variability import LightCurve

LONG_FORMAT_COLUMNS = (
    "transit_id",
    "band",
    "time",
    "flux",
    "flux_error",
    "rejected_by_photometry",
)


WIDE_FORMAT_COLUMNS = (
    "transit_id",
    "g_n_obs",
    "g_obs_time",
    "g_flux",
    "g_flux_error",
    "bp_flux",
    "rp_flux",
)

DR3_FORMAT_COLUMNS = (
    "transit_id",
    "g_transit_time",
    "g_transit_flux",
    "g_transit_flux_error",
    "bp_flux",
    "rp_flux",
    "rejected_by_photometry",
)

# phot_ccd_proc_flags holds one short per CCD in the order SM, AF1-9, BP, RP (Gaia DR4
# documentation, release 1.0, section 25.12.1). The cache stores it as one column per CCD.
CCD_FLAG_COLUMN: Final = "phot_ccd_proc_flags_{index}"
BP_CCD_INDEX: Final = 10
RP_CCD_INDEX: Final = 11
# Bit 6: CCD transit excluded from the mean source photometry by pre-filtering on its
# acquisition and processing flags, the DR4 counterpart of DR3's rejected_by_photometry.
# Bit 7 (outlier rejection) is deliberately ignored: a deep dip is exactly such an outlier.
PREFILTER_EXCLUDED_BIT: Final = 1 << 6


def light_curve_from_epoch_rows(columns: Mapping[str, ArrayLike]) -> LightCurve:
    """Convert Gaia epoch photometry, in either structure, into a light curve.

    Transits rejected by the Gaia photometric processing, or missing one of the three bands,
    are dropped so that colour statistics always compare simultaneous measurements.
    """
    if "band" in columns:
        return _light_curve_from_long_rows(columns)
    if "g_transit_time" in columns:
        return _light_curve_from_dr3_rows(columns)
    return _light_curve_from_wide_rows(columns)


def _light_curve_from_wide_rows(columns: Mapping[str, ArrayLike]) -> LightCurve:
    flag_columns = [CCD_FLAG_COLUMN.format(index=index) for index in (BP_CCD_INDEX, RP_CCD_INDEX)]
    missing = [name for name in (*WIDE_FORMAT_COLUMNS, *flag_columns) if name not in columns]
    if missing:
        raise ValueError(f"epoch photometry is missing columns: {missing}")

    g_flux = np.asarray(columns["g_flux"], dtype=np.float64)
    bp_flux = np.asarray(columns["bp_flux"], dtype=np.float64)
    rp_flux = np.asarray(columns["rp_flux"], dtype=np.float64)
    bp_flags, rp_flags = (np.asarray(columns[name], dtype=np.int64) for name in flag_columns)
    # g_n_obs = 0 means every AF CCD flux of the transit was discarded (DR4 documentation).
    usable = (
        (np.asarray(columns["g_n_obs"], dtype=np.int64) > 0)
        & (bp_flags & PREFILTER_EXCLUDED_BIT == 0)
        & (rp_flags & PREFILTER_EXCLUDED_BIT == 0)
        & _positive(g_flux)
        & _positive(bp_flux)
        & _positive(rp_flux)
    )
    order = np.argsort(np.asarray(columns["transit_id"], dtype=np.int64)[usable], kind="stable")
    return LightCurve(
        times_day=np.asarray(columns["g_obs_time"], dtype=np.float64)[usable][order],
        g_flux=g_flux[usable][order],
        g_flux_error=np.asarray(columns["g_flux_error"], dtype=np.float64)[usable][order],
        bp_flux=bp_flux[usable][order],
        rp_flux=rp_flux[usable][order],
    )


def _light_curve_from_dr3_rows(columns: Mapping[str, ArrayLike]) -> LightCurve:
    missing = [name for name in DR3_FORMAT_COLUMNS if name not in columns]
    if missing:
        raise ValueError(f"epoch photometry is missing columns: {missing}")

    g_flux = np.asarray(columns["g_transit_flux"], dtype=np.float64)
    bp_flux = np.asarray(columns["bp_flux"], dtype=np.float64)
    rp_flux = np.asarray(columns["rp_flux"], dtype=np.float64)
    # Same rule as the INDIVIDUAL structure: transits rejected by the photometric processing
    # are dropped; BP and RP fluxes rejected or unavailable are already NaN (Gaia DR3
    # documentation, section 20.7.1). The variability_flag_*_reject columns are deliberately
    # ignored, like DR4 bit 7: they mark outliers, and a deep dip is exactly such an outlier.
    usable = (
        ~np.asarray(columns["rejected_by_photometry"], dtype=bool)
        & _positive(g_flux)
        & _positive(bp_flux)
        & _positive(rp_flux)
    )
    order = np.argsort(np.asarray(columns["transit_id"], dtype=np.int64)[usable], kind="stable")
    return LightCurve(
        times_day=np.asarray(columns["g_transit_time"], dtype=np.float64)[usable][order],
        g_flux=g_flux[usable][order],
        g_flux_error=np.asarray(columns["g_transit_flux_error"], dtype=np.float64)[usable][order],
        bp_flux=bp_flux[usable][order],
        rp_flux=rp_flux[usable][order],
    )


def _positive(values: NDArray[np.float64]) -> NDArray[np.bool_]:
    with np.errstate(invalid="ignore"):
        return np.isfinite(values) & (values > 0)


def _light_curve_from_long_rows(columns: Mapping[str, ArrayLike]) -> LightCurve:
    missing = [name for name in LONG_FORMAT_COLUMNS if name not in columns]
    if missing:
        raise ValueError(f"epoch photometry is missing columns: {missing}")

    transit_ids = np.asarray(columns["transit_id"], dtype=np.int64)
    bands = np.asarray(columns["band"]).astype(str)
    times = np.asarray(columns["time"], dtype=np.float64)
    fluxes = np.asarray(columns["flux"], dtype=np.float64)
    errors = np.asarray(columns["flux_error"], dtype=np.float64)
    rejected = np.asarray(columns["rejected_by_photometry"], dtype=bool)
    usable = ~rejected & np.isfinite(fluxes) & (fluxes > 0)

    per_band = {
        band: _band_values(transit_ids, bands, usable, band, times, fluxes, errors)
        for band in ("G", "BP", "RP")
    }
    common = sorted(set(per_band["G"]) & set(per_band["BP"]) & set(per_band["RP"]))
    return LightCurve(
        times_day=np.array([per_band["G"][t][0] for t in common]),
        g_flux=np.array([per_band["G"][t][1] for t in common]),
        g_flux_error=np.array([per_band["G"][t][2] for t in common]),
        bp_flux=np.array([per_band["BP"][t][1] for t in common]),
        rp_flux=np.array([per_band["RP"][t][1] for t in common]),
    )


def _band_values(
    transit_ids: NDArray[np.int64],
    bands: NDArray[np.str_],
    usable: NDArray[np.bool_],
    band: str,
    times: NDArray[np.float64],
    fluxes: NDArray[np.float64],
    errors: NDArray[np.float64],
) -> dict[int, tuple[float, float, float]]:
    selected = usable & (bands == band)
    return {
        int(transit_id): (float(time), float(flux), float(error))
        for transit_id, time, flux, error in zip(
            transit_ids[selected], times[selected], fluxes[selected], errors[selected], strict=True
        )
    }
