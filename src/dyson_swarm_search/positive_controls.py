"""Positive controls: variable stars of known nature that the statistics must tell apart (pure).

Scientific validation, step 3 of the research plan. Gaia DR3 published epoch photometry for
the sources it classified as variable (Eyer et al. 2023, A&A 674, A13), so eclipsing
binaries, spotted rotators and young stellar objects can be scored before DR4. The checks
below compare class medians only: they follow from the working hypothesis of the
variability module and need no threshold, so they cannot be tuned to pass. The pass
criterion is pre-registered: an ordering must hold in most bootstrap resamples of the
classes, so that it does not rest on a few stars.
"""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray

from dyson_swarm_search.variability import VariabilityScore


class ReferenceClass(StrEnum):
    """Classes of known variables used as positive controls."""

    ECLIPSING_BINARY = "eclipsing_binary"
    ROTATION_MODULATION = "rotation_modulation"
    YOUNG_STELLAR_OBJECT = "young_stellar_object"
    BOYAJIAN_STAR = "boyajian_star"


# Position of KIC 8462852 (Boyajian et al. 2016, MNRAS 457, 3988), J2000, in degrees; the
# star is resolved in the Gaia archive by a cone search around it.
BOYAJIAN_STAR_RA_DEG: Final = 301.564387
BOYAJIAN_STAR_DEC_DEG: Final = 44.456886

# Pass criterion of the pre-registration: the predicted ordering holds in at least 95 % of
# 1,000 percentile-bootstrap resamples (Efron & Tibshirani 1993, An Introduction to the
# Bootstrap, Chapman & Hall); fixed seed so the outcome is reproducible.
REQUIRED_SUPPORT: Final = 0.95
BOOTSTRAP_RESAMPLES: Final = 1000
BOOTSTRAP_SEED: Final = 20261202

ClassMedians = dict[ReferenceClass, dict[str, float]]
ClassScores = Mapping[ReferenceClass, Sequence[VariabilityScore]]


@dataclass(frozen=True, slots=True)
class Prediction:
    """Expected ordering of two class centres, and how robustly the data follow it."""

    description: str
    lower: tuple[ReferenceClass, str]
    higher: tuple[ReferenceClass, str]
    centre: Literal["median", "mean"] = "median"

    def support(
        self,
        scores: ClassScores,
        resamples: int = BOOTSTRAP_RESAMPLES,
        seed: int = BOOTSTRAP_SEED,
    ) -> float:
        """Return the fraction of bootstrap resamples where the lower centre is lower.

        Each class is resampled with replacement; NaN when a class has no defined value.
        """
        lower = _finite_values(scores, *self.lower)
        higher = _finite_values(scores, *self.higher)
        if len(lower) == 0 or len(higher) == 0:
            return float("nan")
        rng = np.random.default_rng(seed)
        centre = np.mean if self.centre == "mean" else np.median
        lower_centres = centre(rng.choice(lower, size=(resamples, len(lower))), axis=1)
        higher_centres = centre(rng.choice(higher, size=(resamples, len(higher))), axis=1)
        return float(np.mean(lower_centres < higher_centres))

    def outcome(self, scores: ClassScores) -> bool | None:
        """Return whether the ordering passes the pre-registered criterion, None if untested."""
        support = self.support(scores)
        if np.isnan(support):
            return None
        return support >= REQUIRED_SUPPORT


EB = ReferenceClass.ECLIPSING_BINARY
SPOTS = ReferenceClass.ROTATION_MODULATION
YSO = ReferenceClass.YOUNG_STELLAR_OBJECT

# Pre-registration version 3 withdrew "young stellar objects are less periodic than spotted
# rotators": the highest periodogram power depends on amplitude and number of transits,
# which differ too much between these two classes to test periodicity.
PREDICTIONS: Final = (
    Prediction(
        "eclipses are more dip-dominated than spot modulation",
        (EB, "dimming_asymmetry"),
        (SPOTS, "dimming_asymmetry"),
    ),
    Prediction(
        "eclipses dim more epochs than spot modulation",
        (SPOTS, "dip_fraction"),
        (EB, "dip_fraction"),
        # Means, not medians (pre-registration version 3): most eclipsing binaries are never
        # caught in eclipse by sparse Gaia transits, so both class medians are 0.
        centre="mean",
    ),
    Prediction(
        "young stellar objects are less periodic than eclipsing binaries",
        (YSO, "periodicity_power"),
        (EB, "periodicity_power"),
    ),
    Prediction(
        "dust dimming of young stellar objects is redder than eclipses",
        (EB, "dip_color_slope"),
        (YSO, "dip_color_slope"),
    ),
)


def class_medians(scores: ClassScores) -> ClassMedians:
    """Return the median of every statistic per class, ignoring undefined values."""
    medians: ClassMedians = {}
    for reference_class, class_scores in scores.items():
        if not class_scores:
            continue
        rows = [asdict(score) for score in class_scores]
        medians[reference_class] = {
            name: _nan_median([float(row[name]) for row in rows]) for name in rows[0]
        }
    return medians


def _finite_values(
    scores: ClassScores, reference_class: ReferenceClass, name: str
) -> NDArray[np.float64]:
    values = np.array(
        [getattr(score, name) for score in scores.get(reference_class, ())], dtype=np.float64
    )
    return values[np.isfinite(values)]


def _nan_median(values: list[float]) -> float:
    array = np.asarray(values, dtype=np.float64)
    finite = array[np.isfinite(array)]
    return float(np.median(finite)) if len(finite) else float("nan")
