# Getting started

## Install

Requires [uv](https://docs.astral.sh/uv/); it installs the pinned Python version itself.

```bash
git clone https://github.com/Skitourer/dyson-swarm-search.git
cd dyson-swarm-search
uv sync --all-groups
```

## Configure

Copy `.env.example` to `.env` or set the variables in your shell:

| Variable | Default | Meaning |
|---|---|---|
| `DSS_DATA_DIR` | `data` | Cache folder for query results and light curves |
| `DSS_GAIA_SCHEMA` | `gaiadr3` | Gaia archive schema; switch to `gaiadr4` once DR4 is public |

## Run

```bash
uv run dyson-swarm-search candidates            # published candidates A to J
uv run dyson-swarm-search query D I             # Gaia + AllWISE photometry
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I             # variability statistics
uv run dyson-swarm-search control D I           # percentiles against matched stars
```

Without labels, `query`, `fetch-light-curves`, `score` and `control` use the candidates whose infrared
excess is not yet explained by a background source. Downloads are cached: a second run reads
the Parquet files in `DSS_DATA_DIR` instead of the archive.

!!! note "Gaia DR3"
    In DR3, epoch photometry exists only for sources classified as variable, so most
    candidates return none. That is expected: DR4 publishes it for every source.
