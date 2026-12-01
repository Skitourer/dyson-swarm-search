"""Command-line entry point: list candidates, query the archive, fetch and score light curves."""

import argparse
import sys
from collections.abc import Sequence

from dyson_swarm_search import archive
from dyson_swarm_search.adql import sources_with_wise_query
from dyson_swarm_search.candidates import (
    HEPHAISTOS_CANDIDATES,
    Candidate,
    candidate_by_label,
    viable_candidates,
)
from dyson_swarm_search.config import Settings, load_settings
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from dyson_swarm_search.variability import score_light_curve


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return its exit code."""
    arguments = _parser().parse_args(argv)
    settings = load_settings()
    return arguments.handler(arguments, settings)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dyson-swarm-search", description="Search for partial Dyson swarms in Gaia data."
    )
    commands = parser.add_subparsers(required=True, metavar="command")

    listing = commands.add_parser("candidates", help="list published Dyson sphere candidates")
    listing.add_argument("--viable", action="store_true", help="hide contaminated candidates")
    listing.set_defaults(handler=_list_candidates)

    for name, handler, help_text in (
        ("query", _query_candidates, "fetch Gaia and AllWISE photometry of candidates"),
        ("fetch-light-curves", _fetch_light_curves, "download Gaia epoch photometry"),
        ("score", _score_candidates, "compute variability statistics of downloaded light curves"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("labels", nargs="*", help="candidate labels (default: all viable)")
        command.set_defaults(handler=handler)
    return parser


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


def _query_candidates(arguments: argparse.Namespace, settings: Settings) -> int:
    ids = [candidate.gaia_dr3_source_id for candidate in _selected(arguments.labels)]
    query = sources_with_wise_query(ids, settings.gaia_schema)
    path = archive.cached_query(query, settings.data_dir)
    rows = len(next(iter(archive.read_columns(path).values()), []))
    print(f"Saved {rows} rows to {path}")
    return 0


def _fetch_light_curves(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    paths = archive.cached_epoch_photometry(
        [candidate.gaia_dr3_source_id for candidate in candidates],
        settings.gaia_data_release,
        settings.data_dir,
    )
    print(f"{len(paths)} of {len(candidates)} light curves available in {settings.data_dir}")
    return 0 if len(paths) == len(candidates) else 1


def _score_candidates(arguments: argparse.Namespace, settings: Settings) -> int:
    candidates = _selected(arguments.labels)
    paths = archive.cached_epoch_photometry(
        [candidate.gaia_dr3_source_id for candidate in candidates],
        settings.gaia_data_release,
        settings.data_dir,
    )
    print("label  epochs  excess_var  asymmetry  dip_frac  color_slope  period_power")
    for candidate in candidates:
        path = paths.get(candidate.gaia_dr3_source_id)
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


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
