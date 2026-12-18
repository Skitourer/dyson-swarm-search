"""Plot cached Gaia DR4 light curves of control stars for the documentation site.

Usage: uv run --group docs python scripts/plot_light_curves.py SOURCE_ID [SOURCE_ID ...]

Reads the epoch-photometry cache (DSS_DATA_DIR, default data/) and writes one PNG per star
to docs/assets/light-curves/, plus, for the first star, the same light curve with a
simulated grey step to show what the SETI analysis looks for. Blinding: a dyson candidate
or a listed SETI ellipsoid target is refused, so only control and matched-pool stars can be
published before their analyses; the SETI target list must therefore be in the cache.
"""

import argparse
import csv
import os
import sys
from collections.abc import Iterable
from pathlib import Path

import matplotlib as mpl
import numpy as np

mpl.use("Agg")
import matplotlib.pyplot as plt

from dyson_swarm_search import archive
from dyson_swarm_search.candidates import HEPHAISTOS_CANDIDATES
from dyson_swarm_search.change_point import inject_step
from dyson_swarm_search.epoch_photometry import light_curve_from_epoch_rows
from dyson_swarm_search.variability import LightCurve

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "assets" / "light-curves"
# Gaia time is BJD - 2455197.5 (Gaia DR3 documentation, section 20.1); MJD is JD - 2400000.5.
GAIA_TIME_TO_MJD = 2_455_197.5 - 2_400_000.5
# Categorical slot 1 of the documentation's chart palette.
SERIES_COLOR = "#257de0"
CREDIT = "Data: ESA/Gaia/DPAC, Gaia DR4 epoch photometry"
# Simulated step for the explanatory figure: 2 % dimming, inside the pre-registered grid.
EXAMPLE_STEP = -0.02


def forbidden_ids(results_dir: Path) -> set[int]:
    """Return the dyson candidates and every listed SETI ellipsoid target.

    Fails when no SETI target list is cached: without it a target could not be excluded.
    """
    target_lists = sorted(results_dir.glob("ellipsoid-targets-dr4-*.csv"))
    if not target_lists:
        raise FileNotFoundError(f"no ellipsoid-targets-dr4 list in {results_dir}")
    forbidden = {candidate.gaia_dr3_source_id for candidate in HEPHAISTOS_CANDIDATES}
    for path in target_lists:
        with path.open(encoding="utf-8") as table:
            forbidden.update(int(row["source_id"]) for row in csv.DictReader(table))
    return forbidden


def checked_ids(requested: Iterable[int], forbidden: set[int]) -> list[int]:
    """Return the requested ids, refusing any that blinding forbids to publish."""
    ids = list(requested)
    refused = sorted(set(ids) & forbidden)
    if refused:
        raise ValueError(f"blinded stars cannot be plotted: {refused}")
    return ids


def plot(light_curve: LightCurve, title: str, path: Path, step_mjd: float | None = None) -> None:
    """Write G, BP and RP fluxes divided by their medians, one panel per band."""
    times = light_curve.times_day + GAIA_TIME_TO_MJD
    bands = (
        ("G", light_curve.g_flux),
        ("BP", light_curve.bp_flux),
        ("RP", light_curve.rp_flux),
    )
    figure, axes = plt.subplots(3, 1, figsize=(9, 7), sharex=True, constrained_layout=True)
    for axis, (band, flux) in zip(axes, bands, strict=True):
        axis.plot(
            times, flux / np.median(flux), "o", ms=4, color=SERIES_COLOR, mec="white", mew=0.6
        )
        axis.axhline(1.0, color="#bbbbbb", lw=0.8, zorder=0)
        if step_mjd is not None:
            axis.axvline(step_mjd, color="#888888", lw=1.0, ls="--", zorder=0)
        axis.set_ylabel(f"{band} flux / median")
        axis.grid(axis="y", color="#eeeeee", lw=0.6)
        for side in ("top", "right"):
            axis.spines[side].set_visible(False)
    axes[-1].set_xlabel("Date (MJD)")
    axes[0].set_title(title, fontsize=10, loc="left")
    figure.text(0.99, 0.002, CREDIT, ha="right", va="bottom", fontsize=7, color="#666666")
    figure.savefig(path, dpi=120)
    plt.close(figure)


def main(argv: list[str] | None = None) -> int:
    """Plot the requested control stars and an example injection."""
    parser = argparse.ArgumentParser(description="Plot cached Gaia DR4 control-star light curves.")
    parser.add_argument("source_ids", nargs="+", type=int)
    arguments = parser.parse_args(argv)
    data_dir = Path(os.environ.get("DSS_DATA_DIR", "data"))
    ids = checked_ids(arguments.source_ids, forbidden_ids(data_dir / "results"))
    paths = archive.cached_epoch_photometry(ids, "Gaia DR4", data_dir, max_downloads=0)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for source_id in ids:
        light_curve = light_curve_from_epoch_rows(archive.read_columns(paths[source_id]))
        count = len(light_curve.times_day)
        plot(
            light_curve,
            f"Gaia DR4 {source_id}, control star, {count} transits",
            OUTPUT_DIR / f"control-{source_id}.png",
        )
    first = light_curve_from_epoch_rows(archive.read_columns(paths[ids[0]]))
    step_day = float(np.median(first.times_day))
    plot(
        inject_step(first, step_day, EXAMPLE_STEP),
        f"Simulated: Gaia DR4 {ids[0]} with a {EXAMPLE_STEP:+.0%} grey step injected (dashed line)",
        OUTPUT_DIR / f"injected-step-{ids[0]}.png",
        step_mjd=step_day + GAIA_TIME_TO_MJD,
    )
    print(f"Figures written to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
