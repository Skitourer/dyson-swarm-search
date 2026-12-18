"""Command-line entry point: list candidates, query the archive, fetch and score light curves."""

import argparse
import dataclasses
import os
import sys
from collections.abc import Callable, Generator, Iterable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import partial
from typing import Any

import numpy as np
from astropy.coordinates import SkyCoord
from numpy.typing import NDArray

from dyson_swarm_search import archive, mie
from dyson_swarm_search.adql import (
    bayestar_profile_query,
    boyajian_star_query,
    control_pool_query,
    dr3_neighbourhood_query,
    ellipsoid_targets_query,
    nilipour_sample_query,
    reference_variables_query,
    sources_with_wise_query,
    wow_field_stars_query,
    wow_xp_parameters_query,
)
from dyson_swarm_search.candidates import (
    HEPHAISTOS_CANDIDATES,
    Candidate,
    candidate_by_label,
    viable_candidates,
)
from dyson_swarm_search.config import Settings, load_settings
from dyson_swarm_search.control_sample import (
    DEFAULT_CONTROL_SIZE,
    MAX_RUWE,
    MatchTolerance,
    StarProperties,
    drop_repeated_sources,
    select_control_sample,
    star_properties,
    swarm_like_p_values,
)
from dyson_swarm_search.ellipsoid import (
    DAYS_PER_JULIAN_YEAR,
    DR3_END_GAIA_TIME,
    DR3_START_GAIA_TIME,
    DR4_END_GAIA_TIME,
    DR4_START_GAIA_TIME,
    LIGHT_YEARS_PER_PARSEC,
    MINIMUM_PARALLAX_OVER_ERROR,
    SN_1987A,
    WINDOW_SIGMAS,
    angular_separation_rad,
    crossing_dates,
    crossing_delay_year,
    delay_window_year,
    julian_epoch,
    within_window,
)
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from dyson_swarm_search.identifiers import IdentifierMatch, match_identifiers
from dyson_swarm_search.injection import (
    EFFICIENCY_TOLERANCE,
    EXCLUSION_EFFICIENCY,
    Mapper,
    Scorer,
    Swarm,
    crossing_time_day,
    detection_efficiency,
    largest_drop,
    seed_difference,
)
from dyson_swarm_search.positive_controls import (
    PREDICTIONS,
    ReferenceClass,
    class_medians,
)
from dyson_swarm_search.progress import Progress, tracked
from dyson_swarm_search.replication import (
    NILIPOUR_EVENTS,
    NILIPOUR_TOTAL,
    NilipourEvent,
    delay_bounds_year,
    nilipour_selection,
    published_source_ids,
)
from dyson_swarm_search.results import ControlResult, write_results, write_table
from dyson_swarm_search.seti_commands import run_seti_pool
from dyson_swarm_search.variability import LightCurve, VariabilityScore, score_light_curve
from dyson_swarm_search.verdict import (
    DEFAULT_ALPHA,
    ROBUSTNESS_TOLERANCE_SCALES,
    classify,
    color_slope_interval,
    false_positive_limit,
    false_positive_rate,
    is_grey,
    is_robust,
)
from dyson_swarm_search.wow_signal import (
    WOW_FIELDS,
    WOW_SOURCE_EVENTS,
    WowField,
    chance_hit_probability,
    is_solar_type,
    largest_reddening_step,
    overlaps_target,
    wow_target_distance,
)

_STATISTICS_HEADER = "excess_var  asymmetry  dip_frac  color_slope  period_power"
# Injection grid: covering fractions spanning, with margin, those fitted to the candidates
# (Suazo et al. 2024, MNRAS 531, 695) and element sizes from tiny to larger than the star.
_COVERING_FRACTIONS = (0.001, 0.003, 0.01, 0.03, 0.1, 0.3)
_ELEMENT_AREA_RATIOS = (1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0)
# Data collection windows of the Gaia releases whose epoch photometry is searched.
_WINDOWS = {
    "dr3": (DR3_START_GAIA_TIME, DR3_END_GAIA_TIME),
    "dr4": (DR4_START_GAIA_TIME, DR4_END_GAIA_TIME),
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return its exit code."""
    arguments = _parser().parse_args(argv)
    settings = load_settings()
    if settings.gaia_user is not None and settings.gaia_password is not None:
        archive.use_gaia_account(settings.gaia_user, settings.gaia_password)
    try:
        return arguments.handler(arguments, settings)
    except archive.DownloadLimitError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        # Network failures of the archive clients (requests exceptions derive from OSError),
        # such as HTTP 429 when the Gaia archive is overloaded, are reported without a
        # traceback; nothing is cached, so the command can simply be rerun.
        print(f"Archive or file access failed: {error}", file=sys.stderr)
        return 3


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dyson-swarm-search", description="Search for partial Dyson swarms in Gaia data."
    )
    commands = parser.add_subparsers(required=True, metavar="command")

    listing = commands.add_parser("candidates", help="list published Dyson sphere candidates")
    listing.add_argument("--viable", action="store_true", help="hide contaminated candidates")
    listing.set_defaults(handler=_list_candidates)

    for name, handler, help_text in (
        ("identifiers", _check_identifiers, "check that candidates keep one Gaia DR4 source"),
        ("query", _query_candidates, "fetch Gaia and AllWISE photometry of candidates"),
        ("fetch-light-curves", _fetch_light_curves, "download Gaia epoch photometry"),
        ("score", _score_candidates, "compute variability statistics of downloaded light curves"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("labels", nargs="*", help="candidate labels (default: all viable)")
        command.set_defaults(handler=handler)

    control = commands.add_parser(
        "control", help="compare candidate statistics with a matched control sample"
    )
    control.add_argument("labels", nargs="*", help="candidate labels (default: all viable)")
    control.add_argument(
        "--size",
        type=_positive_int,
        default=DEFAULT_CONTROL_SIZE,
        help="control stars per candidate",
    )
    control.add_argument(
        "--tolerance-scale",
        type=_positive_float,
        default=1.0,
        help="multiply every matching tolerance, e.g. 0.5 and 2 for the sensitivity test",
    )
    _add_workers_option(control)
    control.set_defaults(handler=_rank_against_controls)

    robustness = commands.add_parser(
        "robustness",
        help="redo the control comparison with tolerances halved and doubled (sensitivity test)",
    )
    robustness.add_argument("labels", nargs="*", help="candidate labels (default: all viable)")
    robustness.add_argument(
        "--size", type=_positive_int, default=DEFAULT_CONTROL_SIZE, help="control stars"
    )
    _add_workers_option(robustness)
    robustness.set_defaults(handler=_check_robustness)

    negative = commands.add_parser(
        "negative-control",
        help="false-positive rate of each candidate's control stars, without its light curve",
    )
    negative.add_argument("labels", nargs="*", help="candidate labels (default: all viable)")
    negative.add_argument(
        "--size", type=_positive_int, default=DEFAULT_CONTROL_SIZE, help="control stars"
    )
    _add_workers_option(negative)
    negative.set_defaults(handler=_check_negative_controls)

    positive = commands.add_parser(
        "positive-controls", help="score known variables and check the expected class ordering"
    )
    positive.add_argument(
        "--per-class", type=_positive_int, default=100, help="variables fetched per class"
    )
    _add_workers_option(positive)
    positive.set_defaults(handler=_check_positive_controls)

    injection = commands.add_parser(
        "injection-recovery",
        help="detection efficiency of simulated swarms injected into a candidate's control stars",
    )
    injection.add_argument("label", help="candidate whose control stars receive the injections")
    injection.add_argument("--size", type=_positive_int, default=DEFAULT_CONTROL_SIZE)
    injection.add_argument("--alpha", type=_positive_float, default=DEFAULT_ALPHA)
    injection.add_argument("--star-radius", type=_positive_float, default=0.3, help="R_sun")
    injection.add_argument("--star-mass", type=_positive_float, default=0.3, help="M_sun")
    injection.add_argument("--orbit", type=_positive_float, default=0.1, help="au")
    injection.add_argument("--seed", type=int, default=20261202)
    _add_workers_option(injection)
    injection.set_defaults(handler=_measure_detection_efficiency)

    mie_command = commands.add_parser(
        "mie-color-slope",
        help="BP/RP dimming ratio of astronomical silicate grains versus grain radius",
    )
    mie_command.add_argument(
        "--temperature",
        type=_positive_float,
        action="append",
        help="black-body temperature of the star in K, repeatable (default: 3000 and 6000)",
    )
    mie_command.add_argument(
        "--tolerance",
        type=_positive_float,
        default=None,
        help="mark radii whose ratio lies within this distance of 1 (grey)",
    )
    mie_command.add_argument(
        "--size-distribution",
        action="store_true",
        help="power-law grain sizes (MRN, dn/da ~ a^-3.5) instead of a single size",
    )
    mie_command.set_defaults(handler=_compute_mie_color_slope)

    ellipsoid_command = commands.add_parser(
        "ellipsoid-targets",
        help="stars whose SN 1987A SETI ellipsoid crossing date lies in a Gaia window",
    )
    ellipsoid_command.add_argument(
        "--window",
        choices=sorted(_WINDOWS),
        default="dr4",
        help="Gaia data collection window the crossing date +/- sigmas must fit in",
    )
    ellipsoid_command.add_argument(
        "--sigmas",
        type=_positive_float,
        default=WINDOW_SIGMAS,
        help="crossing-date uncertainties kept inside the window (pre-registered value: 2)",
    )
    ellipsoid_command.set_defaults(handler=_select_ellipsoid_targets)

    seti_pool = commands.add_parser(
        "seti-pool",
        help="draw and fetch the SETI matched pool (pre-registration v2), never a target",
    )
    seti_pool.add_argument(
        "--null-rate",
        action="store_true",
        help="then check the pre-registered null-rate criterion on the pool",
    )
    seti_pool.set_defaults(handler=_draw_seti_pool)

    replication = commands.add_parser(
        "replicate-nilipour",
        help="redo the 465 Gaia DR3 ellipsoid targets of Nilipour et al. 2023 and compare",
    )
    replication.set_defaults(handler=_replicate_nilipour)

    wow = commands.add_parser(
        "wow-fields",
        help="Gaia stars of the two Wow! signal fields and their SETI ellipsoid target distances",
    )
    wow.set_defaults(handler=_report_wow_fields)
    return parser


def _positive_float(text: str) -> float:
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError("must be a positive number")
    return value


def _add_workers_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--workers",
        type=_positive_int,
        default=os.cpu_count() or 1,
        help="processes scoring light curves in parallel (default: all CPUs)",
    )


def _positive_int(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def _selected(labels: Sequence[str]) -> tuple[Candidate, ...]:
    if not labels:
        return viable_candidates()
    return tuple(candidate_by_label(label) for label in labels)


def _list_candidates(arguments: argparse.Namespace, _settings: Settings) -> int:
    candidates = viable_candidates() if arguments.viable else HEPHAISTOS_CANDIDATES
    for candidate in candidates:
        print(
            f"{candidate.label}  {candidate.designation}  {candidate.gaia_dr3_source_id:>19}  "
            f"{candidate.contamination.value:<10}  {candidate.discovery_reference}"
        )
    return 0


def _check_identifiers(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    matches = _dr4_identifiers(candidates, settings)
    print("label  dr3_source_id        dr4_source_id        status")
    for candidate in candidates:
        match = matches[candidate.gaia_dr3_source_id]
        dr4 = "" if match.dr4_source_id is None else str(match.dr4_source_id)
        print(
            f"{candidate.label:<5}  {candidate.gaia_dr3_source_id:<19}  {dr4:<19}  "
            f"{match.status.value}"
        )
    return 0 if all(match.scorable for match in matches.values()) else 1


def _dr4_identifiers(
    candidates: Sequence[Candidate], settings: Settings
) -> dict[int, IdentifierMatch]:
    dr3_ids = [candidate.gaia_dr3_source_id for candidate in candidates]
    path = archive.cached_query(dr3_neighbourhood_query(dr3_ids), settings.data_dir)
    return match_identifiers(dr3_ids, archive.read_columns(path))


def _source_ids(candidates: Sequence[Candidate], settings: Settings) -> dict[Candidate, int]:
    """Return each candidate's source id in the configured release; unscorable ones are left out.

    Candidates are identified by their DR3 source; in DR4 a merged, split or missing source
    is reported and not scored (pre-registration, Targets).
    """
    if settings.gaia_schema != "gaiadr4":
        return {candidate: candidate.gaia_dr3_source_id for candidate in candidates}
    matches = _dr4_identifiers(candidates, settings)
    ids: dict[Candidate, int] = {}
    for candidate in candidates:
        match = matches[candidate.gaia_dr3_source_id]
        if match.dr4_source_id is None:
            print(
                f"{candidate.label:<5}  not scored: DR4 source {match.status.value}",
                file=sys.stderr,
            )
        else:
            ids[candidate] = match.dr4_source_id
    return ids


def _query_candidates(arguments: argparse.Namespace, settings: Settings) -> int:
    ids = list(_source_ids(_selected(arguments.labels), settings).values())
    if not ids:
        return 1
    query = sources_with_wise_query(ids, settings.gaia_schema)
    path = archive.cached_query(query, settings.data_dir)
    rows = len(next(iter(archive.read_columns(path).values()), []))
    print(f"Saved {rows} rows to {path}")
    return 0


def _fetch_light_curves(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    paths = archive.cached_epoch_photometry(
        list(_source_ids(candidates, settings).values()),
        settings.gaia_data_release,
        settings.data_dir,
        max_downloads=settings.max_epoch_downloads,
    )
    print(f"{len(paths)} of {len(candidates)} light curves available in {settings.data_dir}")
    return 0 if len(paths) == len(candidates) else 1


def _score_candidates(arguments: argparse.Namespace, settings: Settings) -> int:
    source_ids = _source_ids(_selected(arguments.labels), settings)
    paths = archive.cached_epoch_photometry(
        list(source_ids.values()),
        settings.gaia_data_release,
        settings.data_dir,
        max_downloads=settings.max_epoch_downloads,
    )
    print(f"label  epochs  {_STATISTICS_HEADER}")
    for candidate, source_id in source_ids.items():
        path = paths.get(source_id)
        if path is None:
            print(f"{candidate.label:<5}  no epoch photometry", file=sys.stderr)
            continue
        light_curve = light_curve_from_epoch_rows(archive.read_columns(path))
        score = score_light_curve(light_curve)
        print(
            f"{candidate.label:<5}  {len(light_curve.times_day):>6}  "
            f"{score.excess_variance:>10.2e}  {score.dimming_asymmetry:>9.3f}  "
            f"{score.dip_fraction:>8.3f}  {score.dip_color_slope:>11.3f}  "
            f"{score.periodicity_power:>12.3f}"
        )
    return 0


def _rank_against_controls(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    source_ids = _source_ids(candidates, settings)
    rows = _candidate_rows(source_ids, settings)
    print(
        f"label  controls  {_STATISTICS_HEADER}  slope_95%_interval  verdict"
        "  (empirical p-values, swarm-like tail)"
    )
    results: list[ControlResult] = []
    for candidate, source_id in source_ids.items():
        result = _control_result(
            candidate, source_id, rows, arguments.tolerance_scale, arguments, settings
        )
        if result is not None:
            _print_result(result)
            results.append(result)
    _save(results, "control", settings)
    return 0 if len(results) == len(candidates) else 1


def _check_robustness(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    source_ids = _source_ids(candidates, settings)
    rows = _candidate_rows(source_ids, settings)
    exit_code = 0 if len(source_ids) == len(candidates) else 1
    scales = "  ".join(f"x{scale:<11}" for scale in ROBUSTNESS_TOLERANCE_SCALES)
    print(f"label  {scales}  robust")
    results: list[ControlResult] = []
    for candidate, source_id in source_ids.items():
        by_scale = [
            _control_result(candidate, source_id, rows, scale, arguments, settings)
            for scale in ROBUSTNESS_TOLERANCE_SCALES
        ]
        complete = [result for result in by_scale if result is not None]
        results.extend(complete)
        if len(complete) < len(by_scale):
            exit_code = 1
            continue
        verdicts = [result.verdict for result in complete]
        robust = "yes" if is_robust(verdicts) else "NO"
        print(f"{candidate.label:<5}  " + "  ".join(f"{v.value:<12}" for v in verdicts) + robust)
    _save(results, "robustness", settings)
    return exit_code


def _candidate_rows(source_ids: dict[Candidate, int], settings: Settings) -> archive.Columns:
    if not source_ids:
        return {"source_id": np.array([], dtype=np.int64)}
    query = sources_with_wise_query(list(source_ids.values()), settings.gaia_schema)
    return _wise_rows(query, settings)


def _wise_rows(query: str, settings: Settings) -> archive.Columns:
    """Run a Gaia + AllWISE query, dropping sources with an ambiguous AllWISE match."""
    return drop_repeated_sources(
        archive.read_columns(archive.cached_query(query, settings.data_dir))
    )


def _control_result(
    candidate: Candidate,
    source_id: int,
    rows: archive.Columns,
    tolerance_scale: float,
    arguments: argparse.Namespace,
    settings: Settings,
) -> ControlResult | None:
    """Apply the decision rule to one candidate; report and return None when impossible."""
    matches = np.flatnonzero(rows["source_id"] == source_id)
    if len(matches) == 0:
        print(f"{candidate.label:<5}  not in the Gaia query result", file=sys.stderr)
        return None
    target = star_properties(rows, int(matches[0]))
    tolerance = MatchTolerance().scaled(tolerance_scale)
    control_ids = _control_ids(target, settings, arguments.size, tolerance)
    light_curves = _light_curves_by_source([target.source_id, *control_ids], settings)
    curve = light_curves.pop(target.source_id, None)
    if curve is None or len(light_curves) < 2:
        print(f"{candidate.label:<5}  no epoch photometry to compare", file=sys.stderr)
        return None
    progress = Progress(f"{candidate.label}: control light curves scored", len(light_curves))
    with _scoring_mapper(arguments.workers, len(light_curves), progress) as mapper:
        controls = list(mapper(score_light_curve, light_curves.values()))
    score = score_light_curve(curve)
    interval = color_slope_interval(curve.bp_flux, curve.rp_flux)
    return ControlResult(
        label=candidate.label,
        source_id=target.source_id,
        tolerance_scale=tolerance_scale,
        control_count=len(controls),
        p_values=swarm_like_p_values(score, controls),
        color_slope_low=interval[0],
        color_slope_high=interval[1],
        verdict=classify(score, controls, interval),
        false_positive_rate=false_positive_rate(controls),
        false_positive_limit=false_positive_limit(len(controls)),
    )


def _print_result(result: ControlResult) -> None:
    """Print p-values, colour-slope interval and verdict, then the negative control."""
    p = result.p_values
    print(
        f"{result.label:<5}  {result.control_count:>8}  {p['excess_variance']:>10.4f}  "
        f"{p['dimming_asymmetry']:>9.4f}  {p['dip_fraction']:>8.4f}  "
        f"{p['dip_color_slope']:>11.4f}  {p['periodicity_power']:>12.4f}  "
        f"[{result.color_slope_low:5.2f}, {result.color_slope_high:5.2f}]  "
        f"{result.verdict.value}"
    )
    outcome = "PASS" if result.false_positive_rate <= result.false_positive_limit else "FAIL"
    print(
        f"{'':5}  negative control: {result.false_positive_rate:.4f} of controls variable at "
        f"alpha = {DEFAULT_ALPHA} (limit {result.false_positive_limit:.4f})  {outcome}"
    )


def _check_negative_controls(arguments: argparse.Namespace, settings: Settings) -> int:
    """Test each control star against the others, never loading the candidate's light curve.

    Same control sample (tolerance scale 1) and same rule as the negative-control line of
    ``control``, so this pre-registered criterion can be checked before any candidate
    light curve is fetched.
    """
    candidates = _selected(arguments.labels)
    source_ids = _source_ids(candidates, settings)
    rows = _candidate_rows(source_ids, settings)
    exit_code = 0 if len(source_ids) == len(candidates) else 1
    print("label  controls  false_positive_rate  limit   outcome")
    table: list[list[object]] = []
    for candidate, source_id in source_ids.items():
        matches = np.flatnonzero(rows["source_id"] == source_id)
        if len(matches) == 0:
            print(f"{candidate.label:<5}  not in the Gaia query result", file=sys.stderr)
            exit_code = 1
            continue
        target = star_properties(rows, int(matches[0]))
        control_ids = _control_ids(target, settings, arguments.size, MatchTolerance())
        light_curves = list(_light_curves_by_source(control_ids, settings).values())
        if len(light_curves) < 2:
            print(f"{candidate.label:<5}  too few control light curves", file=sys.stderr)
            exit_code = 1
            continue
        progress = Progress(f"{candidate.label}: control light curves scored", len(light_curves))
        with _scoring_mapper(arguments.workers, len(light_curves), progress) as mapper:
            scores = list(mapper(score_light_curve, light_curves))
        rate = false_positive_rate(scores)
        limit = false_positive_limit(len(scores))
        outcome = "PASS" if rate <= limit else "FAIL"
        if outcome == "FAIL":
            exit_code = 1
        print(f"{candidate.label:<5}  {len(scores):>8}  {rate:>19.4f}  {limit:.4f}  {outcome}")
        table.append([candidate.label, source_id, len(scores), rate, limit, outcome])
    if table:
        _save_table(
            [
                "label",
                "source_id",
                "control_count",
                "false_positive_rate",
                "false_positive_limit",
                "outcome",
            ],
            table,
            "negative-control",
            settings,
        )
    return exit_code


def _save_table(
    header: Sequence[str], rows: Sequence[Sequence[object]], command: str, settings: Settings
) -> None:
    path = write_table(header, rows, settings.data_dir / "results", command, settings.gaia_schema)
    print(f"Results saved to {path}")


def _save(results: list[ControlResult], command: str, settings: Settings) -> None:
    if results:
        path = write_results(results, settings.data_dir / "results", command, settings.gaia_schema)
        print(f"Results saved to {path}")


def _control_ids(
    target: StarProperties, settings: Settings, size: int, tolerance: MatchTolerance
) -> list[int]:
    pool = _wise_rows(control_pool_query(target, settings.gaia_schema, tolerance), settings)
    return select_control_sample(target, pool, size, tolerance)


def _measure_detection_efficiency(arguments: argparse.Namespace, settings: Settings) -> int:
    candidate = candidate_by_label(arguments.label)
    source_ids = _source_ids([candidate], settings)
    rows = _candidate_rows(source_ids, settings)
    if len(rows["source_id"]) == 0:
        print(f"{candidate.label}  not in the Gaia query result", file=sys.stderr)
        return 1
    target = star_properties(rows, 0)
    control_ids = _control_ids(target, settings, arguments.size, MatchTolerance())
    light_curves = list(_light_curves_by_source(control_ids, settings).values())
    print(f"{len(light_curves)} control light curves of candidate {candidate.label}")
    # The uninjected curves, then every swarm of the grid for each of the two seeds.
    grid_cells = len(_COVERING_FRACTIONS) * len(_ELEMENT_AREA_RATIOS)
    progress = Progress(
        f"{candidate.label}: light curves scored", len(light_curves) * (1 + 2 * grid_cells)
    )
    with _scoring_mapper(arguments.workers, len(light_curves), progress) as mapper:
        reference = list(mapper(score_light_curve, light_curves))
        # A second seed checks that the grid does not depend on the random draws.
        grid, other_seed_grid = (
            _efficiency_grid(light_curves, reference, seed, arguments, mapper)
            for seed in (arguments.seed, arguments.seed + 1)
        )
    print("covering  " + "  ".join(f"a={ratio:<8.0e}" for ratio in _ELEMENT_AREA_RATIOS))
    for covering_fraction, efficiencies in zip(_COVERING_FRACTIONS, grid, strict=True):
        cells = (f"{e:>9.2f}{'*' if e >= EXCLUSION_EFFICIENCY else ' '}" for e in efficiencies)
        print(f"{covering_fraction:<8}  " + "  ".join(cells))
    print(f"* excluded if the candidate is quiet (efficiency >= {EXCLUSION_EFFICIENCY})")
    difference = seed_difference(grid, other_seed_grid)
    print(
        f"{_pass_or_fail(difference)}  seeds {arguments.seed} and {arguments.seed + 1} differ "
        f"by at most {difference:.2f} (limit {EFFICIENCY_TOLERANCE})"
    )
    drop = largest_drop(grid)
    print(
        f"{_pass_or_fail(drop)}  efficiency falls by at most {drop:.2f} when the covering "
        f"fraction increases (limit {EFFICIENCY_TOLERANCE})"
    )
    cells = [
        [candidate.label, seed, covering_fraction, ratio, efficiency]
        for seed, seed_grid in ((arguments.seed, grid), (arguments.seed + 1, other_seed_grid))
        for covering_fraction, efficiencies in zip(_COVERING_FRACTIONS, seed_grid, strict=True)
        for ratio, efficiency in zip(_ELEMENT_AREA_RATIOS, efficiencies, strict=True)
    ]
    _save_table(
        ["label", "seed", "covering_fraction", "element_area_ratio", "efficiency"],
        cells,
        "injection-recovery",
        settings,
    )
    _save_table(
        ["label", "check", "value", "limit", "outcome"],
        [
            [
                candidate.label,
                "seed_difference",
                difference,
                EFFICIENCY_TOLERANCE,
                _pass_or_fail(difference),
            ],
            [candidate.label, "largest_drop", drop, EFFICIENCY_TOLERANCE, _pass_or_fail(drop)],
        ],
        "injection-recovery-criteria",
        settings,
    )
    # A failed pass criterion stops the analysis (pre-registration), as for negative-control.
    passed = _pass_or_fail(difference) == "PASS" and _pass_or_fail(drop) == "PASS"
    return 0 if passed else 1


def _pass_or_fail(deviation: float) -> str:
    return "PASS" if deviation <= EFFICIENCY_TOLERANCE else "FAIL"


def _efficiency_grid(
    light_curves: list[LightCurve],
    reference: list[VariabilityScore],
    seed: int,
    arguments: argparse.Namespace,
    mapper: Mapper,
) -> list[list[float]]:
    """Return detection efficiencies, rows by covering fraction, columns by element size."""
    rng = np.random.default_rng(seed)
    grid: list[list[float]] = []
    for covering_fraction in _COVERING_FRACTIONS:
        row: list[float] = []
        for ratio in _ELEMENT_AREA_RATIOS:
            crossing = crossing_time_day(
                arguments.star_radius, arguments.star_mass, arguments.orbit, ratio
            )
            swarm = Swarm(covering_fraction, ratio, crossing)
            row.append(
                detection_efficiency(
                    light_curves, swarm, rng, arguments.alpha, reference=reference, mapper=mapper
                )
            )
        grid.append(row)
    return grid


@contextmanager
def _scoring_mapper(workers: int, task_count: int, progress: Progress) -> Generator[Mapper]:
    """Yield a map that scores in a process pool (or in place for one worker).

    ``task_count`` is the number of curves per call, which sizes the chunks; ``progress``
    counts every curve scored, over all calls.
    """
    if workers == 1:
        yield _tracked_mapper(map, progress)
        return
    # A few chunks per worker balance the load without paying one round trip per curve.
    chunk_size = max(1, task_count // (4 * workers))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        yield _tracked_mapper(partial(pool.map, chunksize=chunk_size), progress)


def _tracked_mapper(mapper: Mapper, progress: Progress) -> Mapper:
    def scores(score: Scorer, curves: Iterable[LightCurve]) -> Iterator[VariabilityScore]:
        return tracked(mapper(score, curves), progress)

    return scores


def _light_curves_by_source(source_ids: list[int], settings: Settings) -> dict[int, LightCurve]:
    """Load every source with usable epoch photometry; too short light curves are skipped."""
    paths = archive.cached_epoch_photometry(
        source_ids,
        settings.gaia_data_release,
        settings.data_dir,
        max_downloads=settings.max_epoch_downloads,
    )
    light_curves: dict[int, LightCurve] = {}
    for source_id, path in paths.items():
        try:
            light_curves[source_id] = light_curve_from_epoch_rows(archive.read_columns(path))
        except ValueError as error:
            print(f"{source_id}  skipped: {error}", file=sys.stderr)
    return light_curves


def _check_positive_controls(arguments: argparse.Namespace, settings: Settings) -> int:
    # The pre-registered positive controls are Gaia DR3 variables, whatever the release
    # configured for the candidates.
    settings = dataclasses.replace(settings, gaia_schema="gaiadr3")
    ids_by_class: dict[ReferenceClass, list[int]] = {}
    for reference_class in ReferenceClass:
        query = (
            boyajian_star_query(settings.gaia_schema)
            if reference_class is ReferenceClass.BOYAJIAN_STAR
            else reference_variables_query(
                reference_class, settings.gaia_schema, arguments.per_class
            )
        )
        rows = archive.read_columns(archive.cached_query(query, settings.data_dir))
        ids_by_class[reference_class] = [int(source_id) for source_id in rows["source_id"]]
    light_curves = _light_curves_by_source(
        [source_id for ids in ids_by_class.values() for source_id in ids], settings
    )
    progress = Progress("Reference light curves scored", len(light_curves))
    with _scoring_mapper(arguments.workers, len(light_curves), progress) as mapper:
        scores = dict(
            zip(light_curves, mapper(score_light_curve, light_curves.values()), strict=True)
        )
    scores_by_class = {
        reference_class: [scores[i] for i in ids if i in scores]
        for reference_class, ids in ids_by_class.items()
    }
    medians = class_medians(scores_by_class)
    print(f"class                 scored  {_STATISTICS_HEADER}  (medians)")
    for reference_class, class_scores in scores_by_class.items():
        values = medians.get(reference_class)
        statistics = (
            "no epoch photometry"
            if values is None
            else (
                f"{values['excess_variance']:>10.2e}  {values['dimming_asymmetry']:>9.3f}  "
                f"{values['dip_fraction']:>8.3f}  {values['dip_color_slope']:>11.3f}  "
                f"{values['periodicity_power']:>12.3f}"
            )
        )
        print(f"{reference_class.value:<20}  {len(class_scores):>6}  {statistics}")
    print()
    checks: list[list[object]] = []
    for prediction in PREDICTIONS:
        support = prediction.support(scores_by_class)
        verdict = {True: "PASS", False: "FAIL", None: "N/A "}[prediction.outcome(scores_by_class)]
        print(f"{verdict}  {prediction.description}  (bootstrap support {support:.3f})")
        checks.append([prediction.description, verdict.strip(), support, "", ""])
    boyajian = [light_curves[i] for i in ids_by_class[ReferenceClass.BOYAJIAN_STAR] if i in scores]
    if boyajian:
        interval = color_slope_interval(boyajian[0].bp_flux, boyajian[0].rp_flux)
        verdict = "FAIL" if is_grey(interval) else "PASS"
    else:
        interval, verdict = (float("nan"), float("nan")), "N/A "
    print(
        f"{verdict}  Boyajian's star dips are not grey "
        f"(colour slope interval [{interval[0]:.2f}, {interval[1]:.2f}])"
    )
    checks.append(["Boyajian's star dips are not grey", verdict.strip(), "", *interval])
    _save_table(
        ["check", "outcome", "bootstrap_support", "color_slope_low", "color_slope_high"],
        checks,
        "positive-controls",
        settings,
    )
    size_mb = archive.cache_size_bytes(settings.data_dir) / 1e6
    print(f"\nCache: {size_mb:.1f} MB in {settings.data_dir}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


# Grain radii from 0.01 to 10 micron, 12 per decade: from Rayleigh grains to elements far
# larger than the wavelength.
_MIE_RADII_MICRON = tuple(10 ** (exponent / 12) for exponent in range(-24, 13))
# Size-distribution tables: largest grains from just above the MRN smallest grains to the
# largest single radius above, and smallest grains up to a few microns (beyond which the
# single-size table already shows grey dimming).
_MIE_LARGEST_RADIUS_MICRON = 10.0
_MIE_MAX_RADII_MICRON = (0.01, 0.03, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0)
_MIE_MIN_RADII_MICRON = (0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0)
# M dwarfs (most candidates) to Sun-like stars; the ratio barely depends on it.
_MIE_DEFAULT_TEMPERATURES_K = (3000.0, 6000.0)
# The passbands are tabulated every 1 nm; resampling every 2 nm halves the computing time
# and changes the ratio by less than 2e-5 over the whole radius grid (checked once with
# the DR4 passbands).
_MIE_PASSBAND_STEP_MICRON = 0.002


def _compute_mie_color_slope(arguments: argparse.Namespace, settings: Settings) -> int:
    passbands = mie.parse_gaia_passbands(
        archive.cached_reference_text(
            archive.GAIA_PASSBANDS_URL,
            settings.data_dir,
            "gaia_dr4_passband.dat",
            member=archive.GAIA_PASSBANDS_MEMBER,
        )
    )
    wavelengths, indices = mie.parse_draine_refractive_index(
        archive.cached_reference_text(
            archive.DRAINE_SILICATE_URL, settings.data_dir, "draine2003_silicate.txt"
        )
    )
    index = mie.interpolated_index(wavelengths, indices)
    bp, rp = (mie.resampled(passbands[name], _MIE_PASSBAND_STEP_MICRON) for name in ("BP", "RP"))
    temperatures = arguments.temperature or list(_MIE_DEFAULT_TEMPERATURES_K)
    print("Astronomical silicate (Draine 2003), Gaia DR4 passbands, Delta BP / Delta RP")
    if arguments.size_distribution:
        _print_size_distribution_slopes(index, bp, rp, temperatures, arguments.tolerance)
        return 0
    print("radius_um  " + "  ".join(f"T={t:<7.0f}" for t in temperatures))
    for radius in _MIE_RADII_MICRON:
        slopes = [mie.color_slope(radius, index, bp, rp, t) for t in temperatures]
        _print_slope_row(f"{radius:<9.4f}", slopes, arguments.tolerance)
    return 0


def _print_size_distribution_slopes(
    index: Callable[[float], complex],
    bp: mie.Passband,
    rp: mie.Passband,
    temperatures: Sequence[float],
    tolerance: float | None,
) -> None:
    """Print the ratio versus the largest grains (MRN smallest), then versus the smallest."""
    header = "  ".join(f"T={t:<7.0f}" for t in temperatures)
    print(f"dn/da ~ a^-{mie.MRN_POWER_LAW_INDEX}, from a_min = {mie.MRN_MIN_RADIUS_MICRON} um")
    print(f"a_max_um   {header}")
    by_temperature = [
        mie.size_distribution_color_slopes(_MIE_MAX_RADII_MICRON, index, bp, rp, t)
        for t in temperatures
    ]
    for row, max_radius in enumerate(_MIE_MAX_RADII_MICRON):
        _print_slope_row(f"{max_radius:<9.4f}", [s[row] for s in by_temperature], tolerance)
    print(f"dn/da ~ a^-{mie.MRN_POWER_LAW_INDEX}, up to a_max = {_MIE_LARGEST_RADIUS_MICRON} um")
    print(f"a_min_um   {header}")
    for min_radius in _MIE_MIN_RADII_MICRON:
        slopes = [
            mie.size_distribution_color_slopes(
                [_MIE_LARGEST_RADIUS_MICRON], index, bp, rp, t, min_radius_micron=min_radius
            )[0]
            for t in temperatures
        ]
        _print_slope_row(f"{min_radius:<9.4f}", slopes, tolerance)


def _print_slope_row(label: str, slopes: Sequence[float], tolerance: float | None) -> None:
    grey = tolerance is not None and all(abs(slope - 1) <= tolerance for slope in slopes)
    cells = "  ".join(f"{slope:<9.3f}" for slope in slopes)
    print(f"{label}  {cells}{'  grey' if grey else ''}")


def _select_ellipsoid_targets(arguments: argparse.Namespace, settings: Settings) -> int:
    start, end = _WINDOWS[arguments.window]
    first_delay, last_delay = delay_window_year(SN_1987A, start, end)
    query = ellipsoid_targets_query(SN_1987A, settings.gaia_schema, first_delay, last_delay)
    rows = archive.read_columns(archive.cached_query(query, settings.data_dir))
    dates = crossing_dates(
        rows["ra"], rows["dec"], rows["parallax"], rows["parallax_error"], SN_1987A
    )
    kept = within_window(dates, start, end, arguments.sigmas)
    epochs = julian_epoch(dates.gaia_time_day)
    uncertainties_year = dates.uncertainty_day / DAYS_PER_JULIAN_YEAR
    table = [
        (
            int(rows["source_id"][index]),
            f"{rows['ra'][index]:.6f}",
            f"{rows['dec'][index]:.6f}",
            f"{rows['parallax'][index]:.4f}",
            f"{rows['parallax_error'][index]:.4f}",
            f"{rows['phot_g_mean_mag'][index]:.3f}",
            f"{dates.gaia_time_day[index]:.2f}",
            f"{dates.uncertainty_day[index]:.2f}",
            f"{epochs[index]:.3f}",
            f"{uncertainties_year[index]:.3f}",
        )
        for index in np.flatnonzero(kept)
    ]
    print(
        f"{len(rows['source_id'])} stars cross the {SN_1987A.name} ellipsoid during Gaia "
        f"{arguments.window.upper()}; {len(table)} keep +/- {arguments.sigmas:g} sigma inside"
    )
    header = (
        "source_id",
        "ra",
        "dec",
        "parallax",
        "parallax_error",
        "phot_g_mean_mag",
        "crossing_gaia_time",
        "crossing_uncertainty_day",
        "crossing_julian_epoch",
        "crossing_uncertainty_year",
    )
    _save_table(header, table, f"ellipsoid-targets-{arguments.window}", settings)
    return 0


# VizieR catalogue of Nilipour et al. 2023 (AJ 166, 79), their Table 2.
_NILIPOUR_CATALOG = "J/AJ/166/79"


def _nilipour_targets(event: NilipourEvent, settings: Settings) -> list[int]:
    """Gaia DR3 ids selected by their rule for one event."""
    source_event = event.source_event(*archive.resolve_name(event.resolver_name))
    bounds = delay_bounds_year(source_event)
    query = nilipour_sample_query(source_event, max(bounds[0], 0.0), bounds[1])
    rows = archive.read_columns(archive.cached_query(query, settings.data_dir))
    separation = angular_separation_rad(
        rows["ra"], rows["dec"], source_event.ra_deg, source_event.dec_deg
    )
    delay = crossing_delay_year(
        np.asarray(rows["r_med_photogeo"], dtype=np.float64) * LIGHT_YEARS_PER_PARSEC,
        separation,
        source_event.distance_pc * LIGHT_YEARS_PER_PARSEC,
    )
    kept = nilipour_selection(delay, rows["r_lo_photogeo"], rows["r_hi_photogeo"], bounds)
    return sorted(int(source_id) for source_id in rows["source_id"][kept])


def _draw_seti_pool(arguments: argparse.Namespace, settings: Settings) -> int:
    return run_seti_pool(arguments.null_rate, settings)


def _replicate_nilipour(_arguments: argparse.Namespace, settings: Settings) -> int:
    if settings.gaia_schema != "gaiadr3":
        print("replicate-nilipour needs DSS_GAIA_SCHEMA=gaiadr3", file=sys.stderr)
        return 1
    published = set(
        published_source_ids(
            archive.read_columns(archive.cached_vizier_table(_NILIPOUR_CATALOG, settings.data_dir))
        ).tolist()
    )
    table: list[tuple[str, int]] = []
    for event in NILIPOUR_EVENTS:
        ids = _nilipour_targets(event, settings)
        print(f"{event.label:<9} {len(ids):>4} targets (published {event.published_count})")
        table.extend((event.label, source_id) for source_id in ids)
    ours = {source_id for _label, source_id in table}
    print(
        f"Total {len(table)} (published {NILIPOUR_TOTAL}); VizieR ellipsoid targets "
        f"{len(published)}: {len(ours & published)} in both, {len(ours - published)} only "
        f"here, {len(published - ours)} only published"
    )
    _save_table(("event", "source_id"), table, "replicate-nilipour", settings)
    return 0 if ours == published else 4


def _wow_field_rows(field: WowField, settings: Settings) -> archive.Columns:
    """Gaia DR3 stars of a Wow! field, with XP parameters (NaN where XP gives none)."""
    stars_runner = archive.run_gavo_query if settings.gaia_tap == "gavo" else None
    stars = archive.read_columns(
        archive.cached_query(
            wow_field_stars_query(field, settings.gaia_tap), settings.data_dir, stars_runner
        )
    )
    xp = archive.read_columns(
        archive.cached_query(
            wow_xp_parameters_query(field), settings.data_dir, archive.run_gavo_query
        )
    )
    position = {int(source_id): index for index, source_id in enumerate(xp["source_id"])}
    rows_in_xp = [position.get(int(source_id), -1) for source_id in stars["source_id"]]
    for name in ("teff", "logg"):
        values = np.asarray(xp[name], dtype=np.float64)
        stars[name] = np.array([values[row] if row >= 0 else np.nan for row in rows_in_xp])
    parallax = np.asarray(stars["parallax"], dtype=np.float64)
    error = np.asarray(stars["parallax_error"], dtype=np.float64)
    ruwe = np.asarray(stars["ruwe"], dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        stars["precise"] = (parallax >= MINIMUM_PARALLAX_OVER_ERROR * error) & (ruwe <= MAX_RUWE)
    return stars


def _print_wow_field(field: WowField, rows: archive.Columns, settings: Settings) -> None:
    precise = np.asarray(rows["precise"], dtype=bool)
    distance = np.asarray(rows["r_med_geo"], dtype=np.float64)
    solar = precise & is_solar_type(rows["teff"], rows["logg"])
    print(
        f"Field {field.name}: {len(precise)} sources, {int(precise.sum())} with precise "
        f"distances, {int(solar.sum())} solar-type"
    )
    for index in np.flatnonzero(solar)[np.argsort(distance[solar])][:3]:
        print(
            f"  solar-type {int(rows['source_id'][index])}  G {rows['phot_g_mean_mag'][index]:.2f}"
            f"  {distance[index]:.0f} pc"
        )
    centre: Any = SkyCoord(field.ra_deg, field.dec_deg, unit="deg").galactic
    profile = archive.read_columns(
        archive.cached_query(
            bayestar_profile_query(float(centre.l.deg), float(centre.b.deg)),
            settings.data_dir,
            archive.run_gavo_query,
        )
    )
    reddening = [float(profile[f"best_fit_{index}"][0]) for index in range(31)]
    step = largest_reddening_step(
        reddening, float(profile["dm_reliable_min"][0]), float(profile["dm_reliable_max"][0])
    )
    print(
        f"  reddening E(B-V) {step.total_mag:.3f}; largest rise {step.rise_mag:.3f} between "
        f"{step.near_pc:.0f} and {step.far_pc:.0f} pc"
    )


def _report_wow_fields(_arguments: argparse.Namespace, settings: Settings) -> int:
    rows_by_field = {field.name: _wow_field_rows(field, settings) for field in WOW_FIELDS}
    for field in WOW_FIELDS:
        _print_wow_field(field, rows_by_field[field.name], settings)
    table: list[tuple[object, ...]] = []
    for historical in WOW_SOURCE_EVENTS:
        for field in WOW_FIELDS:
            rows = rows_by_field[field.name]
            precise = np.asarray(rows["precise"], dtype=bool)
            target = wow_target_distance(historical, field)
            matched = precise & overlaps_target(target, rows["r_lo_geo"], rows["r_hi_geo"])
            solar = matched & is_solar_type(rows["teff"], rows["logg"])
            chance = _chance_of_a_match(rows, precise, target.distance_pc, target.error_pc)
            print(
                f"{historical.event.name:<15} {field.name:<5} {target.distance_pc:9.1f} "
                f"+/- {target.error_pc:6.1f} pc  {int(matched.sum()):3d} stars "
                f"({int(solar.sum())} solar-type), chance {chance:.2f}"
            )
            table.append(
                (
                    historical.event.name,
                    field.name,
                    f"{target.distance_pc:.2f}",
                    f"{target.error_pc:.2f}",
                    int(matched.sum()),
                    int(solar.sum()),
                    f"{chance:.3f}",
                    ";".join(str(int(value)) for value in rows["source_id"][matched]),
                )
            )
    header = (
        "event",
        "field",
        "target_distance_pc",
        "target_error_pc",
        "matched_stars",
        "solar_type_stars",
        "chance_probability",
        "matched_source_ids",
    )
    _save_table(header, table, "wow-fields", settings)
    return 0


def _chance_of_a_match(
    rows: archive.Columns, precise: NDArray[np.bool_], distance_pc: float, error_pc: float
) -> float:
    """Probability that a target this wide meets a precise field star by chance (ADR 0007).

    The window, the target error plus the median half-width of the distance intervals of
    the stars near the target, slides over half to one and a half times the target distance.
    """
    start, stop = 0.5 * distance_pc, 1.5 * distance_pc
    distances = np.asarray(rows["r_med_geo"], dtype=np.float64)
    nearby = precise & (distances >= start) & (distances <= stop)
    if not np.any(nearby):
        return 0.0
    half_intervals = (
        np.asarray(rows["r_hi_geo"], dtype=np.float64)[nearby]
        - np.asarray(rows["r_lo_geo"], dtype=np.float64)[nearby]
    ) / 2.0
    half_width = error_pc + float(np.median(half_intervals))
    return chance_hit_probability(distances[precise], half_width, start, stop)
