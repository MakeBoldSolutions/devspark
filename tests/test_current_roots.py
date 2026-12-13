"""Exercise canonical version lookup and app-aware work paths in both shells."""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.bash_twin import BASH_EXE, to_bash_path

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "042-spec-handbook"


def invoke(shell: str, command: str) -> str:
    executable = shutil.which("pwsh") if shell == "powershell" else BASH_EXE
    if not executable:
        pytest.skip(f"{shell} is unavailable")
    args = ["-NoProfile", "-NonInteractive", "-Command"] if shell == "powershell" else ["-c"]
    result = subprocess.run(
        [executable, *args, command],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout.strip()


def ps_quote(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


@pytest.mark.parametrize("shell", ["powershell", "bash"])
@pytest.mark.parametrize("stamp", [None, "version: 9.10.1\n", "9.10.1\n"])
def test_version_comes_from_the_canonical_framework_stamp(
    tmp_path: Path, shell: str, stamp: str | None
) -> None:
    # Other repository version files must not be mistaken for the toolkit stamp.
    (tmp_path / "VERSION").write_text("42.0.0\n", encoding="utf-8")
    (tmp_path / ".knowledge").mkdir()
    (tmp_path / ".knowledge/VERSION").write_text("42.0.0\n", encoding="utf-8")
    if stamp is not None:
        (tmp_path / ".devspark").mkdir()
        (tmp_path / ".devspark/VERSION").write_text(stamp, encoding="utf-8")
    if shell == "powershell":
        common = ps_quote(ROOT / "scripts/powershell/common.ps1")
        command = f". {common}; (Get-DevSparkVersion -RepoRoot {ps_quote(tmp_path)}).VERSION"
    else:
        common = shlex.quote(to_bash_path(ROOT / "scripts/bash/common.sh"))
        command = f"source {common}; get_devspark_version {shlex.quote(to_bash_path(tmp_path))}"
    assert invoke(shell, command) == ("unknown" if stamp is None else "9.10.1")


@pytest.mark.parametrize("shell", ["powershell", "bash"])
@pytest.mark.parametrize("app_scope", [False, True])
def test_app_aware_paths_use_current_work_root_and_preserve_explicit_scope(
    tmp_path: Path, shell: str, app_scope: bool
) -> None:
    work_root = tmp_path / "apps/api/.devspark.work" if app_scope else tmp_path / ".devspark.work"
    if shell == "powershell":
        common = ps_quote(ROOT / "scripts/powershell/common.ps1")
        scope = (
            "([pscustomobject]@{Scope='app';AppId='api';DocRoot=" + ps_quote(work_root) + "})"
            if app_scope
            else "$null"
        )
        command = (
            f". {common}; "
            f"function Get-RepoRoot {{ {ps_quote(tmp_path)} }}; "
            f"function Get-CurrentBranch {{ '{BRANCH}' }}; "
            "function Test-HasGit { $false }; "
            f"Get-FeaturePathsAppAware -Scope {scope} | ConvertTo-Json -Compress"
        )
        paths = json.loads(invoke(shell, command))
        actual_root = paths["DOC_ROOT"]
    else:
        common = shlex.quote(to_bash_path(ROOT / "scripts/bash/common.sh"))
        override = shlex.quote(to_bash_path(work_root)) if app_scope else "''"
        command = (
            f"source {common}; "
            f"get_repo_root() {{ printf '%s\\n' {shlex.quote(to_bash_path(tmp_path))}; }}; "
            f"get_current_branch() {{ printf '%s\\n' '{BRANCH}'; }}; "
            "has_git() { return 1; }; "
            f"DEVSPARK_DOC_ROOT={override} get_feature_paths_app_aware"
        )
        paths = {
            key: shlex.split(value)[0]
            for line in invoke(shell, command).splitlines()
            for key, separator, value in [line.partition("=")]
            if separator and value != "''"
        }
        actual_root = paths["DEVSPARK_DOC_ROOT"]
    assert Path(actual_root) == work_root
    assert Path(paths["FEATURE_DIR"]) == work_root / "specs" / BRANCH
    assert Path(paths["FEATURE_SPEC"]) == work_root / "specs" / BRANCH / "spec.md"
