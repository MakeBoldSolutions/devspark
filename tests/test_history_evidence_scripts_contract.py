# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Run the history and review evidence scripts in both shells and parse what they print.

`repo-story-context`, `commit-audit` and `evolution-context` feed prompts that parse stdout as JSON. Reading the
scripts for expected tokens did not catch crashes on larger repositories, so these tests run
them on a repository with more than 26 authors, no `origin` remote, and enough changed paths
to overflow a pipe.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from tests.bash_twin import BASH_EXE, to_bash_path

ROOT = Path(__file__).resolve().parent.parent
PWSH = shutil.which("pwsh")
TIMEOUT = 180

AUTHORS = 30
PATHS = 6000
HOTSPOT_LIMIT = 50
# U+0101 is UTF-8 C4 81; byte 81 is undefined in cp1252, the default Windows text encoding.
LATEST_SUBJECT = "feat: add māori locale"

SHELLS = [
    pytest.param("bash", marks=pytest.mark.skipif(BASH_EXE is None, reason="bash not available")),
    pytest.param("pwsh", marks=pytest.mark.skipif(PWSH is None, reason="pwsh not available")),
]


def _fast_import_stream() -> bytes:
    """One commit per author; the first adds every path. Author 0 also makes the latest commit."""
    out: list[bytes] = []

    def commit(author: int, when: int, subject: str, files: list[str]) -> None:
        message = subject.encode("utf-8")
        ident = f"Author{author:02d} <author{author:02d}@example.com> {when} +0000"
        out.append(
            f"commit refs/heads/main\nauthor {ident}\ncommitter {ident}\ndata {len(message)}\n".encode()
            + message
            + b"\n"
        )
        # The content differs per commit, so each listed path counts as changed.
        content = str(when).encode()
        out.extend(f"M 100644 inline {path}\ndata {len(content)}\n".encode() + content + b"\n" for path in files)
        out.append(b"\n")

    start = int(time.time()) - 60 * 86400
    long_dir = "src/" + "a-long-directory-name/" * 3
    commit(0, start, "chore: initial import", [f"{long_dir}file{n:05d}.txt" for n in range(PATHS)])
    for author in range(1, AUTHORS):
        commit(author, start + author * 3600, f"fix: change {author}", ["hot.txt" if author % 2 else "warm.txt"])
    commit(0, start + AUTHORS * 3600, LATEST_SUBJECT, ["README.md"])
    return b"".join(out)


@pytest.fixture(scope="module")
def history_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    repo = tmp_path_factory.mktemp("history") / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True, timeout=30)
    subprocess.run(
        ["git", "fast-import", "--quiet"], cwd=repo, input=_fast_import_stream(), check=True, timeout=60
    )
    for tag in ("v1.0.0", "v1.1.0", "v2.0.0"):
        subprocess.run(["git", "tag", tag, "main"], cwd=repo, check=True, timeout=30)
    return repo


def _run(shell: str, script: str, args: list[str], repo: Path) -> subprocess.CompletedProcess[str]:
    if shell == "bash":
        command = [BASH_EXE, to_bash_path(ROOT / "scripts" / "bash" / f"{script}.sh"), *args]
    else:
        command = [PWSH, "-NoProfile", "-File", str(ROOT / "scripts" / "powershell" / f"{script}.ps1"), *args]
    return subprocess.run(
        command,
        cwd=repo,
        env={k: v for k, v in os.environ.items() if not k.startswith("DEVSPARK_")},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT,
    )


def _json_stdout(result: subprocess.CompletedProcess[str]) -> dict:
    assert result.returncode == 0, f"exit {result.returncode}\n{result.stderr}"
    return json.loads(result.stdout)


def _story(shell: str, repo: Path, output: Path, *args: str) -> subprocess.CompletedProcess[str]:
    flag, stdout = ("--output", "--stdout") if shell == "bash" else ("-Output", "-Stdout")
    path = to_bash_path(output) if shell == "bash" else str(output)
    return _run(shell, "repo-story-context", [*args, flag, path, stdout], repo)


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_stdout_is_json_on_a_large_repo_without_a_remote(
    shell: str, history_repo: Path, tmp_path: Path
) -> None:
    output = tmp_path / "history.json"
    result = _story(shell, history_repo, output)
    history = _json_stdout(result)

    assert json.loads(output.read_text(encoding="utf-8")) == history
    assert "history.json written to" in result.stderr
    assert history["repo"]["remote_origin"] == ""
    assert history["repo"]["default_branch"] == "main"
    assert history["summary"]["total_commits"] == AUTHORS + 1
    assert history["summary"]["total_contributors"] == AUTHORS
    assert history["summary"]["total_tags"] == 3
    hotspots = history["change_patterns"]["hotspots"]
    assert len(hotspots) == HOTSPOT_LIMIT
    assert hotspots[0] == {"path": "hot.txt", "changes": AUTHORS // 2}


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_reads_git_output_as_utf8(shell: str, history_repo: Path, tmp_path: Path) -> None:
    history = _json_stdout(_story(shell, history_repo, tmp_path / "history.json"))
    assert history["timeline"]["latest_commit"]["subject"] == LATEST_SUBJECT


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_accepts_the_flags_its_prompt_documents(
    shell: str, history_repo: Path, tmp_path: Path
) -> None:
    flags = ["--scope=velocity", "--months", "6", "--compare-baseline", "2026-01"]
    history = _json_stdout(_story(shell, history_repo, tmp_path / "history.json", *flags))
    parameters = history["audit_parameters"]
    assert (parameters["scope"], parameters["months"], parameters["compare_baseline"]) == ("velocity", 6, "2026-01")


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_rejects_an_unknown_flag(shell: str, history_repo: Path, tmp_path: Path) -> None:
    result = _story(shell, history_repo, tmp_path / "history.json", "--no-such-flag=1")
    assert result.returncode != 0
    assert "no-such-flag" in result.stderr


@pytest.mark.skipif(BASH_EXE is None or PWSH is None, reason="needs both shells")
def test_repo_story_twins_report_the_same_facts(history_repo: Path, tmp_path: Path) -> None:
    bash = _json_stdout(_story("bash", history_repo, tmp_path / "bash.json"))
    pwsh = _json_stdout(_story("pwsh", history_repo, tmp_path / "pwsh.json"))
    for history in (bash, pwsh):
        del history["generated_at"]
        # Paths changed equally often may be listed in a different order.
        history["change_patterns"]["hotspots"] = history["change_patterns"]["hotspots"][:2]
    assert bash == pwsh
    assert [tag["tag"] for tag in bash["milestones"]["tags"]] == ["v1.0.0", "v1.1.0", "v2.0.0"]


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_never_prints_contributor_identities(shell: str, history_repo: Path, tmp_path: Path) -> None:
    result = _story(shell, history_repo, tmp_path / "history.json")
    assert result.returncode == 0, result.stderr
    assert "example.com" not in result.stdout and "Author0" not in result.stdout


@pytest.mark.parametrize("shell", SHELLS)
def test_repo_story_labels_more_than_26_developers(shell: str, history_repo: Path, tmp_path: Path) -> None:
    history = _json_stdout(_story(shell, history_repo, tmp_path / "history.json"))
    roles = [entry["role"] for entry in history["contributor_census"]["role_assignments"]]
    assert roles[0] == "Lead Architect"
    assert [roles[1], roles[26], roles[27], roles[-1]] == [
        "Developer A", "Developer Z", "Developer AA", "Developer AC",
    ]


@pytest.mark.parametrize("shell", SHELLS)
def test_commit_audit_labels_more_than_26_contributors(shell: str, history_repo: Path) -> None:
    result = _run(shell, "commit-audit", ["--json" if shell == "bash" else "-Json"], history_repo)
    audit = _json_stdout(result)

    roles = [entry["role"] for entry in audit["contributors"]]
    assert len(roles) == len(set(roles)) == AUTHORS
    assert [roles[0], roles[25], roles[26], roles[-1]] == [
        "Contributor A", "Contributor Z", "Contributor AA", "Contributor AD",
    ]
    assert audit["total_commits"] == AUTHORS + 1
    assert "example.com" not in result.stdout and "Author0" not in result.stdout


@pytest.mark.parametrize("shell", SHELLS)
def test_commit_audit_handles_a_single_commit(shell: str, tmp_path: Path) -> None:
    stream = b"commit refs/heads/main\ncommitter A <a@example.com> 1767225600 +0000\ndata 4\ninit\n"
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True, timeout=30)
    subprocess.run(["git", "fast-import", "--quiet"], cwd=tmp_path, input=stream, check=True, timeout=30)
    audit = _json_stdout(_run(shell, "commit-audit", [], tmp_path))
    assert audit["date_range"] == {"first": "2026-01-01", "last": "2026-01-01"}


@pytest.mark.skipif(BASH_EXE is None or PWSH is None, reason="needs both shells")
def test_commit_audit_twins_report_the_same_facts(history_repo: Path) -> None:
    bash = _json_stdout(_run("bash", "commit-audit", ["--json"], history_repo))
    pwsh = _json_stdout(_run("pwsh", "commit-audit", ["-Json"], history_repo))
    assert list(bash) == list(pwsh)
    for key in ("branch", "total_commits", "date_range", "contributors", "commits", "monthly_velocity"):
        assert bash[key] == pwsh[key], key


@pytest.fixture
def review_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    for folder in (".devspark.work/pr-review", ".devspark.work/audit", ".devspark.work/governance", ".knowledge/governance"):
        (repo / folder).mkdir(parents=True)
    (repo / ".knowledge/governance/constitution.md").write_text("# C\n\n**Version**: 1.0.0\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, timeout=30)
    return repo


LISTS = ("CONSTITUTION_PRINCIPLES", "PR_REVIEWS", "AUDIT_REPORTS", "PROPOSALS", "PATTERN_SUMMARY")


@pytest.mark.parametrize("shell", SHELLS)
def test_evolution_context_with_nothing_to_report(shell: str, review_repo: Path) -> None:
    flag = "--json" if shell == "bash" else "-Json"
    context = _json_stdout(_run(shell, "evolution-context", [flag], review_repo))
    assert {name: context[name] for name in LISTS} == {name: [] for name in LISTS}
    counts = ("PR_REVIEW_COUNT", "AUDIT_COUNT", "CRITICAL_COUNT", "HIGH_COUNT")
    assert [context[name] for name in counts] == [0, 0, 0, 0]


@pytest.mark.parametrize("shell", SHELLS)
def test_evolution_context_summarizes_one_review(shell: str, review_repo: Path) -> None:
    (review_repo / ".devspark.work/pr-review/pr-7.md").write_text(
        "| Testing | x |\n| Testing | y |\n| Security First | z |\nCRITICAL HIGH HIGH\n", encoding="utf-8"
    )
    flag = "--json" if shell == "bash" else "-Json"
    context = _json_stdout(_run(shell, "evolution-context", [flag], review_repo))
    assert context["PR_REVIEWS"] == ["pr-7"]
    assert (context["PR_REVIEW_COUNT"], context["CRITICAL_COUNT"], context["HIGH_COUNT"]) == (1, 1, 2)
    assert context["PATTERN_SUMMARY"] == [
        {"principle": "Testing", "count": 2}, {"principle": "Security First", "count": 1},
    ]


@pytest.mark.parametrize("shell", SHELLS)
def test_evolution_suggestion_text_is_not_parsed_as_arguments(shell: str, review_repo: Path) -> None:
    flag = "--json" if shell == "bash" else "-Json"
    context = _json_stdout(_run(shell, "evolution-context", [flag, "suggest", "approve", "releases"], review_repo))
    assert (context["ACTION"], context["SUGGESTION"]) == ("suggest", "approve releases")


def test_no_fallback_value_is_appended_to_a_count() -> None:
    """`grep -c` and `wc -l` print 0 themselves; `|| echo 0` then yields two values."""
    doubled = re.compile(r"(grep -c|wc -l)[^\n]*\|\| *echo")
    hits = [
        f"{path.name}:{number}"
        for path in sorted((ROOT / "scripts" / "bash").glob("*.sh"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if doubled.search(line)
    ]
    assert hits == []
