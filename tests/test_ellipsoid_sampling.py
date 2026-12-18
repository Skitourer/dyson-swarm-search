import numpy as np
import pytest

from dyson_swarm_search.ellipsoid_sampling import (
    MAXIMUM_POOL_FETCHES_PER_TARGET,
    POOL_STARS_PER_TARGET,
    SAMPLE_SEED,
    PoolDraw,
    draw_pool_stars,
    eligible_targets,
    pool_assignment,
    sample_generator,
    shuffled,
)


def test_seed_is_the_earth_date_of_sn_1987a() -> None:
    assert SAMPLE_SEED == 19870223


def test_eligible_targets_need_the_window_and_a_reliable_astrometry() -> None:
    eligible = eligible_targets([True, True, False, True], [1.0, 1.5, 1.0, float("nan")])
    assert eligible.tolist() == [True, False, False, False]


def test_shuffle_is_reproducible_and_ignores_the_row_order() -> None:
    ids = [50, 10, 40, 20, 30]
    first = shuffled(ids, sample_generator())
    again = shuffled(list(reversed(ids)), sample_generator())
    assert first.tolist() == again.tolist()
    assert sorted(first.tolist()) == [10, 20, 30, 40, 50]


def test_shuffle_drops_repeated_ids() -> None:
    assert sorted(shuffled([3, 3, 1], sample_generator()).tolist()) == [1, 3]


def test_pool_draw_stops_at_four_usable_stars() -> None:
    checked: list[int] = []

    def check(source_id: int) -> str | None:
        checked.append(source_id)
        return None

    taken: set[int] = set()
    draw = draw_pool_stars(1, range(100, 120), sample_generator(), taken, check)
    assert len(draw.kept) == POOL_STARS_PER_TARGET
    assert checked == list(draw.kept)
    assert taken == set(draw.kept)
    assert draw.rejected == ()


def test_pool_draw_skips_taken_stars_and_the_target_without_fetching() -> None:
    checked: list[int] = []

    def check(source_id: int) -> str | None:
        checked.append(source_id)
        return None

    taken = {101, 102}
    draw = draw_pool_stars(103, [101, 102, 103, 104, 105], sample_generator(), taken, check)
    assert set(draw.kept) == {104, 105}
    assert set(checked) == {104, 105}


def test_pool_draw_records_rejections_and_caps_the_fetches() -> None:
    def check(source_id: int) -> str | None:
        return "too few epochs" if source_id % 2 else None

    draw = draw_pool_stars(1, range(1001, 1101, 2), sample_generator(), set(), check)
    assert draw.kept == ()
    assert len(draw.rejected) == MAXIMUM_POOL_FETCHES_PER_TARGET
    assert all(reason == "too few epochs" for _star, reason in draw.rejected)


def test_pool_draw_depends_on_the_generator_state() -> None:
    rng = np.random.default_rng(SAMPLE_SEED)
    first = draw_pool_stars(1, range(100, 200), rng, set(), lambda _star: None)
    second = draw_pool_stars(2, range(100, 200), rng, set(), lambda _star: None)
    assert first.kept != second.kept


def test_pool_assignment_maps_stars_to_their_target() -> None:
    draws = [PoolDraw(1, (10, 11), ()), PoolDraw(2, (12,), ((13, "no data"),))]
    assert pool_assignment(draws) == {10: 1, 11: 1, 12: 2}


@pytest.mark.parametrize("ids", [[], [7]])
def test_shuffle_of_tiny_lists(ids: list[int]) -> None:
    assert shuffled(ids, sample_generator()).tolist() == ids
