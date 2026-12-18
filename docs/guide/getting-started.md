# Getting started

## Install

Requires [uv](https://docs.astral.sh/uv/); it installs the pinned Python version itself.

```bash
git clone https://github.com/Skitourer/gaia-technosignatures.git
cd gaia-technosignatures
uv sync --all-groups
```

## Configure

Set the variables in your shell, or copy `.env.example` to `.env` and pass it to every
command: `uv run --env-file .env dyson-swarm-search …`.

| Variable | Default | Meaning |
|---|---|---|
| `DSS_DATA_DIR` | `data` | Cache folder for query results and light curves |
| `DSS_GAIA_SCHEMA` | `gaiadr3` | Gaia archive schema, `gaiadr3` or `gaiadr4`; with `gaiadr4`, candidates are mapped to their DR4 source first |
| `DSS_MAX_EPOCH_DOWNLOADS` | `2000` | Most light curves one command may download; it refuses to start beyond |
| `DSS_GAIA_USER`, `DSS_GAIA_PASSWORD` | empty | Optional [Gaia archive account](https://www.cosmos.esa.int/web/gaia-users/register); set both or neither |

Anonymous users share one job queue, which the archive closes when it is busy (HTTP 429,
as on DR4 release day); with an account, jobs run in your own queue. Keep the password
in `.env`, which git ignores.

## Run

```bash
uv run dyson-swarm-search candidates            # published candidates A to J
uv run dyson-swarm-search identifiers D I       # DR3 to DR4 source ids (gaiadr4)
uv run dyson-swarm-search query D I             # Gaia + AllWISE photometry
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I             # variability statistics
uv run dyson-swarm-search control D I           # p-values against matched stars
uv run dyson-swarm-search robustness D I        # same, tolerances halved and doubled
uv run dyson-swarm-search negative-control A    # false-positive rate of the controls only
uv run dyson-swarm-search positive-controls     # known variables, expected ordering
uv run dyson-swarm-search injection-recovery D  # detection efficiency of simulated swarms
uv run dyson-swarm-search mie-color-slope       # BP/RP dimming ratio of silicate grains
```

Without labels, `query`, `fetch-light-curves`, `score` and `control` use the candidates whose infrared
excess is not yet explained by a background source. Downloads are cached: a second run reads
the Parquet files in `DSS_DATA_DIR` instead of the archive.

!!! note "Gaia DR3"
    In DR3, epoch photometry exists only for sources classified as variable, so most
    candidates return none. That is expected: DR4 publishes it for every source.

!!! note "Gaia DR4"
    With `DSS_GAIA_SCHEMA=gaiadr4`, a candidate whose DR3 source is merged, split or
    missing in DR4 is reported and not scored; `identifiers` lists the status of each.
    `positive-controls` always uses the Gaia DR3 variables it was pre-registered with.

## SETI ellipsoid

The second strand ([plan](../technical/seti-ellipsoid-plan.md)) starts by listing the
stars whose SN 1987A crossing date ± 2σ lies inside a Gaia data collection window:

```bash
DSS_GAIA_SCHEMA=gaiadr4 uv run dyson-swarm-search ellipsoid-targets            # DR4 window
DSS_GAIA_SCHEMA=gaiadr3 uv run dyson-swarm-search ellipsoid-targets --window dr3
```

The archive query keeps parallaxes above 10σ and delays inside the window; crossing
dates and the ± 2σ rule are computed locally. The table goes to
`DSS_DATA_DIR/results/ellipsoid-targets-<window>-<time>.csv`. The query scans the whole
`gaia_source` table and may take long: a Gaia archive account (`DSS_GAIA_USER`) avoids
the anonymous queue.

To check the geometry against the 465 Gaia DR3 targets of Nilipour et al. 2023:

```bash
DSS_GAIA_SCHEMA=gaiadr3 uv run dyson-swarm-search replicate-nilipour
```

It resolves the four supernova names with CDS Sesame, downloads their published table
from VizieR (J/AJ/166/79) once, prints the count per supernova next to the published one
and the overlap of source ids, and exits with code 4 when the two sets differ.

To draw the matched pool of the SETI pre-registration (version 2) and check its null rate,
without ever fetching a target light curve (about 2,000 light curves, a day of downloads
that resume from the cache):

```bash
DSS_GAIA_SCHEMA=gaiadr4 uv run dyson-swarm-search seti-pool --null-rate
```

It exits with code 4 when the null-rate criterion fails.

## Wow! signal fields

Exploratory strand (ADR 0007): Gaia DR3 stars of the two fields of the 1977 Wow! signal,
their reddening profile and their SETI ellipsoid target distances for historical
supernovae and novae ([plan](../technical/wow-signal-plan.md)):

```bash
uv run dyson-swarm-search wow-fields
DSS_GAIA_TAP=gavo uv run dyson-swarm-search wow-fields  # when the ESA archive is down
```

XP parameters and the Bayestar map always come from the GAVO service. The table goes to
`DSS_DATA_DIR/results/wow-fields-<time>.csv`.

## Storage

Light curves are cached as compressed Parquet, a few tens of kilobytes each (estimate): the 300 positive
controls take a few megabytes, a full control-sample run (5 viable candidates × 1,000 stars) a few
hundred. Commands print the cache size and refuse to download more light curves than
`DSS_MAX_EPOCH_DOWNLOADS`. For larger runs, point `DSS_DATA_DIR` to a data disk, for
example `DSS_DATA_DIR=D:/dyson-swarm-search-data`. The cache can be deleted at any time:
everything in it can be downloaded again.
