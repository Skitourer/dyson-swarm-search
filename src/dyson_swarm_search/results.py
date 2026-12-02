"""Comparison results of candidates with their control samples, and their CSV export."""

import csv
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from dyson_swarm_search.control_sample import SWARM_LIKENESS
from dyson_swarm_search.verdict import Verdict


@dataclass(frozen=True, slots=True)
class ControlResult:
    """Outcome of the decision rule for one candidate at one tolerance scale."""

    label: str
    source_id: int
    tolerance_scale: float
    control_count: int
    p_values: dict[str, float]
    color_slope_low: float
    color_slope_high: float
    verdict: Verdict
    false_positive_rate: float
    false_positive_limit: float


def write_table(
    header: Sequence[str],
    rows: Iterable[Sequence[object]],
    directory: Path,
    command: str,
    gaia_schema: str,
) -> Path:
    """Write rows to a new timestamped CSV file and return its path.

    Each row ends with the code version, Gaia schema and time, so a published table can be
    traced back to the release that produced it.
    """
    created = datetime.now(UTC)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{command}-{created:%Y%m%dT%H%M%S%fZ}.csv"
    provenance = [version("dyson-swarm-search"), gaia_schema, created.isoformat()]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([*header, "code_version", "gaia_schema", "created_utc"])
        for row in rows:
            writer.writerow([*row, *provenance])
    return path


def write_results(
    results: Sequence[ControlResult], directory: Path, command: str, gaia_schema: str
) -> Path:
    """Write control-sample comparisons to a new timestamped CSV file and return its path."""
    statistics = list(SWARM_LIKENESS)
    header = [
        "label",
        "source_id",
        "tolerance_scale",
        "control_count",
        *(f"p_{name}" for name in statistics),
        "color_slope_low",
        "color_slope_high",
        "verdict",
        "false_positive_rate",
        "false_positive_limit",
    ]
    rows = (
        [
            result.label,
            result.source_id,
            result.tolerance_scale,
            result.control_count,
            *(result.p_values[name] for name in statistics),
            result.color_slope_low,
            result.color_slope_high,
            result.verdict.value,
            result.false_positive_rate,
            result.false_positive_limit,
        ]
        for result in results
    )
    return write_table(header, rows, directory, command, gaia_schema)
