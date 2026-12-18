"""Change of a light curve at a crossing date, against placebo dates and matched stars (pure).

SETI ellipsoid research plan, signature and controls. A synchronised signal could change a
star's light curve from its crossing date on; Nilipour et al. (2023, AJ 166, 79, section 6)
split Gaia DR3 light curves at that date and compared the two halves. Here every statistic
is the absolute difference between the epochs after and before a split, so larger always
means a stronger change.

The crossing date is known only to +/- its uncertainty, so the statistic of a window is the
largest change over every split inside it. A placebo window of the same width, elsewhere in
the same light curve, gets the same treatment, so the comparison carries the same
look-elsewhere effect. The thresholds used to call a change significant belong to the
strand's pre-registration, not to this module.
"""

from collections.abc import Callable, Sequence
from dataclasses import astuple, dataclass, fields, replace
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from dyson_swarm_search.control_sample import empirical_p_value
from dyson_swarm_search.variability import (
    MINIMUM_EPOCHS,
    LightCurve,
    dip_fraction,
    periodicity_power,
    robust_scatter,
)

FloatArray = NDArray[np.float64]

# Each side of a split needs as many epochs as any variability statistic (variability
# module); fewer leave a half whose median and scatter are meaningless.
MINIMUM_EPOCHS_PER_SIDE: Final = MINIMUM_EPOCHS


@dataclass(frozen=True, slots=True)
class ChangeStatistics:
    """Absolute change of light-curve statistics between the epochs after and before a split."""

    mean_flux: float
    scatter: float
    dip_fraction: float
    color: float
    periodicity_power: float


STATISTIC_NAMES: Final = tuple(field.name for field in fields(ChangeStatistics))


def _mean_color_mag(light_curve: LightCurve, mask: NDArray[np.bool_]) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        colors = -2.5 * np.log10(light_curve.bp_flux[mask] / light_curve.rp_flux[mask])
    finite = colors[np.isfinite(colors)]
    return float(np.mean(finite)) if len(finite) else float("nan")


def split_statistics(light_curve: LightCurve, split_day: float) -> ChangeStatistics:
    """Change of each statistic between the epochs after and before ``split_day``.

    - mean flux: relative shift of the G mean (a step or a long brightening);
    - scatter: absolute log ratio of the robust G scatters (added or removed modulation);
    - dip fraction: change of the fraction of 3-sigma dips (new occultations or flashes);
    - color: change of the mean BP - RP colour in magnitudes (a chromatic signal);
    - periodicity power: change of the highest Lomb-Scargle power (a new periodic signal).

    Levels use means, not medians: a split away from a step mixes the two levels in its
    mean, so the change peaks at the true date, which the placebo comparison relies on;
    the median of a mostly stepped half jumps to the full step.
    """
    after = light_curve.times_day >= split_day
    before = ~after
    if min(int(np.sum(before)), int(np.sum(after))) < MINIMUM_EPOCHS_PER_SIDE:
        raise ValueError(f"each side of a split needs {MINIMUM_EPOCHS_PER_SIDE} epochs")
    flux = light_curve.g_flux
    times = light_curve.times_day
    mean_before, mean_after = float(np.mean(flux[before])), float(np.mean(flux[after]))
    scatter_before, scatter_after = robust_scatter(flux[before]), robust_scatter(flux[after])
    with np.errstate(divide="ignore", invalid="ignore"):
        scatter_change = abs(float(np.log(scatter_after / scatter_before)))
    return ChangeStatistics(
        mean_flux=abs(mean_after - mean_before) / float(np.mean(flux)),
        scatter=scatter_change if np.isfinite(scatter_change) else float("nan"),
        dip_fraction=abs(dip_fraction(flux[after]) - dip_fraction(flux[before])),
        color=abs(_mean_color_mag(light_curve, after) - _mean_color_mag(light_curve, before)),
        periodicity_power=abs(
            periodicity_power(times[after], flux[after])
            - periodicity_power(times[before], flux[before])
        ),
    )


def candidate_splits(times_day: ArrayLike) -> FloatArray:
    """Every distinct split of a light curve.

    Midpoints between consecutive epochs that leave enough epochs on each side.
    """
    times = np.unique(np.asarray(times_day, dtype=np.float64))
    midpoints = (times[:-1] + times[1:]) / 2
    return midpoints[MINIMUM_EPOCHS_PER_SIDE - 1 : len(midpoints) - MINIMUM_EPOCHS_PER_SIDE + 1]


def _has_enough_epochs(times_day: FloatArray, split_day: float) -> bool:
    after = int(np.sum(times_day >= split_day))
    return min(after, len(times_day) - after) >= MINIMUM_EPOCHS_PER_SIDE


def _epochs_after(times_day: FloatArray, dates: FloatArray | float) -> NDArray[np.int64]:
    """Count the epochs at or after each date: two dates with the same count split alike."""
    times = np.sort(times_day)
    return len(times) - np.searchsorted(times, dates, side="left")


@dataclass(frozen=True, slots=True)
class SplitTable:
    """Statistics of every candidate split of one light curve, computed once.

    A window is then read from the table without new statistics: a date splits the light
    curve exactly as the candidate split between the same two epochs, so the split at a
    window's center is the row with the same number of epochs after it.
    """

    times_day: FloatArray
    splits: FloatArray
    epochs_after: NDArray[np.int64]
    rows: FloatArray

    @classmethod
    def of(
        cls, light_curve: LightCurve, center_day: float = 0.0, half_width_day: float = np.inf
    ) -> "SplitTable":
        """Statistics of the candidate splits within center +/- half_width (all by default)."""
        times = np.asarray(light_curve.times_day, dtype=np.float64)
        splits = candidate_splits(times)
        after = _epochs_after(times, splits)
        keep = (np.abs(splits - center_day) <= half_width_day) | (
            after == _epochs_after(times, center_day)
        )
        splits, after = splits[keep], after[keep]
        rows = np.array(
            [astuple(split_statistics(light_curve, split)) for split in splits],
            dtype=np.float64,
        ).reshape(len(splits), len(STATISTIC_NAMES))
        return cls(times, splits, after, rows)

    def window(self, center_day: float, half_width_day: float) -> ChangeStatistics:
        """Largest change of each statistic over the splits of one window, center included."""
        inside = (np.abs(self.splits - center_day) <= half_width_day) | (
            self.epochs_after == _epochs_after(self.times_day, center_day)
        )
        rows = self.rows[inside]
        if len(rows) == 0:
            return ChangeStatistics(*([float("nan")] * len(STATISTIC_NAMES)))
        largest = [
            float(np.nanmax(column)) if np.any(np.isfinite(column)) else float("nan")
            for column in rows.T
        ]
        return ChangeStatistics(*largest)


def has_usable_split(light_curve: LightCurve, center_day: float, half_width_day: float) -> bool:
    """Whether a split within ``center +/- half_width`` leaves enough epochs on each side."""
    if half_width_day < 0:
        raise ValueError("half_width_day must be non-negative")
    times = np.asarray(light_curve.times_day, dtype=np.float64)
    splits = candidate_splits(times)
    return bool(
        np.any(np.abs(splits - center_day) <= half_width_day)
        or _has_enough_epochs(times, center_day)
    )


def window_statistics(
    light_curve: LightCurve, center_day: float, half_width_day: float
) -> ChangeStatistics:
    """Largest change of each statistic over the splits within ``center +/- half_width``.

    The split at the center itself is always included, so a window narrower than the
    epoch spacing still gives one value. NaN when no split leaves enough epochs per side.
    """
    if half_width_day < 0:
        raise ValueError("half_width_day must be non-negative")
    return SplitTable.of(light_curve, center_day, half_width_day).window(center_day, half_width_day)


def placebo_centers(times_day: ArrayLike, crossing_day: float, half_width_day: float) -> FloatArray:
    """Placebo window centers, never sharing a split with the crossing window.

    Two dates between the same consecutive epochs split the light curve identically, so
    windows are compared by the epochs they put after the split: a placebo window is kept
    only when none of its splits matches one of the crossing window.
    """
    times = np.sort(np.asarray(times_day, dtype=np.float64))
    splits = candidate_splits(times)

    def epochs_after(dates: FloatArray | float) -> NDArray[np.int64]:
        return len(times) - np.searchsorted(times, dates, side="left")

    # Epochs after a split decrease with its date: a window [c - w, c + w] spans the counts
    # from epochs_after(c + w) to epochs_after(c - w).
    target_fewest = epochs_after(crossing_day + half_width_day)
    target_most = epochs_after(crossing_day - half_width_day)
    fewest = epochs_after(splits + half_width_day)
    most = epochs_after(splits - half_width_day)
    return splits[(most < target_fewest) | (fewest > target_most)]


def _rows(statistics: Sequence[ChangeStatistics]) -> FloatArray:
    return np.array([astuple(row) for row in statistics], dtype=np.float64).reshape(
        len(statistics), len(STATISTIC_NAMES)
    )


def _p_values(target: ChangeStatistics, references: Sequence[ChangeStatistics]) -> dict[str, float]:
    reference_rows = _rows(references)
    target_row = astuple(target)
    return {
        name: empirical_p_value(target_row[index], reference_rows[:, index])
        for index, name in enumerate(STATISTIC_NAMES)
    }


@dataclass(frozen=True, slots=True)
class PlaceboComparison:
    """Crossing window of a star against its own placebo windows."""

    target: ChangeStatistics
    placebos: tuple[ChangeStatistics, ...]

    def p_values(self) -> dict[str, float]:
        """Per statistic, (k + 1) / (N + 1) over the placebo windows with a finite value."""
        return _p_values(self.target, self.placebos)

    def is_largest(self) -> dict[str, bool]:
        """Per statistic, whether no finite placebo window changes at least as much.

        False when the target or every placebo window is undefined.
        """
        rows = _rows(self.placebos)
        target_row = astuple(self.target)
        result: dict[str, bool] = {}
        for index, name in enumerate(STATISTIC_NAMES):
            column = rows[:, index]
            finite = column[np.isfinite(column)]
            value = target_row[index]
            result[name] = bool(np.isfinite(value) and len(finite) and np.all(finite < value))
        return result


def placebo_comparison(
    light_curve: LightCurve, crossing_day: float, half_width_day: float
) -> PlaceboComparison:
    """Statistics of the crossing window and of every placebo window of the same star."""
    return placebo_comparison_from_table(SplitTable.of(light_curve), crossing_day, half_width_day)


def placebo_comparison_from_table(
    table: SplitTable, crossing_day: float, half_width_day: float
) -> PlaceboComparison:
    """Placebo comparison from a precomputed table of every split of the star."""
    if half_width_day < 0:
        raise ValueError("half_width_day must be non-negative")
    target = table.window(crossing_day, half_width_day)
    placebos = tuple(
        table.window(center, half_width_day)
        for center in placebo_centers(table.times_day, crossing_day, half_width_day)
    )
    return PlaceboComparison(target, placebos)


def placebo_p_values(
    light_curve: LightCurve, crossing_day: float, half_width_day: float
) -> dict[str, float]:
    """Per statistic, how rarely placebo windows of the same star change at least as much."""
    return placebo_comparison(light_curve, crossing_day, half_width_day).p_values()


def reference_p_values(
    target: ChangeStatistics, references: Sequence[ChangeStatistics]
) -> dict[str, float]:
    """Per statistic, (k + 1) / (N + 1) of a window against precomputed reference windows."""
    return _p_values(target, references)


def matched_star_p_values(
    light_curve: LightCurve,
    matched_light_curves: Sequence[LightCurve],
    crossing_day: float,
    half_width_day: float,
) -> dict[str, float]:
    """Per statistic, how rarely matched stars change at least as much at the same dates.

    Matched stars are split in the same calendar window, so a Gaia calibration change or a
    scanning-law effect at that date affects them as it affects the target.
    """
    target = window_statistics(light_curve, crossing_day, half_width_day)
    matched = [
        window_statistics(other, crossing_day, half_width_day) for other in matched_light_curves
    ]
    return _p_values(target, matched)


def inject_step(light_curve: LightCurve, start_day: float, relative_change: float) -> LightCurve:
    """Multiply every flux from ``start_day`` on by (1 + relative_change), in all bands."""
    return inject_profile(
        light_curve, lambda times: np.where(times >= start_day, relative_change, 0.0)
    )


def inject_pulse(
    light_curve: LightCurve, start_day: float, duration_day: float, relative_change: float
) -> LightCurve:
    """Multiply the fluxes within [start, start + duration) by (1 + relative_change)."""
    if duration_day <= 0:
        raise ValueError("duration_day must be positive")

    def profile(times: FloatArray) -> FloatArray:
        inside = (times >= start_day) & (times < start_day + duration_day)
        return np.where(inside, relative_change, 0.0)

    return inject_profile(light_curve, profile)


def inject_template(
    light_curve: LightCurve,
    start_day: float,
    template_days: ArrayLike,
    template_values: ArrayLike,
    amplitude: float,
) -> LightCurve:
    """Add a scaled template (e.g. a supernova light-curve shape) from ``start_day`` on.

    ``template_values`` is the relative flux change at ``template_days`` after the start,
    interpolated linearly and zero outside the template; ``amplitude`` scales it.
    """
    days = np.asarray(template_days, dtype=np.float64)
    values = np.asarray(template_values, dtype=np.float64)
    if days.shape != values.shape or len(days) < 2 or np.any(np.diff(days) <= 0):
        raise ValueError("template days must increase and match the template values")
    return inject_profile(
        light_curve,
        lambda times: amplitude * np.interp(times - start_day, days, values, left=0.0, right=0.0),
    )


def inject_profile(
    light_curve: LightCurve, relative_change: Callable[[FloatArray], FloatArray]
) -> LightCurve:
    """Multiply G, BP and RP fluxes by (1 + relative_change(time)): a grey signal."""
    factor = 1.0 + relative_change(light_curve.times_day)
    if np.any(factor < 0):
        raise ValueError("an injected signal cannot make a flux negative")
    return replace(
        light_curve,
        g_flux=light_curve.g_flux * factor,
        g_flux_error=light_curve.g_flux_error * factor,
        bp_flux=light_curve.bp_flux * factor,
        rp_flux=light_curve.rp_flux * factor,
    )


def recovery_fraction(
    light_curves: Sequence[LightCurve],
    inject: Callable[[LightCurve], LightCurve],
    crossing_day: float,
    half_width_day: float,
    statistic: str,
    alpha: float,
) -> float:
    """Fraction of light curves whose injected change has a placebo p-value at most alpha."""
    if statistic not in STATISTIC_NAMES:
        raise ValueError(f"unknown statistic {statistic!r}")
    if not 0 < alpha < 1 or not light_curves:
        raise ValueError("alpha must be in (0, 1) and light_curves non-empty")
    recovered = [
        placebo_p_values(inject(curve), crossing_day, half_width_day)[statistic] <= alpha
        for curve in light_curves
    ]
    return float(np.mean(recovered))
