# Contributing

1. Install [uv](https://docs.astral.sh/uv/), then `uv sync --all-groups` and
   `uv run pre-commit install`.
2. Create a branch named `<type>/<short-description>` (for example `feat/control-sample`).
3. Run the same checks as CI: `uv run poe check` and `uv run poe docs-build`.
4. Open a pull request whose title follows
   [Conventional Commits](https://www.conventionalcommits.org/); it is squash-merged.
5. Update the English documentation and its French mirror (`page.fr.md`) in the same PR.

Every structural choice gets a short decision record in `docs/decisions/`.
