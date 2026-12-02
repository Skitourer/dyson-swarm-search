# Pre-registration

!!! warning "Draft, not frozen"
    This document becomes binding once it is tagged and archived on Zenodo (research plan,
    validation step 2). Until then it may change; afterwards only a new dated version may,
    and the analysis reports which version it followed.

**Version**: draft of 2 December 2026 · **Code**: frozen at the tag that freezes this
document · **Data**: Gaia DR4 epoch photometry, AllWISE.

## Blinding

1. No DR4 light curve of a candidate (A to J) is fetched before this document is frozen.
2. DR4-specific adaptations (column names, quality flags of the epoch photometry product)
   are made and tested on control stars only, then the code is tagged again.
3. The candidates are scored once, with the frozen code, and the outcome is published
   whatever it is.

## Targets

The ten candidates of `candidates.py`, with the Gaia DR3 source ids of Suazo et al. 2024
(MNRAS 531, 695, Table 5) and Ren et al. 2026 (arXiv:2607.03619). Their DR4 source ids are
checked first; a merged or split source is reported and not scored. The candidates whose
infrared excess is confirmed or strongly suspected to come from a background source (B, C,
G) are scored but kept out of the statistical conclusions: they serve as variability
references with a known infrared explanation.

## Light curves

- Transits flagged `rejected_by_photometry`, without a positive finite flux, or missing
  one of G, BP and RP are dropped.
- A light curve needs at least 10 transits; shorter ones are reported as not scored.

## Statistics

The five statistics of `variability.py`, unchanged:

| Statistic | Definition | Swarm-like direction |
|---|---|---|
| Normalised excess variance | Nandra et al. 1997 (ApJ 476, 70), G band | high |
| Dimming asymmetry | Bowley quartile skewness of the G flux | low (negative) |
| Dip fraction | fraction of G epochs fainter than the median by 3 robust sigmas | high |
| Dip colour slope | BP-over-RP dimming in magnitudes, fit through the origin | close to 1 |
| Periodicity power | highest Lomb-Scargle power up to 12 per day | low |

## Control sample

For each candidate, up to 1,000 stars drawn at random (`random_index`) among those that:

- pass the candidates' selection: parallax ≥ 1000/300 mas, parallax over error > 10,
  RUWE ≤ 1.4 (Suazo et al. 2024);
- match the candidate within ±0.5 mag in G, ±0.2 mag in BP−RP, ±20 % in number of G
  transits, ±5° in ecliptic latitude and ±1σ in corrected BP/RP flux excess factor
  (Riello et al. 2021, A&A 649, A3, Eq. 9 and 21);
- show no W3 or W4 excess above 3 robust sigmas, are point sources in AllWISE and have
  no artefact flag in a detected band.

A candidate with fewer than 500 control stars with light curves is reported but not
tested: below that, the smallest possible p-value, 1/(N + 1), cannot reach α/5 = 0.002.

## Decision rule

- **Per statistic**: empirical p-value (k + 1)/(N + 1) against the control sample, in the
  swarm-like direction (Davison & Hinkley 1997).
- **Variable**: at least one statistic with p ≤ α/5, α = 0.01 per candidate (Bonferroni
  over the five statistics). The same rule sets the injection efficiencies.
- **Swarm-compatible**: variable, and at the same time dimming asymmetry and dip fraction
  with p ≤ 0.05, periodicity power with p ≥ 0.05 in the periodic direction (not more
  periodic than 95 % of controls) and a dip colour slope between 0.8 and 1.2. Dust (slope
  ≈ 1.7, Wang & Chen 2019, ApJ 877, 116) falls outside.
- **Across candidates**: seven viable candidates are tested, so a single candidate passing
  by chance has probability at most 7 × 0.01 = 0.07; the paper quotes this figure.
- **Ranking** for follow-up: swarm-compatible first, then variable, each ordered by the
  smallest p-value.
- **Robustness**: the control sample is redrawn with every tolerance halved and doubled
  (`--tolerance-scale 0.5` and `2`). A verdict that changes at either scale is reported as
  not robust.

## Pass criteria of the validation steps

These are fixed before the corresponding data are looked at (research plan).

- **Positive controls** (DR3 variables, up to 100 per class): each of the five predicted
  median orderings of `positive_controls.py` holds in at least 95 % of 1,000 bootstrap
  resamples of each class. Boyajian's star, if Gaia published its epoch photometry, must
  not be swarm-compatible (chromatic dust dips, Boyajian et al. 2018, ApJL 853, L8).
- **Negative controls**: each control star in turn is tested against the others; the
  fraction found variable must not exceed α plus three binomial standard deviations.
- **Injection and recovery**: at every grid point, the efficiencies from two seeds differ
  by at most 0.05, and at fixed element size the efficiency does not fall by more than
  0.05 when the covering fraction increases.

A failed criterion stops the analysis until the method is revised, in a new dated version
of this document.

## Outcomes and upper limits

- For a candidate not found variable, a swarm (γ, element size) is excluded when the
  injection efficiency on its control stars is at least 0.95: such a swarm would have been
  missed with probability at most 5 %. Default orbit: 0.1 au around a 0.3 R☉, 0.3 M☉ star;
  the paper also gives 1 au.
- A swarm-compatible candidate is announced only as a target for independent photometry
  (TESS or ground-based), never as a detection.
