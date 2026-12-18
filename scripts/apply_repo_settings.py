"""Apply the standard GitHub repository settings of AGENTS.md (section 3) with the gh CLI.

Run it on a machine where `gh auth login` was done with an account that administers the
repository. It is idempotent: running it again leaves the settings unchanged.

    uv run python scripts/apply_repo_settings.py --dry-run
    uv run python scripts/apply_repo_settings.py
"""

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_REPOSITORY = "Skitourer/gaia-technosignatures"
RULESET_NAME = "Protect main"
# Check names as GitHub reports them: job names of ci.yml and codeql.yml.
REQUIRED_CHECKS = ("Lint, type check and test", "Secret scan", "analyze")
# Built-in repository role id of "Admin" in GitHub rulesets.
ADMIN_ROLE_ID = 5

Json = dict[str, Any]


@dataclass(frozen=True, slots=True)
class ApiRequest:
    """One call to the GitHub REST API."""

    description: str
    method: str
    path: str
    body: Json | None = None


class GhError(RuntimeError):
    """A gh api call failed."""


GhRunner = Callable[[ApiRequest], str]


def settings_requests(repository: str) -> list[ApiRequest]:
    """Return the API calls that set merge, feature, security and Actions settings."""
    base = f"repos/{repository}"
    return [
        ApiRequest(
            "Squash merge only with the PR title, delete merged branches, unused features off, "
            "secret scanning with push protection",
            "PATCH",
            base,
            {
                "allow_squash_merge": True,
                "allow_merge_commit": False,
                "allow_rebase_merge": False,
                "squash_merge_commit_title": "PR_TITLE",
                "squash_merge_commit_message": "PR_BODY",
                "delete_branch_on_merge": True,
                "has_wiki": False,
                "has_projects": False,
                "has_discussions": False,
                "description": (
                    "Technosignature searches in Gaia DR4 epoch photometry: partial Dyson swarms"
                    " (WISE infrared excess + grey dimming), SN 1987A SETI ellipsoid crossings,"
                    " and an exploratory look at the Wow! signal fields."
                ),
                "homepage": "https://skitourer.github.io/gaia-technosignatures/",
                "security_and_analysis": {
                    "secret_scanning": {"status": "enabled"},
                    "secret_scanning_push_protection": {"status": "enabled"},
                },
            },
        ),
        ApiRequest("Dependabot alerts", "PUT", f"{base}/vulnerability-alerts"),
        ApiRequest("Dependabot security updates", "PUT", f"{base}/automated-security-fixes"),
        ApiRequest(
            "Private vulnerability reporting", "PUT", f"{base}/private-vulnerability-reporting"
        ),
        ApiRequest(
            "Workflow token read-only; Actions cannot create or approve pull requests",
            "PUT",
            f"{base}/actions/permissions/workflow",
            {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False},
        ),
        ApiRequest(
            "Topics",
            "PUT",
            f"{base}/topics",
            {"names": ["seti", "technosignatures", "dyson-sphere", "gaia", "astronomy"]},
        ),
    ]


def main_ruleset() -> Json:
    """Return the ruleset protecting the default branch."""
    return {
        "name": RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        # Admins may bypass only through a pull request, never by pushing directly, so a PR
        # whose checks cannot run (for example a GitHub outage) can still be merged.
        "bypass_actors": [
            {
                "actor_id": ADMIN_ROLE_ID,
                "actor_type": "RepositoryRole",
                "bypass_mode": "pull_request",
            }
        ],
        "rules": [
            {"type": "deletion"},
            {"type": "non_fast_forward"},
            {"type": "required_linear_history"},
            {
                "type": "pull_request",
                "parameters": {
                    "required_approving_review_count": 0,
                    "dismiss_stale_reviews_on_push": False,
                    "require_code_owner_review": False,
                    "require_last_push_approval": False,
                    "required_review_thread_resolution": False,
                    "allowed_merge_methods": ["squash"],
                },
            },
            {
                "type": "required_status_checks",
                "parameters": {
                    "strict_required_status_checks_policy": False,
                    "required_status_checks": [{"context": name} for name in REQUIRED_CHECKS],
                },
            },
        ],
    }


def run_gh(request: ApiRequest) -> str:
    """Send one request with `gh api` and return its JSON output."""
    gh = shutil.which("gh")
    if gh is None:
        raise GhError("The GitHub CLI 'gh' is not installed or not on PATH")
    command = [gh, "api", "--method", request.method, request.path]
    if request.body is not None:
        command += ["--input", "-"]
    # Arguments are built from constants and the repository name, never from a shell string.
    result = subprocess.run(  # noqa: S603
        command,
        input=json.dumps(request.body) if request.body is not None else None,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise GhError(f"{request.method} {request.path}: {result.stderr.strip()}")
    return result.stdout


def apply_settings(repository: str, run: GhRunner, dry_run: bool) -> list[str]:
    """Apply every setting and return one report line per step."""
    report: list[str] = []
    for request in settings_requests(repository):
        if not dry_run:
            run(request)
        report.append(f"{request.method:<6} {request.description}")
    report.append(_apply_pages(repository, run, dry_run))
    report.append(_apply_ruleset(repository, run, dry_run))
    return report


def _apply_pages(repository: str, run: GhRunner, dry_run: bool) -> str:
    body = {"build_type": "workflow"}
    path = f"repos/{repository}/pages"
    if dry_run:
        return "POST   GitHub Pages published by the Docs workflow"
    try:
        run(ApiRequest("Read Pages", "GET", path))
    except GhError:
        run(ApiRequest("Enable Pages", "POST", path, body))
        return "POST   GitHub Pages published by the Docs workflow"
    run(ApiRequest("Update Pages", "PUT", path, body))
    return "PUT    GitHub Pages published by the Docs workflow"


def _apply_ruleset(repository: str, run: GhRunner, dry_run: bool) -> str:
    path = f"repos/{repository}/rulesets"
    description = f"Ruleset '{RULESET_NAME}': PR + squash, checks, linear history, no force push"
    if dry_run:
        return f"POST   {description}"
    existing = json.loads(run(ApiRequest("List rulesets", "GET", path)) or "[]")
    for ruleset in existing:
        if ruleset.get("name") == RULESET_NAME:
            run(ApiRequest("Update ruleset", "PUT", f"{path}/{ruleset['id']}", main_ruleset()))
            return f"PUT    {description}"
    run(ApiRequest("Create ruleset", "POST", path, main_ruleset()))
    return f"POST   {description}"


def main(argv: Sequence[str] | None = None, run: GhRunner = run_gh) -> int:
    """Parse arguments, apply the settings and print what was done."""
    parser = argparse.ArgumentParser(description="Apply the standard GitHub repository settings.")
    parser.add_argument("--repo", default=DEFAULT_REPOSITORY, help="owner/name")
    parser.add_argument("--dry-run", action="store_true", help="print the steps only")
    arguments = parser.parse_args(argv)
    try:
        for line in apply_settings(arguments.repo, run, arguments.dry_run):
            print(line)
    except GhError as error:
        print(f"Failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
