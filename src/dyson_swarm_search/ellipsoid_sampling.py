"""Target sample and matched pool of the SETI ellipsoid pre-registration, version 2 (pure).

The archive serves DR4 epoch photometry one source per request, so version 2 (frozen on
18 December 2026, Zenodo 10.5281/zenodo.25381448) analyses a seeded random sample of the
eligible targets and one matched pool shared by all of them. One generator, seeded with
the Earth date of SN 1987A, first shuffles the targets and then draws the matched stars,
target after target, so the whole selection is reproducible from the cached queries.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.control_sample import MAX_RUWE

# Pre-registration v2, targets: seed of the shuffle, the Earth date of SN 1987A.
SAMPLE_SEED: Final = 19870223
# Pre-registration v2, targets: K = 500 kept targets, at most 1,000 fetched light curves.
TARGET_SAMPLE_SIZE: Final = 500
MAXIMUM_TARGET_FETCHES: Final = 1000
# Pre-registration v2, matched pool: 4 matched stars per sampled target.
POOL_STARS_PER_TARGET: Final = 4
# Implementation limit, recorded in the plan: at most three times the stars needed are
# fetched per target, so a target whose candidates mostly fail the quality rules cannot
# exhaust the archive budget; such a target gets fewer pool stars, which is reported.
MAXIMUM_POOL_FETCHES_PER_TARGET: Final = 3 * POOL_STARS_PER_TARGET

Int64Array = NDArray[np.int64]


def sample_generator() -> np.random.Generator:
    """Return the generator of the pre-registered selection, at its start."""
    return np.random.default_rng(SAMPLE_SEED)


def eligible_targets(inside_window: ArrayLike, ruwe: ArrayLike) -> NDArray[np.bool_]:
    """Whether each listed star is an eligible target: crossing inside, RUWE <= 1.4."""
    inside = np.asarray(inside_window, dtype=np.bool_)
    with np.errstate(invalid="ignore"):
        reliable = np.asarray(ruwe, dtype=np.float64) <= MAX_RUWE
    return inside & reliable


def shuffled(source_ids: Iterable[int], rng: np.random.Generator) -> Int64Array:
    """Sort the ids, then permute them with the generator.

    Sorting first makes the order independent of how the archive returned the rows.
    """
    ordered = np.unique(np.fromiter(source_ids, dtype=np.int64))
    return rng.permutation(ordered)


@dataclass(frozen=True, slots=True)
class PoolDraw:
    """Matched stars drawn for one target."""

    target_id: int
    kept: tuple[int, ...]
    rejected: tuple[tuple[int, str], ...]


def draw_pool_stars(
    target_id: int,
    candidate_ids: Iterable[int],
    rng: np.random.Generator,
    taken: set[int],
    check: Callable[[int], str | None],
) -> PoolDraw:
    """Draw up to 4 matched stars for one target, in a random order of its candidates.

    ``check`` returns None for a usable star, or the reason it is not (it fetches the light
    curve, so it is called only as long as stars are needed). Stars already in the pool
    are skipped without a fetch; at most ``MAXIMUM_POOL_FETCHES_PER_TARGET`` are checked.
    """
    kept: list[int] = []
    rejected: list[tuple[int, str]] = []
    for source_id in shuffled(candidate_ids, rng):
        if len(kept) == POOL_STARS_PER_TARGET or len(kept) + len(rejected) == (
            MAXIMUM_POOL_FETCHES_PER_TARGET
        ):
            break
        star = int(source_id)
        if star in taken or star == target_id:
            continue
        reason = check(star)
        if reason is None:
            kept.append(star)
            taken.add(star)
        else:
            rejected.append((star, reason))
    return PoolDraw(target_id, tuple(kept), tuple(rejected))


def pool_assignment(draws: Iterable[PoolDraw]) -> Mapping[int, int]:
    """Return, for every pool star, the target it was drawn for."""
    return {star: draw.target_id for draw in draws for star in draw.kept}
