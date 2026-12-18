# gaia-technosignatures

Two technosignature searches in Gaia DR4 epoch photometry: partial Dyson swarms and
[SN 1987A SETI ellipsoid](docs/technical/seti-ellipsoid-plan.md) crossings. The Python
package and command keep the name `dyson-swarm-search`.

The main search looks for partial Dyson swarms by combining two independent signatures:
the waste heat a swarm re-emits in the mid-infrared (WISE) and the irregular, achromatic dimming its elements
cause when they cross the star, now measurable for every star in
[Gaia Data Release 4](https://www.cosmos.esa.int/web/gaia/dr4) epoch photometry.

For astronomers, SETI researchers and curious programmers. Research code, early stage.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24748718.svg)](https://doi.org/10.5281/zenodo.24748718)
The analysis is [pre-registered](docs/technical/pre-registration.md): version 1 is archived
with release 0.4.0 on Zenodo ([10.5281/zenodo.24748719](https://doi.org/10.5281/zenodo.24748719)).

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

Set `DSS_GAIA_SCHEMA=gaiadr4` (see `.env.example`) once Gaia DR4 is public.

## Documentation

English and French: **https://skitourer.github.io/gaia-technosignatures/** — the
[research plan](docs/technical/research-plan.md) explains the scientific idea. A second
strand searches the same photometry for signals synchronised with SN 1987A on its SETI
ellipsoid ([plan](docs/technical/seti-ellipsoid-plan.md)).

## Licence

[MIT](LICENSE). Developed with the help of Claude (Anthropic).
