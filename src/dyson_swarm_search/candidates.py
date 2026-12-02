"""Published Dyson sphere candidates used as the first targets of the variability search."""

from dataclasses import dataclass
from enum import StrEnum


class ContaminationVerdict(StrEnum):
    """Evidence that a background source explains the infrared excess.

    Verdicts of Ren et al. 2026 (MNRAS, arXiv:2607.03619), except D and E: JWST/MIRI shows
    background galaxies within about 1 arcsec (Zackrisson et al. 2026, arXiv:2607.09460).
    """

    CONFIRMED = "confirmed"
    STRONG = "strong"
    SUGGESTIVE = "suggestive"
    AMBIGUOUS = "ambiguous"
    WEAK = "weak"


@dataclass(frozen=True, slots=True)
class Candidate:
    """A published Dyson sphere candidate identified by its Gaia DR3 source_id."""

    label: str
    designation: str
    gaia_dr3_source_id: int
    discovery_reference: str
    contamination: ContaminationVerdict


# Source ids from Suazo et al. 2024 (MNRAS 531, 695, Table 5) and the candidate list and
# contamination verdicts of Ren et al. 2026 (arXiv:2607.03619), updated for D and E by
# Zackrisson et al. 2026 (arXiv:2607.09460). Gaia keeps DR3 source ids
# across releases except for merged or split sources, so DR4 cross-matching must check this.
_SUAZO_2024 = "Suazo et al. 2024, MNRAS 531, 695"
_KORN_2026 = "Suazo 2024 (thesis); Korn et al. 2026"

HEPHAISTOS_CANDIDATES: tuple[Candidate, ...] = (
    Candidate("A", "J1245-2652", 3496509309189181184, _SUAZO_2024, ContaminationVerdict.SUGGESTIVE),
    Candidate("B", "J0356-4031", 4843191593270342656, _SUAZO_2024, ContaminationVerdict.STRONG),
    Candidate("C", "J0456-7410", 4649396037451459712, _SUAZO_2024, ContaminationVerdict.STRONG),
    Candidate("D", "J2327+0506", 2660349163149053824, _SUAZO_2024, ContaminationVerdict.CONFIRMED),
    Candidate("E", "J0402-1054", 3190232820489766656, _SUAZO_2024, ContaminationVerdict.CONFIRMED),
    Candidate("F", "J0513-2511", 2956570141274256512, _SUAZO_2024, ContaminationVerdict.AMBIGUOUS),
    Candidate("G", "J2335-0004", 2644370304260053376, _SUAZO_2024, ContaminationVerdict.CONFIRMED),
    Candidate("H", "J2336-0920", 2437221214075471744, _KORN_2026, ContaminationVerdict.AMBIGUOUS),
    Candidate("I", "J0939+0700", 3854090071297359616, _KORN_2026, ContaminationVerdict.WEAK),
    Candidate("J", "J0832+1442", 651765552072217216, _KORN_2026, ContaminationVerdict.AMBIGUOUS),
)


def viable_candidates() -> tuple[Candidate, ...]:
    """Return candidates whose infrared excess is not yet explained by a background source."""
    excluded = {ContaminationVerdict.CONFIRMED, ContaminationVerdict.STRONG}
    return tuple(c for c in HEPHAISTOS_CANDIDATES if c.contamination not in excluded)


def candidate_by_label(label: str) -> Candidate:
    """Return the candidate with the given letter label (case-insensitive)."""
    for candidate in HEPHAISTOS_CANDIDATES:
        if candidate.label == label.upper():
            return candidate
    raise KeyError(f"Unknown candidate label: {label!r}")
