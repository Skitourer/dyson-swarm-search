# SETI ellipsoid literature review

Step 1 of the [SETI ellipsoid research plan](seti-ellipsoid-plan.md): find what has been
done with synchronised-signal schemes and Gaia, and state the claim of novelty. Searches
were made on 17 December 2026 on arXiv and GitHub. Every reference below was read in its original
text (arXiv version) unless stated otherwise; the status given is the journal reference
listed there.

## Signalling schemes

| Reference | What it proposes | Status |
|---|---|---|
| Makovetskii 1977 (Soviet Ast. 21, 251) | Signals synchronised with a conspicuous event, received from stars on an ellipsoid; cited through Davenport et al. 2022, not read | published |
| Lemarchand 1994 (Ap&SS 214, 209) | Formal SETI ellipsoid with foci at the event and at Earth; cited through Davenport et al. 2022, not read | published |
| Seto 2019 (ApJL, doi:10.3847/2041-8213/ab133a; arXiv:1904.00536) | Coordinated signalling scheme based on a precisely measured event | published |
| Seto 2021 (ApJ 917, 96, as cited by Nilipour et al. 2023; arXiv:2108.01173) | Seto scheme with historical Galactic supernovae: two rings on the sky, no star distance needed, only an upper bound | published |
| Seto 2025 (arXiv:2509.20718), Seto 2026 (arXiv:2606.27664) | Hybrid and dual-burst variants anchored on the Galactic centre or on extragalactic bursts | preprints |

## Searches with survey data

| Reference | What it does | Status |
|---|---|---|
| Davenport et al. 2022 (AJ 164, 117; arXiv:2206.04092) | SN 1987A ellipsoid (51.4 ± 1.2 kpc, Panagia 1999) and 278 novae on the Gaia Catalogue of Nearby Stars (100 pc); crossing dates matched with Gaia Science Alerts; no synchronised signal found | published |
| Nilipour et al. 2023 (AJ 166, 79; arXiv:2308.00066; VizieR J/AJ/166/79) | Gaia DR3 variable stars: 465 ellipsoid targets (SN 1987A 217, SN 1604 121, SN 1572 119, SN 1054 8) and 403 Seto targets; light curves split at the crossing date; eclipsing binaries only; no significant change, upper limit 0.47 % | published |
| Davenport et al. 2023 (arXiv:2306.03118) | SN 2023ixf as a new synchronising event; more than 100 stars within 100 pc near its ellipsoid; radio monitoring | preprint |
| Cabrales et al. 2024 (arXiv:2402.11037) | SN 1987A ellipsoid targets in the TESS continuous viewing zone: 32 targets with uncertainties below 0.5 ly; Monte Carlo crossing windows including the SN distance; no anomaly | AJ 167, 101 cited by the user, not checked: arXiv lists no journal reference |
| Gallay, Davenport & Croft 2025 (doi:10.3847/1538-3881/ade4bb; arXiv:2506.14744) | Ellipsoid and other spatio-temporal SETI methods on real-time ZTF alert brokers | published |
| Shaad & Khan 2026 (Zenodo, doi:10.5281/zenodo.23301789; GitHub zabdax/Research_WoW-open) | Gaia DR4 positions and radial velocities of 38,399 sources in the Wow! signal beams tested against the ellipsoids of six supernovae and eight novae; no synchronised sender; no epoch photometry. README read, not the manuscript | not peer-reviewed |
| jzsalinas/seti-ellipsoid-detector (GitHub) | Software combining ellipsoid geometry with alert streams, WISE excess and radio archives; no published result | software |

## What earlier work left open

- **Distances**: Davenport et al. 2022, Nilipour et al. 2023 and Cabrales et al. 2024
  use the Bailer-Jones et al. (2021) distances. Nilipour et al. 2023 ignore the supernova
  distance uncertainty; Cabrales et al. 2024 include it by Monte Carlo.
- **Light curves**: Gaia DR3 published epoch photometry only for about 10.5 million
  variable stars over 34 months, too sparse for a supernova-shaped signal (Nilipour et
  al. 2023, section 6). Non-variable stars were never searched in Gaia.
- **Controls**: the split light curves were compared with themselves; no placebo dates,
  matched stars or injection-recovery were reported.

## Gap and claim of novelty

No work found uses Gaia DR4 epoch photometry for ellipsoid targets; the only Gaia DR4 ellipsoid test found (Shaad & Khan 2026) uses astrometry and radial velocities for a radio signal. Claim: **the first
search of the SN 1987A SETI ellipsoid in Gaia DR4 epoch photometry for all stars with a
crossing date in the 66-month window, against placebo dates and matched stars, with an
upper limit calibrated by injection and recovery.** The search is limited to what arXiv and
GitHub returned on the date above; it is not exhaustive.

## Consequences for the project

- SN 1987A is the only pre-registered event: its distance matters only at second order
  for nearby stars, and three earlier searches used it, so results compare directly.
- The DR3 replication (plan step 5) checks the geometry against the 465 published
  targets before any new result.
- Nilipour et al. 2023 list 51.5 kpc for SN 1987A in their Table 1 while citing Panagia
  (1999), whose value is 51.4 ± 1.2 kpc in Davenport et al. 2022 and Cabrales et al.
  2024. Their code (Zenodo release v1) uses 51.4 kpc, so 51.5 is a typo; their code also
  places SN 1054 at 1.90 kpc (a Bailer-Jones et al. 2021 distance of the Crab pulsar),
  not at the 1.93 kpc of their Table 1. The replication follows the code.
