# Wow! signal fields

Exploratory strand (ADR 0007): what Gaia says about the stars and the gas in the two
fields the 1977 Wow! signal may have come from. Nothing here is pre-registered.

## Fields

The Wow! signal arrived on 16 August 1977 at 03:16:01 UTC, at 1420.726 MHz, with a
signal-to-noise ratio of 30 (Méndez et al. 2025, arXiv:2508.10657, "Arecibo Wow! II").
Big Ear had two horns, and the archive did not record which one saw it, so there are two
possible fields (Méndez et al. 2025, Table 4):

| Field | RA (J2000) | Dec (J2000) |
|---|---|---|
| east (positive horn) | 19h25m02s ± 3 s | −26°57′18″ ± 20′ |
| west (negative horn) | 19h27m55s ± 3 s | −26°57′13″ ± 20′ |

The box kept for each field is ±5′ on the sky in right ascension (3 s of time plus half
of the 8′ beam) and ±20′ in declination. The radial velocity of the signal is
V_LSR = −74 ± 2 km/s (same paper).

The paper's Table 4 gives b = −17.85° for the east horn; its own right ascension and
declination give b = −18.82°, probably a typo. The west horn agrees (l = 11.87°,
b = −19.42°, checked in the tests).

## Analyses

```mermaid
flowchart LR
    A[Two Wow! fields] --> B[Gaia DR3 stars + Bailer-Jones distances]
    A --> C[XP parameters]
    A --> D[Bayestar19 profile]
    B --> E[Inventory]
    C --> E
    D --> F[Reddening along the line of sight]
    B --> G[Inverse SETI ellipsoid]
    H[Historical supernovae and novae] --> G
```

1. **Inventory**: stars of each field with Bailer-Jones et al. 2021 geometric distances
   and, where available, the XP effective temperature and gravity (Zhang, Green & Rix
   2023). Precise distances mean parallax over error ≥ 10 and RUWE ≤ 1.4, the thresholds
   already used by the other strands. Solar-type stars are G dwarfs: 5300 to 6000 K,
   log g ≥ 4.0 (Pecaut & Mamajek 2013).
2. **Reddening**: the Bayestar19 cumulative E(B−V) profile at each field centre (Green et
   al. 2019) and its largest rise inside the reliable distance range. It tests the
   natural explanation of Méndez et al. 2024 ("Arecibo Wow! I"), a maser-like flare of a
   cold hydrogen cloud, as far as dust traces such a cloud.
3. **Inverse SETI ellipsoid**: a sender that transmits on seeing an event is heard on
   Earth a delay k = d + d₁ − D after the event (Davenport et al. 2022). With the arrival
   date and direction fixed, the distance of the sender is
   d = (k² + 2kD) / (2(k + D(1 − cos θ))), θ being the angle between the field and the
   event. `wow_signal.target_distance_ly` computes it; the tests check it against
   `ellipsoid.crossing_delay_year` and a 3D construction. The error comes from the event
   distance and date (first order). A field star matches when its 16–84 % distance
   interval meets the target ± 1σ.

Each match comes with a **chance probability**: the fraction of windows of the same
width, slid over 0.5 to 1.5 times the target distance, that hold at least one precise
field star. A match is only interesting when that probability is small.

Events (`WOW_SOURCE_EVENTS`): SN 1006, 1054, 1181, 1572, 1604, Cas A, and the novae
T CrB (1866 and 1946), GK Per, V603 Aql, RR Pic, DQ Her, CP Pup, HR Del and V1500 Cyg,
each with its cited distance and date. SN 1987A is excluded: it was seen after 1977.

## Run

```bash
uv run dyson-swarm-search wow-fields                    # ESA archive for Gaia
DSS_GAIA_TAP=gavo uv run dyson-swarm-search wow-fields  # when the ESA archive is down
```

The table goes to `DSS_DATA_DIR/results/wow-fields-<time>.csv`.

## Results (2026-12-18, Gaia DR3 through GAVO)

- **Inventory**: 7320 sources in the east field and 6376 in the west, of which 396 and
  333 have precise distances; 118 and 63 are solar-type. No Gaia source is closer than
  139 pc.
- **The star proposed by Caballero (2022, Int. J. Astrobiol.)**, 2MASS 19281982−2640123,
  lies 5.5′ east of the west field centre in right ascension, outside the revised box.
- **Nearest Sun-like star**: Gaia DR3 6765790345636231552, G = 10.85, BP − RP = 0.93,
  164 pc (absolute G ≈ 4.8, a G dwarf), 4.3′ from the west centre. XP gives no parameters
  for it, so the command does not flag it; its class comes from its colour and
  luminosity.
- **Reddening**: E(B−V) ≈ 0.10 in both fields. The largest rise is 0.033 mag between 1.0
  and 1.26 kpc in the east field, and only 0.005 mag in the west. The signal's
  V_LSR = −74 km/s cannot come from Galactic rotation at l ≈ 12°: it points to an
  intermediate-velocity cloud, often poor in dust. Dust alone can neither confirm nor
  exclude the cloud; the HI4PI spectrum at −74 km/s is the next test.
- **Ellipsoid**: novae, SN 1572 and Cas A give targets closer than 105 pc, where the
  fields hold no star. SN 1054 and SN 1181 each match one faint star of the west field
  (chance 0.17 and 0.32). SN 1006 (target 569 ± 4 pc east, 561 ± 4 pc west) matches 9 and
  8 stars, including the K giant Gaia DR3 6765766534336096128 (G = 10.9, 564 pc; 568 pc
  from its Gaia DR4 parallax without zero-point correction), but at a chance
  probability of 1.00, and that star lies 19.8′ from the field centre in declination, at
  the edge of the box. SN 1604 matches 37 and 23 stars, also at chance 1.00.

**Conclusion**: no match is significant. The targets are either empty or wider than the
spacing of field stars.

## Limits

- The sender is assumed to transmit as soon as it sees the event; any reaction time
  shortens the delay and widens the target.
- The Gaia parallax zero point (a few hundredths of a milliarcsecond) shifts distances
  near 500 pc by several parsecs, as much as the SN 1006 target width.
- The beam response is not modelled: a star at the edge of a box counts like one at the
  centre.
- Bailer-Jones distances exist for Gaia DR3 only; Gaia DR4 has about 40 % more
  parallaxes above 5σ in these fields.

## Next steps

1. Compare the HI4PI spectrum at −74 km/s with the 1.0–1.26 kpc reddening rise of the
   east field.
2. Redo the ellipsoid with Gaia DR4 parallaxes, with a zero-point correction.
3. Weight field stars by the beam response.
