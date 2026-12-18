"""Gaia stars in the two possible fields of the Wow! signal (pure, exploratory strand).

The Wow! signal arrived on 16 August 1977 from one of two adjacent fields, one per Big Ear
feed horn (Méndez et al. 2025, arXiv:2508.10657, Table 4). This module holds the fields,
the inverse SETI ellipsoid problem (arrival date and direction known, star distance
unknown) and helpers to read 3D reddening profiles. ADR 0007 classifies the strand as
exploratory: nothing here is pre-registered.
"""

import math
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike

from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    LIGHT_YEARS_PER_PARSEC,
    BoolArray,
    FloatArray,
    SourceEvent,
    angular_separation_rad,
)


def julian_date(year: int, month: int, day: float) -> float:
    """Julian date at 0 h UT of a calendar date (Meeus 1998, Astronomical Algorithms, ch. 7).

    Dates before 15 October 1582 are in the Julian calendar, later ones in the Gregorian
    calendar, as in historical records of supernovae and novae.
    """
    if not 1 <= month <= 12 or not 1.0 <= day < 32.0:
        raise ValueError("month must lie in 1..12 and day in [1, 32)")
    if month <= 2:
        year, month = year - 1, month + 12
    gregorian = (year, month, day) >= (1582, 10, 15)
    century = math.floor(year / 100)
    correction = 2 - century + math.floor(century / 4) if gregorian else 0
    return (
        math.floor(365.25 * (year + 4716))
        + math.floor(30.6001 * (month + 1))
        + day
        + correction
        - 1524.5
    )


# Arrival of the Wow! signal: 15 August 1977 22:16:01 EST = 16 August 1977 03:16:01 UTC
# (Méndez et al. 2025, Table 4). UTC minus TCB (about a minute) is irrelevant here.
WOW_ARRIVAL_JD: Final = julian_date(1977, 8, 16) + (3.0 + 16.0 / 60.0 + 1.0 / 3600.0) / 24.0

# Field size: the revised right ascensions are known to +/- 3 s of time, about 0.7' at this
# declination, and the beam is about 8' wide in right ascension (Méndez et al. 2025,
# section 5), hence +/- 5' on the sky; declination stays uncertain by +/- 20' (same paper).
FIELD_HALF_WIDTH_RA_ARCMIN: Final = 5.0
FIELD_HALF_HEIGHT_DEC_ARCMIN: Final = 20.0


@dataclass(frozen=True, slots=True)
class WowField:
    """One of the two possible fields of the Wow! signal (J2000 centre)."""

    name: str
    ra_deg: float
    dec_deg: float

    def bounds_deg(self) -> tuple[float, float, float, float]:
        """Return (ra_min, ra_max, dec_min, dec_max) of the field box."""
        half_ra = FIELD_HALF_WIDTH_RA_ARCMIN / 60.0 / math.cos(math.radians(self.dec_deg))
        half_dec = FIELD_HALF_HEIGHT_DEC_ARCMIN / 60.0
        return (
            self.ra_deg - half_ra,
            self.ra_deg + half_ra,
            self.dec_deg - half_dec,
            self.dec_deg + half_dec,
        )

    def contains(self, ra_deg: ArrayLike, dec_deg: ArrayLike) -> BoolArray:
        """Whether positions lie inside the field box."""
        ra = np.asarray(ra_deg, dtype=np.float64)
        dec = np.asarray(dec_deg, dtype=np.float64)
        ra_min, ra_max, dec_min, dec_max = self.bounds_deg()
        return (ra >= ra_min) & (ra <= ra_max) & (dec >= dec_min) & (dec <= dec_max)


def _hours(hours: float, minutes: float, seconds: float) -> float:
    return (hours + minutes / 60.0 + seconds / 3600.0) * 15.0


def _degrees(sign: float, degrees: float, minutes: float, seconds: float) -> float:
    return sign * (degrees + minutes / 60.0 + seconds / 3600.0)


# Revised positions of the positive (east) and negative (west) horns, J2000
# (Méndez et al. 2025, Table 4).
WOW_FIELDS: Final = (
    WowField("east", _hours(19, 25, 2.0), _degrees(-1, 26, 57, 18.0)),
    WowField("west", _hours(19, 27, 55.0), _degrees(-1, 26, 57, 13.0)),
)


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    """A source event seen from Earth, with the uncertainty of its Earth date."""

    event: SourceEvent
    earth_epoch_error_year: float
    reference: str


def _event(
    name: str,
    ra_deg: float,
    dec_deg: float,
    distance: tuple[float, float],
    date: tuple[int, int, int],
    reference: str,
    epoch_error_year: float = 0.0,
) -> HistoricalEvent:
    source = SourceEvent(name, ra_deg, dec_deg, distance[0], distance[1], julian_date(*date))
    return HistoricalEvent(source, epoch_error_year, reference)


_NILIPOUR = "Nilipour et al. 2023, AJ 166, 79, Table 1"
_BAILER_JONES = "Bailer-Jones et al. 2021, AJ 161, 147"
_DUERBECK = "Duerbeck 1987, Space Sci. Rev. 45, 1"

# Source events tested against the Wow! arrival. Supernova dates follow Nilipour et al.
# 2023 where the repository already uses them (replication.py), Stephenson & Green 2002
# (Historical Supernovae and their Remnants) otherwise; nova dates are discovery dates
# (Duerbeck 1987). A date wrong by ten days moves a target distance by less than 0.01 pc.
# Nova distances are the Bailer-Jones et al. 2021 geometric distances of their Gaia DR3
# counterparts, the error being half the 16-84 % interval.
WOW_SOURCE_EVENTS: Final = (
    _event(
        "SN 1006",
        _hours(15, 2, 48.4),
        _degrees(-1, 41, 54, 42.0),
        (2_180.0, 80.0),
        (1006, 5, 1),
        "distance Winkler et al. 2003, ApJ 585, 324",
    ),
    _event(
        "SN 1054",
        _hours(5, 34, 31.94),
        _degrees(1, 22, 0, 52.2),
        # Crab pulsar photogeometric distance 1899 pc, 16-84 % interval 1712-2193 pc.
        (1_899.34, 240.6),
        (1054, 7, 4),
        f"distance {_BAILER_JONES} (Crab pulsar); date {_NILIPOUR}",
    ),
    _event(
        "SN 1181",
        _hours(0, 53, 11.2),
        _degrees(1, 67, 30, 2.0),
        (2_300.0, 140.0),
        (1181, 8, 6),
        "remnant Pa 30, distance Ritter et al. 2021, ApJL 918, L33",
    ),
    _event(
        "SN 1572",
        _hours(0, 25, 19.9),
        _degrees(1, 64, 8, 18.0),
        # 8970 ly; +/- 1 kpc covers 2.5-3.0 kpc (Tian & Leahy 2011, ApJL 729, L15) and
        # 4 +/- 1 kpc (Hayato et al. 2010, ApJ 725, 894).
        (8_970.0 / LIGHT_YEARS_PER_PARSEC, 1_000.0),
        (1572, 11, 2),
        f"distance and date {_NILIPOUR}",
    ),
    _event(
        "SN 1604",
        _hours(17, 30, 41.3),
        _degrees(-1, 21, 29, 29.0),
        # 16600 ly; error from 5.1 (+0.8, -0.7) kpc (Sankrit et al. 2016, ApJ 817, 36).
        (16_600.0 / LIGHT_YEARS_PER_PARSEC, 750.0),
        (1604, 10, 9),
        f"distance and date {_NILIPOUR}",
    ),
    _event(
        "Cas A",
        _hours(23, 23, 24.0),
        _degrees(1, 58, 48, 54.0),
        (3_400.0, 300.0),
        # Explosion seen from Earth in 1671.3 +/- 0.9 (Fesen et al. 2006, ApJ 645, 283).
        (1671, 4, 21),
        "distance Reed et al. 1995, ApJ 440, 706; date Fesen et al. 2006",
        epoch_error_year=0.9,
    ),
    _event(
        "T CrB 1866",
        _hours(15, 59, 30.16),
        _degrees(1, 25, 55, 12.6),
        (887.0, 23.6),
        (1866, 5, 12),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "GK Per 1901",
        _hours(3, 31, 12.01),
        _degrees(1, 43, 54, 15.4),
        (429.5, 6.1),
        (1901, 2, 21),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "V603 Aql 1918",
        _hours(18, 48, 54.64),
        _degrees(1, 0, 35, 2.9),
        (315.4, 3.3),
        (1918, 6, 8),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "RR Pic 1925",
        _hours(6, 35, 36.07),
        _degrees(-1, 62, 38, 24.3),
        (491.8, 4.5),
        (1925, 5, 25),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "DQ Her 1934",
        _hours(18, 7, 30.25),
        _degrees(1, 45, 51, 32.1),
        (491.1, 3.8),
        (1934, 12, 13),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "CP Pup 1942",
        _hours(8, 11, 46.02),
        _degrees(-1, 35, 21, 5.2),
        (757.3, 9.3),
        (1942, 11, 8),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "T CrB 1946",
        _hours(15, 59, 30.16),
        _degrees(1, 25, 55, 12.6),
        (887.0, 23.6),
        (1946, 2, 9),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "HR Del 1967",
        _hours(20, 42, 20.34),
        _degrees(1, 19, 9, 39.2),
        (867.7, 17.5),
        (1967, 7, 8),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
    _event(
        "V1500 Cyg 1975",
        _hours(21, 11, 36.59),
        _degrees(1, 48, 9, 2.0),
        (1_567.4, 230.7),
        (1975, 8, 29),
        f"distance {_BAILER_JONES}; date {_DUERBECK}",
    ),
)


def target_distance_ly(delay_year: float, separation_rad: float, event_distance_ly: float) -> float:
    """Distance d on a line of sight whose crossing delay equals ``delay_year``.

    Inverse of ``ellipsoid.crossing_delay_year``: d + d1 - D = k with
    d1^2 = D^2 + d^2 - 2 D d cos theta gives d = (k^2 + 2 k D) / (2 (k + D (1 - cos theta))),
    with 1 - cos theta written 2 sin^2(theta / 2) to stay accurate at small angles.
    """
    if delay_year <= 0.0 or event_distance_ly <= 0.0:
        raise ValueError("the delay and the event distance must be positive")
    one_minus_cos = 2.0 * math.sin(separation_rad / 2.0) ** 2
    return (delay_year**2 + 2.0 * delay_year * event_distance_ly) / (
        2.0 * (delay_year + event_distance_ly * one_minus_cos)
    )


@dataclass(frozen=True, slots=True)
class TargetDistance:
    """Distance (pc) at which a field star would be heard at the Wow! arrival, one sigma."""

    distance_pc: float
    error_pc: float


def wow_target_distance(
    historical: HistoricalEvent, field: WowField, arrival_jd: float = WOW_ARRIVAL_JD
) -> TargetDistance:
    """Target distance of a field for an event, with first-order error from D and the date.

    The sender is assumed to transmit as soon as it sees the event; a reaction time would
    shorten the delay and is not modelled (ADR 0007).
    """
    event = historical.event
    separation = float(
        angular_separation_rad(field.ra_deg, field.dec_deg, event.ra_deg, event.dec_deg)
    )
    delay = (arrival_jd - event.earth_epoch_jd) / DAYS_PER_JULIAN_YEAR
    event_ly = event.distance_pc * LIGHT_YEARS_PER_PARSEC
    distance = target_distance_ly(delay, separation, event_ly)
    # Central differences: the closed form is smooth, so steps of 1e-4 relative suffice.
    step_distance = 1e-4 * event_ly
    step_delay = 1e-4 * delay
    by_distance = (
        target_distance_ly(delay, separation, event_ly + step_distance)
        - target_distance_ly(delay, separation, event_ly - step_distance)
    ) / (2.0 * step_distance)
    by_delay = (
        target_distance_ly(delay + step_delay, separation, event_ly)
        - target_distance_ly(delay - step_delay, separation, event_ly)
    ) / (2.0 * step_delay)
    error = math.hypot(
        by_distance * event.distance_error_pc * LIGHT_YEARS_PER_PARSEC,
        by_delay * historical.earth_epoch_error_year,
    )
    return TargetDistance(distance / LIGHT_YEARS_PER_PARSEC, error / LIGHT_YEARS_PER_PARSEC)


def overlaps_target(
    target: TargetDistance, distance_low_pc: ArrayLike, distance_high_pc: ArrayLike
) -> BoolArray:
    """Whether each star's distance interval meets the target +/- one sigma."""
    low = np.asarray(distance_low_pc, dtype=np.float64)
    high = np.asarray(distance_high_pc, dtype=np.float64)
    return (high >= target.distance_pc - target.error_pc) & (
        low <= target.distance_pc + target.error_pc
    )


def chance_hit_probability(
    star_distances_pc: ArrayLike,
    half_width_pc: float,
    start_pc: float,
    stop_pc: float,
    steps: int = 2_000,
) -> float:
    """Fraction of windows +/- ``half_width_pc`` centred in [start, stop] holding a star.

    It measures how often a target interval of that width would meet a precisely placed
    field star by chance, whatever the event.
    """
    if half_width_pc <= 0.0 or stop_pc <= start_pc or steps < 2:
        raise ValueError("need a positive half width, an increasing range and two steps")
    distances = np.sort(np.asarray(star_distances_pc, dtype=np.float64))
    centres = np.linspace(start_pc, stop_pc, steps)
    first = np.searchsorted(distances, centres - half_width_pc, side="left")
    last = np.searchsorted(distances, centres + half_width_pc, side="right")
    return float(np.mean(last > first))


# Solar-type dwarfs: G0V to G9V effective temperatures span about 5300-6000 K (Pecaut &
# Mamajek 2013, ApJS 208, 9, Table 5); log g >= 4.0 keeps the main sequence.
SOLAR_TYPE_TEFF_K: Final = (5_300.0, 6_000.0)
SOLAR_TYPE_MIN_LOGG: Final = 4.0


def is_solar_type(teff_k: ArrayLike, logg: ArrayLike) -> BoolArray:
    """Whether stars are G dwarfs; missing parameters (NaN) give False."""
    teff = np.asarray(teff_k, dtype=np.float64)
    gravity = np.asarray(logg, dtype=np.float64)
    return (
        (teff >= SOLAR_TYPE_TEFF_K[0])
        & (teff <= SOLAR_TYPE_TEFF_K[1])
        & (gravity >= SOLAR_TYPE_MIN_LOGG)
    )


# Bayestar19 reddening profiles have 31 distance-modulus bins from 4 to 19 mag in steps of
# 0.5 mag (Green et al. 2019, ApJ 887, 93).
BAYESTAR_DISTANCE_MODULI: Final = np.arange(4.0, 19.0 + 0.25, 0.5)


def distance_from_modulus_pc(distance_modulus: ArrayLike) -> FloatArray:
    """Distance in parsecs of a distance modulus (m - M = 5 log10(d / 10 pc))."""
    return 10.0 ** (np.asarray(distance_modulus, dtype=np.float64) / 5.0 + 1.0)


@dataclass(frozen=True, slots=True)
class ReddeningStep:
    """Largest rise of cumulative reddening between two bins, inside the reliable range."""

    near_pc: float
    far_pc: float
    rise_mag: float
    total_mag: float


def largest_reddening_step(
    cumulative_reddening: ArrayLike, reliable_min_modulus: float, reliable_max_modulus: float
) -> ReddeningStep:
    """Find the bin pair where a Bayestar profile rises most, within its reliable range."""
    reddening = np.asarray(cumulative_reddening, dtype=np.float64)
    if reddening.shape != BAYESTAR_DISTANCE_MODULI.shape:
        raise ValueError(f"expected {BAYESTAR_DISTANCE_MODULI.size} reddening bins")
    rises = np.diff(reddening)
    near_moduli = BAYESTAR_DISTANCE_MODULI[:-1]
    reliable = (near_moduli >= reliable_min_modulus) & (
        BAYESTAR_DISTANCE_MODULI[1:] <= reliable_max_modulus
    )
    if not np.any(reliable):
        raise ValueError("no bin pair lies inside the reliable distance range")
    index = int(np.flatnonzero(reliable)[np.argmax(rises[reliable])])
    near, far = distance_from_modulus_pc(BAYESTAR_DISTANCE_MODULI[index : index + 2])
    return ReddeningStep(float(near), float(far), float(rises[index]), float(reddening[-1]))
