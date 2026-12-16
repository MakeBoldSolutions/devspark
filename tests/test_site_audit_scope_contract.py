# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Every scope the site-audit command advertises must be accepted by both pre-scan scripts.

The documented scope table is the source of truth; a scope that appears there but is rejected by
a script is an advertised capability that cannot run. The scans run against a small fixture
repository so scope acceptance is verified without walking the whole workspace.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from tests.bash_twin import BASH_EXE, to_bash_path

ROOT = Path(__file__).resolve().parent.parent
COMMAND_DOC = ROOT / "templates" / "commands" / "site-audit.md"
POWERSHELL = ROOT / "scripts" / "powershell" / "site-audit.ps1"
BASH = ROOT / "scripts" / "bash" / "site-audit.sh"

DOCUMENTED_SCOPES = sorted(set(re.findall(r"`--scope=([a-z]+)`", COMMAND_DOC.read_text(encoding="utf-8"))))


def _wsl_path(path: Path) -> str:
    return to_bash_path(path)


@pytest.fixture(scope="module")
def sample_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    repo = tmp_path_factory.mktemp("site-audit-repo")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    knowledge = repo / ".knowledge" / "architecture"
    knowledge.mkdir(parents=True)
    (knowledge / "app.md").write_text(
        "---\nid: app\ntype: architecture\ntitle: App\n---\n\n# App\n\nCurrent behavior.\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init"], cwd=repo, capture_output=True, text=True, timeout=60, check=True)
    return repo


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=180)


def test_documented_scopes_are_discovered() -> None:
    assert {"full", "comments", "evidence", "knowledge"}.issubset(set(DOCUMENTED_SCOPES))


def test_dependency_workflow_requires_approval_and_preserves_bounded_output() -> None:
    prompt = COMMAND_DOC.read_text(encoding="utf-8")
    dependency_section = prompt.split("### 7. Package/Dependency Health", 1)[1].split(
        "### 8. Code Quality Metrics", 1
    )[0]

    assert "run --approve-plan <plan-id>" in dependency_section
    assert "run --decline" in dependency_section
    assert "ask once whether to approve all of them" in dependency_section
    assert re.search(r"do not run `pip-audit`, `npm\s+audit`, `dotnet list package`", dependency_section)
    assert "<!-- end of dependency report section -->" in dependency_section
    assert "five-finding cap" in dependency_section


@pytest.mark.parametrize("scope", DOCUMENTED_SCOPES)
def test_powershell_accepts_every_documented_scope(scope: str, sample_repo: Path) -> None:
    if not shutil.which("pwsh"):
        pytest.skip("pwsh is not available")
    result = _run(
        ["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", scope, "-OutputFormat", "summary"],
        sample_repo,
    )
    assert result.returncode == 0, f"scope '{scope}' rejected: {result.stderr}"


@pytest.mark.parametrize("scope", DOCUMENTED_SCOPES)
def test_bash_accepts_every_documented_scope(scope: str, sample_repo: Path) -> None:
    if not BASH_EXE:
        pytest.skip("bash is not available")
    result = _run([BASH_EXE, _wsl_path(BASH), f"--scope={scope}", "--summary"], sample_repo)
    assert result.returncode == 0, f"scope '{scope}' rejected: {result.stderr}"


def test_powershell_rejects_an_unknown_scope(sample_repo: Path) -> None:
    if not shutil.which("pwsh"):
        pytest.skip("pwsh is not available")
    result = _run(["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", "not-a-scope"], sample_repo)
    assert result.returncode != 0


def test_bash_rejects_an_unknown_scope(sample_repo: Path) -> None:
    if not BASH_EXE:
        pytest.skip("bash is not available")
    result = _run([BASH_EXE, _wsl_path(BASH), "--scope=not-a-scope"], sample_repo)
    assert result.returncode != 0


def test_knowledge_scope_reports_index_currency(sample_repo: Path) -> None:
    if not shutil.which("pwsh"):
        pytest.skip("pwsh is not available")
    result = _run(["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", "knowledge"], sample_repo)
    assert result.returncode == 0, result.stderr
    knowledge = json.loads(result.stdout)["knowledge"]
    assert knowledge["present"] is True
    assert "index_present" in knowledge
    assert "index_current" in knowledge
    assert "dangling_references" in knowledge
    assert knowledge["counts"]["documents"] == 1


def test_both_twins_report_the_same_knowledge_fields(sample_repo: Path) -> None:
    if not (shutil.which("pwsh") and BASH_EXE):
        pytest.skip("both pwsh and bash are required")
    ps_result = _run(
        ["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", "knowledge"], sample_repo
    )
    bash_result = _run([BASH_EXE, _wsl_path(BASH), "--scope=knowledge"], sample_repo)
    assert ps_result.returncode == 0, ps_result.stderr
    assert bash_result.returncode == 0, bash_result.stderr
    ps_knowledge = json.loads(ps_result.stdout)["knowledge"]
    bash_knowledge = json.loads(bash_result.stdout)["knowledge"]
    assert set(ps_knowledge) == set(bash_knowledge)


@pytest.fixture(scope="module")
def dependency_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    repo = tmp_path_factory.mktemp("site-audit-deps")
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "sample"\nversion = "0.1.0"\ndependencies = ["requests==2.31.0"]\n',
        encoding="utf-8",
    )
    web = repo / "web"
    web.mkdir()
    (web / "package.json").write_text(
        json.dumps({"name": "web", "version": "1.0.0", "dependencies": {"left-pad": "^1.3.0"}}),
        encoding="utf-8",
    )
    (web / "package-lock.json").write_text(
        json.dumps({
            "name": "web",
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "web", "version": "1.0.0", "dependencies": {"left-pad": "^1.3.0"}},
                "node_modules/left-pad": {"version": "1.3.0"},
            },
        }),
        encoding="utf-8",
    )
    subprocess.run(["git", "init"], cwd=repo, capture_output=True, text=True, timeout=60, check=True)
    return repo


def test_both_twins_report_the_same_dependency_plan(dependency_repo: Path) -> None:
    if not (shutil.which("pwsh") and BASH_EXE):
        pytest.skip("both pwsh and bash are required")
    ps_result = _run(
        ["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", "packages"], dependency_repo
    )
    bash_result = _run([BASH_EXE, _wsl_path(BASH), "--scope=packages"], dependency_repo)
    assert ps_result.returncode == 0, ps_result.stderr
    assert bash_result.returncode == 0, bash_result.stderr
    ps_health = json.loads(ps_result.stdout)["dependency_health"]
    bash_health = json.loads(bash_result.stdout)["dependency_health"]
    assert ps_health["available"] is True, ps_health["reason"]
    assert bash_health["available"] is True, bash_health["reason"]
    assert ps_health["plan"] == bash_health["plan"]
    plan = ps_health["plan"]
    assert plan["mode"] == "plan"
    assert {p["ecosystem"] for p in plan["projects"]} == {"npm", "python"}
    assert plan["operations"], "external checks must be listed for approval, not run"


def test_powershell_pre_scan_runs_no_unapproved_audit_tool(dependency_repo: Path, tmp_path: Path) -> None:
    if not shutil.which("pwsh"):
        pytest.skip("pwsh is not available")
    shims = tmp_path / "shims"
    shims.mkdir()
    marker = tmp_path / "pip-audit-ran"
    (shims / "pip-audit.cmd").write_text(f'@echo off\r\necho ran> "{marker}"\r\n', encoding="utf-8")
    posix_shim = shims / "pip-audit"
    posix_shim.write_text(f'#!/bin/sh\necho ran > "{marker}"\n', encoding="utf-8")
    posix_shim.chmod(0o755)
    env = {**os.environ, "PATH": f"{shims}{os.pathsep}{os.environ.get('PATH', '')}"}
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Scope", "packages"],
        cwd=dependency_repo, capture_output=True, text=True, timeout=180, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert not marker.exists(), "the pre-scan must not run pip-audit before approval"
    assert json.loads(result.stdout)["packages"]["analysis"]["vulnerable"] == []


@pytest.fixture(scope="module")
def mixed_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A repository under a folder named `build`, with one case per pre-scan rule."""
    repo = tmp_path_factory.mktemp("site-audit-mixed") / "build" / "repo"
    files = {
        ".devspark/VERSION": "version: 1.2.3\ninstalled: 2026-01-02\nmethod: test\n",
        ".github/workflows/ci.yml": "on: push\n",
        ".knowledge/governance/constitution.md": "# C\n\n### I. Tests\n\n### II. \"Quoted\" rule\n\n**Version**: 2.1.0 | **Ratified**: 2026-01-01\n",
        "Dockerfile": "FROM scratch\n",
        "README.md": "# Read me\n",
        "node_modules/dep/index.js": "ignored\n",
        "package.json": "{}\n",
        "pnpm-lock.yaml": "\n",
        "pyproject.toml": "[project]\nname = 'x'\n",
        "run.sh": "echo\n",
        "src/big.py": "x = 1\n\n" * 300,
        "src/secret.py": 'api_key = "abcdefghij0123456789"\npassword = "hunter22"\nresult = eval(x)\n# TODO: fix the caf\u00e9\ndebug = 1\n',
        "src/vendor.min.js": "x\n",
        "tests/test_app.py": "def test(): pass\n",
    }
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    subprocess.run(["git", "init", "-q"], cwd=repo, timeout=60, check=True)
    return repo


@pytest.fixture(scope="module")
def mixed_scans(mixed_repo: Path) -> dict[str, dict]:
    if not (shutil.which("pwsh") and BASH_EXE):
        pytest.skip("both pwsh and bash are required")
    commands = {
        "pwsh": ["pwsh", "-NoProfile", "-File", str(POWERSHELL), "-Json"],
        "bash": [BASH_EXE, _wsl_path(BASH), "--json"],
    }
    scans = {}
    for shell, command in commands.items():
        result = subprocess.run(command, cwd=mixed_repo, capture_output=True, timeout=180)
        assert result.returncode == 0, result.stderr
        scans[shell] = json.loads(result.stdout.decode("utf-8", errors="replace"))
    return scans


def test_both_twins_report_the_same_facts(mixed_scans: dict[str, dict]) -> None:
    bash, pwsh = mixed_scans["bash"], mixed_scans["pwsh"]
    assert set(bash) == set(pwsh)
    for key in ("constitution", "devspark", "files", "metrics", "pre_scan_limits", "scope"):
        assert bash[key] == pwsh[key], key
    for key in ("manager", "manifest", "lockfile"):
        assert bash["packages"][key] == pwsh["packages"][key], key
    assert bash["patterns"]["security"] == pwsh["patterns"]["security"]
    assert bash["patterns"]["quality"]["todo_comments_total"] == pwsh["patterns"]["quality"]["todo_comments_total"]


def test_pre_scan_reports_the_expected_facts(mixed_scans: dict[str, dict]) -> None:
    scan = mixed_scans["bash"]
    assert scan["files"]["source"] == ["src/big.py", "src/secret.py"]
    assert scan["files"]["build"] == [".github/workflows/ci.yml", "Dockerfile"]
    assert scan["files"]["tests"] == ["tests/test_app.py"]
    assert scan["constitution"]["version"] == "2.1.0"
    assert scan["constitution"]["principles"] == ["I. Tests", 'II. "Quoted" rule']
    assert scan["packages"]["lockfile"] == "pnpm-lock.yaml"
    assert scan["metrics"]["large_files"] == [{"file": "src/big.py", "lines": 600}]
    assert [item["type"] for item in scan["patterns"]["security"]["hardcoded_secrets"]] == ["API Key", "Password"]
    assert scan["patterns"]["quality"]["todo_comments_total"] == 1, "debug is not a BUG marker"


def test_pre_scan_never_prints_a_suspected_secret(mixed_scans: dict[str, dict]) -> None:
    for shell, scan in mixed_scans.items():
        assert "hunter22" not in json.dumps(scan), shell
