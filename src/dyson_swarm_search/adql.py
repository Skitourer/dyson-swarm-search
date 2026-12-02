"""ADQL query builders for the Gaia archive (pure string construction, validated inputs)."""

import re
from collections.abc import Iterable

from dyson_swarm_search.control_sample import (
    MAX_DISTANCE_PC,
    MAX_RUWE,
    MIN_PARALLAX_OVER_ERROR,
    MatchTolerance,
    StarProperties,
)
from dyson_swarm_search.positive_controls import (
    BOYAJIAN_STAR_DEC_DEG,
    BOYAJIAN_STAR_RA_DEG,
    ReferenceClass,
)

_SCHEMA_PATTERN = re.compile(r"gaiadr\d")

# AllWISE magnitudes come from the archive's copy of the AllWISE catalogue, linked to Gaia
# through the best-neighbour cross-match of the same release (Marrese et al. 2019, A&A 621, A144).
_ALLWISE_TABLE = "gaiadr1.allwise_original_valid"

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
    columns = ",\n       ".join(_GAIA_COLUMNS + _WISE_COLUMNS)
    return (
        f"SELECT {limit}{columns}\n"
        f"FROM {schema}.gaia_source AS g\n"
        f"LEFT JOIN {schema}.allwise_best_neighbour AS x ON x.source_id = g.source_id\n"
        f"LEFT JOIN {_ALLWISE_TABLE} AS w ON w.allwise_oid = x.allwise_oid\n"
    )


def sources_with_wise_query(source_ids: Iterable[int], schema: str) -> str:
    """Return a query for Gaia astrometry, photometry and AllWISE magnitudes of given sources."""
    checked_schema = _checked_schema(schema)
    ids = [int(source_id) for source_id in source_ids]
    if not ids or any(source_id <= 0 for source_id in ids):
        raise ValueError("source_ids must be a non-empty list of positive integers")
    id_list = ", ".join(str(source_id) for source_id in ids)
    return _select_with_wise(checked_schema) + f"WHERE g.source_id IN ({id_list})"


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
