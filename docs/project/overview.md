# Overview

Gaia Data Release 4 (2 December 2026) publishes, for the first time, the brightness of
every one of its stars at each of its passes over 5.5 years: about 70 measurements per
star in three bands, G, BP and RP. This project searches that epoch photometry for
technosignatures, signs of technology around other stars, in three independent strands.

Every analysis that could produce a claim is **pre-registered**: its targets, statistics,
thresholds and pass criteria are written down, tagged and archived on Zenodo before any
light curve of a target is fetched, and the result is published whatever it is.

## Partial Dyson swarms ("dyson")

A partial Dyson swarm is a large number of independent elements orbiting a star to
collect its light. It leaves two traces: its elements re-emit the absorbed light as waste
heat in the mid-infrared, seen by WISE, and, because they orbit, they cross our line of
sight irregularly and dim the star by the same amount at every wavelength.

Earlier searches used the infrared trace only and found a few candidates, most of which
later turned out to be contaminated by background galaxies. Here the remaining candidates
are tested on the second trace: dimming-only, aperiodic and grey variability, compared
with control stars matched in brightness, colour, distance and sky position.

[Research plan](../technical/research-plan.md) ·
[Pre-registration](../technical/pre-registration.md) ·
[Scoring runbook](../operations/scoring-runbook.md)

## SN 1987A SETI ellipsoid ("seti")

A civilisation that saw the supernova SN 1987A in the Large Magellanic Cloud could have
used it as a synchronisation beacon and sent a signal at once. Signals from all such
senders reach Earth at a predictable date for each star: the stars lie on an ellipsoid
with foci at the supernova and at Earth. About 72,000 Gaia stars have their crossing date
inside the DR4 window. The analysis looks for a change in their light curve at that date,
beyond what the same star does at other dates and what similar stars do at the same date.

[Plan](../technical/seti-ellipsoid-plan.md) ·
[Pre-registration](../technical/seti-ellipsoid-pre-registration.md) ·
[Literature](../technical/seti-ellipsoid-literature.md)

## Wow! signal fields ("wow")

An exploratory, not pre-registered strand: what Gaia says about the stars and the gas in
the two possible fields of the 1977 Wow! radio signal.

[Plan](../technical/wow-signal-plan.md)

## Follow the project

- [Status](status.md): where each strand stands, with dates and archived versions.
- [Light curves](light-curves.md): what Gaia DR4 epoch photometry looks like, and what
  the analyses look for.
