import math
import re
from decimal import Decimal, getcontext
from types import SimpleNamespace
from typing import cast

import numpy as np
import pytest
from astropy.time import Time

from dyson_swarm_search.adql import ellipsoid_targets_query, matched_pool_query
from dyson_swarm_search.control_sample import StarProperties
from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    DR4_END_GAIA_TIME,
    DR4_START_GAIA_TIME,
    GAIA_TIME_ZERO_JD,
    LIGHT_YEARS_PER_PARSEC,
    SN_1987A,
    CrossingDates,
    SourceEvent,
    angular_separation_rad,
    crossing_dates,
    crossing_delay_uncertainty_year,
    crossing_delay_year,
    delay_window_year,
    distance_from_parallax_pc,
    julian_epoch,
    outside_window,
    within_window,
)

EVENT_LY = SN_1987A.distance_pc * LIGHT_YEARS_PER_PARSEC


def _julian_date(utc: str) -> float:
    return cast(float, Time(utc, scale="utc").jd)


def test_light_years_per_parsec_matches_iau_value() -> None:
    # 1 pc = 3.261 563 777 ly (IAU 2015 B2 parsec, Julian-year light year).
    assert pytest.approx(3.261563777, rel=1e-9) == LIGHT_YEARS_PER_PARSEC


def test_dr4_window_and_event_epoch_match_astropy() -> None:
    start = _julian_date("2014-07-25T10:30:00") - GAIA_TIME_ZERO_JD
    end = _julian_date("2020-01-20T22:00:00") - GAIA_TIME_ZERO_JD
    epoch = _julian_date("1987-02-23T07:35:35")
    assert pytest.approx(start, abs=1e-6) == DR4_START_GAIA_TIME
    assert pytest.approx(end, abs=1e-6) == DR4_END_GAIA_TIME
    assert pytest.approx(epoch, abs=1e-6) == SN_1987A.earth_epoch_jd


def test_angular_separation_known_values() -> None:
    assert angular_separation_rad(10.0, 20.0, 10.0, 20.0) == pytest.approx(0.0, abs=1e-12)
    assert angular_separation_rad(0.0, 90.0, 123.0, -90.0) == pytest.approx(np.pi)
    assert angular_separation_rad(0.0, 0.0, 90.0, 0.0) == pytest.approx(np.pi / 2)


@pytest.mark.parametrize(
    ("separation", "expected"),
    [(0.0, 0.0), (np.pi, 2.0 * 100.0)],
)
def test_delay_on_the_event_axis(separation: float, expected: float) -> None:
    # A star in front of the event is heard together with it; one behind Earth, 2d later.
    assert crossing_delay_year(100.0, separation, EVENT_LY) == pytest.approx(expected, abs=1e-9)


def test_delay_at_right_angle_is_exact() -> None:
    distance = 300.0
    expected = distance + np.sqrt(EVENT_LY**2 + distance**2) - EVENT_LY
    assert crossing_delay_year(distance, np.pi / 2, EVENT_LY) == pytest.approx(expected, rel=1e-9)


def test_delay_is_numerically_stable_for_nearby_stars() -> None:
    getcontext().prec = 50
    distance, separation = 10.0, 0.3
    d, big, cos = Decimal(distance), Decimal(EVENT_LY), Decimal(np.cos(separation))
    exact = (big * big + d * d - 2 * big * d * cos).sqrt() + d - big
    assert crossing_delay_year(distance, separation, EVENT_LY) == pytest.approx(
        float(exact), rel=1e-12
    )


def test_delay_tends_to_small_distance_limit() -> None:
    # For d << D, t_x -> d (1 - cos theta) (Nilipour et al. 2023, section 3).
    delay = crossing_delay_year(50.0, 1.0, EVENT_LY)
    assert delay == pytest.approx(50.0 * (1.0 - np.cos(1.0)), rel=1e-3)


def test_delay_rejects_negative_distance() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        crossing_delay_year(-1.0, 0.5, EVENT_LY)


def test_uncertainty_matches_finite_differences() -> None:
    distance, separation, event_error = 400.0, 0.8, 3_900.0
    step = 1e-3
    star_slope = (
        crossing_delay_year(distance + step, separation, EVENT_LY)
        - crossing_delay_year(distance - step, separation, EVENT_LY)
    ) / (2 * step)
    big_step = 10.0
    event_slope = (
        crossing_delay_year(distance, separation, EVENT_LY + big_step)
        - crossing_delay_year(distance, separation, EVENT_LY - big_step)
    ) / (2 * big_step)
    expected = np.hypot(star_slope * 2.0, event_slope * event_error)
    result = crossing_delay_uncertainty_year(distance, 2.0, separation, EVENT_LY, event_error)
    assert result == pytest.approx(expected, rel=1e-6)


def test_event_distance_barely_matters_for_nearby_stars() -> None:
    only_event = crossing_delay_uncertainty_year(300.0, 0.0, 1.0, EVENT_LY, 3_900.0)
    assert only_event < 0.01


def test_parallax_rule_and_distance_error() -> None:
    distance, error = distance_from_parallax_pc([10.0], [0.5])
    assert distance == pytest.approx([100.0])
    assert error == pytest.approx([5.0])
    with pytest.raises(ValueError, match="parallax over error"):
        distance_from_parallax_pc([10.0], [1.01])
    with pytest.raises(ValueError, match="positive"):
        distance_from_parallax_pc([10.0], [0.0])


# Cabrales et al. 2024 (arXiv:2402.11037, table of SN 1987A targets): RA, Dec (degrees,
# rounded to 0.01), distance (pc, Bailer-Jones et al. 2021) and crossing date (year).
CABRALES_TARGETS = [
    (102.35, -57.57, 313.32, 2018.58),
    (81.26, -57.24, 431.33, 2018.60),
    (79.61, -55.79, 346.06, 2019.08),
    (78.59, -56.03, 371.06, 2020.64),
]


@pytest.mark.parametrize(("ra", "dec", "distance_pc", "year"), CABRALES_TARGETS)
def test_crossing_dates_reproduce_cabrales_2024(
    ra: float, dec: float, distance_pc: float, year: float
) -> None:
    parallax = 1_000.0 / distance_pc
    dates = crossing_dates([ra], [dec], [parallax], [parallax / 200.0], SN_1987A)
    decimal_year = Time(
        dates.gaia_time_day[0] + GAIA_TIME_ZERO_JD, format="jd", scale="utc"
    ).decimalyear
    # Positions rounded to 0.01 degree shift t_x by up to about 0.1 year at these distances.
    assert decimal_year == pytest.approx(year, abs=0.1)


def test_crossing_date_uncertainty_scales_with_parallax_error() -> None:
    narrow = crossing_dates([102.35], [-57.57], [3.0], [0.01], SN_1987A)
    wide = crossing_dates([102.35], [-57.57], [3.0], [0.02], SN_1987A)
    assert wide.uncertainty_day[0] == pytest.approx(2.0 * narrow.uncertainty_day[0], rel=1e-3)


def test_within_window_needs_the_whole_two_sigma_interval() -> None:
    middle = (DR4_START_GAIA_TIME + DR4_END_GAIA_TIME) / 2
    dates = CrossingDates(
        gaia_time_day=np.array([middle, DR4_START_GAIA_TIME + 15.0, middle]),
        uncertainty_day=np.array([30.0, 10.0, 1_500.0]),
    )
    assert within_window(dates).tolist() == [True, False, False]
    assert within_window(dates, sigmas=1.0).tolist() == [True, True, False]


def test_within_window_rejects_empty_window() -> None:
    dates = CrossingDates(np.array([0.0]), np.array([1.0]))
    with pytest.raises(ValueError, match="positive length"):
        within_window(dates, start_gaia_time=5.0, end_gaia_time=5.0)


def test_delay_window_of_sn_1987a() -> None:
    first, last = delay_window_year(SN_1987A)
    assert first == pytest.approx(27.42, abs=0.01)
    assert last - first == pytest.approx(2005.479 / DAYS_PER_JULIAN_YEAR, abs=1e-3)


def test_source_event_validation() -> None:
    with pytest.raises(ValueError, match="declination"):
        SourceEvent("bad", 0.0, 91.0, 1.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="positive"):
        SourceEvent("bad", 0.0, 0.0, 0.0, 0.0, 0.0)


def _separation_deg(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    return math.degrees(float(angular_separation_rad(ra1, dec1, ra2, dec2)))


def evaluate_adql(
    expression: str, ra: float, dec: float, parallax: float = 1.0, **tables: object
) -> float:
    """Evaluate an ADQL arithmetic expression for one fictitious star (test helper)."""
    point = re.compile(
        r"DISTANCE\(POINT\('ICRS', ([^,]+), ([^)]+)\), POINT\('ICRS', ([^,]+), ([^)]+)\)\)"
    )
    python = point.sub(r"_separation_deg(\1, \2, \3, \4)", expression)
    for adql_name, python_name in (
        ("SQRT", "math.sqrt"),
        ("COS", "math.cos"),
        ("RADIANS", "math.radians"),
    ):
        python = python.replace(f"{adql_name}(", f"{python_name}(")
    namespace = {
        "math": math,
        "g": SimpleNamespace(ra=ra, dec=dec, parallax=parallax),
        "_separation_deg": _separation_deg,
        **tables,
    }
    return float(eval(python, namespace))  # noqa: S307 - test-only, expression built by our code


def test_adql_delay_expression_matches_crossing_delay() -> None:
    first, last = delay_window_year(SN_1987A)
    query = ellipsoid_targets_query(SN_1987A, "gaiadr4", first, last)
    expression = re.search(r"\n       (\(.*\)) AS crossing_delay_year", query)
    assert expression is not None
    ra, dec, parallax = 102.35, -57.57, 3.19
    separation = angular_separation_rad(ra, dec, SN_1987A.ra_deg, SN_1987A.dec_deg)
    expected = crossing_delay_year(
        1_000.0 / parallax * LIGHT_YEARS_PER_PARSEC, separation, EVENT_LY
    )
    assert evaluate_adql(expression.group(1), ra, dec, parallax) == pytest.approx(
        float(expected), rel=1e-12
    )


def test_adql_query_keeps_only_precise_parallaxes_in_the_delay_range() -> None:
    query = ellipsoid_targets_query(SN_1987A, "gaiadr4", 27.0, 33.0, top=10)
    assert query.startswith("SELECT TOP 10 g.source_id")
    assert "FROM gaiadr4.gaia_source AS g" in query
    assert "g.parallax_over_error >= 10.0" in query
    assert "BETWEEN 27.0 AND 33.0" in query
    assert query.endswith("ORDER BY g.source_id")


@pytest.mark.parametrize(
    ("schema", "first", "last", "top", "message"),
    [
        ("dr4", 27.0, 33.0, 1, "schema"),
        ("gaiadr4", 33.0, 27.0, 1, "delay range"),
        ("gaiadr4", 27.0, 33.0, 0, "top"),
    ],
)
def test_adql_query_rejects_invalid_arguments(
    schema: str, first: float, last: float, top: int, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        ellipsoid_targets_query(SN_1987A, schema, first, last, top=top)


def test_julian_epoch_of_gaia_time_zero() -> None:
    assert julian_epoch([0.0, DAYS_PER_JULIAN_YEAR]).tolist() == [2010.0, 2011.0]


def test_outside_window_needs_the_whole_interval_outside() -> None:
    dates = CrossingDates(
        gaia_time_day=np.array(
            [
                DR4_START_GAIA_TIME - 300.0,  # 2 sigma = 200 days, ends before the window
                DR4_START_GAIA_TIME - 50.0,  # interval overlaps the start
                (DR4_START_GAIA_TIME + DR4_END_GAIA_TIME) / 2,  # inside
                DR4_END_GAIA_TIME + 300.0,  # starts after the window
                float("nan"),  # unknown crossing
            ]
        ),
        uncertainty_day=np.full(5, 100.0),
    )
    assert outside_window(dates).tolist() == [True, False, False, True, False]
    with pytest.raises(ValueError, match="positive length"):
        outside_window(dates, DR4_END_GAIA_TIME, DR4_START_GAIA_TIME)


def test_ellipsoid_query_recomputes_the_excess_factor_in_dr4() -> None:
    dr4 = ellipsoid_targets_query(SN_1987A, "gaiadr4", 20.0, 30.0)
    dr3 = ellipsoid_targets_query(SN_1987A, "gaiadr3", 20.0, 30.0)
    assert "g.phot_bp_mean_flux + g.phot_rp_mean_flux" in dr4
    assert "g.phot_bp_rp_excess_factor" in dr3
    assert "g.phot_bp_mean_mag" in dr4


def test_matched_pool_query_applies_the_tolerances_in_random_order() -> None:
    target = StarProperties(
        source_id=42,
        g_mag=15.0,
        bp_rp=1.0,
        n_obs=400.0,
        ecliptic_latitude_deg=-30.0,
        corrected_excess_factor=0.0,
    )
    query = matched_pool_query(target, "gaiadr4")
    assert query.startswith("SELECT TOP 200 ")
    assert "g.phot_g_mean_mag BETWEEN 14.5000 AND 15.5000" in query
    assert "g.bp_rp BETWEEN 0.8000 AND 1.2000" in query
    assert "g.phot_g_n_obs BETWEEN 320.0 AND 480.0" in query
    assert "g.ecl_lat BETWEEN -35.0000 AND -25.0000" in query
    assert "g.parallax_over_error >= 10.0" in query
    assert "g.ruwe <= 1.400" in query
    assert "g.source_id <> 42" in query
    assert query.endswith("ORDER BY g.random_index")
    with pytest.raises(ValueError, match="top"):
        matched_pool_query(target, "gaiadr4", top=0)
