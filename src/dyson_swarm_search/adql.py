"""ADQL query builders for the Gaia archive (pure string construction, validated inputs)."""

import math
import re
from collections.abc import Iterable

from dyson_swarm_search.control_sample import (
    MAX_DISTANCE_PC,
    MAX_RUWE,
    MIN_PARALLAX_OVER_ERROR,
    MatchTolerance,
    StarProperties,
)
from dyson_swarm_search.ellipsoid import (
    LIGHT_YEARS_PER_PARSEC,
    MINIMUM_PARALLAX_OVER_ERROR,
    SourceEvent,
)
from dyson_swarm_search.positive_controls import (
    BOYAJIAN_STAR_DEC_DEG,
    BOYAJIAN_STAR_RA_DEG,
    ReferenceClass,
)
from dyson_swarm_search.wow_signal import WowField

_SCHEMA_PATTERN = re.compile(r"gaiadr\d")

# AllWISE magnitudes come from the archive's copy of the AllWISE catalogue, linked to Gaia
# through the best-neighbour cross-match of the same release (Marrese et al. 2019, A&A 621, A144).
_ALLWISE_TABLE = "gaiadr1.allwise_original_valid"
# Gaia DR4 publishes no AllWISE cross-match: its sources reach the DR3 one through the
# DR3 neighbourhood table, keeping only probable matches (ADR 0004).
_SCHEMAS_LINKED_THROUGH_DR3 = frozenset({"gaiadr4"})
_DR3_ALLWISE_MATCH = "gaiadr3.allwise_best_neighbour"
# Gaia DR4 drops phot_bp_rp_excess_factor; it is recomputed from its definition
# C = (I_BP + I_RP) / I_G (Riello et al. 2021, A&A 649, A3, section 6).
_EXCESS_FACTOR_FROM_FLUXES = (
    "(g.phot_bp_mean_flux + g.phot_rp_mean_flux) / g.phot_g_mean_flux AS phot_bp_rp_excess_factor"
)

_GAIA_COLUMNS = (
    "g.source_id",
    "g.ra",
    "g.dec",
    "g.parallax",
    "g.parallax_over_error",
    "g.ruwe",
    "g.phot_g_mean_mag",
    "g.phot_bp_mean_mag",
    "g.phot_rp_mean_mag",
    "g.phot_g_n_obs",
    "g.phot_g_mean_flux_over_error",
    "g.phot_variable_flag",
    "g.ecl_lat",
    "g.phot_bp_rp_excess_factor",
)
_WISE_COLUMNS = (
    *(f"w.w{band}mpro{suffix}" for band in range(1, 5) for suffix in ("", "_error")),
    "w.ph_qual",
    "w.cc_flags",
    "w.ext_flag",
)


def _checked_schema(schema: str) -> str:
    if _SCHEMA_PATTERN.fullmatch(schema) is None:
        raise ValueError(f"Invalid Gaia schema: {schema!r}")
    return schema


def _select_with_wise(schema: str, top: int | None = None) -> str:
    limit = f"TOP {top} " if top is not None else ""
    if schema not in _SCHEMAS_LINKED_THROUGH_DR3:
        columns = ",\n       ".join(_GAIA_COLUMNS + _WISE_COLUMNS)
        return (
            f"SELECT {limit}{columns}\n"
            f"FROM {schema}.gaia_source AS g\n"
            f"LEFT JOIN {schema}.allwise_best_neighbour AS x ON x.source_id = g.source_id\n"
            f"LEFT JOIN {_ALLWISE_TABLE} AS w ON w.allwise_oid = x.allwise_oid\n"
        )
    gaia_columns = tuple(
        _EXCESS_FACTOR_FROM_FLUXES if name == "g.phot_bp_rp_excess_factor" else name
        for name in _GAIA_COLUMNS
    )
    columns = ",\n       ".join(gaia_columns + _WISE_COLUMNS)
    return (
        f"SELECT {limit}{columns}\n"
        f"FROM {schema}.gaia_source AS g\n"
        f"LEFT JOIN {schema}.dr3_neighbourhood AS n\n"
        "  ON n.source_id = g.source_id AND n.probable_match = 'true'\n"
        f"LEFT JOIN {_DR3_ALLWISE_MATCH} AS x ON x.source_id = n.dr3_source_id\n"
        f"LEFT JOIN {_ALLWISE_TABLE} AS w ON w.allwise_oid = x.allwise_oid\n"
    )


def dr3_neighbourhood_query(dr3_source_ids: Iterable[int]) -> str:
    """Return a query for the DR4 neighbours of DR3 sources and their other DR3 neighbours.

    The second level lets ``identifiers.match_identifiers`` see a DR4 source that merged
    a candidate with another DR3 source.
    """
    id_list = _id_list(dr3_source_ids)
    columns = ", ".join(
        f"n.{name}"
        for name in (
            "source_id",
            "dr3_source_id",
            "probable_match",
            "angular_distance",
            "magnitude_difference",
        )
    )
    return (
        f"SELECT {columns}\n"  # noqa: S608 - ids are validated ints
        "FROM gaiadr4.dr3_neighbourhood AS n\n"
        "WHERE n.source_id IN (\n"
        "  SELECT m.source_id FROM gaiadr4.dr3_neighbourhood AS m\n"
        f"  WHERE m.dr3_source_id IN ({id_list}))\n"
        "ORDER BY n.source_id, n.dr3_source_id"
    )


def _id_list(source_ids: Iterable[int]) -> str:
    ids = [int(source_id) for source_id in source_ids]
    if not ids or any(source_id <= 0 for source_id in ids):
        raise ValueError("source_ids must be a non-empty list of positive integers")
    return ", ".join(str(source_id) for source_id in ids)


def sources_with_wise_query(source_ids: Iterable[int], schema: str) -> str:
    """Return a query for Gaia astrometry, photometry and AllWISE magnitudes of given sources."""
    checked_schema = _checked_schema(schema)
    return _select_with_wise(checked_schema) + f"WHERE g.source_id IN ({_id_list(source_ids)})"


def nearby_wise_detected_query(
    schema: str, max_distance_pc: float, max_ruwe: float = 1.4, top: int = 100_000
) -> str:
    """Return a query for well-measured nearby stars detected by WISE at 12 and 22 microns.

    Cuts follow Suazo et al. 2024 (MNRAS 531, 695): RUWE <= 1.4 for a clean single-star
    astrometric solution and W3 and W4 detections, which carry the swarm's waste heat. A
    band is detected when AllWISE gives an error; otherwise its magnitude is a 95 % upper
    limit (Cutri et al. 2013, AllWISE explanatory supplement).
    """
    checked_schema = _checked_schema(schema)
    if max_distance_pc <= 0 or max_ruwe <= 0 or top <= 0:
        raise ValueError("max_distance_pc, max_ruwe and top must be positive")
    min_parallax_mas = 1000.0 / max_distance_pc
    return _select_with_wise(checked_schema, top) + (
        f"WHERE g.parallax >= {min_parallax_mas:.6f}\n"
        f"  AND g.parallax_over_error > {MIN_PARALLAX_OVER_ERROR:.1f}\n"
        f"  AND g.ruwe <= {max_ruwe:.3f}\n"
        "  AND w.w3mpro_error IS NOT NULL\n"
        "  AND w.w4mpro_error IS NOT NULL\n"
        "ORDER BY g.parallax DESC"
    )


def control_pool_query(
    target: StarProperties,
    schema: str,
    tolerance: MatchTolerance | None = None,
    top: int = 20_000,
) -> str:
    """Return a query for stars near a candidate in magnitude, colour and Gaia sampling.

    Control stars pass the candidates' selection (volume and astrometric cuts of Suazo et
    al. 2024, MNRAS 531, 695) and need a W1 detection only: requiring W3 and W4 detections
    would keep mostly stars with an excess. Rows come in ``random_index`` order, an unbiased
    subset when the pool exceeds ``top``; crowding and infrared excess are checked locally.
    """
    checked_schema = _checked_schema(schema)
    limits = tolerance if tolerance is not None else MatchTolerance()
    if top <= 0:
        raise ValueError("top must be positive")
    fewest_obs = target.n_obs * (1 - limits.n_obs_fraction)
    most_obs = target.n_obs * (1 + limits.n_obs_fraction)
    latitude = target.ecliptic_latitude_deg
    return _select_with_wise(checked_schema, top) + (
        f"WHERE g.phot_g_mean_mag BETWEEN {target.g_mag - limits.g_mag:.4f} "
        f"AND {target.g_mag + limits.g_mag:.4f}\n"
        f"  AND g.bp_rp BETWEEN {target.bp_rp - limits.bp_rp:.4f} "
        f"AND {target.bp_rp + limits.bp_rp:.4f}\n"
        f"  AND g.phot_g_n_obs BETWEEN {fewest_obs:.1f} AND {most_obs:.1f}\n"
        f"  AND g.ecl_lat BETWEEN {latitude - limits.ecliptic_latitude_deg:.4f} "
        f"AND {latitude + limits.ecliptic_latitude_deg:.4f}\n"
        f"  AND g.parallax >= {1000.0 / MAX_DISTANCE_PC:.6f}\n"
        f"  AND g.parallax_over_error > {MIN_PARALLAX_OVER_ERROR:.1f}\n"
        f"  AND g.ruwe <= {MAX_RUWE:.3f}\n"
        "  AND w.w1mpro_error IS NOT NULL\n"
        f"  AND g.source_id <> {target.source_id}\n"
        "ORDER BY g.random_index"
    )


# Gaia DR3 variability tables of Eyer et al. 2023 (A&A 674, A13): one table per specific
# object study, and the general classifier for classes without one.
_REFERENCE_CLASS_SOURCES = {
    ReferenceClass.ECLIPSING_BINARY: ("vari_eclipsing_binary", None),
    ReferenceClass.ROTATION_MODULATION: ("vari_rotation_modulation", None),
    ReferenceClass.YOUNG_STELLAR_OBJECT: ("vari_classifier_result", "v.best_class_name = 'YSO'"),
}

# Cone radius for resolving a named star: 5 arcsec covers J2000 positions moved by proper
# motion to the Gaia epoch, while one magnitude range below keeps the right star.
_NAMED_STAR_RADIUS_DEG = 5.0 / 3600.0


def reference_variables_query(reference_class: ReferenceClass, schema: str, top: int) -> str:
    """Return a query for a random subset of Gaia-classified variables of one class."""
    checked_schema = _checked_schema(schema)
    if reference_class not in _REFERENCE_CLASS_SOURCES:
        raise ValueError(f"{reference_class} has no Gaia variability table")
    if top <= 0:
        raise ValueError("top must be positive")
    table, condition = _REFERENCE_CLASS_SOURCES[reference_class]
    where = f"WHERE {condition}\n" if condition else ""
    return (
        f"SELECT TOP {top} g.source_id, g.phot_g_mean_mag\n"
        f"FROM {checked_schema}.gaia_source AS g\n"
        f"JOIN {checked_schema}.{table} AS v ON v.source_id = g.source_id\n"
        f"{where}"
        "ORDER BY g.random_index"
    )


def boyajian_star_query(schema: str) -> str:
    """Return a query resolving Boyajian's star (KIC 8462852, G about 11.7) in Gaia."""
    checked_schema = _checked_schema(schema)
    return (
        "SELECT TOP 1 g.source_id, g.phot_g_mean_mag\n"
        f"FROM {checked_schema}.gaia_source AS g\n"
        "WHERE 1 = CONTAINS(POINT('ICRS', g.ra, g.dec),\n"
        f"                 CIRCLE('ICRS', {BOYAJIAN_STAR_RA_DEG:.6f}, "
        f"{BOYAJIAN_STAR_DEC_DEG:.6f}, {_NAMED_STAR_RADIUS_DEG:.6f}))\n"
        "  AND g.phot_g_mean_mag BETWEEN 11.0 AND 12.5\n"
        "ORDER BY g.phot_g_mean_mag"
    )


_ELLIPSOID_COLUMNS = (
    "g.source_id",
    "g.ra",
    "g.dec",
    "g.parallax",
    "g.parallax_error",
    "g.parallax_over_error",
    "g.ruwe",
    "g.phot_g_mean_mag",
    "g.phot_bp_mean_mag",
    "g.phot_rp_mean_mag",
    "g.bp_rp",
    "g.phot_g_n_obs",
    "g.ecl_lat",
)


def _excess_factor_column(schema: str) -> str:
    """Return the BP/RP excess factor column, recomputed where the release drops it."""
    if schema in _SCHEMAS_LINKED_THROUGH_DR3:
        return _EXCESS_FACTOR_FROM_FLUXES
    return "g.phot_bp_rp_excess_factor"


def ellipsoid_targets_query(
    event: SourceEvent,
    schema: str,
    min_delay_year: float,
    max_delay_year: float,
    top: int = 500_000,
) -> str:
    """Return a query for stars whose crossing delay of an event's SETI ellipsoid is in range.

    The delay t_x = d + (d^2 - 2 D d cos theta) / (d1 + D) is the exact, cancellation-free
    form of ``ellipsoid.crossing_delay_year`` (light years, d = 1/parallax). Two necessary
    conditions keep the result small; ``ellipsoid.within_window`` then applies the exact
    +/- 2 sigma rule locally:

    - parallax over error of at least 10, the condition for using 1/parallax;
    - 2 sigma from the star distance alone, (dt/dd) d / (parallax over error), at most the
      window length (the exact rule needs 4 sigma within it, so no target is lost).
    """
    checked_schema = _checked_schema(schema)
    if not 0.0 <= min_delay_year < max_delay_year:
        raise ValueError("the delay range must be non-negative and increasing")
    if top <= 0:
        raise ValueError("top must be positive")
    distance = f"({1000.0 * LIGHT_YEARS_PER_PARSEC!r} / g.parallax)"
    delay, slope = _crossing_delay_expressions(event, distance)
    columns = ",\n       ".join(
        (
            *_ELLIPSOID_COLUMNS,
            _excess_factor_column(checked_schema),
            f"{delay} AS crossing_delay_year",
        )
    )
    return (
        f"SELECT TOP {top} {columns}\n"
        f"FROM {checked_schema}.gaia_source AS g\n"
        f"WHERE g.parallax_over_error >= {MINIMUM_PARALLAX_OVER_ERROR!r}\n"
        f"  AND g.parallax > 0\n"
        f"  AND {delay} BETWEEN {min_delay_year!r} AND {max_delay_year!r}\n"
        f"  AND 2.0 * {slope} * {distance} / g.parallax_over_error <= "
        f"{max_delay_year - min_delay_year!r}\n"
        "ORDER BY g.source_id"
    )


def matched_pool_query(target: StarProperties, schema: str, top: int = 200) -> str:
    """Return candidate matched stars of one SETI ellipsoid target, in random order.

    SETI pre-registration version 2, matched pool: the swarm control-sample tolerances in
    G, BP - RP, number of G transits and ecliptic latitude, parallax over error >= 10 and
    RUWE <= 1.4. Rows come in ``random_index`` order, an unbiased subset when more stars
    match; the excess-factor tolerance and the crossing date outside the window are
    checked locally, where the random draw among the rows also happens.
    """
    checked_schema = _checked_schema(schema)
    if top <= 0:
        raise ValueError("top must be positive")
    limits = MatchTolerance()
    fewest_obs = target.n_obs * (1 - limits.n_obs_fraction)
    most_obs = target.n_obs * (1 + limits.n_obs_fraction)
    latitude = target.ecliptic_latitude_deg
    columns = ",\n       ".join((*_ELLIPSOID_COLUMNS, _excess_factor_column(checked_schema)))
    return (
        f"SELECT TOP {top} {columns}\n"
        f"FROM {checked_schema}.gaia_source AS g\n"
        f"WHERE g.phot_g_mean_mag BETWEEN {target.g_mag - limits.g_mag:.4f} "
        f"AND {target.g_mag + limits.g_mag:.4f}\n"
        f"  AND g.bp_rp BETWEEN {target.bp_rp - limits.bp_rp:.4f} "
        f"AND {target.bp_rp + limits.bp_rp:.4f}\n"
        f"  AND g.phot_g_n_obs BETWEEN {fewest_obs:.1f} AND {most_obs:.1f}\n"
        f"  AND g.ecl_lat BETWEEN {latitude - limits.ecliptic_latitude_deg:.4f} "
        f"AND {latitude + limits.ecliptic_latitude_deg:.4f}\n"
        f"  AND g.parallax_over_error >= {MINIMUM_PARALLAX_OVER_ERROR!r}\n"
        f"  AND g.ruwe <= {MAX_RUWE:.3f}\n"
        f"  AND g.source_id <> {target.source_id}\n"
        "ORDER BY g.random_index"
    )


def _crossing_delay_expressions(event: SourceEvent, distance_ly: str) -> tuple[str, str]:
    """ADQL expressions of the crossing delay and of its derivative d t_x / d d.

    ``distance_ly`` is an ADQL expression of the star distance in light years; the delay
    is the cancellation-free form of ``ellipsoid.crossing_delay_year``.
    """
    event_ly = event.distance_pc * LIGHT_YEARS_PER_PARSEC
    cosine = (
        "COS(RADIANS(DISTANCE(POINT('ICRS', g.ra, g.dec), "
        f"POINT('ICRS', {event.ra_deg!r}, {event.dec_deg!r}))))"
    )
    event_star = (
        f"SQRT({event_ly!r} * {event_ly!r} + {distance_ly} * {distance_ly} "
        f"- 2.0 * {event_ly!r} * {distance_ly} * {cosine})"
    )
    delay = (
        f"({distance_ly} + ({distance_ly} * {distance_ly} - 2.0 * {event_ly!r} * {distance_ly}"
        f" * {cosine}) / ({event_star} + {event_ly!r}))"
    )
    slope = f"(({distance_ly} - {event_ly!r} * {cosine}) / {event_star} + 1.0)"
    return delay, slope


def nilipour_sample_query(
    event: SourceEvent, min_delay_year: float, max_delay_year: float, top: int = 3_000_000
) -> str:
    """Return the Gaia DR3 sample of Nilipour et al. 2023 restricted to a delay range.

    Their sample (queryGaia.py of their code, Zenodo release v1): variable stars of
    gaiadr3.vari_summary with epoch photometry, a Gaia variability class and a
    photogeometric distance r_med_photogeo of Bailer-Jones et al. (2021,
    external.gaiaedr3_distance). Their selection keeps only delays within the window
    widened by their tolerance, so this range is a necessary condition and keeps the
    download small; ``replication.nilipour_selection`` applies their rule locally.
    """
    if not 0.0 <= min_delay_year < max_delay_year:
        raise ValueError("the delay range must be non-negative and increasing")
    if top <= 0:
        raise ValueError("top must be positive")
    distance = f"({LIGHT_YEARS_PER_PARSEC!r} * dist.r_med_photogeo)"
    delay, _slope = _crossing_delay_expressions(event, distance)
    return (
        f"SELECT TOP {top} g.source_id, g.ra, g.dec, dist.r_med_photogeo, dist.r_lo_photogeo,\n"
        f"       dist.r_hi_photogeo, vclass.best_class_name, {delay} AS crossing_delay_year\n"
        "FROM gaiadr3.vari_summary AS var\n"
        "JOIN gaiadr3.gaia_source AS g ON g.source_id = var.source_id\n"
        "JOIN external.gaiaedr3_distance AS dist ON dist.source_id = var.source_id\n"
        "JOIN gaiadr3.vari_classifier_result AS vclass ON vclass.source_id = var.source_id\n"
        "WHERE g.has_epoch_photometry = 'true'\n"
        f"  AND {delay} BETWEEN {min_delay_year!r} AND {max_delay_year!r}\n"
        "ORDER BY g.source_id"
    )


# Gaia DR3 sources and Bailer-Jones et al. 2021 distances on each TAP service (ADR 0002):
# the ESA archive, or the Heidelberg GAVO copies of the same columns.
_WOW_GAIA_TABLES = {
    "esa": ("gaiadr3.gaia_source", "external.gaiaedr3_distance"),
    "gavo": ("gaia.dr3lite", "gedr3dist.main"),
}
_WOW_STAR_COLUMNS = (
    "g.source_id",
    "g.ra",
    "g.dec",
    "g.parallax",
    "g.parallax_error",
    "g.ruwe",
    "g.phot_g_mean_mag",
    "g.phot_bp_mean_mag",
    "g.phot_rp_mean_mag",
    "d.r_med_geo",
    "d.r_lo_geo",
    "d.r_hi_geo",
)
# Stellar parameters and extinctions from Gaia XP spectra (Zhang, Green & Rix 2023, MNRAS
# 524, 1855; extinction curves of Zhang & Green 2025, Science 387, 1209), served only by
# GAVO (table xpparams2.main).
_XP_COLUMNS = (
    "x.source_id",
    "x.teff",
    "x.logg",
    "x.fe_h",
    "x.ext",
    "x.err_ext",
    "x.teff_confidence",
    "x.logg_confidence",
)


def _field_box(field: WowField, alias: str) -> str:
    """ADQL condition for a Wow! field: a circle the index can use, then the exact box."""
    ra_min, ra_max, dec_min, dec_max = field.bounds_deg()
    radius = (
        math.hypot(
            (ra_max - ra_min) / 2.0 * math.cos(math.radians(field.dec_deg)),
            (dec_max - dec_min) / 2.0,
        )
        * 1.01
    )
    return (
        f"1 = CONTAINS(POINT('ICRS', {alias}.ra, {alias}.dec), "
        f"CIRCLE('ICRS', {field.ra_deg!r}, {field.dec_deg!r}, {radius!r}))\n"
        f"  AND {alias}.ra BETWEEN {ra_min!r} AND {ra_max!r}\n"
        f"  AND {alias}.dec BETWEEN {dec_min!r} AND {dec_max!r}"
    )


def wow_field_stars_query(field: WowField, service: str) -> str:
    """Return Gaia DR3 sources of a Wow! field with their Bailer-Jones geometric distances."""
    if service not in _WOW_GAIA_TABLES:
        raise ValueError(f"unknown TAP service {service!r}")
    sources, distances = _WOW_GAIA_TABLES[service]
    columns = ",\n       ".join(_WOW_STAR_COLUMNS)
    return (
        f"SELECT {columns}\n"
        f"FROM {sources} AS g\n"
        f"LEFT OUTER JOIN {distances} AS d ON d.source_id = g.source_id\n"
        f"WHERE {_field_box(field, 'g')}\n"
        "ORDER BY g.source_id"
    )


def wow_xp_parameters_query(field: WowField) -> str:
    """Return the XP stellar parameters and extinctions of a Wow! field (GAVO only)."""
    columns = ",\n       ".join(_XP_COLUMNS)
    return (
        f"SELECT {columns}\n"
        "FROM xpparams2.main AS x\n"
        f"WHERE {_field_box(field, 'x')}\n"
        "ORDER BY x.source_id"
    )


def bayestar_profile_query(galactic_l_deg: float, galactic_b_deg: float) -> str:
    """Return the Bayestar19 reddening profile of the order-10 HEALPix holding a direction.

    The map is indexed by HEALPix in galactic coordinates (Green et al. 2019, ApJ 887, 93;
    GAVO table prdust.map_union).
    """
    if not -90.0 <= galactic_b_deg <= 90.0:
        raise ValueError("galactic latitude must lie in [-90, 90] degrees")
    return (
        "SELECT healpix, converged, dm_reliable_min, dm_reliable_max, best_fit\n"
        "FROM prdust.map_union\n"
        f"WHERE healpix = ivo_healpix_index(10, {galactic_l_deg % 360.0!r}, "
        f"{galactic_b_deg!r})"
    )
