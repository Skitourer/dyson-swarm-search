"""Crossing dates of stars on the SETI ellipsoid of a source event (pure).

A civilisation that sends a signal as soon as it sees the source event is heard on Earth a
delay t_x = (d1 + d - D) / c after Earth saw the event, where d is the star's distance from
Earth, D the event's and d1 the event-star distance (Davenport et al. 2022, AJ 164, 117;
Nilipour et al. 2023, AJ 166, 79, section 3). Distances are in light years and delays in
Julian years, so c = 1. Dates are Gaia times: barycentric Julian date in TCB minus
2455197.5 (Gaia DR4 documentation); the difference between UTC on Earth and TCB at the
barycentre (minutes) is negligible against crossing-date uncertainties of months.
"""

import math
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]

# The parsec is 648000/pi astronomical units (IAU 2015 Resolution B2), the astronomical unit
# 149 597 870 700 m (IAU 2012 Resolution B2), and the light year the distance light travels
# in a Julian year of 365.25 days (IAU Style Manual, Wilkins 1989).
ASTRONOMICAL_UNIT_M: Final = 149_597_870_700.0
SPEED_OF_LIGHT_M_S: Final = 299_792_458.0
DAYS_PER_JULIAN_YEAR: Final = 365.25
PARSEC_M: Final = 648_000.0 / math.pi * ASTRONOMICAL_UNIT_M
LIGHT_YEAR_M: Final = SPEED_OF_LIGHT_M_S * DAYS_PER_JULIAN_YEAR * 86_400.0
LIGHT_YEARS_PER_PARSEC: Final = PARSEC_M / LIGHT_YEAR_M

# Gaia time is BJD(TCB) - 2455197.5 days (Gaia DR4 documentation, epoch photometry).
GAIA_TIME_ZERO_JD: Final = 2_455_197.5

# Gaia DR4 data collection: 25 July 2014 10:30 UTC to 20 January 2020 22:00 UTC (Gaia DR4
# page, cosmos.esa.int/web/gaia/dr4), as Gaia times.
DR4_START_GAIA_TIME: Final = 2_456_863.9375 - GAIA_TIME_ZERO_JD
DR4_END_GAIA_TIME: Final = 2_458_869.416_666_667 - GAIA_TIME_ZERO_JD

# Gaia DR3 data collection: 25 July 2014 10:30 UTC to 28 May 2017 08:44 UTC (Gaia DR3 page,
# cosmos.esa.int/web/gaia/dr3; the window of Nilipour et al. 2023), as Gaia times.
DR3_START_GAIA_TIME: Final = DR4_START_GAIA_TIME
DR3_END_GAIA_TIME: Final = 2_457_901.863_888_889 - GAIA_TIME_ZERO_JD

# Gaia time zero, JD 2455197.5, is the Julian epoch J2010.0.
GAIA_TIME_ZERO_JULIAN_EPOCH: Final = 2010.0

# 1/parallax is used only above this parallax signal-to-noise ratio: inverting the parallax
# is not trivial beyond a fractional error of about 20 % (Bailer-Jones 2015, PASP 127, 994);
# 10 keeps the bias small without a prior (SETI ellipsoid research plan, target selection).
MINIMUM_PARALLAX_OVER_ERROR: Final = 10.0

# A target's crossing date +/- this many sigma must lie inside the window (SETI ellipsoid
# research plan, target selection).
WINDOW_SIGMAS: Final = 2.0


@dataclass(frozen=True, slots=True)
class SourceEvent:
    """A conspicuous event used as a synchronisation signal, as seen from Earth."""

    name: str
    ra_deg: float
    dec_deg: float
    distance_pc: float
    distance_error_pc: float
    earth_epoch_jd: float

    def __post_init__(self) -> None:
        """Reject impossible geometry at the boundary."""
        if not -90.0 <= self.dec_deg <= 90.0:
            raise ValueError("declination must lie in [-90, 90] degrees")
        if self.distance_pc <= 0.0 or self.distance_error_pc < 0.0:
            raise ValueError("event distance must be positive and its error non-negative")


# SN 1987A: distance 51.4 +/- 1.2 kpc (Panagia 1999, IAU Symp. 190, 549), the value of
# Davenport et al. 2022 and Cabrales et al. 2024; J2000 position 05h35m27.99s -69d16m11.1s
# (SIMBAD, as resolved by Nilipour et al. 2023's code); Earth epoch the neutrino burst,
# 23 February 1987 07:35:35 UT (Hirata et al. 1987, PRL 58, 1490).
SN_1987A: Final = SourceEvent(
    name="SN 1987A",
    ra_deg=(5.0 + 35.0 / 60.0 + 27.99 / 3600.0) * 15.0,
    dec_deg=-(69.0 + 16.0 / 60.0 + 11.1 / 3600.0),
    distance_pc=51_400.0,
    distance_error_pc=1_200.0,
    earth_epoch_jd=2_446_849.5 + (7.0 + 35.0 / 60.0 + 35.0 / 3600.0) / 24.0,
)


@dataclass(frozen=True, slots=True)
class CrossingDates:
    """Crossing dates as Gaia times (days), with their one-sigma uncertainty."""

    gaia_time_day: FloatArray
    uncertainty_day: FloatArray


def angular_separation_rad(
    ra1_deg: ArrayLike, dec1_deg: ArrayLike, ra2_deg: ArrayLike, dec2_deg: ArrayLike
) -> FloatArray:
    """Great-circle separation, accurate at every angle (Vincenty formula)."""
    ra1, dec1, ra2, dec2 = (
        np.radians(np.asarray(value, dtype=np.float64))
        for value in (ra1_deg, dec1_deg, ra2_deg, dec2_deg)
    )
    delta_ra = ra2 - ra1
    numerator = np.hypot(
        np.cos(dec2) * np.sin(delta_ra),
        np.cos(dec1) * np.sin(dec2) - np.sin(dec1) * np.cos(dec2) * np.cos(delta_ra),
    )
    denominator = np.sin(dec1) * np.sin(dec2) + np.cos(dec1) * np.cos(dec2) * np.cos(delta_ra)
    return np.arctan2(numerator, denominator)


def _event_star_distance(
    distance: FloatArray, separation_rad: FloatArray, event_distance: float
) -> FloatArray:
    """Distance d1 between the event and the star (law of cosines)."""
    return np.sqrt(
        event_distance**2 + distance**2 - 2.0 * event_distance * distance * np.cos(separation_rad)
    )


def crossing_delay_year(
    distance_ly: ArrayLike, separation_rad: ArrayLike, event_distance_ly: float
) -> FloatArray:
    """Delay t_x = d1 + d - D in Julian years for distances in light years.

    d1 - D is computed as (d^2 - 2 D d cos theta) / (d1 + D): when D is much larger than d,
    the direct difference loses most significant digits.
    """
    distance = np.asarray(distance_ly, dtype=np.float64)
    separation = np.asarray(separation_rad, dtype=np.float64)
    if np.any(distance < 0.0) or event_distance_ly <= 0.0:
        raise ValueError("distances must be non-negative and the event distance positive")
    event_star = _event_star_distance(distance, separation, event_distance_ly)
    excess = (distance**2 - 2.0 * event_distance_ly * distance * np.cos(separation)) / (
        event_star + event_distance_ly
    )
    return excess + distance


def crossing_delay_uncertainty_year(
    distance_ly: ArrayLike,
    distance_error_ly: ArrayLike,
    separation_rad: ArrayLike,
    event_distance_ly: float,
    event_distance_error_ly: float,
) -> FloatArray:
    """First-order uncertainty of t_x from the star and event distances (independent errors).

    dt/dd = (d - D cos theta)/d1 + 1 and dt/dD = (D - d cos theta)/d1 - 1 (SETI ellipsoid
    research plan, geometry); the second is written as a difference over (d1 + D - d cos
    theta) to stay accurate when it is of order (d/D)^2.
    """
    distance = np.asarray(distance_ly, dtype=np.float64)
    distance_error = np.asarray(distance_error_ly, dtype=np.float64)
    separation = np.asarray(separation_rad, dtype=np.float64)
    event_star = _event_star_distance(distance, separation, event_distance_ly)
    cos_separation = np.cos(separation)
    along_event = event_distance_ly - distance * cos_separation
    # (D - d cos)^2 - d1^2 = -d^2 sin^2, hence
    # (D - d cos)/d1 - 1 = -d^2 sin^2 / (d1 (D - d cos + d1)).
    event_derivative = -((distance * np.sin(separation)) ** 2) / (
        event_star * (along_event + event_star)
    )
    star_derivative = (distance - event_distance_ly * cos_separation) / event_star + 1.0
    return np.hypot(star_derivative * distance_error, event_derivative * event_distance_error_ly)


def distance_from_parallax_pc(
    parallax_mas: ArrayLike, parallax_error_mas: ArrayLike
) -> tuple[FloatArray, FloatArray]:
    """Distance 1/parallax and its first-order error; refuses parallaxes below 10 sigma."""
    parallax = np.asarray(parallax_mas, dtype=np.float64)
    parallax_error = np.asarray(parallax_error_mas, dtype=np.float64)
    if np.any(parallax_error <= 0.0):
        raise ValueError("parallax errors must be positive")
    if np.any(parallax < MINIMUM_PARALLAX_OVER_ERROR * parallax_error):
        raise ValueError(
            f"1/parallax needs parallax over error of at least {MINIMUM_PARALLAX_OVER_ERROR:g}"
        )
    distance = 1_000.0 / parallax
    return distance, distance * parallax_error / parallax


def crossing_dates(
    ra_deg: ArrayLike,
    dec_deg: ArrayLike,
    parallax_mas: ArrayLike,
    parallax_error_mas: ArrayLike,
    event: SourceEvent,
) -> CrossingDates:
    """Crossing dates of stars from their Gaia position and parallax."""
    distance_pc, distance_error_pc = distance_from_parallax_pc(parallax_mas, parallax_error_mas)
    separation = angular_separation_rad(ra_deg, dec_deg, event.ra_deg, event.dec_deg)
    distance_ly = distance_pc * LIGHT_YEARS_PER_PARSEC
    event_distance_ly = event.distance_pc * LIGHT_YEARS_PER_PARSEC
    delay = crossing_delay_year(distance_ly, separation, event_distance_ly)
    uncertainty = crossing_delay_uncertainty_year(
        distance_ly,
        distance_error_pc * LIGHT_YEARS_PER_PARSEC,
        separation,
        event_distance_ly,
        event.distance_error_pc * LIGHT_YEARS_PER_PARSEC,
    )
    return CrossingDates(
        gaia_time_day=event.earth_epoch_jd - GAIA_TIME_ZERO_JD + delay * DAYS_PER_JULIAN_YEAR,
        uncertainty_day=uncertainty * DAYS_PER_JULIAN_YEAR,
    )


def within_window(
    dates: CrossingDates,
    start_gaia_time: float = DR4_START_GAIA_TIME,
    end_gaia_time: float = DR4_END_GAIA_TIME,
    sigmas: float = WINDOW_SIGMAS,
) -> BoolArray:
    """Whether each crossing date +/- ``sigmas`` uncertainties lies inside the window."""
    if end_gaia_time <= start_gaia_time or sigmas < 0.0:
        raise ValueError("the window must have positive length and sigmas be non-negative")
    margin = sigmas * dates.uncertainty_day
    return (dates.gaia_time_day - margin >= start_gaia_time) & (
        dates.gaia_time_day + margin <= end_gaia_time
    )


def outside_window(
    dates: CrossingDates,
    start_gaia_time: float = DR4_START_GAIA_TIME,
    end_gaia_time: float = DR4_END_GAIA_TIME,
    sigmas: float = WINDOW_SIGMAS,
) -> BoolArray:
    """Whether each crossing date +/- ``sigmas`` uncertainties lies entirely outside the window.

    Undefined dates are never outside: a star whose crossing is unknown cannot serve as a
    star known not to cross.
    """
    if end_gaia_time <= start_gaia_time or sigmas < 0.0:
        raise ValueError("the window must have positive length and sigmas be non-negative")
    margin = sigmas * dates.uncertainty_day
    with np.errstate(invalid="ignore"):
        return (dates.gaia_time_day + margin < start_gaia_time) | (
            dates.gaia_time_day - margin > end_gaia_time
        )


def delay_window_year(
    event: SourceEvent,
    start_gaia_time: float = DR4_START_GAIA_TIME,
    end_gaia_time: float = DR4_END_GAIA_TIME,
) -> tuple[float, float]:
    """Range of delays t_x (Julian years) whose crossing date falls inside the window."""
    epoch_gaia_time = event.earth_epoch_jd - GAIA_TIME_ZERO_JD
    return (
        (start_gaia_time - epoch_gaia_time) / DAYS_PER_JULIAN_YEAR,
        (end_gaia_time - epoch_gaia_time) / DAYS_PER_JULIAN_YEAR,
    )


def julian_epoch(gaia_time_day: ArrayLike) -> FloatArray:
    """Julian epoch (e.g. 2018.58) of Gaia times, for reports."""
    return GAIA_TIME_ZERO_JULIAN_EPOCH + np.asarray(gaia_time_day, dtype=np.float64) / (
        DAYS_PER_JULIAN_YEAR
    )
