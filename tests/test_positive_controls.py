"""Tests of the positive-control checks, the reference queries and the download limit."""

import math
from pathlib import Path

import numpy as np
import pytest
from astropy.table import Table

from dyson_swarm_search import archive, cli
from dyson_swarm_search.adql import boyajian_star_query, reference_variables_query
from dyson_swarm_search.config import load_settings
from dyson_swarm_search.positive_controls import (
    PREDICTIONS,
    Prediction,
    ReferenceClass,
    class_medians,
)
from dyson_swarm_search.variability import VariabilityScore, score_light_curve
from tests.conftest import make_dr3_epoch_table, make_light_curve

EB = ReferenceClass.ECLIPSING_BINARY
SPOTS = ReferenceClass.ROTATION_MODULATION
YSO = ReferenceClass.YOUNG_STELLAR_OBJECT


def _score(asymmetry: float, dips: float, slope: float, power: float) -> VariabilityScore:
    return VariabilityScore(1e-3, asymmetry, dips, slope, power)


def test_expected_classes_pass_every_prediction() -> None:
    scores = {
        EB: [_score(-0.4, 0.10, 1.0, 0.9), _score(-0.2, 0.08, 1.1, 0.8)],
        SPOTS: [_score(0.0, 0.01, 1.2, 0.7), _score(0.05, 0.0, math.nan, 0.6)],
        YSO: [_score(-0.3, 0.05, 1.7, 0.2)],
    }
    assert all(prediction.support(scores) == 1.0 for prediction in PREDICTIONS)
    assert all(prediction.outcome(scores) for prediction in PREDICTIONS)
    assert class_medians(scores)[SPOTS]["dip_color_slope"] == 1.2


def test_reversed_ordering_fails_and_missing_class_is_not_available() -> None:
    prediction = Prediction("test", (EB, "periodicity_power"), (YSO, "periodicity_power"))
    assert prediction.outcome({EB: [_score(0, 0, 1, 0.9)], YSO: [_score(0, 0, 1, 0.1)]}) is False
    assert prediction.outcome({EB: [_score(0, 0, 1, 0.9)], YSO: []}) is None
    assert math.isnan(prediction.support({EB: [_score(0, 0, 1, math.nan)]}))


def test_overlapping_classes_get_partial_support(rng: np.random.Generator) -> None:
    prediction = Prediction("test", (EB, "periodicity_power"), (YSO, "periodicity_power"))
    scores = {
        EB: [_score(0, 0, 1, float(power)) for power in rng.normal(0.50, 0.1, 30)],
        YSO: [_score(0, 0, 1, float(power)) for power in rng.normal(0.52, 0.1, 30)],
    }
    support = prediction.support(scores)
    assert 0.2 < support < 0.95
    assert prediction.support(scores) == support  # fixed seed
    assert prediction.outcome(scores) is False


def test_statistics_order_simulated_classes_as_predicted(rng: np.random.Generator) -> None:
    # Fictitious stand-ins: frequent grey dips, a sinusoid, and rare red dips.
    eclipses = [score_light_curve(make_light_curve(rng, 0.3, 3)) for _ in range(5)]
    spots = [score_light_curve(make_light_curve(rng, sinusoid_amplitude=0.02)) for _ in range(5)]
    dust = [score_light_curve(make_light_curve(rng, 0.3, 7, 1.7)) for _ in range(5)]
    scores = {EB: eclipses, SPOTS: spots, YSO: dust}
    assert PREDICTIONS[0].outcome(scores)
    assert PREDICTIONS[1].outcome(scores)
    assert PREDICTIONS[3].outcome(scores)


def test_dip_fraction_ordering_compares_means_of_mostly_zero_fractions() -> None:
    # Pre-registration version 3: most eclipsing binaries are never caught in eclipse, so
    # both class medians are 0 while the means still differ.
    scores = {
        EB: [_score(0, 0.0, 1, 0.5)] * 6 + [_score(0, 0.1, 1, 0.5)] * 4,
        SPOTS: [_score(0, 0.0, 1, 0.5)] * 9 + [_score(0, 0.02, 1, 0.5)],
    }
    dip_prediction = next(p for p in PREDICTIONS if p.lower == (SPOTS, "dip_fraction"))
    assert dip_prediction.centre == "mean"
    assert class_medians(scores)[EB]["dip_fraction"] == 0.0
    assert dip_prediction.outcome(scores)


def test_young_stars_are_not_compared_with_spotted_rotators_for_periodicity() -> None:
    # Withdrawn in pre-registration version 3: the highest periodogram power depends on the
    # number of transits and the amplitude, which differ between these two classes.
    assert len(PREDICTIONS) == 4
    assert all(
        {p.lower[0], p.higher[0]} != {YSO, SPOTS} or p.lower[1] != "periodicity_power"
        for p in PREDICTIONS
    )


def test_reference_queries() -> None:
    query = reference_variables_query(YSO, "gaiadr3", 50)
    assert query.startswith("SELECT TOP 50 g.source_id")
    assert "JOIN gaiadr3.vari_classifier_result AS v" in query
    assert "v.best_class_name = 'YSO'" in query
    assert "WHERE" not in reference_variables_query(EB, "gaiadr3", 5)
    assert "CIRCLE('ICRS', 301.564387, 44.456886, 0.001389)" in boyajian_star_query("gaiadr3")
    with pytest.raises(ValueError, match="no Gaia variability table"):
        reference_variables_query(ReferenceClass.BOYAJIAN_STAR, "gaiadr3", 5)
    with pytest.raises(ValueError, match="positive"):
        reference_variables_query(EB, "gaiadr3", 0)


def test_download_limit_refuses_before_fetching(tmp_path: Path) -> None:
    def fail_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        raise AssertionError("must not download")

    with pytest.raises(archive.DownloadLimitError, match="exceed the limit of 2"):
        archive.cached_epoch_photometry([1, 2, 3], "Gaia DR3", tmp_path, fail_fetch, 2)
    assert archive.cache_size_bytes(tmp_path / "missing") == 0


def test_download_limit_setting_is_validated() -> None:
    assert load_settings({"DSS_MAX_EPOCH_DOWNLOADS": "10"}).max_epoch_downloads == 10
    assert load_settings({}).max_epoch_downloads == 2000
    with pytest.raises(ValueError, match="DSS_MAX_EPOCH_DOWNLOADS"):
        load_settings({"DSS_MAX_EPOCH_DOWNLOADS": "0"})


def test_cli_reports_positive_controls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rng: np.random.Generator,
) -> None:
    class_ids = {"vari_eclipsing_binary": [11, 12], "vari_rotation_modulation": [21]}

    queries: list[str] = []
    releases: set[str] = set()

    def fake_run(adql: str) -> Table:
        queries.append(adql)
        for table, ids in class_ids.items():
            if table in adql:
                return Table({"source_id": ids, "phot_g_mean_mag": [15.0] * len(ids)})
        if "CIRCLE" in adql:
            return Table({"source_id": [41], "phot_g_mean_mag": [11.7]})
        return Table({"source_id": np.array([], dtype=np.int64), "phot_g_mean_mag": []})

    def fake_fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        releases.add(data_release)
        return {source_id: make_dr3_epoch_table(source_id, rng) for source_id in source_ids}

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    # Pre-registered on DR3 variables: the configured DR4 schema must not apply.
    monkeypatch.setenv("DSS_GAIA_SCHEMA", "gaiadr4")
    monkeypatch.setattr(archive, "run_gaia_query", fake_run)
    monkeypatch.setattr(archive, "fetch_gaia_epoch_photometry", fake_fetch)
    assert cli.main(["positive-controls", "--per-class", "2", "--workers", "1"]) == 0
    assert all("gaiadr3." in query and "gaiadr4" not in query for query in queries)
    assert releases == {"Gaia DR3"}
    output = capsys.readouterr().out
    assert "young_stellar_object       0  no epoch photometry" in output
    assert "N/A   young stellar objects are less periodic than eclipsing binaries" in output
    # The fictitious Boyajian's star has grey dips, so it fails its check.
    assert "FAIL  Boyajian's star dips are not grey" in output
    assert "Cache:" in output
    saved = next(tmp_path.glob("results/positive-controls-*.csv")).read_text(encoding="utf-8")
    rows = saved.splitlines()
    assert rows[0].startswith("check,outcome,bootstrap_support,color_slope_low,color_slope_high")
    assert rows[-1].startswith("Boyajian's star dips are not grey,FAIL,")
    assert rows[1].endswith(",gaiadr3," + rows[1].split(",")[-1])


def test_cli_refuses_downloads_above_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DSS_MAX_EPOCH_DOWNLOADS", "1")
    assert cli.main(["fetch-light-curves", "D", "I"]) == 2
    assert "Refused: 2 light curves" in capsys.readouterr().err


def test_cli_reports_archive_failures_without_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def overloaded(adql: str) -> Table:
        raise OSError("429")  # requests' HTTPError derives from OSError

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "run_gaia_query", overloaded)
    assert cli.main(["query", "D"]) == 3
    assert capsys.readouterr().err.strip() == "Archive or file access failed: 429"


def test_gaia_account_settings_go_together_and_stay_out_of_repr() -> None:
    settings = load_settings({"DSS_GAIA_USER": "fictitious", "DSS_GAIA_PASSWORD": "secret"})
    assert settings.gaia_user == "fictitious"
    assert "secret" not in repr(settings)
    assert load_settings({"DSS_GAIA_USER": "", "DSS_GAIA_PASSWORD": ""}).gaia_user is None
    with pytest.raises(ValueError, match="set together"):
        load_settings({"DSS_GAIA_USER": "fictitious"})
