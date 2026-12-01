"""Tests of scripts/apply_repo_settings.py with gh replaced by a fake."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

_SCRIPT = Path(__file__).parents[1] / "scripts" / "apply_repo_settings.py"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("apply_repo_settings", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def test_dry_run_calls_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    def forbidden(request: Any) -> str:
        raise AssertionError(f"unexpected call {request}")

    assert script.main(["--dry-run"], run=forbidden) == 0
    assert "Ruleset 'Protect main'" in capsys.readouterr().out


def test_creates_pages_and_ruleset_when_missing() -> None:
    calls: list[tuple[str, str]] = []

    def fake(request: Any) -> str:
        method, path = request.method, request.path
        calls.append((method, path))
        if (method, path) == ("GET", "repos/o/r/pages"):
            raise script.GhError("HTTP 404")
        return "[]" if method == "GET" else "{}"

    assert script.main(["--repo", "o/r"], run=fake) == 0
    assert ("POST", "repos/o/r/pages") in calls
    assert calls[-1] == ("POST", "repos/o/r/rulesets")


def test_updates_existing_ruleset_and_reports_failures(capsys: pytest.CaptureFixture[str]) -> None:
    def fake(request: Any) -> str:
        method, path = request.method, request.path
        if (method, path) == ("GET", "repos/o/r/rulesets"):
            return json.dumps([{"id": 42, "name": "Protect main"}])
        if method == "PUT" and path == "repos/o/r/rulesets/42":
            raise script.GhError("HTTP 403")
        return "{}"

    assert script.main(["--repo", "o/r"], run=fake) == 1
    assert "rulesets/42" not in capsys.readouterr().out


def test_ruleset_requires_ci_checks_and_squash() -> None:
    ruleset = script.main_ruleset()
    rules = {rule["type"]: rule for rule in ruleset["rules"]}
    checks = [
        c["context"]
        for c in rules["required_status_checks"]["parameters"]["required_status_checks"]
    ]
    assert checks == ["Lint, type check and test", "Secret scan", "analyze"]
    assert rules["pull_request"]["parameters"]["allowed_merge_methods"] == ["squash"]
    assert {"deletion", "non_fast_forward", "required_linear_history"} <= rules.keys()
