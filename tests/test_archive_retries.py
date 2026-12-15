"""Tests of the polite retries on an overloaded archive, without network or real waits."""

import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.table import Table

from dyson_swarm_search import archive
from dyson_swarm_search.archive import RETRY_DELAYS_SECONDS, is_transient, with_retries


class FlakyArchive:
    """Fail with the given errors, then answer."""

    def __init__(self, errors: list[Exception]) -> None:
        self.errors = errors
        self.calls = 0

    def __call__(self) -> str:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "table"


def test_overloads_are_retried_after_growing_waits(capsys: pytest.CaptureFixture[str]) -> None:
    waits: list[float] = []
    archive = FlakyArchive([OSError("429"), OSError("503 Service Unavailable")])
    assert with_retries(archive, sleep=waits.append) == "table"
    assert waits == list(RETRY_DELAYS_SECONDS[:2])
    assert "Gaia archive busy (429); retrying in 30 s" in capsys.readouterr().err


def test_other_errors_and_the_last_overload_propagate() -> None:
    waits: list[float] = []
    with pytest.raises(OSError, match="404"):
        with_retries(FlakyArchive([OSError("404")]), sleep=waits.append)
    assert waits == []
    overloaded = FlakyArchive([OSError("429")] * 3)
    with pytest.raises(OSError, match="429"):
        with_retries(overloaded, delays=(1.0, 2.0), sleep=waits.append)
    assert overloaded.calls == 3
    assert waits == [1.0, 2.0]


class FakeProtocolError(Exception):
    """Stand-in for urllib3's ProtocolError, which is not an OSError."""


def wrapped_reset() -> OSError:
    """Build a reset as requests reports it: ConnectionResetError inside two wrappers."""
    reset = ConnectionResetError(10054, "An existing connection was forcibly closed")
    return OSError(FakeProtocolError("Connection aborted.", reset))


def test_reset_connections_are_retried(capsys: pytest.CaptureFixture[str]) -> None:
    waits: list[float] = []
    archive_answers = FlakyArchive([ConnectionResetError(10054, "reset"), wrapped_reset()])
    assert with_retries(archive_answers, sleep=waits.append) == "table"
    assert waits == list(RETRY_DELAYS_SECONDS[:2])
    assert "retrying in 60 s" in capsys.readouterr().err


def test_transient_errors_are_found_in_causes() -> None:
    login_failure = OSError("login failed")
    login_failure.__cause__ = ConnectionResetError(10054, "reset")
    assert is_transient(login_failure)
    assert is_transient(wrapped_reset())
    assert not is_transient(OSError("Error 500: Unable to create connection to database"))
    assert not is_transient(OSError("404"))


def test_maintenance_page_is_an_archive_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class MaintenanceArchive:
        def load_data(self, **_: Any) -> None:
            raise zipfile.BadZipFile("File is not a zip file")

    monkeypatch.setattr(archive, "_gaia_client", MaintenanceArchive)
    with pytest.raises(archive.ArchiveUnavailableError, match="maintenance"):
        archive.fetch_gaia_epoch_photometry([1], "Gaia DR4")
    assert issubclass(archive.ArchiveUnavailableError, OSError)  # so the CLI exits with 3


def test_archive_account_logs_in_once(monkeypatch: pytest.MonkeyPatch) -> None:
    from astroquery.gaia import Gaia

    logins: list[tuple[str, str]] = []

    def fake_login(user: str, password: str) -> None:
        logins.append((user, password))

    monkeypatch.setattr(Gaia, "login", fake_login)
    monkeypatch.setattr(archive, "_gaia_account", None)
    monkeypatch.setattr(archive, "_logged_in", False)
    archive._gaia_client()  # pyright: ignore[reportPrivateUsage]
    assert logins == []  # anonymous by default
    archive.use_gaia_account("fictitious-user", "fictitious-password")
    archive._gaia_client()  # pyright: ignore[reportPrivateUsage]
    archive._gaia_client()  # pyright: ignore[reportPrivateUsage]
    assert logins == [("fictitious-user", "fictitious-password")]


def test_cli_passes_the_configured_account(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from dyson_swarm_search import cli

    accounts: list[tuple[str, str]] = []

    def remember(user: str, password: str) -> None:
        accounts.append((user, password))

    monkeypatch.setattr(archive, "use_gaia_account", remember)
    monkeypatch.setenv("DSS_GAIA_USER", "fictitious-user")
    monkeypatch.setenv("DSS_GAIA_PASSWORD", "fictitious-password")
    assert cli.main(["candidates"]) == 0
    assert accounts == [("fictitious-user", "fictitious-password")]
    capsys.readouterr()


def fictitious_light_curve(source_id: int) -> Table:
    """Return a tiny fictitious light curve for the given source."""
    return Table({"g_flux": np.array([1.0, 0.98, 1.01]), "source_id": np.full(3, source_id)})


def test_light_curves_are_fetched_one_by_one_and_cached_at_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    requests: list[list[int]] = []

    def fetch_until_reset(source_ids: list[int], data_release: str) -> dict[int, Table]:
        requests.append(source_ids)
        if source_ids == [3]:
            raise ConnectionResetError(10054, "reset")
        return {source_id: fictitious_light_curve(source_id) for source_id in source_ids}

    with pytest.raises(ConnectionResetError):
        archive.cached_epoch_photometry([1, 2, 3, 4], "Gaia DR4", tmp_path, fetch_until_reset)
    assert requests == [[1], [2], [3]]  # ESA advice: a single source per request
    assert len(list(tmp_path.rglob("*.parquet"))) == 2  # cached before the failure

    def fetch(source_ids: list[int], data_release: str) -> dict[int, Table]:
        requests.append(source_ids)
        return {source_id: fictitious_light_curve(source_id) for source_id in source_ids}

    paths = archive.cached_epoch_photometry([1, 2, 3, 4], "Gaia DR4", tmp_path, fetch)
    assert requests[3:] == [[3], [4]]  # the rerun resumes after the cached curves
    assert sorted(paths) == [1, 2, 3, 4]
    assert "Light curves downloaded: 2/2" in capsys.readouterr().err


def test_progress_is_redrawn_on_a_terminal_and_sparse_in_a_log(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for done in range(1, 51):
        archive.report_progress(done, 50)
    log_lines = capsys.readouterr().err.splitlines()
    assert log_lines == ["Light curves downloaded: 25/50", "Light curves downloaded: 50/50"]

    monkeypatch.setattr("sys.stderr.isatty", lambda: True)
    archive.report_progress(1, 2)
    archive.report_progress(2, 2)
    assert capsys.readouterr().err == (
        "\rLight curves downloaded: 1/2\rLight curves downloaded: 2/2\n"
    )
