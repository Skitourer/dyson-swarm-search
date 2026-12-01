# dyson-swarm-search

Search for partial Dyson swarms by combining two independent signatures: the waste heat a
swarm re-emits in the mid-infrared (WISE) and the irregular, achromatic dimming its elements
cause when they cross the star, now measurable for every star in
[Gaia Data Release 4](https://www.cosmos.esa.int/web/gaia/dr4) epoch photometry.

For astronomers, SETI researchers and curious programmers. Research code, early stage.

```console
$ uv run dyson-swarm-search candidates --viable
A  J1245-2652  3496509309189181184  suggestive  Suazo et al. 2024, MNRAS 531, 695
D  J2327+0506  2660349163149053824  weak        Suazo et al. 2024, MNRAS 531, 695
...
```

## Quick start

```bash
git clone https://github.com/Skitourer/dyson-swarm-search.git
cd dyson-swarm-search
uv sync --all-groups
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I
```

Set `DSS_GAIA_SCHEMA=gaiadr4` (see `.env.example`) once Gaia DR4 is public.

## Documentation

English and French: **https://skitourer.github.io/dyson-swarm-search/** — the
[research plan](docs/technical/research-plan.md) explains the scientific idea.

## Licence

[MIT](LICENSE). Developed with the help of Claude (Anthropic).
