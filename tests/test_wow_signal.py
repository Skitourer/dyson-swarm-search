import math
from typing import Any

import numpy as np
import pytest
from astropy.coordinates import SkyCoord

from dyson_swarm_search.adql import (
    bayestar_profile_query,
    wow_field_stars_query,
    wow_xp_parameters_query,
)
from dyson_swarm_search.config import load_settings
from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    LIGHT_YEARS_PER_PARSEC,
    SourceEvent,
    angular_separation_rad,
    crossing_delay_year,
)
from dyson_swarm_search.wow_signal import (
    BAYESTAR_DISTANCE_MODULI,
    WOW_ARRIVAL_JD,
    WOW_FIELDS,
    WOW_SOURCE_EVENTS,
    HistoricalEvent,
    TargetDistance,
    WowField,
    chance_hit_probability,
    distance_from_modulus_pc,
    is_solar_type,
    julian_date,
    largest_reddening_step,
    overlaps_target,
    target_distance_ly,
    wow_target_distance,
)


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        # Worked examples of Meeus 1998, chapter 7.
        ((1957, 10, 4.81), 2_436_116.31),
        ((333, 1, 27.5), 1_842_713.0),
        ((2000, 1, 1.5), 2_451_545.0),
        # Last Julian and first Gregorian days are consecutive.
        ((1582, 10, 4), 2_299_159.5),
        ((1582, 10, 15), 2_299_160.5),
    ],
)
def test_julian_date_matches_reference_values(
    date: tuple[int, int, float], expected: float
) -> None:
    assert julian_date(*date) == pytest.approx(expected, abs=1e-6)


def test_julian_date_rejects_impossible_dates() -> None:
    with pytest.raises(ValueError, match="month"):
        julian_date(2000, 13, 1)


def test_wow_arrival_is_16_august_1977_utc() -> None:
    assert pytest.approx(2_443_371.5 + 3.267_0 / 24.0, abs=1e-4) == WOW_ARRIVAL_JD


def test_fields_match_published_galactic_coordinates_of_the_west_horn() -> None:
    west = next(field for field in WOW_FIELDS if field.name == "west")
    galactic: Any = SkyCoord(west.ra_deg, west.dec_deg, unit="deg").galactic
    # Méndez et al. 2025, Table 4: l = 11.87, b = -19.42 degrees.
    assert galactic.l.deg == pytest.approx(11.87, abs=0.02)
    assert galactic.b.deg == pytest.approx(-19.42, abs=0.04)


def test_field_box_is_ten_by_forty_arcminutes() -> None:
    field = WowField("test", 290.0, -27.0)
    ra_min, ra_max, dec_min, dec_max = field.bounds_deg()
    width_arcmin = (ra_max - ra_min) * 60.0 * math.cos(math.radians(-27.0))
    assert width_arcmin == pytest.approx(10.0)
    assert (dec_max - dec_min) * 60.0 == pytest.approx(40.0)
    inside = field.contains([290.0, 290.0, 291.0], [-27.0, -27.4, -27.0])
    assert inside.tolist() == [True, False, False]


@pytest.mark.parametrize("separation_deg", [0.0, 1e-6, 30.0, 90.0, 150.0, 180.0])
@pytest.mark.parametrize("delay_year", [0.5, 60.0, 971.0])
def test_target_distance_inverts_crossing_delay(separation_deg: float, delay_year: float) -> None:
    event_ly = 7_000.0
    separation = math.radians(separation_deg)
    distance = target_distance_ly(delay_year, separation, event_ly)
    # rel 1e-7: behind the event the forward law of cosines loses digits, not the inverse.
    assert float(crossing_delay_year(distance, separation, event_ly)) == pytest.approx(
        delay_year, rel=1e-7
    )


def test_target_distance_behind_the_event_is_half_the_delay_beyond_it() -> None:
    # Star and event on one line: the path difference is 2 (d - D).
    assert target_distance_ly(100.0, 0.0, 1_000.0) == pytest.approx(1_050.0)


def test_target_distance_rejects_non_positive_delays() -> None:
    with pytest.raises(ValueError, match="positive"):
        target_distance_ly(0.0, 1.0, 1_000.0)


def test_wow_target_distance_checks_by_three_dimensional_geometry() -> None:
    field = WOW_FIELDS[0]
    event = SourceEvent("fictitious", 226.0, -42.0, 2_000.0, 0.0, 2_088_000.5)
    target = wow_target_distance(HistoricalEvent(event, 0.0, "test"), field)
    star_direction: Any = SkyCoord(field.ra_deg, field.dec_deg, unit="deg")
    event_direction: Any = SkyCoord(event.ra_deg, event.dec_deg, unit="deg")
    to_star = star_direction.cartesian.xyz.value
    to_event = event_direction.cartesian.xyz.value
    star = to_star * target.distance_pc
    source = to_event * event.distance_pc
    path_difference_pc = np.linalg.norm(source - star) + target.distance_pc - event.distance_pc
    delay_year = (WOW_ARRIVAL_JD - event.earth_epoch_jd) / DAYS_PER_JULIAN_YEAR
    assert path_difference_pc * LIGHT_YEARS_PER_PARSEC == pytest.approx(delay_year, rel=1e-9)
    assert target.error_pc == 0.0


def test_wow_target_distance_error_grows_with_event_distance_error() -> None:
    field = WOW_FIELDS[1]
    sharp = SourceEvent("fictitious", 226.0, -42.0, 2_000.0, 10.0, 2_088_000.5)
    blurred = SourceEvent("fictitious", 226.0, -42.0, 2_000.0, 100.0, 2_088_000.5)
    sharp_error = wow_target_distance(HistoricalEvent(sharp, 0.0, "test"), field).error_pc
    blurred_error = wow_target_distance(HistoricalEvent(blurred, 0.0, "test"), field).error_pc
    assert blurred_error == pytest.approx(10.0 * sharp_error, rel=1e-3)
    dated = wow_target_distance(HistoricalEvent(sharp, 5.0, "test"), field).error_pc
    assert dated > sharp_error


def test_every_source_event_precedes_the_arrival() -> None:
    names = [historical.event.name for historical in WOW_SOURCE_EVENTS]
    assert len(names) == len(set(names))
    for historical in WOW_SOURCE_EVENTS:
        assert historical.event.earth_epoch_jd < WOW_ARRIVAL_JD
        assert historical.reference


def test_overlap_uses_one_sigma_target_interval() -> None:
    target = TargetDistance(500.0, 5.0)
    kept = overlaps_target(target, [490.0, 506.0, 480.0], [494.0, 520.0, 496.0])
    assert kept.tolist() == [False, False, True]


def test_chance_probability_counts_windows_holding_a_star() -> None:
    assert chance_hit_probability([150.0], 25.0, 100.0, 200.0, steps=101) == pytest.approx(
        0.5, abs=0.01
    )
    assert chance_hit_probability([], 25.0, 100.0, 200.0) == 0.0
    with pytest.raises(ValueError, match="half width"):
        chance_hit_probability([1.0], 0.0, 100.0, 200.0)


def test_chance_probability_matches_poisson_for_uniform_stars(rng: np.random.Generator) -> None:
    distances = rng.uniform(0.0, 10_000.0, 1_000)
    probability = chance_hit_probability(distances, 2.0, 1_000.0, 9_000.0, steps=20_000)
    assert probability == pytest.approx(1.0 - math.exp(-1_000 * 4.0 / 10_000.0), abs=0.03)


def test_solar_type_needs_g_dwarf_parameters() -> None:
    flags = is_solar_type([5_800.0, 5_800.0, 4_500.0, np.nan], [4.4, 3.5, 4.6, 4.4])
    assert flags.tolist() == [True, False, False, False]


def test_distance_modulus_conversion() -> None:
    assert distance_from_modulus_pc([0.0, 10.0]).tolist() == pytest.approx([10.0, 1_000.0])
    assert BAYESTAR_DISTANCE_MODULI.size == 31


def test_largest_reddening_step_stays_in_reliable_range() -> None:
    reddening = np.full(31, 0.10)
    reddening[:3] = 0.0  # big rise below the reliable range
    reddening[3:13] = 0.05
    assert BAYESTAR_DISTANCE_MODULI[13] == 10.5
    step = largest_reddening_step(reddening, 8.0, 15.0)
    assert step.near_pc == pytest.approx(1_000.0)
    assert step.far_pc == pytest.approx(1_258.925, rel=1e-6)
    assert step.rise_mag == pytest.approx(0.05)
    assert step.total_mag == pytest.approx(0.10)


def test_largest_reddening_step_rejects_bad_profiles() -> None:
    with pytest.raises(ValueError, match="31"):
        largest_reddening_step(np.zeros(5), 8.0, 15.0)
    with pytest.raises(ValueError, match="reliable"):
        largest_reddening_step(np.zeros(31), 30.0, 31.0)


def test_separation_helper_agrees_with_astropy() -> None:
    east, west = WOW_FIELDS
    expected: Any = SkyCoord(east.ra_deg, east.dec_deg, unit="deg").separation(
        SkyCoord(west.ra_deg, west.dec_deg, unit="deg")
    )
    computed = angular_separation_rad(east.ra_deg, east.dec_deg, west.ra_deg, west.dec_deg)
    assert math.degrees(float(computed)) == pytest.approx(expected.deg, rel=1e-9)


def test_field_queries_use_each_service_tables() -> None:
    east = WOW_FIELDS[0]
    esa = wow_field_stars_query(east, "esa")
    assert "FROM gaiadr3.gaia_source AS g" in esa
    assert "external.gaiaedr3_distance" in esa
    gavo = wow_field_stars_query(east, "gavo")
    assert "FROM gaia.dr3lite AS g" in gavo
    assert "gedr3dist.main" in gavo
    ra_min, ra_max, _dec_min, _dec_max = east.bounds_deg()
    assert f"g.ra BETWEEN {ra_min!r} AND {ra_max!r}" in esa
    assert "FROM xpparams2.main AS x" in wow_xp_parameters_query(east)
    with pytest.raises(ValueError, match="unknown TAP service"):
        wow_field_stars_query(east, "simbad")


def test_bayestar_query_wraps_longitude_and_checks_latitude() -> None:
    assert "ivo_healpix_index(10, 11.5, -18.8)" in bayestar_profile_query(371.5, -18.8)
    with pytest.raises(ValueError, match="latitude"):
        bayestar_profile_query(10.0, 91.0)


def test_settings_validate_the_tap_service() -> None:
    assert load_settings({}).gaia_tap == "esa"
    assert load_settings({"DSS_GAIA_TAP": "gavo"}).gaia_tap == "gavo"
    with pytest.raises(ValueError, match="DSS_GAIA_TAP"):
        load_settings({"DSS_GAIA_TAP": "vizier"})
