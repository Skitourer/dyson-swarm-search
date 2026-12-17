# Literature review

Validation step 1 of the [research plan](research-plan.md): check that no published work
already combines an infrared excess with epoch variability, and adjust the claim of
novelty. Searches were made on 2 December 2026. Every reference below was read in its
original text (arXiv version); the status given is the journal reference listed there.

## Infrared-excess searches

| Reference | What it does | Status |
|---|---|---|
| Suazo et al. 2024, Project Hephaistos II (MNRAS 531, 695; arXiv:2405.02927) | Gaia DR3, 2MASS and WISE within 300 pc: 7 M-dwarf candidates (A to G) with a W3/W4 excess | published |
| Korn et al. 2026, Project Hephaistos III (arXiv:2607.25701) | Stellar parameters and spectra of the 7 candidates plus 3 more (H to J): normal main-sequence M dwarfs, excess still unexplained | preprint |
| Zackrisson et al. 2018 (ApJ 862, 21; arXiv:1804.08351) | Nearly complete spheres as optically subluminous stars: spectrophotometric distance larger than the Gaia parallax distance | published |

**Variability was filtered, not searched.** Suazo et al. 2024 (section 2.5.2) reject every
star with a variability proxy G_var above 2 to remove young stars, and note that this
"rejects potential Dyson swarms with very large absorbing elements since these in principle
could generate detectable variations in the photometry of the host star".

## Contamination of the candidates

| Reference | Finding | Status |
|---|---|---|
| Ren, Garrett & Siemion 2024 (arXiv:2405.14921) | Radio sources near A, B and G; hot dust-obscured galaxies (DOGs) could explain all 7 candidates | preprint |
| Ren et al. 2025 (MNRAS 538, L56; arXiv:2501.05152) | The radio source near G is a background radio-loud AGN | published |
| Ren et al. 2026 (MNRAS, doi:10.1093/mnras/stag1558; arXiv:2607.03619 v7) | Archival astrometry and imaging of 9 candidates: significant contamination in B and C, suggestive in A, marginal in H and J; D, E, F and I without obvious contamination; awaits JWST | published |
| **Zackrisson et al. 2026, Project Hephaistos IV (arXiv:2607.09460)** | **JWST/MIRI: the excess of D and E comes from background galaxies within about 1″ (D: a hot DOG at z ≈ 0.9; E: a dusty starburst at z ≈ 0.4)** | preprint |

## Variability-based work

| Reference | Relation to this project | Status |
|---|---|---|
| Wright et al. 2016 (ApJ 816, 17; arXiv:1510.04606) | Lists the signatures of transiting megastructures, including aperiodicity for swarms and nearly achromatic transits for geometric absorbers: the basis of our statistics | published |
| Tzanidakis et al. 2025 (arXiv:2508.03964) | 81 main-sequence dipper candidates among 63 million FGK stars (Gaia eDR3 and ZTF); no infrared excess found. Variability first, opposite to our selection | preprint |
| Nilipour et al. 2023 (AJ 166, 79; arXiv:2308.00066) | Gaia DR3 light curves for synchronised-signal SETI, not megastructures; basis of the [SETI ellipsoid strand](seti-ellipsoid-literature.md) | published |
| Barlow et al. 2026, Gaia in Technicolor I (arXiv:2610.22804) | Variability-encoded colour-magnitude diagram from Gaia DR3 epoch photometry; no SETI aim | preprint |
| Baghram 2026 (ApJ 997, 104; arXiv:2512.07924) | Theory: swarms around primordial black holes seen in microlensing, with an infrared excess | published |

## Gap and claim of novelty

No work found combines the infrared-excess Dyson-sphere candidates with their epoch
photometry. The closest are the Hephaistos papers, which used variability only as a
rejection filter, and dipper searches, which start from variability and ignore swarms.

Claim, adjusted: **the first test of infrared-excess Dyson-sphere candidates for
dimming-only, aperiodic, grey variability in Gaia epoch photometry, against matched
control stars, and the first variability-based upper limits on swarm covering fractions
around them.** The search is limited to what arXiv and web searches returned on the date
above; it is not exhaustive.

## Consequences for the project

- **Candidates D and E.** Their infrared excess is now explained by background galaxies
  (Zackrisson et al. 2026). The project rule says verdicts change only with a cited
  reference; this is one. Pre-registration version 1 keeps only B, C and G out of the
  statistical conclusions, and was frozen after that paper appeared: updating it needs a
  dated version 2, possible while no candidate DR4 light curve has been fetched.
- **The excess is now explained for 5 of the 10 candidates** (B, C, D, E, G). The
  variability test keeps its value as a contamination-independent check: a background
  galaxy cannot dim the Gaia star.
