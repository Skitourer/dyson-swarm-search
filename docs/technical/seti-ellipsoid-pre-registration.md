# SETI ellipsoid pre-registration

!!! note "Version 1, frozen on 18 December 2026"
    Frozen with release 0.12.0 (tag `dyson-swarm-search-v0.12.0`), after the DR3
    replication (plan step 5) passed on 18 December 2026 and before any DR4 light curve of
    an ellipsoid target was fetched; archived on Zenodo
    ([10.5281/zenodo.25373846](https://doi.org/10.5281/zenodo.25373846)). Its open points were settled the
    same day, before the replication was run. Only a new dated version may change this
    document, and the analysis reports which version it followed. It does not change the
    swarm pre-registration ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)).

**Version**: 1 · **Code**: the first release implementing it · **Data**: Gaia DR4
epoch photometry and astrometry.

## Blinding

1. No DR4 light curve of an ellipsoid target is fetched before this document is frozen.
2. DR4-specific adaptations are made and tested on matched stars only (they are not on
   the ellipsoid during the window), then the code is tagged again.
3. The targets are analysed once, with the frozen code, and the outcome is published
   whatever it is.

## Events

- **Pre-registered**: SN 1987A, 51.4 ± 1.2 kpc (Panagia 1999, IAU Symp. 190, 549), Earth
  epoch the neutrino burst of 23 February 1987 07:35:35 UT (Hirata et al. 1987, PRL 58,
  1490).
- **Exploratory**: SN 1054, SN 1572, SN 1604 and the Seto scheme (Seto 2021, ApJ 917,
  96). Analysed with the same code and reported separately, descriptively only: their
  change statistics and p-values are published without the flag rule, population test or
  upper limits below, and never counted in the pre-registered statistics.

## Targets

- Stars listed by `ellipsoid-targets` on Gaia DR4: parallax over error ≥ 10 (1/parallax
  as distance, Bailer-Jones 2015, PASP 127, 994) and crossing date ± 2σ inside the DR4
  window (25 July 2014 to 20 January 2020).
- RUWE ≤ 1.4, for a reliable single-star astrometric solution, the cut of the swarm
  candidates (Suazo et al. 2024, MNRAS 531, 695).
- Light-curve quality rules of the swarm pre-registration (dropped transits, positive
  finite fluxes in G, BP and RP), and at least 10 transits on each side of every split
  used (`change_point.MINIMUM_EPOCHS_PER_SIDE`).

## Statistics

The five change statistics of `change_point.py`, each the absolute difference between
the epochs after and before a split: mean G flux (relative), robust G scatter (log
ratio), dip fraction, mean BP − RP colour, Lomb-Scargle peak power. The statistic of a
window is the largest change over the splits within the crossing date ± 2σ.

## References

- **Placebo windows**: every window of the same width in the same light curve that shares
  no split with the crossing window; p-value (k + 1)/(N + 1) (Davison & Hinkley 1997).
- **Matched stars**: up to 200 stars per target with the swarm control-sample tolerances
  (±0.5 mag in G, ±0.2 mag in BP − RP, ±20 % in number of G transits, ±5° in ecliptic
  latitude, ±1σ in corrected BP/RP excess factor), parallax over error ≥ 10, RUWE ≤ 1.4,
  and a crossing date ± 2σ entirely outside the DR4 window. Each is split in the target's
  crossing window; same p-value formula.

## Decision rule

- **Flag**: a target is flagged for a statistic when its crossing window shows the
  largest change of its own light curve (placebo p-value at its minimum, 1/(N + 1)) and
  its matched-star p-value is at most 0.01.
- **Null rate**: the same rule applied to every matched star as a pseudo-target (its own
  placebo windows, the other matched stars as references) gives the flag rate without a
  signal, per statistic.
- **Population test**: for each statistic, the number of flagged targets is compared with
  a binomial law at the null rate; a one-sided p-value at most 0.01 / 5 (Bonferroni over
  the five statistics) is a significant excess.
- **Follow-up list**: flagged targets, ordered by matched-star p-value, whatever the
  population test gives; a listed star is a target for independent photometry, never a
  detection.

## Injection and upper limits

- Injected grey signals at the crossing date, into the targets' light curves: steps of
  ±0.5, 1, 2, 5 and 10 %; pulses of 1, 10 and 100 days with the same amplitudes. No
  supernova-shaped template: it would need a chosen published light curve; a later
  version may add one.
- Efficiency ε: fraction of injected light curves flagged by the rule above.
- Without a significant excess, the fraction of target stars sending such a signal is
  below 3.0 / (ε K) at 95 % confidence, K the number of targets (one-sided Poisson limit
  for zero events, Gehrels 1986, ApJ 303, 336), for each signal and amplitude.

## Pass criteria of the validation steps

- **Replication** (plan step 5): for each supernova, the number of DR3 targets is within
  5 % of the published count, and at least 95 % of the published SN 1987A ellipsoid
  targets are recovered.
- **Injection stability**: efficiencies from two seeds differ by at most 0.05 at every
  grid point.
- **Null rate**: on pseudo-targets, the flag rate of each statistic does not exceed
  0.01 times the mean of 1/(N + 1) over their placebo windows by more than three
  binomial standard deviations: the rule is not more permissive than its levels.

A failed criterion stops the analysis until the method is revised, in a new dated version
of this document.

## Settled points

Open points of the first draft, settled on 18 December 2026, before the DR3 replication
was run:

1. Replication tolerances: 5 % in counts and 95 % in SN 1987A ids, as in the pass
   criteria above, fixed before seeing the replication result.
2. Supernova-shaped template: not injected in this version (see Injection).
3. Matched stars: up to 200 per target and a matched level of 0.01 are kept; the smallest
   matched p-value is 1/201, so 0.01 keeps two ranks of margin.
4. Exploratory events: descriptive only, without a frozen rule of their own (see Events).
