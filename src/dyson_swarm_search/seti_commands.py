"""Archive side of the SETI ellipsoid analysis: target sample and matched pool (I/O).

Pre-registration version 2 (Zenodo 10.5281/zenodo.25381448): the matched-pool light
curves are fetched and the null rate is checked on them before any target light curve,
so this module never fetches the epoch photometry of a target.
"""

import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from dyson_swarm_search import archive
from dyson_swarm_search.adql import ellipsoid_targets_query, matched_pool_query
from dyson_swarm_search.change_point import STATISTIC_NAMES, SplitTable, has_usable_split
from dyson_swarm_search.config import Settings
from dyson_swarm_search.control_sample import star_properties, within_tolerance
from dyson_swarm_search.ellipsoid import (
    DR4_END_GAIA_TIME,
    DR4_START_GAIA_TIME,
    SN_1987A,
    WINDOW_SIGMAS,
    crossing_dates,
    delay_window_year,
    outside_window,
    within_window,
)
from dyson_swarm_search.ellipsoid_decision import (
    null_rate_is_calibrated,
    null_rates,
    pool_null_outcomes,
)
from dyson_swarm_search.ellipsoid_sampling import (
    TARGET_SAMPLE_SIZE,
    PoolDraw,
    draw_pool_stars,
    eligible_targets,
    sample_generator,
    shuffled,
)
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from dyson_swarm_search.progress import Progress, tracked
from dyson_swarm_search.results import write_table
from dyson_swarm_search.variability import LightCurve

Columns = dict[str, NDArray[Any]]


@dataclass(frozen=True, slots=True)
class TargetWindow:
    """Crossing window of one sampled target."""

    source_id: int
    crossing_day: float
    half_width_day: float


def _dr4_targets(
    settings: Settings,
) -> tuple[Columns, NDArray[np.bool_], NDArray[np.float64], NDArray[np.float64]]:
    """Rows of the listed stars, eligibility, crossing dates and window half-widths."""
    first_delay, last_delay = delay_window_year(SN_1987A, DR4_START_GAIA_TIME, DR4_END_GAIA_TIME)
    query = ellipsoid_targets_query(SN_1987A, settings.gaia_schema, first_delay, last_delay)
    rows = archive.read_columns(archive.cached_query(query, settings.data_dir))
    dates = crossing_dates(
        rows["ra"], rows["dec"], rows["parallax"], rows["parallax_error"], SN_1987A
    )
    eligible = eligible_targets(within_window(dates), rows["ruwe"])
    return rows, eligible, dates.gaia_time_day, WINDOW_SIGMAS * dates.uncertainty_day


def _light_curve(source_id: int, settings: Settings) -> LightCurve:
    paths = archive.cached_epoch_photometry(
        [source_id],
        settings.gaia_data_release,
        settings.data_dir,
        max_downloads=settings.max_epoch_downloads,
    )
    return light_curve_from_epoch_rows(archive.read_columns(paths[source_id]))


def _pool_check(window: TargetWindow, settings: Settings) -> Callable[[int], str | None]:
    def check(source_id: int) -> str | None:
        try:
            curve = _light_curve(source_id, settings)
        except ValueError as error:
            return str(error)
        if not has_usable_split(curve, window.crossing_day, window.half_width_day):
            return "too few epochs on a side of the crossing window"
        return None

    return check


def _candidates(rows: Columns, index: int, settings: Settings) -> list[int]:
    """Source ids of the stars matching one target whose crossing lies outside the window."""
    target = star_properties(rows, index)
    pool = archive.read_columns(
        archive.cached_query(matched_pool_query(target, settings.gaia_schema), settings.data_dir)
    )
    if len(pool["source_id"]) == 0:
        return []
    dates = crossing_dates(
        pool["ra"], pool["dec"], pool["parallax"], pool["parallax_error"], SN_1987A
    )
    usable = within_tolerance(target, pool) & outside_window(dates)
    return [int(source_id) for source_id in pool["source_id"][usable]]


def draw_matched_pool(settings: Settings) -> tuple[list[TargetWindow], list[PoolDraw]]:
    """Draw the matched pool for the first 500 targets of the pre-registered order."""
    rows, eligible, crossing, half_width = _dr4_targets(settings)
    rng = sample_generator()
    order = shuffled(rows["source_id"][eligible], rng)
    index_of = {int(source_id): index for index, source_id in enumerate(rows["source_id"])}
    windows: list[TargetWindow] = []
    draws: list[PoolDraw] = []
    taken: set[int] = set()
    progress = Progress("Targets drawn", min(len(order), TARGET_SAMPLE_SIZE))
    for source_id in order[:TARGET_SAMPLE_SIZE]:
        index = index_of[int(source_id)]
        window = TargetWindow(int(source_id), float(crossing[index]), float(half_width[index]))
        windows.append(window)
        try:
            candidates = _candidates(rows, index, settings)
        except ValueError as error:
            draws.append(PoolDraw(window.source_id, (), ((window.source_id, str(error)),)))
            progress.advance()
            continue
        draws.append(
            draw_pool_stars(window.source_id, candidates, rng, taken, _pool_check(window, settings))
        )
        progress.advance()
    return windows, draws


def run_seti_pool(null_rate: bool, settings: Settings) -> int:
    """Draw and fetch the matched pool, optionally check the null rate on it."""
    windows, draws = draw_matched_pool(settings)
    pool_size = sum(len(draw.kept) for draw in draws)
    short = sum(len(draw.kept) < 4 for draw in draws)
    print(
        f"{len(windows)} sampled targets; matched pool of {pool_size} stars "
        f"({short} targets with fewer than 4)"
    )
    table = [
        (
            window.source_id,
            f"{window.crossing_day:.2f}",
            f"{window.half_width_day:.2f}",
            " ".join(str(star) for star in draw.kept),
            "; ".join(f"{star}: {reason}" for star, reason in draw.rejected),
        )
        for window, draw in zip(windows, draws, strict=True)
    ]
    header = ("target_id", "crossing_gaia_time", "half_width_day", "pool_ids", "rejected")
    path = write_table(
        header, table, settings.data_dir / "results", "seti-pool", settings.gaia_schema
    )
    print(f"Results saved to {path}")
    if not null_rate:
        return 0
    return _check_null_rate(windows, draws, settings)


def _check_null_rate(windows: list[TargetWindow], draws: list[PoolDraw], settings: Settings) -> int:
    window_of = {window.source_id: window for window in windows}
    star_windows = {
        star: (window_of[draw.target_id].crossing_day, window_of[draw.target_id].half_width_day)
        for draw in draws
        for star in draw.kept
    }
    if not star_windows:
        print("Null rate: empty pool", file=sys.stderr)
        return 1
    stars = sorted(star_windows)
    curves = [_light_curve(star, settings) for star in stars]
    # Every split of every pool star is computed once, in parallel: the periodogram takes
    # about 0.2 s per half light curve, hours for the whole pool on one core.
    with ProcessPoolExecutor() as executor:
        splits = executor.map(SplitTable.of, curves, chunksize=8)
        progress = Progress("Pool light curves split", len(curves))
        tables = dict(zip(stars, tracked(splits, progress), strict=True))
    # A pseudo-target without placebo window can never be flagged and has no level to
    # compare with; it is reported and left out of the criterion.
    outcomes = [
        outcome
        for outcome in pool_null_outcomes(tables, star_windows).values()
        if outcome.placebo_window_count > 0
    ]
    print(f"{len(star_windows) - len(outcomes)} pseudo-targets without placebo window")
    if not outcomes:
        print("Null rate: no pseudo-target with placebo windows", file=sys.stderr)
        return 1
    rates = null_rates(outcomes)
    counts = [outcome.placebo_window_count for outcome in outcomes]
    passed = True
    for name in STATISTIC_NAMES:
        calibrated = null_rate_is_calibrated(rates[name], counts)
        passed &= calibrated
        print(f"null rate {name:<18} {rates[name]:.4f}  {'PASS' if calibrated else 'FAIL'}")
    print(f"Null-rate criterion on {len(outcomes)} pseudo-targets: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 4
