"""Replication of the Gaia DR3 SETI ellipsoid targets of Nilipour et al. 2023 (pure).

SETI ellipsoid research plan, step 5. Nilipour et al. (2023, AJ 166, 79) found 465 Gaia
DR3 variable stars whose ellipsoid crossing time, with its error, lies in the DR3 window:
217 for SN 1987A, 121 for SN 1604, 119 for SN 1572 and 8 for SN 1054 (their section 3 and
figure 6). Their rule, read in their code (``ellipsoid.crossErrorEllipsoid``, Zenodo
release v1 of github.com/anilipour/Gaia-DR3-Time-Domain-SETI), keeps a star when

    t_x - e >= (start - t0) - tol  and  t_x + e < (end - t0) + tol

with t_x the crossing delay in Julian years, e = (r_hi - r_lo) / 2 the half-width of the
Bailer-Jones et al. (2021) photogeometric distance interval in light years, used directly
as a time error, and tol = 0.1 year. This module reproduces that rule and their constants,
so a mismatch with the published table points at the geometry, not at a choice of ours.
"""

import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from astropy.time import Time
from erfa import ErfaWarning  # pyerfa: required by astropy, which recommends this import
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    DR3_END_GAIA_TIME,
    DR3_START_GAIA_TIME,
    GAIA_TIME_ZERO_JD,
    LIGHT_YEARS_PER_PARSEC,
    SourceEvent,
)

BoolArray = NDArray[np.bool_]

# Tolerance of their selection, in years (their notebook All_SN_Ellipsoid, ``tol = 0.1``).
NILIPOUR_TOLERANCE_YEAR: Final = 0.1


@dataclass(frozen=True, slots=True)
class NilipourEvent:
    """A source event as set in the code of Nilipour et al. 2023.

    Positions were resolved by name (astropy ``SkyCoord.from_name``) in their code; the
    replication resolves the same names. Dates are calendar dates at 00:00 UTC, read by
    astropy as proleptic Gregorian dates, as in their code.
    """

    label: str
    resolver_name: str
    distance_pc: float
    observation_date: str
    published_count: int

    def source_event(self, ra_deg: float, dec_deg: float) -> SourceEvent:
        """Return the event at a resolved position; its distance error plays no role here."""
        with warnings.catch_warnings():
            # ERFA calls years before 1960 "dubious" (no leap seconds then); the date is
            # still converted, as in their code, and the error of a minute is irrelevant.
            warnings.simplefilter("ignore", ErfaWarning)
            epoch_jd = float(Time(self.observation_date, scale="utc").jd)  # pyright: ignore[reportArgumentType]
        return SourceEvent(
            name=self.label,
            ra_deg=ra_deg,
            dec_deg=dec_deg,
            distance_pc=self.distance_pc,
            distance_error_pc=0.0,
            earth_epoch_jd=epoch_jd,
        )


# Distances and dates of their notebook All_SN_Ellipsoid: SN 1987A at 51.4 kpc (Panagia
# 1999); SN 1054 at the Bailer-Jones et al. 2021 photogeometric distance of the Crab
# pulsar, 1899.33655 pc; SN 1604 at 16,600 ly; SN 1572 at 8,970 ly. Their Table 1 lists
# other values for three of them (51.5, 1.93 and 5.1 kpc); the code is what produced the
# 465 targets. Published counts: their figure 6.
NILIPOUR_EVENTS: Final = (
    NilipourEvent("SN 1987A", "SN 1987A", 51_400.0, "1987-02-23", 217),
    NilipourEvent("SN 1604", "SN 1604", 16_600.0 / LIGHT_YEARS_PER_PARSEC, "1604-10-09", 121),
    NilipourEvent("SN 1572", "SN 1572", 8_970.0 / LIGHT_YEARS_PER_PARSEC, "1572-11-02", 119),
    NilipourEvent("SN 1054", "SN 1054", 1_899.336_55, "1054-07-04", 8),
)
NILIPOUR_TOTAL: Final = 465


def delay_bounds_year(
    event: SourceEvent,
    start_gaia_time: float = DR3_START_GAIA_TIME,
    end_gaia_time: float = DR3_END_GAIA_TIME,
    tolerance_year: float = NILIPOUR_TOLERANCE_YEAR,
) -> tuple[float, float]:
    """Delays (start - t0) - tol and (end - t0) + tol bounding their selection."""
    epoch = event.earth_epoch_jd - GAIA_TIME_ZERO_JD
    return (
        (start_gaia_time - epoch) / DAYS_PER_JULIAN_YEAR - tolerance_year,
        (end_gaia_time - epoch) / DAYS_PER_JULIAN_YEAR + tolerance_year,
    )


def nilipour_selection(
    delay_year: ArrayLike,
    distance_low_pc: ArrayLike,
    distance_high_pc: ArrayLike,
    bounds_year: tuple[float, float],
) -> BoolArray:
    """Their rule: t_x - e >= lower bound and t_x + e < upper bound, e in light years."""
    delay = np.asarray(delay_year, dtype=np.float64)
    error_ly = (
        (np.asarray(distance_high_pc, dtype=np.float64) - np.asarray(distance_low_pc))
        / 2
        * LIGHT_YEARS_PER_PARSEC
    )
    lower, upper = bounds_year
    return (delay - error_ly >= lower) & (delay + error_ly < upper)


def published_source_ids(columns: Mapping[str, NDArray[Any]]) -> NDArray[np.int64]:
    """Gaia DR3 source ids of the ellipsoid (not Seto) targets of their VizieR table.

    The table J/AJ/166/79 lists both methods with a boolean Seto flag (their Table 2,
    note f); the id column is recognised by name, the flag by a name starting with
    ``seto``.
    """
    id_names = [name for name in columns if name.lower() in {"source_id", "gaiadr3", "id"}]
    if len(id_names) != 1:
        raise ValueError(f"cannot tell the Gaia id column among {sorted(columns)}")
    ids = np.asarray(columns[id_names[0]], dtype=np.int64)
    seto_names = [name for name in columns if name.lower().startswith("seto")]
    if len(seto_names) > 1:
        raise ValueError(f"several Seto flag columns among {sorted(columns)}")
    if not seto_names:
        return ids
    flags = np.asarray(columns[seto_names[0]])
    is_seto = np.isin(np.char.lower(flags.astype(str)), ["true", "1", "t", "yes"])
    return ids[~is_seto]
