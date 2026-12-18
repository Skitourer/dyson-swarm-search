# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>published targets] --> adql[adql.py<br>query builders]
    adql --> archive[archive.py<br>Gaia archive + Parquet cache]
    archive --> epoch[epoch_photometry.py<br>transits to light curve]
    epoch --> variability[variability.py<br>statistics]
    sed[sed.py<br>swarm SED model] -.-> ranking[(ranking, next step)]
    variability --> control[control_sample.py<br>matched stars, p-values]
    adql --> control
    control --> ranking
    cli[cli.py] --> archive
```

| Module | Role | Pure |
|---|---|---|
| `candidates` | Published candidates and contamination verdicts | yes |
| `sed` | Star plus swarm spectral energy distribution (Wright et al. 2014) | yes |
| `variability` | Light-curve statistics | yes |
| `epoch_photometry` | Gaia DataLink transits into simultaneous G, BP, RP | yes |
| `identifiers` | Gaia DR3 to DR4 source correspondence | yes |
| `mie` | Mie extinction of grains and their BP/RP dimming ratio | yes |
| `control_sample` | Matched control stars without infrared excess, empirical p-values | yes |
| `positive_controls` | Known variable classes and their expected ordering | yes |
| `injection` | Simulated swarm occultations and detection efficiency | yes |
| `verdict` | Pre-registered decision rule and negative control | yes |
| `adql` | Validated ADQL strings | yes |
| `ellipsoid` | SETI ellipsoid crossing dates, their uncertainty and the window rule ([plan](seti-ellipsoid-plan.md)); `adql.ellipsoid_targets_query` preselects the stars in the archive | yes |
| `change_point` | Light-curve change at a crossing date against placebo dates and matched stars; injection of steps, pulses and templates | yes |
| `replication` | Rule and constants of Nilipour et al. 2023 for the DR3 replication | yes |
| `wow_signal` | Wow! signal fields, inverse SETI ellipsoid, chance probability, reddening profiles ([plan](wow-signal-plan.md)) | yes |
| `config` | Environment variables | reads the environment |
| `archive` | Gaia TAP and DataLink through astroquery, GAVO TAP (ADR 0002 amendment), VizieR tables and CDS name resolution, Parquet cache | network, files |
| `progress` | Progress bars of long downloads and computations, with the time left | writes to stderr |
| `cli` | Command line | orchestration |

Pure modules hold the science and get most tests; `archive` is tested with fakes, never
with the network.

## Control sample

`control` compares each candidate statistic with the same statistic on matched stars
(research plan, step 2):

1. `control_pool_query` fetches up to 20,000 stars near the candidate in G, colour, number
   of G observations and ecliptic latitude. They pass the candidates' selection (≤ 300 pc,
   parallax over error > 10, RUWE ≤ 1.4) and need a W1 detection only, in `random_index`
   order.
2. `select_control_sample` keeps the stars within every tolerance, with the same crowding
   and without infrared excess, closest first, up to `--size` (1,000 by default).
3. Each statistic becomes an empirical p-value (k + 1)/(N + 1): the fraction of control
   stars at least as swarm-like (strong, dip-dominated, frequent, grey, aperiodic dimming).

| Quantity | Tolerance | Why |
|---|---|---|
| G magnitude | ± 0.5 mag | photon noise within about 26 % (Riello et al. 2021) |
| BP − RP | ± 0.2 mag | neighbouring spectral subclasses (Pecaut & Mamajek 2013) |
| Number of G observations | ± 20 % | same epoch count (Gaia scanning law, Prusti et al. 2016) |
| Ecliptic latitude | ± 5° | same time spacing of the epochs |
| Corrected BP/RP excess factor C* | ± 1 σ(G) | same crowding, hence same BP/RP contamination (Riello et al. 2021) |

**Infrared excess.** AllWISE gives a magnitude without error when a band is not detected:
it is then a 95 % upper limit. A detected W3 or W4 band must not exceed the matched stars'
median W1 − W3 or W1 − W4 by more than 3 σ, combining their robust scatter with the star's
own errors. A non-detection keeps the star: at matched magnitude it rules out an excess as
bright as a detected candidate's. Requiring W3 and W4 detections instead would keep mostly
stars with an excess. Extended sources and artefact flags on a detected band are excluded.

The tolerances are design choices frozen at pre-registration and checked with
`--tolerance-scale 0.5` and `2`. With 1,000 stars the smallest p-value is about 0.001,
enough for 5 viable candidates × 5 statistics after a Bonferroni correction. In DR3, quiet control
stars have no epoch photometry, so the command becomes useful with DR4.

## Gaia DR4

With `DSS_GAIA_SCHEMA=gaiadr4`:

- **Identifiers.** Candidates are published with DR3 source ids. `identifiers` reads
  `gaiadr4.dr3_neighbourhood` and keeps a candidate only if its DR3 source has exactly one
  probable DR4 match that matches no other DR3 source (`unchanged` or `renamed`); a
  `split`, `merged` or `missing` source is reported and not scored (pre-registration,
  Targets). Every candidate command applies this mapping.
- **AllWISE.** DR4 has no AllWISE cross-match, so a DR4 source goes through its probable
  DR3 match and the DR3 cross-match; a source with two probable DR3 matches is dropped.
  The BP/RP excess factor is recomputed from the mean fluxes ([ADR 0004](../decisions/0004-dr4-allwise-through-dr3.md)).
- **Epoch photometry.** DataLink serves the `DATAMODEL_STANDARD` structure, one row per
  transit. A transit is dropped when every AF flux was discarded (`g_n_obs` = 0) or when
  BP or RP was excluded from the mean photometry by pre-filtering (bit 6 of
  `phot_ccd_proc_flags`), the DR4 counterpart of DR3's `rejected_by_photometry`. Outlier
  rejection (bit 7) is ignored on purpose: a deep dip is such an outlier.
- **Positive controls** stay on the Gaia DR3 variables of the pre-registration.

## Positive controls

`positive-controls` scores Gaia DR3 variables of known nature (scientific validation,
step 3): random subsets (`--per-class`, 100 by default) of eclipsing binaries
(`vari_eclipsing_binary`), spotted rotators (`vari_rotation_modulation`) and young stellar
objects (`vari_classifier_result`, class `YSO`), plus Boyajian's star found by a cone
search. It checks orderings of class medians (means for `dip_fraction`) that follow from
the working hypothesis and need no threshold:

| Prediction | Statistic |
|---|---|
| Eclipses more dip-dominated than spot modulation | `dimming_asymmetry` |
| Eclipses dim more epochs than spot modulation | `dip_fraction` |
| Young stellar objects less periodic than eclipsing binaries | `periodicity_power` |
| Dust dimming of young stellar objects redder than eclipses | `dip_color_slope` |

A prediction passes when it holds in at least 95 % of 1,000 bootstrap resamples of the
classes (pre-registration), so that it does not rest on a few stars. Pre-registration
version 3 compares dip fractions by their means, because most eclipsing binaries show no
dip in sparse Gaia sampling, and withdrew the periodicity comparison with spotted
rotators, whose amplitudes and numbers of transits differ too much. Boyajian's star passes
when its dips fail the grey test of the decision rule.

## Decision rule

`control` prints, for each candidate, the p-values, the 95 % bootstrap interval of the dip
colour slope and the verdict of the pre-registration (`verdict` module):

| Verdict | Meaning |
|---|---|
| `not_tested` | fewer than 500 control stars: no p-value can reach α/5 |
| `quiet` | no statistic with p ≤ α/5 (α = 0.01) |
| `variable` | at least one statistic with p ≤ α/5 |
| `grey_dimming` | variable, dip-dominated and frequent dips (p ≤ 0.05), not more periodic than 95 % of controls, and a slope interval containing 1 and below the interstellar 1.7 |

Grey dimming is what a swarm would show, but also dust of grains larger than about a micron
(Bredall et al. 2020, MNRAS 496, 3257): it rules out small grains only. A second line gives
the negative control: the fraction of control stars found variable against the others,
which must not exceed α plus three binomial standard deviations. `negative-control`
computes the same line from the same control sample without loading the candidate's light
curve, so this pre-registered criterion can be checked before the candidates are scored.

`robustness` runs the same comparison with every tolerance halved and doubled and reports
a candidate as robust only if its verdict is identical at the three scales
(pre-registration). These commands, `positive-controls` and `injection-recovery` save
their results to timestamped CSV files in `data/results/`, with the code version, Gaia
schema and time on every row.

Light curves are requested one source at a time, without parallel requests, as the
archive advises while its DataLink server is under heavy load (Gaia Bulletin #12,
December 2026). Each light curve is cached as soon as it arrives, so a rerun after a
failure resumes where it stopped, and the command shows how many were downloaded.

Long downloads and computations show a progress bar on stderr with the estimated time
left: redrawn in place on a terminal (at most five times a second), one line every 5 %
of the work (and at least every 25 items) in a log file. Scoring counts the light curves
as they come back from the worker processes, so the bar costs no computing time;
`injection-recovery` counts the uninjected curves and every swarm of the grid.

When the archive is overloaded (HTTP 429 or a 5xx gateway error) or resets the
connection, queries and downloads are retried after 30, 60, 120, 240 and 480 s before
giving up. Other archive failures, such as an HTTP 500 or the HTML page the data server
sends during maintenance, are not retried. Every archive failure ends the command with
exit code 3 and a one-line message, without a traceback; nothing is cached, so the command
can be rerun later.

## Injection and recovery

`injection-recovery LABEL` injects simulated swarms into the control stars of a candidate
and measures the fraction detected (research plan, step 3).

- **Swarm model.** Opaque elements, each hiding a fraction *a* of the stellar disc, cross
  the line of sight independently and stay in front for a crossing time set by the
  Keplerian speed (star radius, mass and orbit as options; 0.3 R☉, 0.3 M☉, 0.1 au by
  default). The number in front is Poisson distributed with mean γ / *a*, so the mean
  hidden fraction equals the covering fraction γ for small elements. Close epochs share
  elements, so Gaia's 106-minute pairs are correlated as they should be. Dimming is grey;
  limb darkening is neglected.
- **Detection.** The same rule as the control sample: one statistic with an empirical
  p-value at most α / 5 against the uninjected stars (α = 0.01 by default), each star
  compared with the others only.
- **Grid.** γ from 0.001 to 0.3 and *a* from 10⁻⁴ to 10. Many small elements give a steady
  dimming that variability cannot detect; rare large ones give deep dips.

Scoring costs about 0.2 s per light curve, mostly the exact Lomb-Scargle periodogram
(astropy's compiled direct sum). `--workers` (all CPUs by default) scores the curves in a
process pool; the injections are drawn beforehand, so the grid does not depend on the
number of workers. The grid is drawn twice, with `--seed` and the next seed, to check the
pre-registered criteria: the two grids differ by at most 0.05, and the efficiency never
falls by more than 0.05 when the covering fraction increases. Cells marked `*` (efficiency
≥ 0.95) are the swarms excluded if the candidate is quiet. On 20 CPUs both grids on 1,000
control stars take about twenty minutes.

## Mie colour slope

`mie-color-slope` computes the dip colour slope ΔBP/ΔRP of spherical grains of Draine
2003 astronomical silicate versus their radius ([ADR 0005](../decisions/0005-mie-colour-slope.md)).
For a dip much shallower than the star, the magnitude drop in a band is proportional to
Q_ext averaged over the band, weighted by the passband and the stellar photon rate (a
black body, 3000 and 6000 K by default). The passbands are the official Gaia DR4 ones
(Evans et al. 2026, A&A; Montegriffo et al. 2026, A&A), since passbands of different
releases cannot be compared. Not part of the pre-registered decision rule.

| Radius (µm) | 0.01 | 0.1 | 0.32 | 0.46 | 1 | ≥ 1.2 |
|---|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1.40 | 3.03 | 1.04 | 0.64 | 0.87 | 0.96–0.99 |

Grains from about 1.2 µm up are grey within 0.05. A single size also crosses 1 near
0.3 µm and dims RP more than BP around 0.4–1 µm; a size distribution would smooth these
resonances. A grey slope therefore excludes small grains and interstellar-like dust, not
every grain population.

### Size distribution

`mie-color-slope --size-distribution` replaces the single size by the power law of Mathis,
Rumpl & Nordsieck 1977, dn/da ∝ a^-3.5, smallest grains 0.005 µm (as restated by
Weingartner & Draine 2001, ApJ 548, 296, eq. 1). Results converge to 0.003 with 48 radii
per decade.

| Largest grains a_max (µm), a_min = 0.005 | 0.01 | 0.1 | 0.25 | 1 | 10 |
|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1.39 | 2.45 | 2.07 | 1.29 | 1.21 |

| Smallest grains a_min (µm), a_max = 10 | 0.01 | 0.1 | 0.2 | 0.3 | 1 |
|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1.21 | 1.17 | 1.00 | 0.90 | 0.97 |

With this law, small grains dominate the extinction: the ratio stays above 1.15 as long as
grains of 0.1 µm or less are present, whatever the largest grains. Without grains below
about 0.2 µm it lies within 0.1 of 1. A grey dip colour slope therefore rules out dust that
contains small grains, not dust made only of grains larger than a few tenths of a micron.
These are pure silicate grains; interstellar dust also contains carbonaceous grains, so the
a_max = 0.25 µm value is not expected to match the observed interstellar 1.7.
