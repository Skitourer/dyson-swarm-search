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
