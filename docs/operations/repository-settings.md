# Repository settings

`scripts/apply_repo_settings.py` applies the standard GitHub settings of the project
conventions. It is idempotent, so it can be run again after any manual change.

## Run

On a computer where the [GitHub CLI](https://cli.github.com/) is installed and logged in
with an account that administers the repository:

```bash
gh auth login
uv run poe repo-settings --dry-run   # list the steps
uv run poe repo-settings             # apply them
```

Use `--repo owner/name` for another repository. Cloud agent sessions cannot run it: their
GitHub proxy refuses settings changes.

## What it sets

| Area | Setting |
|---|---|
| Pull requests | Squash merge only, PR title as commit title; merged branches deleted |
| Features | Wiki, Projects and Discussions off |
| Security | Dependabot alerts and security updates; secret scanning with push protection; private vulnerability reporting |
| Actions | Workflow token read-only; Actions cannot create or approve pull requests |
| Pages | Published by the Docs workflow |
| Ruleset `Protect main` | Pull request required, squash only; required checks `Lint, type check and test`, `Secret scan`, `analyze`; linear history; no force push or deletion; admins may bypass only through a pull request |

!!! note "release-please"
    Because Actions cannot create pull requests, release-please stays inactive until a
    dedicated GitHub App is set up (conventions, section 10).
