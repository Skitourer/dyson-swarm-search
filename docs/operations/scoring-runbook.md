# Scoring runbook

The candidates are scored **once**, with the frozen code, and the outcome is published
whatever it is ([pre-registration](../technical/pre-registration.md), Blinding). This page
is the procedure for that run. Follow it in order; do not skip a step.

!!! danger "Never fetch a candidate light curve before step 7"
    `fetch-light-curves`, `score`, `control` and `robustness` download the DR4 light
    curves of the candidates. Until step 7 only `identifiers`, `query`,
    `positive-controls`, `injection-recovery` and `negative-control` may run: they touch catalogue rows,
    DR3 variables and control stars, never a candidate light curve.

## 1. Prepare

```bash
git fetch --tags
git switch --detach dyson-swarm-search-v0.11.0
uv sync --all-groups
```

Release 0.8.0 adds result files and `negative-control` to the code frozen with
pre-registration version 2 (release 0.7.1). Release 0.9.0 only changes the
`mie-color-slope` command, which the scoring does not use, and release 0.9.1 retries the
connections the Gaia data server reset, which made step 4 fail repeatedly in the week of
the DR4 release. Release 0.10.0 downloads light curves one source at a time and caches
each at once, as the archive advises while its DataLink server is under heavy load (Gaia
Bulletin #12, December 2026); a rerun resumes where a failure stopped. Release 0.10.1
reads Gaia DR3 light curves in the structure DataLink now serves: on 0.10.0, step 4
skipped every positive control and all checks read N/A. On 0.10.1, two positive-control
checks failed (result file `positive-controls-20261217T063601456817Z.csv`); release 0.11.0
implements pre-registration version 3, which revises them. The candidates' statistics,
thresholds and decision rule are unchanged (see the CHANGELOG), and no candidate light
curve was fetched before the switch to 0.11.0.

In `.env` (git-ignored):

```bash
DSS_GAIA_SCHEMA=gaiadr4
DSS_GAIA_USER=...            # your Gaia archive account
DSS_GAIA_PASSWORD=...
DSS_DATA_DIR=data            # or a data disk
DSS_MAX_EPOCH_DOWNLOADS=4000 # robustness draws three control samples per candidate
```

Every command below runs as `uv run --env-file .env dyson-swarm-search …`. The
validation and scoring commands write timestamped CSV files to `data/results/`; keep the
console output too, in a run log. In Git Bash, append `| tee -a data/logs/run.log` (create `data/logs`
first); in PowerShell, `| Tee-Object -Append -FilePath data/logs/run.log`.

## 2. Identifiers

```bash
uv run --env-file .env dyson-swarm-search identifiers
```

Pass: each viable candidate (A, F, H, I, J) is `unchanged` or `renamed`. A `split`,
`merged` or `missing` candidate is reported and not scored (pre-registration, Targets);
continue with the others. A query error is a code problem: stop and fix it (step 8).

## 3. Catalogue rows

```bash
uv run --env-file .env dyson-swarm-search query
```

Pass: `Saved N rows`, N being the number of scorable candidates from step 2; the cached
file holds their AllWISE magnitudes, reached through the DR3 cross-match (ADR 0004).
Another count is a code problem: stop (step 8).

## 4. Positive controls (Gaia DR3 variables)

```bash
uv run --env-file .env dyson-swarm-search positive-controls --per-class 100
```

Pass (pre-registration version 3, four predictions): every prediction line reads `PASS` (or `N/A` when a class has no epoch
photometry), and Boyajian's star line reads `PASS` or `N/A`. A `FAIL` stops the analysis
until the method is revised in a new dated pre-registration version.

## 5. Injection and recovery (control stars only)

For each scorable candidate, e.g. A:

```bash
uv run --env-file .env dyson-swarm-search injection-recovery A
```

This downloads and caches the DR4 light curves of the candidate's 1,000 control stars,
which tests the DR4 data path on control stars only (Blinding, item 2). Pass: both
pre-registered criteria print `PASS` (seed agreement within 0.05, efficiency not falling
by more than 0.05 with the covering fraction). A `FAIL` stops the analysis.

## 6. Negative control (control stars only)

```bash
uv run --env-file .env dyson-swarm-search negative-control
```

For each scorable candidate, the fraction of its control stars found variable against
the others, without loading the candidate's light curve. Pass: `PASS` for every
candidate (rate at most α plus three binomial standard deviations). A `FAIL` means that
candidate's verdict would not be interpretable: stop and report it before scoring.

## 7. Scoring (once)

Only after steps 2 to 6 have passed, for all scorable candidates at once:

```bash
uv run --env-file .env dyson-swarm-search control
uv run --env-file .env dyson-swarm-search robustness
```

`control` prints, per candidate, the p-values, the colour-slope interval, the verdict and
the **negative control** line; `robustness` prints the verdicts at tolerance scales 0.5,
1 and 2. Both write a CSV to `data/results/` with the code version, Gaia schema and time.

- The negative-control line of `control` must repeat step 6 (same control sample at
  scale 1). A difference means the control sample changed: stop and report it.
- The run is **not** repeated to obtain another outcome. If it crashes before printing a
  verdict, rerun the same command: cached data are reused and nothing has been seen.

## 8. If something fails before step 7

- **Code problem in the DR4 data path** (steps 2, 3, 5, 6): fix it, test it on control
  stars only, release a new version and restart at step 1 with that tag. This is the
  adaptation Blinding item 2 provides; record the release in the run log.
- **Failed pass criterion** (steps 4, 5, 6): stop. Changing a statistic, threshold or
  criterion needs a new dated pre-registration version before any candidate is scored.

## 9. Archive and publish

Keep `data/results/*.csv`, `data/logs/run.log` and `data/queries/` (cached ADQL results
with their queries in the file metadata). Publish them with the results, citing the
release tag and pre-registration version 3, with the version 2 it revises
([10.5281/zenodo.24754339](https://doi.org/10.5281/zenodo.24754339)) and the failed
positive-control run of 0.10.1. A grey-dimming
verdict is announced only as a follow-up target, never as a detection
(pre-registration, Outcomes).
