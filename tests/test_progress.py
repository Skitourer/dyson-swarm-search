"""Tests of the progress bars of long downloads and computations."""

import io

import pytest

from dyson_swarm_search.progress import Progress, format_duration, tracked


class FakeTerminal(io.StringIO):
    """A text stream that claims to be a terminal."""

    def isatty(self) -> bool:
        return True


class FakeClock:
    """A clock that moves only when told to."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_a_log_gets_a_line_every_five_percent_with_the_time_left() -> None:
    clock = FakeClock()
    log = io.StringIO()
    progress = Progress("Curves scored", 100, clock, log)
    for _ in range(100):
        clock.now += 6.0
        progress.advance()
    lines = log.getvalue().splitlines()
    assert len(lines) == 20
    # 5 curves in 30 s, so 95 more take about 9.5 min.
    assert lines[0] == "Curves scored: 5/100 (5 %), about 10 min left"
    assert lines[-1] == "Curves scored: 100/100 (100 %)"


def test_a_slow_log_still_gets_a_line_every_minute() -> None:
    clock = FakeClock()
    log = io.StringIO()
    progress = Progress("Light curves downloaded", 1000, clock, log)
    for _ in range(4):
        clock.now += 20.0
        progress.advance()
    progress.advance(47)  # 51 items: the 5 % step
    assert log.getvalue().splitlines() == [
        # 3 items in 60 s, so 997 more take about 5.5 h; then 51 in 80 s.
        "Light curves downloaded: 3/1000 (0 %), about 5.5 h left",
        "Light curves downloaded: 51/1000 (5 %), about 25 min left",
    ]


def test_a_terminal_bar_is_redrawn_in_place_at_most_five_times_a_second() -> None:
    clock = FakeClock()
    terminal = FakeTerminal()
    progress = Progress("Scored", 4, clock, terminal)
    progress.advance()  # first call: drawn
    progress.advance()  # same instant: skipped
    clock.now = 0.5
    progress.advance()
    progress.advance()  # finished: always drawn, then a new line
    frames = terminal.getvalue().split("\r")[1:]
    assert len(frames) == 3
    assert frames[0].startswith("Scored: [███████░░░")
    assert "1/4 (25 %)" in frames[0]
    assert frames[-1] == "Scored: [" + "█" * 30 + "] 4/4 (100 %)\n"


def test_counting_stops_at_the_total() -> None:
    log = io.StringIO()
    progress = Progress("Scored", 2, FakeClock(), log)
    progress.advance(5)
    progress.advance()
    assert log.getvalue().splitlines() == ["Scored: 2/2 (100 %)"]


def test_tracked_items_pass_through_unchanged_and_are_counted() -> None:
    progress = Progress("Scored", 3, FakeClock(), io.StringIO())
    assert list(tracked(iter("abc"), progress)) == ["a", "b", "c"]
    assert progress.done == 3


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(30, "under 1 min"), (600, "about 10 min"), (5399, "about 90 min"), (9000, "about 2.5 h")],
)
def test_durations_are_rounded_for_humans(seconds: float, text: str) -> None:
    assert format_duration(seconds) == text
