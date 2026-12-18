"""Progress bars for long downloads and computations, on a terminal or in a log file."""

import math
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from typing import Final, TextIO

# A log file (run in the background) gets a line every 5 % of the work, and at least once a
# minute so that slow downloads still show they are alive; a count-based minimum flooded the
# log of a 73,000-curve injection grid with thousands of lines.
_LOG_STEPS: Final = 20
_LOG_MAX_SECONDS: Final = 60.0
# A terminal is redrawn at most five times a second, so that tens of thousands of fast
# items cost no noticeable time.
_REDRAW_SECONDS: Final = 0.2
_BAR_WIDTH: Final = 30


class Progress:
    """Count finished items and report them with a bar and the estimated time left."""

    def __init__(
        self,
        label: str,
        total: int,
        clock: Callable[[], float] = time.monotonic,
        stream: TextIO | None = None,
    ) -> None:
        """Start counting ``total`` items; ``stream`` defaults to the current stderr."""
        self.label = label
        self.total = total
        self.done = 0
        self._clock = clock
        self._stream = stream
        self._start = clock()
        self._last_redraw: float | None = None
        self._last_log = self._start
        self._log_interval = max(1, math.ceil(total / _LOG_STEPS))

    def advance(self, count: int = 1) -> None:
        """Record ``count`` more finished items and report them when it is time."""
        if self.done >= self.total:
            return
        before = self.done
        self.done = min(self.total, self.done + count)
        stream = self._stream if self._stream is not None else sys.stderr
        finished = self.done == self.total
        if stream.isatty():
            now = self._clock()
            if finished or self._last_redraw is None or now - self._last_redraw >= _REDRAW_SECONDS:
                self._last_redraw = now
                end = "\n" if finished else ""
                print(f"\r{self._bar_line()}", end=end, file=stream, flush=True)
        else:
            now = self._clock()
            new_step = self.done // self._log_interval > before // self._log_interval
            if finished or new_step or now - self._last_log >= _LOG_MAX_SECONDS:
                self._last_log = now
                print(self._log_line(), file=stream, flush=True)

    def _log_line(self) -> str:
        return f"{self.label}: {self.done}/{self.total} ({self._percent()} %){self._time_left()}"

    def _bar_line(self) -> str:
        filled = _BAR_WIDTH * self.done // self.total if self.total else _BAR_WIDTH
        bar = "█" * filled + "░" * (_BAR_WIDTH - filled)
        return (
            f"{self.label}: [{bar}] {self.done}/{self.total} "
            f"({self._percent()} %){self._time_left()}"
        )

    def _percent(self) -> int:
        return 100 * self.done // self.total if self.total else 100

    def _time_left(self) -> str:
        if self.done == 0 or self.done >= self.total:
            return ""
        seconds = (self._clock() - self._start) * (self.total - self.done) / self.done
        return f", {format_duration(seconds)} left"


def format_duration(seconds: float) -> str:
    """Return a rough human duration: under 1 min, minutes, then hours."""
    if seconds < 60:
        return "under 1 min"
    if seconds < 90 * 60:
        return f"about {round(seconds / 60)} min"
    return f"about {seconds / 3600:.1f} h"


def tracked[Item](items: Iterable[Item], progress: Progress) -> Iterator[Item]:
    """Yield the items unchanged, counting each one as finished."""
    for item in items:
        progress.advance()
        yield item
