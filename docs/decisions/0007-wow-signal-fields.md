# ADR 0007: Wow! signal fields as an exploratory third strand

- **Context**: Méndez et al. 2025 (arXiv:2508.10657) narrowed the origin of the 1977 Wow!
  signal to two fields of about 10' × 40', one per Big Ear horn. Gaia DR3 distances, XP
  stellar parameters and 3D reddening maps make three cheap analyses possible: an
  inventory of the field stars, the reddening along the line of sight (to test the
  hydrogen-cloud hypothesis of Méndez et al. 2024), and the inverse SETI ellipsoid problem
  (arrival date and direction known, star distance unknown). The data were first looked at
  on 2026-12-18, before any code.
- **Decision**: a third strand with its own pure module (`wow_signal`), one command
  (`wow-fields`) and a [plan](../technical/wow-signal-plan.md). It is **exploratory**: not
  pre-registered, because the data were seen first; its stars are "field stars", never
  "candidates" or "ellipsoid targets" (the glossary gives both other meanings). It reuses
  `ellipsoid` for the geometry. Every match is reported with its chance probability.
- **Consequences**: no Dyson or SN 1987A result, candidate or verdict changes. Queries
  use Gaia DR3 (the release with Bailer-Jones distances) whatever `DSS_GAIA_SCHEMA` says.
  The XP parameters and the Bayestar map exist only at GAVO (ADR 0002 amendment).
- **Rejected**: pre-registering the strand now (the data were already seen, so it would
  not be a real pre-registration); a separate repository (same archive, cache and
  geometry code, as for ADR 0006); calling matched stars candidates (the glossary
  reserves the word for published infrared-excess sources).
