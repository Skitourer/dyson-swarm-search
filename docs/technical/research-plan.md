# Research plan

## Question

Do any stars combine a mid-infrared excess consistent with waste heat (about 100 to 1000 K)
with dimming-only, aperiodic and achromatic variability in Gaia DR4 epoch photometry?

## Why this is new

- Project Hephaistos searched mean Gaia, 2MASS and WISE photometry and **rejected stars
  with optical variability** to limit contamination (Suazo et al. 2024, MNRAS 531, 695).
  An orbiting swarm should occult its star irregularly, so variability is a second
  signature that was filtered out rather than searched for.
- Gaia DR4 (2 December 2026, 66 months of data) is the first release with epoch photometry
  for every source, with simultaneous G, BP and RP fluxes at each transit.
- Several Hephaistos candidates turned out to be blended with background dust-obscured
  galaxies or AGN (Ren et al. 2025; Ren et al. 2026, arXiv:2607.03619). A background
  galaxy can add infrared flux but cannot make the Gaia star dim, so a variability test is
  independent of this contamination problem.

## Signatures

| Statistic | Swarm expectation | Natural impostors |
|---|---|---|
| Dimming asymmetry (quartile skewness) | negative: dips only | spots and pulsations ≈ 0; flares positive |
| Dip fraction | a few per cent of epochs | eclipsing binaries, dippers |
| Dip colour slope (ΔBP / ΔRP in mag) | ≈ 1: grey, opaque elements | small dust grains ≈ 1.7 |
| Periodicity power | low: many elements, many orbits | rotation, binaries, pulsations high |
| Normalised excess variance | above noise | any variable star |

No single statistic is decisive; the ranking combines them and compares each candidate with
a control sample.

## Steps

1. **Day one.** Fetch DR4 epoch photometry of candidates A to J and score them.
2. **Control sample.** For each candidate, about 1,000 stars passing the same selection,
   matched in G magnitude, colour, Gaia time sampling and crowding, without infrared
   excess; report each statistic as an empirical p-value against this sample. Without it,
   no score means anything.
3. **Injection and recovery.** Inject simulated occultations (covering fraction, element
   size distribution, orbital periods) into real Gaia light curves and measure the detection
   efficiency. This turns a null result into the first variability-based upper limits on
   swarms.
4. **Scale up.** All WISE-detected stars within 300 pc (the Hephaistos volume), then beyond.
5. **Follow-up list.** Top-ranked objects for TESS or ground-based photometry.

## Scientific validation

The method is accepted only if it passes every check below, in this order. Each check has a
written pass criterion fixed before the corresponding data are looked at.

1. **Literature check.** Confirm that no published work already combines infrared excess
   with epoch variability; start from transiting-megastructure signatures (Wright et al.
   2016, ApJ 816, 17) and Gaia searches for obscured stars (Zackrisson et al. 2018, ApJ
   862, 21). Adjust the claim of novelty to what is found.
   Done on 2 December 2026: [Literature review](literature-review.md).
2. **Pre-registration.** Freeze the statistics, thresholds, control-sample definition and
   ranking rule in a dated, tagged version of this document (archived on Zenodo) before
   scoring any DR4 candidate light curve. The control-sample tolerances are frozen with a
   sensitivity test: rerun with every tolerance halved and doubled; a candidate whose
   p-values change markedly is not robust.
   Version 1: [Pre-registration](pre-registration.md).
3. **Positive controls.** The statistics must classify objects of known nature as expected:
   eclipsing binaries (periodic), young-star "dippers" and Boyajian's star (aperiodic but
   chromatic dust dips, Boyajian et al. 2018, ApJL 853, L8), spotted rotators (symmetric).
   Pass: each class lands in its predicted region for a large majority of a published
   sample.
4. **Negative controls.** On the matched control sample, measure how often a quiet star
   reaches each threshold; this false-positive rate, corrected for the number of stars
   searched, sets the significance of any candidate.
5. **Injection and recovery.** Inject simulated swarm occultations into real light curves
   and report the detection efficiency as a function of covering fraction and element
   size. Pass: efficiency curves are smooth and stable when the seed changes.
6. **Blind analysis.** Tune everything on DR3 variable stars and injections only; run the
   frozen code once on the candidates, and report the outcome whatever it is.
7. **Independent confirmation.** Any interesting object must show the same behaviour in
   another instrument (TESS or ground-based photometry) before any claim.
8. **External review.** Share the pre-registered plan with SETI researchers working on Dyson
   sphere searches before submission, then go through journal peer review. Code, cached
   queries and tagged releases stay public for reproducibility.

## Pitfalls

- Gaia samples irregularly, following its scanning law; its 63-day spin-axis precession
  can create spurious periodicities.
- At G = 16 to 18, per-transit errors are about a per cent, so only dips of several per
  cent are detectable.
- BP and RP fluxes are collected over a larger window than G, so neighbours contaminate
  them; check the BP/RP flux excess factor (Riello et al. 2021, A&A 649, A3).
- DR4 is about 400 TB: query subsets, never download the full epoch data.

## Expected outcome

Either candidates worth follow-up, or upper limits on swarm occultations in the solar
neighbourhood. Both are publishable: a research note first, then a full paper.

For the full paper, compute with Mie theory the BP-over-RP dimming ratio as a function of
grain size, to state the smallest grain size Gaia colours can tell from opaque elements;
the pre-registered grey test only uses the two literature bounds (1 and 1.7).
