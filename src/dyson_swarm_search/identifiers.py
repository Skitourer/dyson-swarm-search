"""Correspondence of Gaia DR3 source ids with Gaia DR4 source ids (pure).

The pre-registration scores a candidate in DR4 only if its DR3 source maps to exactly one
DR4 source that maps back to it alone; a merged or split source is reported and not scored.
The correspondence comes from the archive table ``gaiadr4.dr3_neighbourhood`` and its
``probable_match`` flag (Gaia DR4 documentation, release 1.0, chapter 25).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike


class IdentifierStatus(StrEnum):
    """How a DR3 source carries over to DR4."""

    UNCHANGED = "unchanged"
    RENAMED = "renamed"
    SPLIT = "split"
    MERGED = "merged"
    MISSING = "missing"


@dataclass(frozen=True)
class IdentifierMatch:
    """The DR4 counterpart of one DR3 source; dr4_source_id is None unless scorable."""

    dr3_source_id: int
    status: IdentifierStatus
    dr4_source_id: int | None

    @property
    def scorable(self) -> bool:
        """Return whether the source is one and the same object in both releases."""
        return self.dr4_source_id is not None


def match_identifiers(
    dr3_source_ids: Iterable[int], neighbourhood: Mapping[str, ArrayLike]
) -> dict[int, IdentifierMatch]:
    """Classify each DR3 source from rows of the DR3 neighbourhood table.

    The rows must include every DR3 neighbour of every DR4 neighbour of the given sources,
    so that a DR4 source absorbing a second DR3 source is seen as merged.
    """
    dr4_ids = np.asarray(neighbourhood["source_id"], dtype=np.int64)
    dr3_ids = np.asarray(neighbourhood["dr3_source_id"], dtype=np.int64)
    probable = np.asarray(neighbourhood["probable_match"], dtype=bool)
    matches: dict[int, IdentifierMatch] = {}
    for dr3_source_id in dr3_source_ids:
        counterparts = np.unique(dr4_ids[probable & (dr3_ids == dr3_source_id)])
        if len(counterparts) == 0:
            status, dr4_source_id = IdentifierStatus.MISSING, None
        elif len(counterparts) > 1:
            status, dr4_source_id = IdentifierStatus.SPLIT, None
        elif len(np.unique(dr3_ids[probable & (dr4_ids == counterparts[0])])) > 1:
            status, dr4_source_id = IdentifierStatus.MERGED, None
        else:
            dr4_source_id = int(counterparts[0])
            status = (
                IdentifierStatus.UNCHANGED
                if dr4_source_id == dr3_source_id
                else IdentifierStatus.RENAMED
            )
        matches[dr3_source_id] = IdentifierMatch(dr3_source_id, status, dr4_source_id)
    return matches
