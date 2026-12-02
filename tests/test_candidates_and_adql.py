import pytest

from dyson_swarm_search.adql import (
    dr3_neighbourhood_query,
    nearby_wise_detected_query,
    sources_with_wise_query,
)
from dyson_swarm_search.candidates import (
    HEPHAISTOS_CANDIDATES,
    ContaminationVerdict,
    candidate_by_label,
    viable_candidates,
)
from dyson_swarm_search.config import load_settings


def test_candidate_labels_and_ids_are_unique() -> None:
    labels = [candidate.label for candidate in HEPHAISTOS_CANDIDATES]
    ids = [candidate.gaia_dr3_source_id for candidate in HEPHAISTOS_CANDIDATES]
    assert labels == list("ABCDEFGHIJ")
    assert len(set(ids)) == len(ids)


def test_viable_candidates_exclude_explained_infrared_excess() -> None:
    viable = viable_candidates()
    assert {c.label for c in viable} == set("ADEFHIJ")
    assert all(c.contamination is not ContaminationVerdict.CONFIRMED for c in viable)


def test_candidate_lookup_is_case_insensitive() -> None:
    assert candidate_by_label("d").gaia_dr3_source_id == 2660349163149053824
    with pytest.raises(KeyError):
        candidate_by_label("Z")


def test_sources_query_lists_ids_and_joins_allwise() -> None:
    query = sources_with_wise_query([1, 22], "gaiadr3")
    assert "FROM gaiadr3.gaia_source AS g" in query
    assert "gaiadr3.allwise_best_neighbour AS x ON x.source_id = g.source_id" in query
    assert "g.phot_bp_rp_excess_factor" in query
    assert "w.w4mpro_error" in query
    assert query.endswith("WHERE g.source_id IN (1, 22)")


def test_dr4_query_reaches_allwise_through_probable_dr3_matches() -> None:
    query = sources_with_wise_query([1, 22], "gaiadr4")
    assert "FROM gaiadr4.gaia_source AS g" in query
    assert "gaiadr4.dr3_neighbourhood AS n" in query
    assert "n.probable_match = 'true'" in query
    assert "gaiadr3.allwise_best_neighbour AS x ON x.source_id = n.dr3_source_id" in query
    assert "gaiadr4.allwise_best_neighbour" not in query
    assert (
        "(g.phot_bp_mean_flux + g.phot_rp_mean_flux) / g.phot_g_mean_flux "
        "AS phot_bp_rp_excess_factor"
    ) in query
    assert query.endswith("WHERE g.source_id IN (1, 22)")


def test_neighbourhood_query_includes_second_level_neighbours() -> None:
    query = dr3_neighbourhood_query([5, 6])
    assert "FROM gaiadr4.dr3_neighbourhood AS n" in query
    assert "WHERE m.dr3_source_id IN (5, 6))" in query
    with pytest.raises(ValueError, match="source_ids"):
        dr3_neighbourhood_query([0])


@pytest.mark.parametrize("schema", ["gaiadr3; DROP", "public", ""])
def test_queries_reject_unexpected_schemas(schema: str) -> None:
    with pytest.raises(ValueError, match="schema"):
        sources_with_wise_query([1], schema)


@pytest.mark.parametrize("ids", [[], [0], [-5]])
def test_sources_query_rejects_invalid_ids(ids: list[int]) -> None:
    with pytest.raises(ValueError, match="source_ids"):
        sources_with_wise_query(ids, "gaiadr3")


def test_nearby_query_converts_distance_to_parallax() -> None:
    query = nearby_wise_detected_query("gaiadr3", max_distance_pc=100.0, top=50)
    assert query.startswith("SELECT TOP 50 ")
    assert "g.parallax >= 10.000000" in query
    assert "g.ruwe <= 1.400" in query
    # A magnitude without error is an AllWISE upper limit, not a detection.
    assert "w.w4mpro_error IS NOT NULL" in query


def test_nearby_query_rejects_non_positive_limits() -> None:
    with pytest.raises(ValueError, match="positive"):
        nearby_wise_detected_query("gaiadr3", max_distance_pc=0.0)


def test_settings_defaults_and_release_label() -> None:
    settings = load_settings({})
    assert settings.gaia_schema == "gaiadr3"
    assert settings.gaia_data_release == "Gaia DR3"
    assert load_settings({"DSS_GAIA_SCHEMA": "gaiadr4"}).gaia_data_release == "Gaia DR4"


def test_settings_reject_invalid_schema() -> None:
    with pytest.raises(ValueError, match="DSS_GAIA_SCHEMA"):
        load_settings({"DSS_GAIA_SCHEMA": "gaia"})
