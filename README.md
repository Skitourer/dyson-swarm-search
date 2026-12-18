# gaia-technosignatures

Two pre-registered technosignature searches in
[Gaia Data Release 4](https://www.cosmos.esa.int/web/gaia/dr4) epoch photometry, which
covers every star for the first time:

- **Partial Dyson swarms**: the waste heat a swarm re-emits in the mid-infrared (WISE)
  combined with the irregular, achromatic dimming its elements cause when they cross the
  star ([research plan](docs/technical/research-plan.md),
  [pre-registration](docs/technical/pre-registration.md) version 3; version 2 archived on
  Zenodo: [10.5281/zenodo.24754339](https://doi.org/10.5281/zenodo.24754339)).
- **SN 1987A SETI ellipsoid**: a change in the light curve of stars at the date a signal
  synchronised with SN 1987A would reach Earth from them
  ([plan](docs/technical/seti-ellipsoid-plan.md),
  [pre-registration](docs/technical/seti-ellipsoid-pre-registration.md) version 2; version 1
  archived on Zenodo: [10.5281/zenodo.25373846](https://doi.org/10.5281/zenodo.25373846)).

An exploratory third strand looks at the Gaia stars and the gas of the two fields of the
1977 Wow! signal ([plan](docs/technical/wow-signal-plan.md), not pre-registered).

For astronomers, SETI researchers and curious programmers. Research code; the DR4 analyses
are in progress. The Python package and command keep the name `dyson-swarm-search`.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24748718.svg)](https://doi.org/10.5281/zenodo.24748718)

```console
$ uv run dyson-swarm-search candidates --viable
A  J1245-2652  3496509309189181184  suggestive  Suazo et al. 2024, MNRAS 531, 695
D  J2327+0506  2660349163149053824  weak        Suazo et al. 2024, MNRAS 531, 695
...
```

## Quick start

```bash
git clone https://github.com/Skitourer/gaia-technosignatures.git
cd gaia-technosignatures
uv sync --all-groups
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I
```

Set `DSS_GAIA_SCHEMA=gaiadr4` (see `.env.example`) to query Gaia DR4.

## Documentation

English and French: **https://skitourer.github.io/gaia-technosignatures/**.

## Licence

[MIT](LICENSE). Developed with the help of Claude (Anthropic).
