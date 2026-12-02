# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>published targets] --> adql[adql.py<br>query builders]
    adql --> archive[archive.py<br>Gaia archive + Parquet cache]
    archive --> epoch[epoch_photometry.py<br>long format to light curve]
    epoch --> variability[variability.py<br>statistics]
    sed[sed.py<br>swarm SED model] -.-> ranking[(ranking, next step)]
    variability --> control[control_sample.py<br>matched stars, percentiles]
    adql --> control
    control --> ranking
    cli[cli.py] --> archive
```

| Module | Role | Pure |
|---|---|---|
| `candidates` | Published candidates and contamination verdicts | yes |
| `sed` | Star plus swarm spectral energy distribution (Wright et al. 2014) | yes |
| `variability` | Light-curve statistics | yes |
| `epoch_photometry` | Pivot of Gaia DataLink rows into simultaneous G, BP, RP | yes |
| `control_sample` | Matched control stars without infrared excess, percentile ranks | yes |
| `adql` | Validated ADQL strings | yes |
| `config` | Environment variables | reads the environment |
| `archive` | Gaia TAP and DataLink through astroquery, Parquet cache | network, files |
| `cli` | Command line | orchestration |

Pure modules hold the science and get most tests; `archive` is tested with fakes, never
with the network.

## Control sample

`control` ranks each candidate statistic as a percentile of the same statistic on matched
stars (research plan, step 2):

1. `control_pool_query` fetches up to 5,000 stars around the candidate, with the quality
   cuts of the candidate search (RUWE ≤ 1.4, parallax over error > 10, W3 and W4
   detected), in `random_index` order.
2. `select_control_sample` keeps the stars within every tolerance and without infrared
   excess, closest first, up to `--size` (100 by default).
3. Each statistic of the candidate becomes the percentage of control stars at or below it.

| Quantity | Tolerance | Why |
|---|---|---|
| G magnitude | ± 0.5 mag | photon noise within about 26 % (Riello et al. 2021) |
| BP − RP | ± 0.2 mag | neighbouring spectral subclasses (Pecaut & Mamajek 2013) |
| Distance | ± 20 % | similar absolute magnitude and WISE beam size in au |
| Sky position | 10° cone | similar Gaia scanning-law sampling (Prusti et al. 2016) |
| Infrared excess | W1 − W3 or W1 − W4 above the matched stars' median by 3 robust σ | excluded |

The tolerances are design choices to freeze at pre-registration (scientific validation,
step 2). In DR3, quiet control stars have no epoch photometry, so the command becomes
useful with DR4.
