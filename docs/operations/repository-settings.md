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

## Release GitHub App

Actions cannot create pull requests, so release-please opens its release PR with a token of
the dedicated GitHub App `skitourer-publication` (conventions, section 10). A PR opened by
the App also triggers CI, unlike one opened with the workflow token. Set it up once:

1. Install the App on the repository: GitHub → Settings → Applications → the App →
   *Configure* → *Only select repositories*. It needs read and write access to contents,
   issues and pull requests.
2. In the App settings (Settings → Developer settings → GitHub Apps → the App), note the
   *App ID* on the *General* tab and generate a key under *Credentials* → *Key pairs*.
3. Store both in the repository, then delete the downloaded key file (a new key can be
   generated at any time):

    ```bash
    gh variable set RELEASE_APP_ID --body <App ID> --repo Skitourer/gaia-technosignatures
    gh secret set RELEASE_APP_PRIVATE_KEY --repo Skitourer/gaia-technosignatures < key.pem
    ```

    In PowerShell, pipe the key instead:
    `Get-Content -Raw key.pem | gh secret set RELEASE_APP_PRIVATE_KEY --repo Skitourer/gaia-technosignatures`.

## Zenodo archiving

Each GitHub release is archived on Zenodo with a DOI, which freezes the pre-registration
with the code. Metadata come from `.zenodo.json`. One-time setup, with the owner's account:

1. Sign in to [zenodo.org](https://zenodo.org) with GitHub.
2. Open *Account → GitHub*, click *Sync now* and switch `Skitourer/gaia-technosignatures` on.
3. Publish the next release: Zenodo archives it and mints a DOI within minutes. Releases
   published before the switch are not archived.
