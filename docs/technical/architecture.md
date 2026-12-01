# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>published targets] --> adql[adql.py<br>query builders]
    adql --> archive[archive.py<br>Gaia archive + Parquet cache]
    archive --> epoch[epoch_photometry.py<br>long format to light curve]
    epoch --> variability[variability.py<br>statistics]
    sed[sed.py<br>swarm SED model] -.-> ranking[(ranking, next step)]
    variability --> ranking
    cli[cli.py] --> archive
```

| Module | Role | Pure |
|---|---|---|
| `candidates` | Published candidates and contamination verdicts | yes |
| `sed` | Star plus swarm spectral energy distribution (Wright et al. 2014) | yes |
| `variability` | Light-curve statistics | yes |
| `epoch_photometry` | Pivot of Gaia DataLink rows into simultaneous G, BP, RP | yes |
| `adql` | Validated ADQL strings | yes |
| `config` | Environment variables | reads the environment |
| `archive` | Gaia TAP and DataLink through astroquery, Parquet cache | network, files |
| `cli` | Command line | orchestration |

Pure modules hold the science and get most tests; `archive` is tested with fakes, never
with the network.
