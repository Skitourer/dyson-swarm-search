# SETI ellipsoid research plan

Second strand of the project ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)),
independent of the swarm search. Prior work: [SETI ellipsoid literature
review](seti-ellipsoid-literature.md).

## Question

Do stars whose crossing date of the SN 1987A SETI ellipsoid falls inside the Gaia DR4
time window show a change in their epoch photometry at that date, beyond what placebo
dates, matched stars and Gaia systematics explain?

## Why this is new

- The SETI ellipsoid assumes that a civilisation which saw a conspicuous event sends a
  signal at once; signals from all such senders reach Earth from stars on an ellipsoid
  with foci at the event and at Earth (Makovetskii 1977, Soviet Ast. 21, 251; Lemarchand
  1994, Ap&SS 214, 209).
- Nilipour et al. (2023, AJ 166, 79) split Gaia DR3 light curves at the crossing date for
  465 ellipsoid targets of four supernovae. DR3 epoch photometry covered 34 months and
  only about 10.5 million variable stars, so they analysed only eclipsing binaries.
- Gaia DR4 covers 66 months, from 25 July 2014 to 20 January 2020, and publishes epoch
  photometry for every source (Gaia DR4 page). Non-variable stars, the natural hosts of a
  step or a transient, can be searched for the first time, and the longer window holds
  more crossing dates.

## Geometry

For a star at distance d from Earth, at angle θ from the source event at distance D,
the distance from the event to the star is d₁ = √(D² + d² − 2Dd cos θ). A signal sent on
receipt of the event reaches Earth a time t_x after Earth saw the event (Davenport et al.
2022, AJ 164, 117; Nilipour et al. 2023, section 3):

  t_x = (d₁ + d − D) / c

The crossing date is the Earth date of the event plus t_x. The `ellipsoid` module uses
this exact formula, not a small-angle approximation, and propagates the uncertainty of d
and D to first order:

  ∂t_x/∂d = ((d − D cos θ)/d₁ + 1)/c,  ∂t_x/∂D = ((D − d cos θ)/d₁ − 1)/c

For a nearby star (d ≪ D), ∂t_x/∂D is of order (d/D)², so the SN 1987A distance
uncertainty barely matters and the crossing date uncertainty comes from the star's
distance (Nilipour et al. 2023, section 3). This is why SN 1987A is the pre-registered
event; for Galactic supernovae, D is uncertain by 6 to 16 % (Nilipour et al. 2023,
Table 1) and dominates.

## Events

| Event | Distance | Status |
|---|---|---|
| SN 1987A | 51.4 ± 1.2 kpc (Panagia 1999, IAU Symp. 190, 549) | pre-registered |
| SN 1054, SN 1572, SN 1604 | Nilipour et al. 2023, Table 1 | exploratory |
| Seto scheme (SN 1054, 1572, 1604) | Seto 2021, ApJ 917, 96 | exploratory |

Nilipour et al. (2023, Table 1) list 51.5 kpc for SN 1987A while citing Panagia (1999);
Davenport et al. (2022) and Cabrales et al. (2024) use 51.4 ± 1.2 kpc from the same
source, and so does the code of Nilipour et al. (Zenodo release v1), so 51.5 is a typo
of their table. This plan uses 51.4 ± 1.2 kpc.

Exploratory results are published as such: no claim rests on them, and they are not
counted in the pre-registered statistics.

## Target selection

- **Distance**: 1/parallax, only for stars with a parallax above 10 times its
  uncertainty. Below a fractional error of about 20 %, inverting the parallax is not
  trivial (Bailer-Jones 2015, PASP 127, 994); 10 % keeps the bias small without a prior.
- **Window**: the crossing date ± 2σ lies entirely inside the DR4 window. With the
  parallax rule alone, σ can reach 10 % of t_x, about 3 years for SN 1987A targets, so
  this second rule is the one that limits the sample.
- **Query**: an ADQL query restricted to the region where t_x falls in the window, run on
  the Gaia archive and cached ([ADR 0002](../decisions/0002-gaia-archive-access-and-cache.md));
  never a bulk download.

## Signature and controls

The `change_point` module compares the light curve before and after the crossing date:
mean flux, robust scatter, dip fraction, mean colour and periodogram peak power, the last
as in Nilipour et al. (2023, section 6). Levels use means: a split away from a step mixes
the two levels, so the change peaks at the true date, whereas the median of a mostly
stepped half jumps to the full step. As the crossing date is uncertain, a window's
statistic is the largest change over every split within ± 2σ; placebo windows of the same
width get the same treatment and share no split with the crossing window. Statistics,
thresholds and the ranking rule are frozen in the strand's pre-registration, not here.

- **Placebo dates**: the same statistic at dates of the same star outside the crossing
  window; the target's value is ranked among them.
- **Matched stars**: stars matched in magnitude, colour, distance and sky position whose
  crossing date lies outside the DR4 window, split at the target's crossing date. This
  removes Gaia calibration changes and scanning-law effects tied to a calendar date.
- **Injection and recovery**: steps and top-hat pulses injected into real light curves
  at the crossing date (a scaled SN 1987A light-curve shape is left for a later version), to measure the detection
  efficiency and turn a null result into an upper limit.

## Steps

One pull request per step:

1. Documentation: this plan, the literature review, ADR 0006 and the glossary.
2. Pure `ellipsoid` module: exact crossing date and its uncertainty.
3. ADQL query and `ellipsoid-targets` command: targets whose crossing date ± 2σ lies in
   the DR4 window.
4. Pure `change_point` module: before/after statistics, placebo dates, matched stars,
   injection.
5. Replication of the 465 DR3 ellipsoid targets of Nilipour et al. 2023 (VizieR
   J/AJ/166/79), command `replicate-nilipour`: their sample, constants and rule as read
   in their code (photogeometric distances of Bailer-Jones et al. 2021, half the
   distance interval used as a time error, tolerance 0.1 year, names resolved by CDS
   Sesame), then the source ids compared with the published table.
   **Passed on 18 December 2026** (code at commit `b0630dc`): 217 of 217 SN 1987A
   targets, 119 of 119 for SN 1572 and 8 of 8 for SN 1054, all with the published ids;
   SN 1604 gives 119 targets for 121 published (−1.7 %), 116 in common, 5 published only
   and 3 found only here. The command exits with code 4 because the sets are not
   identical; the pass criteria of the pre-registration (5 % in counts, 95 % of SN 1987A
   ids) are met. The CDS VizieR server answered 404 that day, so the published table was
   read from the VizieR mirror at vizier.cfa.harvard.edu.
6. [Pre-registration](seti-ellipsoid-pre-registration.md) version 1 of this strand,
   archived before any DR4 light curve of a target is fetched. Frozen on
   18 December 2026 with release 0.12.0. Version 2, frozen the same day with release
   0.13.1 before any DR4 light curve, samples 500 random targets and shares one matched
   pool of about 2,000 stars: the 72,308 DR4 targets with up to 200 matched stars each
   were beyond what the archive can serve.
7. DR4 analysis of SN 1987A as pre-registered (version 2: no exploratory event). In order:
   the pure `ellipsoid_decision` module (flag rule, null rate, population test, injection
   efficiency and upper limits of the pre-registration); the matched-star selection and
   the analysis command; a run on matched stars only, then a release; the targets,
   analysed once with that release.

   Two implementation choices on points the pre-registration leaves open, approved by the
   author on 18 December 2026 before any DR4 light curve of a matched star or target was
   fetched: an injected light curve counts as recovered when it is flagged for at least
   one statistic; and the injected signal starts at a date drawn from a normal law of
   σ = half the window half-width (the crossing date's own σ), truncated to the crossing
   window, so the two-seed stability check tests the dependence on the unknown true date.

   Matched pool of version 2 (`seti-pool`): it is drawn for the first 500 targets of the
   pre-registered order, before any target light curve; a target later dropped by the
   quality rules is replaced by the next one, whose 4 matched stars are drawn then, with
   the same generator. The candidates of a target are the first 200 matching stars in the
   archive's `random_index` order, then shuffled by the generator; at most 12 are fetched
   per target, so a target whose candidates mostly fail the quality rules gets fewer pool
   stars, which is reported. Pseudo-targets without any placebo window cannot be flagged
   and are left out of the null-rate criterion.

## Pitfalls

- Gaia samples irregularly along its scanning law: a crossing date near a gap or near a
  window edge leaves too few epochs on one side (Nilipour et al. 2023, section 6). The
  pre-registration sets a minimum number of epochs per side.
- Many targets and several statistics: the significance of any target is corrected for
  the number of targets and statistics searched.
- Gaia calibration changes over the mission could mimic a step at a date; matched stars
  split at the same date control for them.
- A crossing date assumes an immediate reply. A delayed reply puts the star inside the
  ellipsoid, outside our window (Nilipour et al. 2023, section 3); a null result says
  nothing about delayed senders.
- DR4 is about 400 TB: query subsets and cache them.

## Expected outcome

Either targets worth follow-up with another instrument, or an upper limit on the fraction
of stars that send a detectable optical signal synchronised with SN 1987A. Nilipour et
al. (2023) placed 0.47 % on 779 DR3 systems with a one-sided 95 % Poisson interval
(Gehrels 1986, ApJ 303, 336) and a 50 % detection probability; DR4 replaces the assumed
probability with a measured injection efficiency.
