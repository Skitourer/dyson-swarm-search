"""Tests of swarm injection and detection efficiency, on fictitious light curves only."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.table import Table

from dyson_swarm_search import archive, cli
from dyson_swarm_search.injection import (
    Swarm,
    crossing_time_day,
    detection_efficiency,
    elements_in_front,
    hidden_fraction,
    inject,
    largest_drop,
    seed_difference,
)
from dyson_swarm_search.variability import (
    LightCurve,
    VariabilityScore,
    dimming_asymmetry,
    dip_color_slope,
    dip_fraction,
    normalized_excess_variance,
)
from tests.conftest import make_epoch_table, make_light_curve, star_rows

ALPHA = 0.3  # large enough for 40 fictitious curves to allow detections


def quick_score(curve: LightCurve) -> VariabilityScore:
    """Score without the periodogram (about 0.3 s per curve) to keep tests fast."""
    return VariabilityScore(
        excess_variance=normalized_excess_variance(curve.g_flux, curve.g_flux_error),
        dimming_asymmetry=dimming_asymmetry(curve.g_flux),
        dip_fraction=dip_fraction(curve.g_flux),
        dip_color_slope=dip_color_slope(curve.bp_flux, curve.rp_flux),
        periodicity_power=float("nan"),
    )


def test_crossing_time_of_an_m_dwarf_swarm() -> None:
    # 0.3 solar radius and mass, orbit at 0.1 au: about 52 km/s, so 0.46 million km take
    # roughly 2.5 hours.
    assert crossing_time_day(0.3, 0.3, 0.1, 0.01) == pytest.approx(0.103, rel=0.01)
    with pytest.raises(ValueError, match="positive"):
        crossing_time_day(0.3, 0.3, 0.0, 0.01)


def test_counts_are_poisson_and_correlated_within_a_crossing(
    rng: np.random.Generator,
) -> None:
    swarm = Swarm(covering_fraction=0.05, element_area_ratio=0.01, crossing_time_day=0.1)
    spread = np.arange(20_000, dtype=np.float64)  # one day apart: independent
    counts = elements_in_front(spread, swarm, rng)
    assert counts.mean() == pytest.approx(5.0, rel=0.03)
    assert counts.var() == pytest.approx(5.0, rel=0.05)
    close = np.repeat(spread[:2000], 2) + np.tile([0.0, 0.001], 2000)  # 1 % of a crossing
    paired = elements_in_front(close, swarm, rng).reshape(-1, 2)
    assert np.corrcoef(paired[:, 0], paired[:, 1])[0, 1] > 0.9


def test_mean_hidden_fraction_matches_the_covering_fraction(rng: np.random.Generator) -> None:
    swarm = Swarm(covering_fraction=0.1, element_area_ratio=1e-4, crossing_time_day=0.1)
    counts = elements_in_front(np.arange(5000, dtype=np.float64), swarm, rng)
    hidden = hidden_fraction(counts, swarm.element_area_ratio)
    assert hidden.mean() == pytest.approx(1 - np.exp(-0.1), rel=0.01)
    assert hidden.std() < 0.005  # many small elements: steady dimming
    assert list(hidden_fraction(np.array([0, 1, 3]), 2.0)) == [0.0, 1.0, 1.0]


def test_injection_is_grey(rng: np.random.Generator) -> None:
    curve = make_light_curve(rng)
    swarm = Swarm(covering_fraction=0.2, element_area_ratio=0.5, crossing_time_day=0.1)
    injected = inject(curve, swarm, rng)
    np.testing.assert_allclose(injected.bp_flux / curve.bp_flux, injected.rp_flux / curve.rp_flux)
    np.testing.assert_allclose(injected.g_flux / curve.g_flux, injected.rp_flux / curve.rp_flux)
    assert np.all(injected.g_flux <= curve.g_flux)


def test_efficiency_separates_rare_large_elements_from_many_small_ones() -> None:
    rng = np.random.default_rng(seed=7)
    curves = [make_light_curve(rng) for _ in range(40)]
    nothing = Swarm(0.0, 0.01, 0.1)
    large = Swarm(0.05, 1.0, 0.1)
    small = Swarm(0.05, 1e-6, 0.1)
    assert detection_efficiency(curves, nothing, rng, ALPHA, quick_score) <= ALPHA + 0.1
    assert detection_efficiency(curves, large, rng, ALPHA, quick_score) >= 0.9
    assert detection_efficiency(curves, small, rng, ALPHA, quick_score) <= ALPHA + 0.1


def test_efficiency_is_stable_when_the_seed_changes() -> None:
    curves = [make_light_curve(np.random.default_rng(seed)) for seed in range(40)]
    swarm = Swarm(0.02, 0.3, 0.1)
    efficiencies = [
        detection_efficiency(curves, swarm, np.random.default_rng(seed), ALPHA, quick_score)
        for seed in (1, 2)
    ]
    assert abs(efficiencies[0] - efficiencies[1]) <= 0.15


def test_invalid_inputs_are_rejected(rng: np.random.Generator) -> None:
    with pytest.raises(ValueError, match="covering_fraction"):
        Swarm(1.0, 0.1, 0.1)
    with pytest.raises(ValueError, match="positive"):
        Swarm(0.1, 0.0, 0.1)
    with pytest.raises(ValueError, match="needs at least"):
        detection_efficiency(
            [make_light_curve(rng)] * 5, Swarm(0.1, 0.1, 0.1), rng, ALPHA, quick_score
        )


def fake_injection_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rng: np.random.Generator
) -> list[str]:
    """Serve fictitious candidate D and 15 control stars; return a quick command."""

    def fake_run(adql: str) -> Table:
        ids = [2660349163149053824] if "IN (" in adql else list(range(100, 115))
        return star_rows(ids, rng)

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        return {source_id: make_epoch_table(source_id, rng) for source_id in source_ids}

    def quick_efficiency(*arguments: Any, **options: Any) -> float:
        options.pop("reference")
        return detection_efficiency(*arguments, score=quick_score, **options)

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)
    monkeypatch.setattr(cli, "detection_efficiency", quick_efficiency)
    monkeypatch.setattr(cli, "score_light_curve", quick_score)
    return ["injection-recovery", "D", "--alpha", "0.5", "--size", "14"]


def test_cli_prints_an_efficiency_grid(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    command = fake_injection_archive(tmp_path, monkeypatch, rng)
    exit_code = cli.main([*command, "--workers", "1"])
    captured = capsys.readouterr()
    # 14 uninjected curves, then 14 per grid cell for two seeds: 14 * (1 + 2 * 36).
    assert "D: light curves scored: 1022/1022 (100 %)" in captured.err
    output = captured.out.splitlines()
    saved = [Path(line.removeprefix("Results saved to ")) for line in output[-2:]]
    lines = output[:-2]
    assert lines[0] == "14 control light curves of candidate D"
    assert len(lines) == 2 + 6 + 3
    assert len(lines[7].replace("*", "").split()) == 7
    assert lines[9].startswith(("PASS  seeds 20261202 and 20261203", "FAIL  seeds"))
    assert "covering fraction increases" in lines[10]
    assert exit_code == (0 if lines[9].startswith("PASS") and lines[10].startswith("PASS") else 1)
    grid_rows = saved[0].read_text(encoding="utf-8").splitlines()
    assert grid_rows[0].startswith("label,seed,covering_fraction,element_area_ratio,efficiency")
    assert len(grid_rows) == 1 + 2 * 6 * 6
    criteria_rows = saved[1].read_text(encoding="utf-8").splitlines()
    assert [row.split(",")[1] for row in criteria_rows[1:]] == ["seed_difference", "largest_drop"]
    # Injections are drawn before scoring, so a process pool gives the same grid.
    assert cli.main([*command, "--workers", "2"]) == exit_code
    assert capsys.readouterr().out.splitlines()[:-2] == lines


def test_a_failed_criterion_fails_the_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    command = fake_injection_archive(tmp_path, monkeypatch, rng)
    monkeypatch.setattr(cli, "seed_difference", lambda *grids: 0.0)  # pyright: ignore[reportUnknownLambdaType]
    monkeypatch.setattr(cli, "largest_drop", lambda *grids: 0.69)  # pyright: ignore[reportUnknownLambdaType]
    # A failed pass criterion stops the analysis (pre-registration), like negative-control.
    assert cli.main([*command, "--workers", "1"]) == 1
    assert "FAIL  efficiency falls by at most 0.69" in capsys.readouterr().out


def test_grid_criteria_measure_seed_noise_and_drops() -> None:
    grid = [[0.0, 0.1], [0.5, 0.9], [0.48, 1.0]]
    assert seed_difference(grid, [[0.0, 0.1], [0.53, 0.9], [0.48, 0.99]]) == pytest.approx(0.03)
    assert largest_drop(grid) == pytest.approx(0.02)
    assert largest_drop([[0.2, 0.3]]) == 0.0
    assert largest_drop([[0.1], [0.2]]) == 0.0
