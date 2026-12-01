"""Conversion of Gaia epoch photometry tables into light curves (pure).

Gaia DataLink serves epoch photometry in long format, one row per band and transit, with the
columns used below (Gaia DR3 DataLink product ``EPOCH_PHOTOMETRY``, INDIVIDUAL structure).
"""

from collections.abc import Mapping

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.variability import LightCurve

REQUIRED_COLUMNS = (
    "transit_id",
    "band",
    "time",
    "flux",
    "flux_error",
    "rejected_by_photometry",
)


def light_curve_from_epoch_rows(columns: Mapping[str, ArrayLike]) -> LightCurve:
    """Pivot long-format epoch photometry into a light curve with simultaneous G, BP and RP.

    Transits rejected by the Gaia photometric processing, or missing one of the three bands,
    are dropped so that colour statistics always compare simultaneous measurements.
    """
    missing = [name for name in REQUIRED_COLUMNS if name not in columns]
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
