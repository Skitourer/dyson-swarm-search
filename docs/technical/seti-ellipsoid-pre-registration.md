# SETI ellipsoid pre-registration

!!! note "Version 2, frozen on 18 December 2026"
    Frozen with release 0.13.1 (tag `dyson-swarm-search-v0.13.1`) and archived on Zenodo
    ([10.5281/zenodo.25381448](https://doi.org/10.5281/zenodo.25381448)), before any DR4 light curve of an ellipsoid target or matched star was fetched. Version
    2 replaces the matched stars and the target list of version 1, which would have needed
    about 14 million light curves once `ellipsoid-targets` listed 72,308 DR4 targets on
    18 December 2026; the changes are listed at the end. Version 1 was frozen the same day
    with release 0.12.0 (tag `dyson-swarm-search-v0.12.0`) and archived on Zenodo
    ([10.5281/zenodo.25373846](https://doi.org/10.5281/zenodo.25373846)). Only a new
    dated version may change this document, and the analysis reports which version it
    followed. It does not change the swarm pre-registration
    ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)).

**Version**: 2 · **Code**: the first release implementing it · **Data**: Gaia DR4
epoch photometry and astrometry.

## Blinding

1. No DR4 light curve of an ellipsoid target or matched star is fetched before this
   document is frozen.
2. The matched-star light curves are fetched first. DR4-specific adaptations are made and
   tested on them only (they are not on the ellipsoid during the window), the null-rate
   criterion is checked on them, then the code is tagged again.
3. The target light curves are then fetched and analysed once, with that tagged code, and
   the outcome is published whatever it is.

## Events

- **Pre-registered**: SN 1987A, 51.4 ± 1.2 kpc (Panagia 1999, IAU Symp. 190, 549), Earth
  epoch the neutrino burst of 23 February 1987 07:35:35 UT (Hirata et al. 1987, PRL 58,
  1490).
- **Exploratory**: SN 1054, SN 1572, SN 1604 and the Seto scheme (Seto 2021, ApJ 917,
  96) are not analysed in this version: their targets would need light curves beyond the
  archive budget below.

## Archive budget

The Gaia archive serves DR4 epoch photometry one source per request while its DataLink
server is overloaded (Gaia Bulletin #12, December 2026), about 40 s each in December 2026;
bulk download of the 400 TB of DR4 epoch photometry is excluded. This version therefore
fetches at most 1,000 target light curves and 4 matched stars per sampled target, about
3,000 light curves in all.

## Targets

- **Eligible stars**: stars listed by `ellipsoid-targets` on Gaia DR4, parallax over
  error ≥ 10 (1/parallax as distance, Bailer-Jones 2015, PASP 127, 994) and crossing date
  ± 2σ inside the DR4 window (25 July 2014 to 20 January 2020), with RUWE ≤ 1.4 for a
  reliable single-star astrometric solution, the cut of the swarm candidates (Suazo et
  al. 2024, MNRAS 531, 695). No magnitude cut: faint stars lower the injection
  efficiency, which the upper limits include.
- **Random order**: the eligible stars, sorted by source id, are shuffled once by
  `numpy.random.default_rng(19870223).permutation` (seed: the Earth date of SN 1987A).
- **Sample**: the stars are taken in that order; a star is kept when its light curve
  passes the quality rules of the swarm pre-registration (dropped transits, positive
  finite fluxes in G, BP and RP) and has at least 10 transits on each side of every split
  used (`change_point.MINIMUM_EPOCHS_PER_SIDE`). Sampling stops at K = 500 kept targets or
  after 1,000 fetched light curves, whichever comes first; K is then the number kept.
  Dropped stars are listed with their reason.

## Statistics

The five change statistics of `change_point.py`, each the absolute difference between
the epochs after and before a split: mean G flux (relative), robust G scatter (log
ratio), dip fraction, mean BP − RP colour, Lomb-Scargle peak power. The statistic of a
window is the largest change over the splits within the crossing date ± 2σ.

## References

- **Placebo windows**: every window of the same width in the same light curve that shares
  no split with the crossing window; p-value (k + 1)/(N + 1) (Davison & Hinkley 1997).
- **Matched pool**: for each sampled target, in the target order, 4 stars drawn at random
  (generator of the same seed, continued) among the Gaia DR4 stars within the swarm
  control-sample tolerances of that target (±0.5 mag in G, ±0.2 mag in BP − RP, ±20 % in
  number of G transits, ±5° in ecliptic latitude, ±1σ in corrected BP/RP excess factor),
  with parallax over error ≥ 10, RUWE ≤ 1.4, a crossing date ± 2σ entirely outside the
  DR4 window and the same light-curve quality rules; a star failing them is replaced by
  the next draw. The pool, about 2,000 stars, follows the distribution of the targets in
  magnitude, colour, sampling and sky position.
- **Matched-star p-value**: every pool star is split in the target's crossing window, so a
  Gaia calibration change or scanning-law effect at that date affects them as it affects
  the target; same p-value formula over the whole pool.

## Decision rule

- **Flag**: a target is flagged for a statistic when its crossing window shows the
  largest change of its own light curve (no placebo window changes as much) and its
  matched-star p-value is at most 0.01.
- **Null rate**: the same rule applied to every pool star as a pseudo-target, at the
  crossing window of the target it was drawn for, with its own placebo windows and the
  other pool stars as references, gives the flag rate without a signal, per statistic.
- **Population test**: for each statistic, the number of flagged targets is compared with
  a binomial law at the null rate; a one-sided p-value at most 0.01 / 5 (Bonferroni over
  the five statistics) is a significant excess.
- **Follow-up list**: flagged targets, ordered by matched-star p-value, whatever the
  population test gives; a listed star is a target for independent photometry, never a
  detection.

## Injection and upper limits

- Injected grey signals into the targets' light curves: steps of ±0.5, 1, 2, 5 and 10 %;
  pulses of 1, 10 and 100 days with the same amplitudes. Each signal starts at a date
  drawn from a normal law centred on the crossing date with the crossing date's σ (half
  the window half-width), truncated to the crossing window. No supernova-shaped template.
- Efficiency ε: fraction of injected light curves flagged by the rule above for at least
  one statistic, each compared with the whole pool as in the real analysis.
- Seeds: 1 and 2 for the two injection runs; seed 1 gives the reported efficiencies.
- Without a significant excess, the fraction of eligible stars sending such a signal is
  below 3.0 / (ε K) at 95 % confidence (one-sided Poisson limit for zero events, Gehrels
  1986, ApJ 303, 336), for each signal and amplitude. The K targets are a random sample of
  the eligible stars, so the limit applies to them.

## Pass criteria of the validation steps

- **Replication** (plan step 5, passed on 18 December 2026): for each supernova, the
  number of DR3 targets is within 5 % of the published count, and at least 95 % of the
  published SN 1987A ellipsoid targets are recovered.
- **Null rate** (on the pool, before any target light curve): the flag rate of each
  statistic does not exceed 0.01 times the mean of 1/(N + 1) over the pseudo-targets'
  placebo windows by more than three binomial standard deviations.
- **Injection stability**: efficiencies from the two seeds differ by at most 0.05 at every
  grid point.

A failed criterion stops the analysis until the method is revised, in a new dated version
of this document.

## Changes from version 1

Version 1 was written before the DR4 target list existed. On 18 December 2026
`ellipsoid-targets` listed 171,813 DR4 stars crossing the SN 1987A ellipsoid during the
window, 72,308 with their crossing date ± 2σ inside it (median distance 226 pc, median
crossing-date σ 96 days). Up to 200 matched stars each meant about 14 million light
curves, years at the archive's rate. No DR4 light curve of a target or matched star had
been fetched.

- **Targets**: a random sample of K = 500 (seeded, fixed order, cap of 1,000 fetched light
  curves) instead of every eligible star. The upper limit applies to the eligible
  population through the random sample.
- **Matched stars**: one pool of 4 matched stars per sampled target, shared by all targets,
  instead of up to 200 per target. The smallest matched p-value is about 1/2,000, so the
  0.01 level keeps a wide margin; the pool controls calendar-date systematics common to
  the target population, the placebo windows control each star's own variability.
- **Exploratory events**: not analysed in this version, for the same budget reason.
- **Injection**: the signal date drawn within the crossing window and the "at least one
  statistic" efficiency, implementation choices approved on 18 December 2026 for version
  1, are now part of the text; the two seeds are fixed.
- **Pass criteria**: the null rate is checked on the pool before any target light curve.

Points settled in version 1 and kept: replication tolerances (5 % in counts, 95 % of
SN 1987A ids), no supernova-shaped template, matched level 0.01.
