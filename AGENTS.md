# Agent instructions

Single source of truth for every coding agent (Claude Code, Codex, Copilot…); `CLAUDE.md`
only contains `@AGENTS.md`. Copy this template into each new repository and fill in the
last two sections. Written in English to save tokens; talk to the user in French.

## 1. Language

- Code, comments, docstrings, file names, commits, PRs/MRs, issues: English.
- Docs are bilingual: English is the source, French a mirror translation updated in the
  same PR (same structure and headings).
- Chat with the user: French, concise, conclusion first, no recap of what is already
  known; explain the technical "why" only when it helps a decision.
- Each project keeps a glossary (Project specifics); use its terms everywhere, no synonyms.
- User-facing app texts are never hard-coded: they live in translation resources, using
  the stack's standard i18n mechanism (chosen with an ADR), so a new language needs no
  code change.

## 2. Code conventions

Tools enforce style; this file only holds what tools cannot check. Every repo has
`.editorconfig`, pre-commit hooks, and CI running the same checks.

| Language | Format | Analysis | Tests | Notes |
|---|---|---|---|---|
| Python | ruff format | ruff, pyright strict | pytest | type hints everywhere; uv only (no pip, no global env) |
| TypeScript / Svelte | prettier | TS `strict`, svelte-check | vitest | no ESLint unless needed |
| JavaScript (no build) | prettier | `tsc` `checkJs` + `strict`, types in JSDoc | vitest | ES modules served as is; `@types/*` for libraries |
| C / C++ | clang-format | clang-tidy; `-Wall -Wextra` as errors in CI | GoogleTest + CTest | CMake; sanitizers (address, undefined) in tests |
| Shell | shfmt | shellcheck | bats | `#!/usr/bin/env bash`, `set -euo pipefail`; beyond ~100 lines, use Python |
| PHP | PHP-CS-Fixer (PER-CS) | PHPStan | PHPUnit | `declare(strict_types=1);`, Composer |
| End-to-end | | | Playwright | |

**Unlisted language**: before writing the first file, propose the community-standard
formatter, linter, dependency manager and test framework; once approved, add a row here
(in the project and in this template).

- Readable without context: explicit names, no abbreviations except universal ones
  (`id`, `url`).
- Small single-purpose functions; ~40 lines is a cue to split, not a hard limit.
- Comments explain **why** (business rule, source, workaround), never what. Numeric rules
  cite their source.
- Docstring for modules and public functions (one sentence is enough).
- No dead or commented-out code: git remembers.
- Business logic is pure (no DB, network or files) in its own module; it gets the most
  tests.
- Configuration through environment variables (12-factor), each documented in
  `.env.example`.
- Simple first: no abstraction before two real uses. Every new dependency is justified
  (maintenance, licence, weight); prefer the standard library.
- Fail early: validate inputs at boundaries; never swallow errors (no bare `except`).

## 3. Repository

Rules apply to GitHub and GitLab ("PR" also means MR).

- GitHub Flow: `main` is always releasable and protected. Short branches named
  `<type>/<short-description>`. One PR = one topic; it references its issue
  (`Closes #12`) and states why, what was verified, and what a human must test.
- Squash merge; the PR title becomes the commit message.
- Conventional Commits: `feat`, `fix`, `docs`, `refactor`, `test`, `perf`, `ci`, `build`,
  `chore`; `!` or `BREAKING CHANGE:` for breaking changes.
- Issues: clear title and acceptance criteria. Use existing labels; never create labels
  without approval.
- Standard files: README, LICENSE, CONTRIBUTING, SECURITY, CHANGELOG (generated),
  `.gitignore`, `.editorconfig`, `.gitattributes`, `.env.example`, short issue and PR/MR
  templates.
- Licence: always ask the user, never pick a default.
- Never commit secrets, `.env` files or personal data.

| | GitHub | GitLab |
|---|---|---|
| CI | Actions | GitLab CI |
| Dependency updates | Dependabot | Renovate |
| Releases and CHANGELOG | release-please | semantic-release or release-please CLI |
| Static security analysis | CodeQL | SAST template (Semgrep) |

### Repository settings

Propose them when a repository is created, apply them once approved:

- Squash merge only, PR title as message; delete branch after merge.
- Protected `main`: required CI checks, linear history, no force push, no deletion.
- Secret scanning and push protection; dependency alerts and security updates;
  CodeQL (GitHub) or SAST (GitLab).
- Private vulnerability reporting on (SECURITY.md points to it).
- CI tokens read-only by default; CI cannot approve PRs.
- Unused features off (wiki, projects…).
- GitLab: protected branches, "Pipelines must succeed", squash required, delete source
  branch.

## 4. Confidentiality

- Before the first commit of a repo, **ask whether it is personal or professional**.
  Never infer it from the folder or the forge.
- Personal: repo-local git identity, never the global one:
  `git config user.name "Skitourer"` and
  `git config user.email "149181038+Skitourer@users.noreply.github.com"`; check with
  `git config --show-origin user.email`.
- Professional: keep the machine's professional identity.
- Personal projects: no professional login, email or machine name in commits, PRs,
  issues, code, docs, screenshots or published logs. No absolute local paths
  (`C:\Users\…`) in committed files, ever.
- Tests, examples and docs use fictitious data only.
- Secrets live only in `.env` (git-ignored) and forge secrets; never printed in logs or CI.
- Secret detection in every repo: gitleaks as a pre-commit hook and in CI (full history,
  `fetch-depth: 0`); on GitHub also secret scanning and push protection.
- A committed secret is revoked immediately; rewriting history is not enough.
- No professional code or data in personal projects, and vice versa. No project data sent
  to external services (online converters, pastebins, third-party APIs) without approval.
- Professional restrictions: none yet. List here the repos, code or data agents must not
  process.
- AI use: agent commits keep the `Co-Authored-By: Claude …` trailer; the README states
  the project is developed with Claude's help.

## 5. Security

Based on OWASP Top 10 and ASVS level 1; applies to anything reachable over a network.

- Inputs: validated at boundaries with schemas (pydantic, zod…); parameterised queries or
  ORM; never build shell commands from user data.
- Outputs: rely on framework escaping (no `{@html}` or `innerHTML` with user data); errors
  returned to clients carry no stack trace or internals.
- Accounts: argon2 or scrypt hashing; rate-limited login; cookies `HttpOnly`, `Secure`,
  `SameSite`; CSRF protection; authorisation checked server-side on every route, never
  only in the UI.
- **Two-factor authentication: whenever a project manages accounts, ask the user whether
  to support 2FA (TOTP, passkeys). The user decides.**
- Web: HTTPS only; security headers (CSP, HSTS, `X-Content-Type-Options`,
  `frame-ancestors`); restrictive CORS; request and upload size limits.
- Least privilege: containers run as non-root on minimal images; CI tokens read-only by
  default; service accounts narrowly scoped.
- Logs: no passwords, tokens or personal data.
- CI: dependency audit (pip-audit, npm audit) and static security analysis (ruff `S`
  rules, CodeQL or Semgrep).
- C / C++: sanitizers in tests; no unbounded functions (`strcpy`, `sprintf`, `gets`).
- Before releasing a network-facing feature, the agent runs a security review of the diff.

## 6. Quality and tests

- New or changed business rule → unit tests. Bug fix → first a failing test that
  reproduces it.
- API or CLI → integration tests (temporary database, no network).
- End-to-end tests (Playwright) only for apps whose UI is used by others than the
  developer: a few critical paths.
- Tests are fast (under a minute in total) and deterministic: no network, fixed dates and
  seeds, fictitious data.
- Coverage is a CI floor (**80 % by default**), not a goal.
- Before saying "done": run the same checks as CI and report real results, failures
  included; check UI changes in a real browser (screenshot); review the own diff; the PR
  lists what a human must test.
- Automated dependency updates, grouped weekly; security alerts and fixes on.

## 7. Documentation

- Updated in the same PR as the code it describes.
- Light Diátaxis: Guide (install, use) · Technical (architecture, algorithms, API, data) ·
  Operations (deploy, backup, upgrade) · Contributing · Decisions (ADR).
- The agent writes an ADR for every structural choice (major dependency, architecture,
  data format): context, decision, consequences, rejected alternatives, ~10 lines.
- Diagrams in Mermaid. API references are generated (OpenAPI, docstrings), never copied
  by hand; for a new project, ask whether to generate one from docstrings (mkdocstrings).
- MkDocs Material for all docs, on GitHub and GitLab alike (no forge wiki); strict build
  in CI, published on GitHub or GitLab Pages. Bilingual with mkdocs-static-i18n
  (`page.md` English, `page.fr.md` mirror). C / C++: Doxygen for the API reference.
- README: what and for whom, a screenshot, quick start in ≤ 5 commands, links to the
  docs, licence, "developed with the help of Claude".

## 8. Environment

- Windows 11 with Git Bash and PowerShell. Documented commands work on Windows and Linux;
  tooling in Python rather than shell beyond a few lines.
- `.gitattributes` with `* text=auto eol=lf`. Pinned tool versions (`.python-version`,
  `engines` in `package.json`, compiler in CMake).
- Task runners: poe (Python), npm scripts, CMake presets. No Makefile.
- Docker and dev containers are optional.
- At the end of each coding session, restart the app's local servers and give the URLs.
  Check that a port is free first; never kill a process the agent did not start.
- Scratch files, one-off scripts, screenshots and downloads go to the session's temporary
  directory, never into the repo.

### Ask at the start of a new project

Personal or professional · Linux environments to use (access, what is allowed) ·
professional network (proxy, corporate certificates, internal mirrors) · licence ·
generated API reference · deliverables · 2FA if there are accounts · repository settings.
Record the answers in Project specifics.

## 9. Agent autonomy

**Without asking**: read, search, run tests, linters and local servers; edit code on a
work branch and commit locally; install already-declared dependencies (`uv sync`,
`npm ci`).

**Propose, then wait for approval.** The user will not think to ask: the agent proposes
at the right time ("the branch is ready, shall I push and open the PR?"), then acts once
approved. An approval covers the proposed action only.

- Push a branch, open a PR or MR; merge it.
- Create an issue.
- Add, remove or major-upgrade a dependency.
- Make a structural choice (with an ADR).
- Change CI, workflows or quality tools.
- Delete files or data the agent did not create.
- Extend the scope: extra ideas are proposed separately, never slipped into the PR.
- Sensitive actions, proposed with their consequences and what is irreversible: release,
  tag, direct push to `main`, force push, history rewrite, deleting remote branches, repo
  settings, branch protection, secrets, production or remote servers, writing outside the
  project repo (other repos, external issues, online services).

**Way of working**

- For a decision that belongs to the user, give an argued recommendation, not a neutral
  list of options.
- When blocked (permission denied, missing tool), explain and ask; never work around it.
- End of session: what was done, what was verified, what remains to test or decide.

**Token economy, without losing quality**

- Instruction files stay short and factual; nothing a tool already enforces.
- Read targeted excerpts (search, line ranges) rather than whole files; do not re-read a
  file just edited.
- Filter long outputs (logs, CI) before reading them.
- Subagents only for truly parallel or large work.
- Do not repeat what is already established in the conversation.
- Never cut verification (tests, CI, screenshots) to save tokens.

## 10. Releases and deployment

- SemVer derived from Conventional Commits (`fix` → patch, `feat` → minor, breaking →
  major). release-please (GitHub) or semantic-release (GitLab) maintains a release PR and
  the CHANGELOG; merging it publishes the release.
- The release bot uses a dedicated identity (GitHub App, GitLab project token), never the
  user's account.
- Deliverables: an app is a Docker image on the forge registry, tagged with the version
  and `latest`, multi-arch if needed; a library goes to PyPI or npm (or an internal
  mirror); anything else is defined with the user.
- Deployment documented step by step: install, upgrade, backup, restore, rollback.
  Configuration through environment variables, one `.env` per environment, never
  versioned. Automated backups; restore tested at least once. Internet exposure only
  behind HTTPS.

## Project exceptions

- Command-line output is English only, without i18n (ADR 0003). Documentation stays
  bilingual.

## Project specifics

**Overview**: research code searching for partial Dyson swarms by combining WISE infrared
excess with dimming-only, aperiodic, achromatic variability in Gaia DR4 epoch photometry.
Scientific rationale: `docs/technical/research-plan.md`. Second strand (ADR 0006): signals
synchronised with SN 1987A on its SETI ellipsoid, same epoch photometry;
`docs/technical/seti-ellipsoid-plan.md`. Third strand, exploratory (ADR 0007): Gaia stars
and reddening of the two Wow! signal fields, inverse SETI ellipsoid;
`docs/technical/wow-signal-plan.md`.

**Start-of-project answers** (2026-12-02): personal project · licence MIT · public
repository `Skitourer/gaia-technosignatures` (renamed from `dyson-swarm-search` on 2026-12-18; package, CLI and release tags keep the old name) · deliverable: Python library and CLI, no Docker
image, no PyPI release for now · no accounts, so no 2FA · no professional network · generated
API reference (mkdocstrings): not decided yet, ask before adding · repository settings:
apply the standard list of section 3.

**Commands**: `uv sync --all-groups` · `uv run poe check` (ruff, pyright, pytest) ·
`uv run poe docs-build` · `uv run poe docs` (local docs server) ·
`uv run dyson-swarm-search --help` · `uv run poe repo-settings` (GitHub settings, needs
the user's own `gh` login; refused from cloud agent sessions).

**Layout**: `src/dyson_swarm_search/` (pure science modules `sed`, `variability`,
`epoch_photometry`, `adql`, `candidates`; I/O in `archive`, `config`, `cli`) · `tests/` ·
`scripts/` (maintenance tools) · `docs/` (MkDocs, `page.md` + `page.fr.md`) · `data/` git-ignored cache.

**Science rules**

- Every numerical threshold or physical constant cites its paper (author, year, journal).
- Tests use fictitious light curves generated with fixed seeds; never real Gaia data.
- Never download bulk Gaia DR4 epoch data (≈ 400 TB): query subsets and cache them.
- Published candidate ids and verdicts change only with a cited reference.

**Glossary** (use these terms everywhere)

| Term | Meaning |
|---|---|
| swarm | partial Dyson sphere made of many independent orbiting elements |
| covering fraction | fraction of the stellar luminosity intercepted by the swarm (γ) |
| candidate | published source with an unexplained infrared excess, labelled A to J |
| epoch photometry | per-transit Gaia fluxes in G, BP and RP |
| transit | one crossing of a source over the Gaia focal plane |
| dip | epoch fainter than the median by a threshold in robust sigmas |
| grey dimming | dimming of equal magnitude in BP and RP (colour slope ≈ 1) |
| contamination | infrared flux from a background source blended with the star |
| control sample | stars matched to a candidate in magnitude, colour, distance and position, without infrared excess |
| source event | conspicuous astronomical event used to synchronise signals (SN 1987A) |
| SETI ellipsoid | stars whose signal, sent on seeing the source event, reaches Earth now; foci at the event and at Earth |
| crossing date | Earth date when a star's synchronised signal arrives, with its uncertainty |
| ellipsoid target | star whose crossing date ± 2σ lies in the DR4 window (never called a candidate) |
| change point | difference in a light-curve statistic before and after the crossing date |
| placebo date | date outside the crossing window where the same statistic is measured as a control |
| pre-registered event | source event whose analysis is frozen before data (SN 1987A only) |
| Wow! field | one of the two boxes the Wow! signal may come from, one per Big Ear horn (Méndez et al. 2025) |
| field star | Gaia source inside a Wow! field (never called a candidate) |
| target distance | distance at which a field star's synchronised signal arrives on the Wow! date, with its uncertainty |
| chance probability | fraction of target-wide windows holding a precise field star by chance |
| exploratory event | source event analysed without pre-registration (SN 1054, 1572, 1604, Seto scheme; every event of the Wow! strand) |
