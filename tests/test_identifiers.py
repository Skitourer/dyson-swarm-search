"""Tests of the Gaia DR3 to DR4 source correspondence, on fictitious source ids."""

import numpy as np

from dyson_swarm_search.control_sample import drop_repeated_sources
from dyson_swarm_search.identifiers import IdentifierStatus, match_identifiers


def neighbourhood(rows: list[tuple[int, int, bool]]) -> dict[str, np.ndarray]:
    """Return DR3 neighbourhood rows given as (DR4 source_id, dr3_source_id, probable)."""
    dr4_ids, dr3_ids, probable = zip(*rows, strict=True)
    return {
        "source_id": np.array(dr4_ids),
        "dr3_source_id": np.array(dr3_ids),
        "probable_match": np.array(probable),
    }


def test_identifier_statuses() -> None:
    rows = neighbourhood(
        [
            (10, 10, True),  # unchanged
            (21, 20, True),  # renamed
            (31, 30, True),  # split into 31 and 32
            (32, 30, True),
            (40, 40, True),  # merged with DR3 source 41
            (40, 41, True),
            (50, 50, False),  # only an improbable neighbour: missing
            (60, 60, True),  # an improbable second neighbour does not merge
            (60, 61, False),
        ]
    )
    matches = match_identifiers([10, 20, 30, 40, 50, 60, 70], rows)
    statuses = {dr3_id: match.status for dr3_id, match in matches.items()}
    assert statuses == {
        10: IdentifierStatus.UNCHANGED,
        20: IdentifierStatus.RENAMED,
        30: IdentifierStatus.SPLIT,
        40: IdentifierStatus.MERGED,
        50: IdentifierStatus.MISSING,
        60: IdentifierStatus.UNCHANGED,
        70: IdentifierStatus.MISSING,
    }
    assert matches[20].dr4_source_id == 21
    assert [dr3_id for dr3_id, match in matches.items() if match.scorable] == [10, 20, 60]


def test_repeated_sources_are_dropped_entirely() -> None:
    rows = {"source_id": np.array([1, 2, 2, 3]), "w1mpro": np.array([9.0, 8.0, 8.5, 7.0])}
    kept = drop_repeated_sources(rows)
    assert kept["source_id"].tolist() == [1, 3]
    assert kept["w1mpro"].tolist() == [9.0, 7.0]
