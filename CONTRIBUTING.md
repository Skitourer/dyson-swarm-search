# Contributing

Thanks for your interest. Full guide: [docs/contributing.md](docs/contributing.md).

In short:

1. Install [uv](https://docs.astral.sh/uv/), then `uv sync --all-groups` and
   `uv run pre-commit install`.
2. Work on a branch named `<type>/<short-description>`.
3. Run `uv run poe check` before opening a pull request.
4. Use [Conventional Commits](https://www.conventionalcommits.org/) for the PR title; PRs
   are squash-merged.
