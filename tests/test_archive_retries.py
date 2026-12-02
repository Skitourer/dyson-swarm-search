"""Tests of the polite retries on an overloaded archive, without network or real waits."""

import pytest

from dyson_swarm_search.archive import RETRY_DELAYS_SECONDS, with_retries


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


def test_archive_account_logs_in_once(monkeypatch: pytest.MonkeyPatch) -> None:
    from astroquery.gaia import Gaia

    from dyson_swarm_search import archive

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
    from dyson_swarm_search import archive, cli

    accounts: list[tuple[str, str]] = []

    def remember(user: str, password: str) -> None:
        accounts.append((user, password))

    monkeypatch.setattr(archive, "use_gaia_account", remember)
    monkeypatch.setenv("DSS_GAIA_USER", "fictitious-user")
    monkeypatch.setenv("DSS_GAIA_PASSWORD", "fictitious-password")
    assert cli.main(["candidates"]) == 0
    assert accounts == [("fictitious-user", "fictitious-password")]
    capsys.readouterr()
