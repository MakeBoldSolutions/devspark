# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""An optional roadmap: absent means inert, present means structurally checked, repaired only inside its root."""

from __future__ import annotations

import hashlib
import json
import os
import runpy
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tests.consumer_skill_helpers import bash_path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "scripts" / "roadmap-check.py"
WORK = ".devspark.work"
ROADMAP = f"{WORK}/roadmap"
DATE = "2026-11-01"
VERSION = "1.1.0"
TIMEOUT = 120
RELEASE_SCRIPTS = (
    "scripts/release-archive.py",
    "scripts/release-context.py",
    "scripts/roadmap-check.py",
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True, timeout=TIMEOUT).stdout


def write(path: Path, content: str, newline: str = "\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline=newline)


def tree(base: Path, skip: tuple[str, ...] = (".git",)) -> dict[str, str]:
    found = {}
    for path in sorted(base.rglob("*")):
        relative = path.relative_to(base).as_posix()
        if path.is_file() and not any(relative == s or relative.startswith(f"{s}/") for s in skip):
            found[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def prospective(root: Path, identity: str, slug: str, status: str = "proposed", folder: str = "specs", body: str = "", **meta: object) -> Path:
    lines = [f"id: {identity}", f"title: {slug.replace('-', ' ').title()}", f"status: {status}"]
    lines += [f"{key}: {json.dumps(value)}" for key, value in meta.items()]
    path = root / folder / f"{identity}-{slug}.md"
    write(path, "---\n" + "\n".join(lines) + f"\n---\n\n# {identity}\n\n## Outcome\n\nA shippable outcome.\n{body}")
    return path


def new_repo(base: Path) -> Path:
    repo = base / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Test User")
    git(repo, "config", "user.email", "test@test.invalid")
    git(repo, "config", "core.autocrlf", "false")
    write(repo / "src" / "app.py", "VALUE = 1\n")
    write(repo / WORK / "devspark.json", '{"version": 1}\n')
    commit(repo, "baseline")
    return repo


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return new_repo(tmp_path)


def check(repo: Path, *args: str) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(CHECKER), *args, "--repo-root", str(repo), "--json"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert result.returncode in (0, 1, 2), result.stderr
    return result.returncode, json.loads(result.stdout)


def codes(payload: dict, severity: str | None = None) -> set[str]:
    return {f["code"] for f in payload["FINDINGS"] if severity is None or f["severity"] == severity}


# Absent roadmap ------------------------------------------------------------------------------------


def test_absent_roadmap_is_inert_and_writes_nothing(repo: Path) -> None:
    before = tree(repo)

    for command in ("check", "repair"):
        code, payload = check(repo, command)
        assert code == 0
        assert payload["PRESENT"] is False and payload["OK"] is True
        assert payload["ITEMS"] == [] and payload["FINDINGS"] == [] and payload["UNBLOCKED"] == []
        assert payload["ROOT_SOURCE"] == "default" and payload["EXTERNAL"] is False
        assert payload["VISION_FILE"] == "vision.md" and payload["VISION_PRESENT"] is False
    _, repair = check(repo, "repair", "--apply")

    assert repair["REPAIRS"] == [] and repair["APPLIED"] is False
    assert tree(repo) == before
    assert not (repo / ROADMAP).exists()


# Location ------------------------------------------------------------------------------------------


def test_default_location_reports_items_unblocked_work_and_next_id(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n- [Base](specs/complete/ps-001-base.md)\n- [Next](specs/ps-002-next.md)\n")
    prospective(root, "ps-001", "base", "complete", folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    prospective(root, "ps-003", "later", depends_on=["ps-002"])

    code, payload = check(repo, "check")

    assert code == 0 and payload["OK"] is True and payload["FINDINGS"] == []
    assert payload["PRESENT"] is True and payload["ROOT_SOURCE"] == "default"
    assert [item["id"] for item in payload["ITEMS"]] == ["ps-001", "ps-002", "ps-003"]
    assert payload["UNBLOCKED"] == ["ps-002"]
    assert payload["NEXT_ID"] == "ps-004"


@pytest.mark.parametrize("status", ["proposed", "ready"])
def test_non_spec_blockers_are_visible_and_excluded_from_unblocked(repo: Path, status: str) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "held", status, blockers=["A named consumer must approve the contract"])
    prospective(root, "ps-002", "open", status)

    code, payload = check(repo, "check")
    _, located = check(repo, "locate", "ps-001")

    assert code == 0 and payload["UNBLOCKED"] == ["ps-002"]
    assert located["ITEM"]["blockers"] == ["A named consumer must approve the contract"]


@pytest.mark.parametrize("blockers", ["not a list", [""], [1]])
def test_malformed_blockers_are_an_error(repo: Path, blockers: object) -> None:
    prospective(repo / ROADMAP, "ps-001", "held", blockers=blockers)

    code, payload = check(repo, "check")

    assert code == 1 and "malformed-metadata" in codes(payload, "error")
    assert payload["UNBLOCKED"] == []


def test_locate_returns_failure_for_an_invalid_item(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "invalid", status="unknown")

    code, payload = check(repo, "locate", "ps-001")

    assert code == 1 and payload["OK"] is False and payload["ITEM"]["id"] == "ps-001"
    assert "invalid-status" in codes(payload, "error")


def test_next_id_never_reuses_an_archived_id_recorded_in_roadmap_history(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n## Delivered\n\n- ps-007 Reports — delivered in 1.0.0\n")
    prospective(root, "ps-002", "next")

    _, payload = check(repo, "check")

    assert payload["NEXT_ID"] == "ps-008"


@pytest.mark.parametrize("relative", [True, False])
def test_configured_external_root_is_used_without_discovery(repo: Path, tmp_path: Path, relative: bool) -> None:
    planning = tmp_path / "planning" / "roadmap"
    prospective(planning, "ps-001", "external")
    configured = "../planning/roadmap" if relative else planning.as_posix()
    write(repo / WORK / "devspark.json", json.dumps({"version": 1, "roadmap": {"root": configured}}))

    code, payload = check(repo, "check")

    assert code == 0
    assert payload["ROOT_SOURCE"] == "config" and payload["EXTERNAL"] is True
    assert Path(payload["ROADMAP_ROOT"]) == planning.resolve()
    assert [item["id"] for item in payload["ITEMS"]] == ["ps-001"]


def test_explicit_root_argument_wins_over_configuration(repo: Path, tmp_path: Path) -> None:
    write(repo / WORK / "devspark.json", json.dumps({"roadmap": {"root": "planning/configured"}}))
    chosen = tmp_path / "chosen"
    prospective(chosen, "ps-001", "chosen")

    _, payload = check(repo, "check", "--root", str(chosen))

    assert payload["ROOT_SOURCE"] == "argument" and payload["EXTERNAL"] is True
    assert [item["id"] for item in payload["ITEMS"]] == ["ps-001"]


def legacy_roadmap(root: Path) -> None:
    write(
        root / ".devspark-roadmap.json",
        json.dumps({
            "overview": "00-roadmap.md",
            "legacy_ids": True,
            "supporting_files": {"specs/complete/PS-07-intake.md": "PS-07"},
        }),
    )
    write(root / "00-roadmap.md", "# Roadmap\n\nReserved legacy item PS-42.\n")
    write(root / "specs/complete/PS-07-main.md", "---\nid: ps-007\ntitle: Base\nstatus: complete\ndelivery: [main]\n---\n")
    write(root / "specs/complete/PS-07-intake.md", "# Supporting intake\n\n[Primary](PS-07-main.md)\n")
    write(root / "specs/complete/PS-24-retired.md", "---\nid: ps-024\ntitle: Retired\nstatus: dropped\n---\n")
    write(root / "specs/PS-25-next.md", "---\nid: PS-25\ntitle: Next\nstatus: proposed\ndepends_on: [PS-07]\n---\n")


def test_legacy_layout_preserves_paths_and_resolves_ids_and_supporting_records(repo: Path) -> None:
    root = repo / ROADMAP
    legacy_roadmap(root)
    before = tree(repo)

    code, payload = check(repo, "check")

    assert code == 0 and payload["FINDINGS"] == []
    assert payload["ROADMAP_FILE"] == "00-roadmap.md"
    assert [item["id"] for item in payload["ITEMS"]] == ["ps-007", "ps-024", "ps-025"]
    assert payload["UNBLOCKED"] == ["ps-025"] and payload["NEXT_ID"] == "ps-043"
    assert payload["SUPPORTING"] == [{"path": "specs/complete/PS-07-intake.md", "id": "ps-007"}]
    for reference in ("PS-07", "ps-007", "specs/complete/PS-07-main.md", "specs/complete/PS-07-intake.md"):
        located_code, located = check(repo, "locate", reference)
        assert located_code == 0 and located["ITEM"]["path"] == "specs/complete/PS-07-main.md"
        assert located["REQUESTED_SUPPORTING"] == ("specs/complete/PS-07-intake.md" if reference.endswith("intake.md") else "")
    assert check(repo, "locate", "PS-25")[1]["DEPENDENCIES"] == {"ps-007": "complete"}
    assert check(repo, "repair", "--apply")[1]["REPAIRS"] == []
    assert tree(repo) == before


def test_legacy_id_aliases_do_not_hide_a_duplicate(repo: Path) -> None:
    root = repo / ROADMAP
    legacy_roadmap(root)
    prospective(root, "ps-007", "another")

    code, payload = check(repo, "check")

    assert code == 1 and "duplicate-id" in codes(payload, "error")
    assert check(repo, "locate", "PS-07")[1]["ITEM"] is None


def test_preserved_paths_are_not_moved_when_status_changes(repo: Path) -> None:
    root = repo / ROADMAP
    legacy_roadmap(root)
    config = root / ".devspark-roadmap.json"
    layout = json.loads(config.read_text(encoding="utf-8"))
    layout["preserve_paths"] = True
    write(config, json.dumps(layout))
    prospective(root, "ps-026", "finished", "complete", delivery=["main"])
    prospective(root, "ps-027", "reopened", folder="specs/complete")
    before = tree(repo)

    code, payload = check(repo, "repair", "--apply")

    assert code == 0 and payload["PRESERVE_PATHS"] is True and payload["FINDINGS"] == [] and payload["REPAIRS"] == []
    assert tree(repo) == before


@pytest.mark.parametrize(
    "layout",
    [
        {"overview": "../roadmap.md"},
        {"vision": "../vision.md"},
        {"vision": "ROADMAP.md"},
        {"legacy_ids": "yes"},
        {"preserve_paths": "yes"},
        {"supporting_files": {"specs/../outside.md": "ps-007"}},
        {"supporting_files": {"specs/missing.md": "ps-007"}},
    ],
)
def test_invalid_roadmap_layout_is_reported_without_writes(repo: Path, layout: dict) -> None:
    root = repo / ROADMAP
    write(root / ".devspark-roadmap.json", json.dumps(layout))
    before = tree(repo)

    code, payload = check(repo, "check")

    assert code == 2 and payload["OK"] is False and payload["ERROR"]
    assert tree(repo) == before


def test_layout_config_that_is_a_directory_is_an_error(repo: Path) -> None:
    config = repo / ROADMAP / ".devspark-roadmap.json"
    config.mkdir(parents=True)

    code, payload = check(repo, "check")

    assert code == 2 and "regular file" in payload["ERROR"]


# Vision --------------------------------------------------------------------------------------------


def test_a_confirmed_vision_alone_establishes_the_planning_root(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / "vision.md", "# Vision: Tasks\n\n## Product Purpose\n\nHelp a team finish work.\n")
    before = tree(repo)

    code, payload = check(repo, "check")

    assert code == 0 and payload["OK"] is True and payload["FINDINGS"] == []
    assert payload["PRESENT"] is True and payload["VISION_PRESENT"] is True
    assert payload["ITEMS"] == [] and payload["NEXT_ID"] == "ps-001"
    assert tree(repo) == before


def test_a_configured_vision_file_is_reported_and_its_links_are_kept_current(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / ".devspark-roadmap.json", json.dumps({"overview": "00-roadmap.md", "vision": "00-vision.md"}))
    write(root / "00-roadmap.md", "# Roadmap\n\n[Vision](00-vision.md)\n")
    write(root / "00-vision.md", "# Vision\n\nFirst slice: [Export](specs/ps-001-export.md); [gone](notes.md)\n")
    prospective(root, "ps-001", "export", "complete", delivery=["main"])

    _, payload = check(repo, "check")

    assert payload["VISION_FILE"] == "00-vision.md" and payload["VISION_PRESENT"] is True
    assert {(f["code"], f["path"]) for f in payload["FINDINGS"] if f["severity"] == "error"} == {
        ("broken-link", "00-vision.md"),
        ("misplaced-item", "specs/ps-001-export.md"),
    }
    _, repaired = check(repo, "repair", "--apply")
    assert {"action": "relink", "file": "00-vision.md"} in repaired["REPAIRS"]
    assert "(specs/complete/ps-001-export.md)" in (root / "00-vision.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("root", [".", ".."])
def test_repository_root_or_above_is_refused(repo: Path, root: str) -> None:
    before = tree(repo)

    code, payload = check(repo, "repair", "--apply", "--root", root)

    assert code == 2 and payload["OK"] is False and "dedicated planning directory" in payload["ERROR"]
    assert tree(repo) == before


def test_non_string_configured_root_is_a_usage_error(repo: Path) -> None:
    write(repo / WORK / "devspark.json", json.dumps({"roadmap": {"root": 5}}))

    code, payload = check(repo, "check")

    assert code == 2 and "roadmap.root" in payload["ERROR"]


def test_unreadable_configuration_falls_back_to_the_default_root(repo: Path) -> None:
    write(repo / WORK / "devspark.json", "{ not json")

    code, payload = check(repo, "check")

    assert code == 0 and payload["ROOT_SOURCE"] == "default" and payload["PRESENT"] is False


# Structural findings --------------------------------------------------------------------------------


def test_structural_errors_are_reported(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "one", depends_on=["ps-099"])
    write(root / "specs" / "ps-001-copy.md", "---\nid: ps-001\ntitle: Copy\nstatus: proposed\n---\n")
    prospective(root, "ps-002", "two", depends_on=["ps-003"])
    prospective(root, "ps-003", "three", depends_on=["ps-002"])
    prospective(root, "ps-004", "four", depends_on=["ps-004"])
    prospective(root, "ps-005", "five", status="someday")
    write(root / "specs" / "ps-006-named.md", "---\nid: ps-060\ntitle: Wrong\nstatus: proposed\n---\n")
    write(root / "specs" / "ps-007-bad.md", "---\nid: [unclosed\n---\n")
    write(root / "specs" / "ps-008-none.md", "# no frontmatter\n")
    write(root / "specs" / "ps-009-missing.md", "---\nid: ps-009\nstatus: proposed\n---\n")
    write(root / "specs" / "item-x.md", "---\nid: item-x\ntitle: X\nstatus: proposed\n---\n")

    code, payload = check(repo, "check")

    assert code == 1 and payload["OK"] is False
    assert {
        "duplicate-id",
        "missing-dependency",
        "dependency-cycle",
        "invalid-status",
        "id-filename-mismatch",
        "malformed-metadata",
        "missing-field",
        "invalid-id",
    } <= codes(payload, "error")
    cycles = [f["message"] for f in payload["FINDINGS"] if f["code"] == "dependency-cycle"]
    assert any("ps-002 -> ps-003 -> ps-002" in m for m in cycles)
    assert any("ps-004 depends on itself" in m for m in cycles)


def test_warnings_alone_keep_the_roadmap_ok(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "dropped", "dropped", folder="specs/complete")
    prospective(root, "ps-002", "after", depends_on=["ps-001"], owner="someone")

    code, payload = check(repo, "check")

    assert code == 0 and payload["OK"] is True
    assert codes(payload) == {"unsupported-field", "depends-on-dropped"}
    assert codes(payload, "error") == set()


def test_tracking_disagreements_are_warnings_backed_by_git_evidence(repo: Path) -> None:
    head = git(repo, "rev-parse", "HEAD").strip()
    root = repo / ROADMAP
    prospective(root, "ps-001", "no-evidence", "complete", folder="specs/complete")
    prospective(root, "ps-002", "behind", "ready", delivery=["feature/behind"])
    prospective(root, "ps-003", "unknown", "complete", folder="specs/complete", delivery=["deadbeef1234567"])
    prospective(root, "ps-004", "real", "complete", folder="specs/complete", delivery=[head])

    code, payload = check(repo, "check")

    assert code == 0
    by_path = {(f["path"], f["code"]) for f in payload["FINDINGS"]}
    assert by_path == {
        ("specs/complete/ps-001-no-evidence.md", "complete-without-delivery"),
        ("specs/ps-002-behind.md", "status-behind-delivery"),
        ("specs/complete/ps-003-unknown.md", "unresolved-delivery-ref"),
    }
    assert all(f["severity"] == "warning" for f in payload["FINDINGS"])


# Repair ----------------------------------------------------------------------------------------------


def misplaced_roadmap(repo: Path) -> Path:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n- [Base](specs/ps-001-base.md)\n- [Next](specs/ps-002-next.md#outcome)\n")
    prospective(root, "ps-001", "base", "complete", delivery=["main"], body="\nFollowed by [next](ps-002-next.md).\n")
    path = prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    crlf = path.read_text(encoding="utf-8").replace("\n", "\r\n") + "Builds on [base](ps-001-base.md#outcome).\r\n"
    path.write_bytes(crlf.encode("utf-8"))
    return root


def test_repair_without_apply_plans_and_writes_nothing(repo: Path) -> None:
    misplaced_roadmap(repo)
    before = tree(repo)

    code, payload = check(repo, "repair")

    assert code == 1 and payload["APPLIED"] is False
    assert {"action": "move", "from": "specs/ps-001-base.md", "to": "specs/complete/ps-001-base.md"} in payload["REPAIRS"]
    assert {r["file"] for r in payload["REPAIRS"] if r["action"] == "relink"} == {
        "roadmap.md",
        "specs/complete/ps-001-base.md",
        "specs/ps-002-next.md",
    }
    assert tree(repo) == before


def test_repair_apply_moves_relinks_and_touches_nothing_outside_the_root(repo: Path) -> None:
    root = misplaced_roadmap(repo)
    write(repo / "src" / "app.py", "VALUE = 2  # uncommitted developer change\n")
    outside_before = tree(repo, skip=(".git", ROADMAP))
    status_before = git(repo, "status", "--porcelain", "--", "src")
    staged_before = git(repo, "diff", "--cached", "--name-only")
    original = (root / "specs" / "ps-001-base.md").read_text(encoding="utf-8")

    code, payload = check(repo, "repair", "--apply")

    assert code == 0 and payload["APPLIED"] is True and payload["OK"] is True and payload["FINDINGS"] == []
    moved = root / "specs" / "complete" / "ps-001-base.md"
    assert not (root / "specs" / "ps-001-base.md").exists()
    assert moved.read_text(encoding="utf-8") == original.replace("(ps-002-next.md)", "(../ps-002-next.md)")
    assert "(specs/complete/ps-001-base.md)" in (root / "roadmap.md").read_text(encoding="utf-8")
    assert "(specs/ps-002-next.md#outcome)" in (root / "roadmap.md").read_text(encoding="utf-8")
    raw = (root / "specs" / "ps-002-next.md").read_bytes().decode("utf-8")
    assert "(complete/ps-001-base.md#outcome)" in raw and "\r\n" in raw and "\n" not in raw.replace("\r\n", "")
    assert [item["status"] for item in payload["ITEMS"]] == ["complete", "ready"]
    assert tree(repo, skip=(".git", ROADMAP)) == outside_before
    assert git(repo, "status", "--porcelain", "--", "src") == status_before
    assert git(repo, "diff", "--cached", "--name-only") == staged_before

    code, again = check(repo, "repair", "--apply")
    assert code == 0 and again["REPAIRS"] == [] and again["APPLIED"] is False


def test_repair_refuses_to_overwrite_an_existing_destination(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "base", "complete", delivery=["main"])
    write(root / "specs" / "complete" / "ps-001-base.md", "# not a prospective spec\n")
    before = tree(repo)

    code, payload = check(repo, "repair", "--apply")

    assert code == 1 and payload["APPLIED"] is False
    assert payload["REFUSED"] and "already exists" in payload["REFUSED"][0]
    assert tree(repo) == before


def test_repair_never_changes_status_or_unrepairable_findings(repo: Path) -> None:
    root = repo / ROADMAP
    path = prospective(root, "ps-001", "base", "ready", depends_on=["ps-404"], delivery=["main"])
    before = tree(repo)

    _, payload = check(repo, "repair", "--apply")

    assert payload["REPAIRS"] == [] and payload["APPLIED"] is False
    assert {"missing-dependency", "status-behind-delivery"} <= codes(payload)
    assert tree(repo) == before and "status: ready" in path.read_text(encoding="utf-8")


# Write boundary --------------------------------------------------------------------------------------


def symlink_or_skip(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("this platform does not allow creating symbolic links")


@pytest.mark.parametrize(
    "root", [".git/roadmap", ".archive/roadmap", ".knowledge/roadmap", ".devspark/roadmap", f"{WORK}/specs/roadmap", f"{WORK}/audit/roadmap"]
)
def test_roots_inside_protected_areas_are_refused(repo: Path, root: str) -> None:
    before = tree(repo)

    code, payload = check(repo, "repair", "--apply", "--root", root)

    assert code == 2 and "never write" in payload["ERROR"]
    assert tree(repo) == before


def test_symlinked_items_are_unsafe_and_never_read_or_written(repo: Path, tmp_path: Path) -> None:
    root = repo / ROADMAP
    outside = tmp_path / "elsewhere" / "ps-009-escape.md"
    write(outside, "---\nid: ps-009\ntitle: Escape\nstatus: complete\n---\n\nOutside the root.\n")
    prospective(root, "ps-001", "base")
    symlink_or_skip(root / "specs" / "ps-009-escape.md", outside)
    before = outside.read_bytes()

    code, payload = check(repo, "repair", "--apply")

    assert code == 1 and "unsafe-path" in codes(payload, "error")
    assert [item["id"] for item in payload["ITEMS"]] == ["ps-001"]
    assert payload["REPAIRS"] == [] and payload["APPLIED"] is False
    assert outside.read_bytes() == before and (root / "specs" / "ps-009-escape.md").is_symlink()


def test_links_into_the_release_archive_are_history_not_broken_links(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n- [ps-001 Base](../../.archive/2026-01-01/roadmap/specs/complete/ps-001-base.md#outcome)\n")
    prospective(root, "ps-002", "next")

    code, payload = check(repo, "check")

    assert code == 0 and "broken-link" not in codes(payload)


@pytest.mark.parametrize("content", [None, "# unreadable status\n", "---\nstatus: complete\n---\n"])
def test_archive_links_without_live_status_never_unblock_a_dependency(repo: Path, content: str | None) -> None:
    root = repo / ROADMAP
    archived = repo / ".archive" / DATE / "roadmap/specs/complete/ps-001-base.md"
    target = Path(os.path.relpath(archived, root)).as_posix()
    write(root / "roadmap.md", f"# Roadmap\n\n- [Base]({target})\n")
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    if content is not None:
        write(archived, content)

    code, payload = check(repo, "check")

    assert code == 0 and payload["ARCHIVED"] == {"ps-001": "unknown"}
    assert payload["UNBLOCKED"] == [] and "unknown-dependency-status" in codes(payload)
    assert payload["NEXT_ID"] == "ps-003"
    assert check(repo, "locate", "ps-002")[1]["DEPENDENCIES"] == {"ps-001": "unknown"}


def test_live_delivered_status_is_used_without_opening_archived_files(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = repo / ROADMAP
    archived = repo / ".archive" / DATE / "roadmap/specs/complete/ps-001-base.md"
    target = Path(os.path.relpath(archived, root)).as_posix()
    write(archived, "---\nstatus: dropped\n---\n")
    write(root / "roadmap.md", f"# Roadmap\n\n## Delivered\n\n- [Base]({target}) — complete; archived with release {VERSION}\n")
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    engine = runpy.run_path(str(CHECKER))
    original_open = Path.open

    def no_archive_open(path: Path, *args, **kwargs):
        assert repo / ".archive" not in path.parents, f"checker opened archived content: {path}"
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", no_archive_open)
    payload = engine["Roadmap"](repo, root, "default").payload("check")

    assert payload["ARCHIVED"] == {"ps-001": "complete"} and payload["UNBLOCKED"] == ["ps-002"]
    assert payload["FINDINGS"] == []


def test_a_live_item_cannot_reuse_the_id_of_a_different_archived_item(repo: Path) -> None:
    root = repo / ROADMAP
    target = f"../../.archive/{DATE}/roadmap/specs/complete/ps-003-original.md"
    write(root / "roadmap.md", f"# Roadmap\n\n## Delivered\n\n- [Original]({target}) — complete; archived with release {VERSION}\n")
    same = prospective(root, "ps-003", "original", "complete", folder="specs/complete", delivery=["main"])

    code, payload = check(repo, "check")
    assert code == 0 and "reused-archived-id" not in codes(payload)

    same.unlink()
    prospective(root, "ps-003", "different-outcome")
    code, payload = check(repo, "check")

    assert code == 1 and codes(payload, "error") == {"reused-archived-id"}
    assert payload["UNBLOCKED"] == [] and payload["NEXT_ID"] == "ps-004"


def test_conflicting_live_archive_statuses_do_not_satisfy_dependencies(repo: Path) -> None:
    root = repo / ROADMAP
    target = f"../../.archive/{DATE}/roadmap/specs/complete/ps-001-base.md"
    write(root / "roadmap.md", "# Roadmap\n\n## Delivered\n\n" + "".join(
        f"- [Base]({target}) — {status}; archived with release {VERSION}\n" for status in ("complete", "dropped")
    ))
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])

    code, payload = check(repo, "check")

    assert code == 1 and payload["ARCHIVED"] == {"ps-001": "unknown"} and payload["UNBLOCKED"] == []
    assert "conflicting-archived-status" in codes(payload)


def test_roadmap_operations_never_touch_code_tests_knowledge_or_delivery_specs(repo: Path) -> None:
    write(repo / "tests" / "test_app.py", "def test_value():\n    assert True\n")
    write(repo / ".knowledge" / "decisions" / "adr-001.md", "# ADR 001\n")
    write(repo / WORK / "specs" / "001-feature" / "spec.md", "# Spec\n\n**Status**: Draft\n")
    commit(repo, "application baseline")
    misplaced_roadmap(repo)
    write(repo / "tests" / "test_app.py", "def test_value():\n    assert True  # uncommitted edit\n")
    outside_before = tree(repo, skip=(".git", ROADMAP))
    status_before = git(repo, "status", "--porcelain", "--", ":!" + ROADMAP)

    for args in (("check",), ("locate", "ps-002"), ("repair",), ("repair", "--apply"), ("check",)):
        check(repo, *args)

    assert tree(repo, skip=(".git", ROADMAP)) == outside_before
    assert git(repo, "status", "--porcelain", "--", ":!" + ROADMAP) == status_before
    assert git(repo, "diff", "--cached", "--name-only") == ""


# Locate ----------------------------------------------------------------------------------------------


def test_locate_reports_the_item_and_its_dependency_status(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "base", "complete", folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "middle", "active", delivery=["feature/middle"])
    prospective(root, "ps-003", "next", "ready", depends_on=["ps-001", "ps-002"])

    for reference in ("ps-003", "PS-003", f"{ROADMAP}/specs/ps-003-next.md"):
        code, payload = check(repo, "locate", reference)
        assert code == 0
        assert payload["ITEM"]["path"] == "specs/ps-003-next.md"
        assert payload["DEPENDENCIES"] == {"ps-001": "complete", "ps-002": "active"}

    code, missing = check(repo, "locate", "ps-099")
    assert code == 1 and missing["OK"] is False and missing["ITEM"] is None and "not found" in missing["ERROR"]


def test_locate_by_path_never_substitutes_another_item_with_the_same_id(repo: Path, tmp_path: Path) -> None:
    root, shared = repo / ROADMAP, tmp_path / "shared"
    local = prospective(root, "ps-003", "local-outcome")
    external = prospective(shared, "ps-003", "external-outcome")

    for reference in (str(external), external.name, f"{ROADMAP}/specs/ps-003-missing.md"):
        code, payload = check(repo, "locate", reference)
        assert code == 1 and payload["OK"] is False and payload["ITEM"] is None
        assert "not found" in payload["ERROR"] and "specs/ps-003-local-outcome.md" in payload["ERROR"]

    for reference in (str(local), local.name, "specs/ps-003-local-outcome.md"):
        code, payload = check(repo, "locate", reference)
        assert code == 0 and payload["ITEM"]["path"] == "specs/ps-003-local-outcome.md"

    code, payload = check(repo, "locate", str(external), "--root", str(shared))
    assert code == 0 and payload["ITEM"]["path"] == "specs/ps-003-external-outcome.md"


# Audit: a final merged PR closes its spec -----------------------------------------------------------


def work_record(repo: Path, branch: str, status: str, ps: str, closes: str, leftovers: list[tuple[str, str]]) -> None:
    rows = "".join(f"| {leftover} | {disposition} |\n" for leftover, disposition in leftovers)
    write(
        repo / WORK / "specs" / branch / "work.md",
        f"# Work\n\n**Status**: {status}\n**Source**: {ps} planning traceability only\n\n"
        f"## Spec disposition\n\nps: {ps}\ncloses_ps: {closes}\n\n| Leftover | Disposition |\n|---|---|\n{rows}",
    )


def audit_codes(repo: Path) -> dict[str, set[str]]:
    code, payload = check(repo, "audit")
    found: dict[str, set[str]] = {"error": set(), "warning": set()}
    for finding in payload["AUDIT"]:
        found[finding["severity"]].add(finding["code"])
    assert code == (1 if found["error"] else 0) and payload["OK"] is (not found["error"])
    return found


def test_audit_reports_a_spec_left_open_by_its_final_work_record(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "active")
    work_record(repo, "001-work-final", "Complete", "ps-001", "yes", [("none", "-")])

    assert audit_codes(repo)["error"] == {"ps-closable"}

    prospective(root, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    (root / "specs" / "ps-001-outcome.md").unlink()
    assert audit_codes(repo) == {"error": set(), "warning": set()}


def test_audit_requires_every_leftover_to_be_homed_before_a_record_completes(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "active")
    prospective(root, "ps-002", "follow-on", "proposed")
    work_record(
        repo,
        "001-work-slice",
        "Complete",
        "ps-001",
        "no",
        [("bulk export", "moved to ps-002"), ("retry tuning", "dropped: no longer needed"), ("docs", "done"), ("alerting", "later")],
    )
    assert audit_codes(repo)["error"] == {"disposition-incomplete"}

    work_record(repo, "001-work-slice", "Complete", "ps-001", "no", [("bulk export", "moved to ps-099")])
    assert audit_codes(repo)["error"] == {"leftover-target-missing"}

    work_record(repo, "001-work-slice", "In Progress", "ps-001", "no", [("alerting", "")])
    assert audit_codes(repo)["error"] == set()


def test_audit_reports_an_umbrella_whose_slices_are_all_resolved(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "slice-a", "complete", folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "slice-b", "dropped", folder="specs/complete")
    prospective(root, "ps-003", "umbrella", "active", slices=["ps-001", "ps-002"])

    assert audit_codes(repo)["error"] == {"ps-open-after-slices"}

    prospective(root, "ps-003", "umbrella", "active", slices=["ps-001", "ps-004"])
    code, payload = check(repo, "check")
    assert code == 1 and "missing-slice" in codes(payload, "error")


@pytest.mark.parametrize("status", ["Complete", "In Progress"])
@pytest.mark.parametrize(("closes", "severity"), [("yes", "error"), ("no", "warning"), ("undecided", "warning")])
def test_audit_reports_a_leftover_moved_to_the_spec_its_own_record_delivers(repo: Path, status: str, closes: str, severity: str) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "active")
    work_record(repo, "001-work-slice", status, "ps-001", closes, [("bulk import", "moved to PS-001")])

    _, payload = check(repo, "audit")
    found = [f for f in payload["AUDIT"] if f["code"] == "leftover-moved-to-itself"]
    assert [f["severity"] for f in found] == [severity]
    assert "bulk import" in found[0]["message"] and "ps-001" in found[0]["message"]


def test_audit_still_reports_a_self_move_after_the_spec_is_closed(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    work_record(repo, "001-work-final", "Complete", "ps-001", "yes", [("bulk import", "moved to ps-001")])

    assert audit_codes(repo) == {"error": {"leftover-moved-to-itself"}, "warning": set()}


def test_audit_recognizes_a_self_move_through_a_legacy_id(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / ".devspark-roadmap.json", json.dumps({"legacy_ids": True}))
    prospective(root, "ps-007", "outcome", "active")
    work_record(repo, "001-work-final", "Complete", "ps-007", "yes", [("bulk import", "moved to PS-07")])

    assert "leftover-moved-to-itself" in audit_codes(repo)["error"]


def test_audit_reports_an_active_spec_that_no_record_is_still_delivering(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "active")
    work_record(repo, "001-work-slice", "Complete", "ps-001", "no", [("none", "-")])

    def idle() -> list[dict]:
        code, payload = check(repo, "audit")
        found = [f for f in payload["AUDIT"] if f["code"] == "ps-idle"]
        assert code == 0 and payload["OK"] is True
        assert all(f["severity"] == "warning" and f["path"] == "specs/ps-001-outcome.md" for f in found)
        return found

    (finding,) = idle()
    assert "may be ready to close" in finding["message"] and "only the scanned work records" in finding["message"]

    work_record(repo, "001-work-slice", "Complete", "ps-001", "no", [("bulk import", "moved to ps-001"), ("docs", "done")])
    (finding,) = idle()
    assert "bulk import" in finding["message"] and "docs" not in finding["message"] and "ready to close" not in finding["message"]

    work_record(repo, "002-work-slice", "In Progress", "ps-001", "no", [("none", "-")])
    assert idle() == []


def test_audit_never_calls_a_closing_umbrella_or_unstarted_spec_idle(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "closing", "active")
    prospective(root, "ps-002", "umbrella", "active", slices=["ps-003"])
    prospective(root, "ps-003", "unstarted", "proposed")
    prospective(root, "ps-004", "unnamed", "active")
    work_record(repo, "001-work-slice", "Complete", "ps-001", "no", [("none", "-")])
    work_record(repo, "002-work-final", "Complete", "ps-001", "yes", [("none", "-")])
    work_record(repo, "003-work-umbrella", "Complete", "ps-002", "no", [("none", "-")])
    work_record(repo, "004-work-early", "Complete", "ps-003", "no", [("none", "-")])

    assert audit_codes(repo) == {"error": {"ps-closable"}, "warning": {"ps-active-without-work"}}


def audit_messages(repo: Path, code: str) -> list[str]:
    return [f["message"] for f in check(repo, "audit")[1]["AUDIT"] if f["code"] == code]


@pytest.mark.parametrize(
    ("disposition", "accepted"),
    [
        ("done", True),
        ("moved to ps-002", True),
        ("dropped: no longer needed", True),
        ("Later slice", True),
        ("later slice, after the API settles", True),
        ("tracked in AB#1234", True),
        ("Tracked in https://tracker.example.invalid/7", True),
        ("later", False),
        ("tracked in", False),
        ("dropped", False),
        ("", False),
    ],
)
def test_a_completed_slice_accepts_exactly_the_documented_dispositions(repo: Path, disposition: str, accepted: bool) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "active")
    prospective(root, "ps-002", "follow-on", "proposed")
    work_record(repo, "001-work-slice", "Complete", "ps-001", "no", [("bulk import", disposition)])

    assert audit_codes(repo)["error"] == (set() if accepted else {"disposition-incomplete"})
    for message in audit_messages(repo, "disposition-incomplete"):
        assert all(option in message for option in ("done", "later slice", "moved to", "tracked in", "dropped"))


@pytest.mark.parametrize("status", ["Complete", "In Progress"])
def test_a_closing_record_cannot_leave_work_for_a_later_slice(repo: Path, status: str) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    work_record(repo, "001-work-final", status, "ps-001", "yes", [("bulk import", "later slice")])

    assert audit_codes(repo) == {"error": {"later-slice-in-closing-record"}, "warning": set()}


def test_a_spec_delivered_in_three_slices_is_clean_until_a_leftover_is_forgotten(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "active")
    work_record(repo, "001-work-a", "Complete", "ps-001", "no", [("Bulk  import", "later slice"), ("audit log", "later slice")])
    (idle,) = audit_messages(repo, "ps-idle")
    assert "Bulk  import" in idle and "audit log" in idle

    work_record(repo, "002-work-b", "In Progress", "ps-001", "no", [("bulk import", "done")])
    assert audit_codes(repo) == {"error": set(), "warning": set()}
    work_record(repo, "002-work-b", "Complete", "ps-001", "no", [("bulk import", "done"), ("audit log", "later slice")])
    (idle,) = audit_messages(repo, "ps-idle")
    assert "import" not in idle and idle.count("audit log") == 1

    prospective(root, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    (root / "specs" / "ps-001-outcome.md").unlink()
    work_record(repo, "003-work-c", "Complete", "ps-001", "yes", [("none", "-")])
    assert audit_codes(repo) == {"error": set(), "warning": {"later-slice-unsettled"}}
    assert all("audit log" in m and "import" not in m for m in audit_messages(repo, "later-slice-unsettled"))

    work_record(repo, "003-work-c", "Complete", "ps-001", "yes", [("audit log", "later slice")])
    assert audit_codes(repo) == {"error": {"later-slice-in-closing-record"}, "warning": set()}

    work_record(repo, "003-work-c", "Complete", "ps-001", "yes", [("audit log", "tracked in AB#12")])
    assert audit_codes(repo) == {"error": set(), "warning": set()}


def test_audit_is_read_only_and_inert_without_work_records(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "active")
    before = tree(repo)

    assert audit_codes(repo) == {"error": set(), "warning": set()}
    assert tree(repo) == before


# Follow-ups ----------------------------------------------------------------------------------------


def follow_up(identity: str = "fu-001", title: str = "Enable export", prose: str = "Turn the setting on.", **fields: str) -> str:
    values = {"status": "open", "owner": "platform team", "review_by": "2027-01-31", **fields}
    lines = "".join(f"{key}: {value}\n" for key, value in values.items() if value != "")
    return f"## {identity}: {title}\n\n```yaml\n{lines}```\n\n{prose}\n\n"


def follow_ups(repo: Path, *entries: str) -> Path:
    path = repo / ROADMAP / "follow-ups.md"
    write(path, "# Follow-ups\n\n" + "".join(entries))
    return path


def as_of(repo: Path, date: str = "2027-01-31", command: str = "check", *args: str) -> tuple[int, dict]:
    return check(repo, command, *args, "--as-of", date)


def test_follow_ups_are_reported_and_located_from_the_specs_they_name(repo: Path) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "other")
    _, before = check(repo, "check")
    assert before["FOLLOW_UPS_FILE"] == "follow-ups.md" and before["FOLLOW_UPS_PRESENT"] is False
    assert before["FOLLOW_UPS"] == [] and before["NEXT_FOLLOW_UP_ID"] == "fu-001"

    follow_ups(
        repo,
        follow_up(specs="[ps-001]", prose="Replaces fu-007. See [the spec](specs/complete/ps-001-outcome.md)."),
        follow_up("fu-002", "Approve wording", status="done", review_by="", evidence="[https://example.invalid/1]"),
    )
    code, payload = as_of(repo)
    assert code == 0 and payload["FINDINGS"] == [] and payload["FOLLOW_UPS_PRESENT"] is True
    assert payload["FOLLOW_UPS"][0] == {
        "id": "fu-001",
        "title": "Enable export",
        "status": "open",
        "owner": "platform team",
        "review_by": "2027-01-31",
        "specs": ["ps-001"],
        "evidence": [],
        "reason": "",
    }
    assert payload["NEXT_FOLLOW_UP_ID"] == "fu-008"
    assert {k: v for k, v in payload.items() if "FOLLOW_UP" not in k} == {k: v for k, v in before.items() if "FOLLOW_UP" not in k}

    assert [f["id"] for f in as_of(repo, "2027-01-31", "locate", "ps-001")[1]["FOLLOW_UPS"]] == ["fu-001"]
    assert as_of(repo, "2027-01-31", "locate", "ps-002")[1]["FOLLOW_UPS"] == []


def test_an_overdue_follow_up_is_a_warning_that_names_its_owner_and_specs(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    follow_ups(
        repo,
        follow_up(specs="[ps-001]"),
        follow_up("fu-002", status="blocked", reason="waiting for approval"),
        follow_up("fu-003", status="done", evidence="release notes"),
        follow_up("fu-004", status="dropped", reason="no longer needed"),
    )

    assert as_of(repo, "2027-01-31")[1]["FINDINGS"] == []
    code, payload = as_of(repo, "2027-02-01")
    assert code == 0 and codes(payload) == {"follow-up-overdue"} == codes(payload, "warning")
    assert [f["message"].split()[0] for f in payload["FINDINGS"]] == ["fu-001", "fu-002"]
    assert "platform team" in payload["FINDINGS"][0]["message"] and "ps-001" in payload["FINDINGS"][0]["message"]


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ("## fu-001: No block\n\nProse only.\n", "follow-up-malformed"),
        ("## fu-001: Open block\n\n```yaml\nstatus: open\n", "follow-up-malformed"),
        ("## fu-001: List\n\n```yaml\n- open\n```\n", "follow-up-malformed"),
        ("## fu-001: Bad YAML\n\n```yaml\nstatus: [open\n```\n", "follow-up-malformed"),
        (follow_up(review_by="2027-02-30"), "follow-up-malformed"),
        (follow_up(review_by="2027-1-5"), "follow-up-malformed"),
        (follow_up(review_by="2027-01-05T10:00:00"), "follow-up-malformed"),
        (follow_up(owner="[a, b]"), "follow-up-malformed"),
        (follow_up(specs="[export]"), "follow-up-malformed"),
        (follow_up(evidence="{a: b}"), "follow-up-malformed"),
        (follow_up() + "### fu-002: Wrong level\n", "follow-up-malformed"),
        (follow_up() + "## fu-2: Short id\n", "follow-up-malformed"),
        (follow_up() + "## FU-002: Capitals\n", "follow-up-malformed"),
        (follow_up(status=""), "follow-up-missing-field"),
        (follow_up(owner=""), "follow-up-missing-field"),
        (follow_up(review_by=""), "follow-up-missing-field"),
        (follow_up(status="done"), "follow-up-missing-field"),
        (follow_up(status="done", evidence='[" "]'), "follow-up-missing-field"),
        (follow_up(status="blocked"), "follow-up-missing-field"),
        (follow_up(status="dropped"), "follow-up-missing-field"),
        (follow_up(status="later"), "follow-up-invalid-status"),
        (follow_up(specs="[ps-099]"), "follow-up-unknown-ps"),
        (follow_up() + follow_up(), "follow-up-duplicate-id"),
    ],
)
def test_follow_up_errors_are_reported_precisely(repo: Path, entry: str, expected: str) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome")
    follow_ups(repo, entry)

    code, payload = as_of(repo)
    assert code == 1 and [f["code"] for f in payload["FINDINGS"]] == [expected]
    assert payload["FINDINGS"][0]["path"] == "follow-ups.md" and "fu-" in payload["FINDINGS"][0]["message"].lower()
    assert payload["UNBLOCKED"] == ["ps-001"]


def test_a_quoted_date_and_an_archived_spec_are_accepted_and_an_unknown_field_warns(repo: Path) -> None:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n## Delivered\n\n- [ps-001-old](../../.archive/2026-01-01/ps-001-old.md) — complete; archived\n")
    follow_ups(repo, follow_up(review_by='"2027-01-31"', specs="[ps-001]", priority="high"))

    code, payload = as_of(repo)
    assert code == 0 and codes(payload) == {"unsupported-field"} == codes(payload, "warning")


@pytest.mark.parametrize("content", [b"# Notes\n\n[gone](missing.md)\n\n```markdown\n## fu-001: Example\n```\n", b"caf\xe9 notes\n"])
def test_an_unrelated_follow_ups_file_is_left_alone(repo: Path, content: bytes) -> None:
    root = repo / ROADMAP
    prospective(root, "ps-001", "outcome", "complete", delivery=["main"])
    _, before = check(repo, "check")
    (root / "follow-ups.md").write_bytes(content)

    assert check(repo, "check")[1] == before
    check(repo, "repair", "--apply")
    assert (root / "follow-ups.md").read_bytes() == content


def test_an_unreadable_follow_ups_file_in_use_is_reported_and_never_rewritten(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", delivery=["main"])
    path = follow_ups(repo, follow_up())
    content = path.read_bytes() + b"caf\xe9 [x](specs/ps-001-outcome.md)\n"
    path.write_bytes(content)

    assert "follow-up-malformed" in codes(as_of(repo)[1], "error")
    check(repo, "repair", "--apply")
    assert path.read_bytes() == content


def test_a_configured_overview_named_follow_ups_is_not_a_tracker(repo: Path) -> None:
    write(repo / ROADMAP / ".devspark-roadmap.json", json.dumps({"overview": "follow-ups.md"}))
    write(repo / ROADMAP / "follow-ups.md", "# Roadmap\n\n## fu-001: A theme\n")

    code, payload = check(repo, "check")
    assert code == 0 and payload["FINDINGS"] == [] and payload["FOLLOW_UPS_PRESENT"] is False


def test_repair_keeps_follow_up_links_current(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", delivery=["main"])
    path = follow_ups(repo, follow_up(prose="See [the spec](specs/ps-001-outcome.md)."))

    check(repo, "repair", "--apply")
    assert "(specs/complete/ps-001-outcome.md)" in path.read_text(encoding="utf-8")


def test_audit_checks_that_a_named_follow_up_exists(repo: Path) -> None:
    prospective(repo / ROADMAP, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    follow_ups(repo, follow_up())
    work_record(repo, "001-work-final", "Complete", "ps-001", "yes", [("switch on", "tracked in fu-001, after release"), ("sign-off", "tracked in FU-900")])
    assert audit_codes(repo) == {"error": set(), "warning": set()}

    work_record(repo, "001-work-final", "Complete", "ps-001", "yes", [("switch on", "tracked in fu-009")])
    assert audit_codes(repo) == {"error": {"leftover-target-missing"}, "warning": set()}


@pytest.mark.parametrize("value", ["", "tomorrow", "2027-02-30", "20270131"])
def test_an_invalid_as_of_date_is_a_usage_error(repo: Path, value: str) -> None:
    code, payload = as_of(repo, value)
    assert code == 2 and "--as-of" in payload["ERROR"]


def test_the_published_follow_up_example_is_valid(repo: Path) -> None:
    template = (ROOT / "templates" / "roadmap-template.md").read_text(encoding="utf-8")
    example = template.split("## Follow-ups (`follow-ups.md`)", 1)[1].split("````markdown\n", 1)[1].split("````", 1)[0]
    prospective(repo / ROADMAP, "ps-004", "export")
    write(repo / ROADMAP / "follow-ups.md", example)

    _, payload = as_of(repo, "2027-01-01")
    assert payload["FINDINGS"] == [] and len(payload["FOLLOW_UPS"]) == 1


def test_follow_up_guidance_prefers_an_existing_tracker_and_needs_a_durable_file() -> None:
    prompt = command("roadmap")
    contract = " ".join((ROOT / "templates" / "closeout-contract.md").read_text(encoding="utf-8").split())

    assert "Offer `tracked in <reference>` first when the team already uses a tracker" in prompt
    assert "Never create a work item" in prompt
    assert "a roadmap follow-up (`fu-NNN`) whose file Git tracks" in contract


# Wrappers --------------------------------------------------------------------------------------------


def test_powershell_wrapper_matches_the_engine(repo: Path) -> None:
    pwsh = shutil.which("pwsh")
    if not pwsh:
        pytest.skip("pwsh is not installed")
    prospective(repo / ROADMAP, "ps-001", "base")
    follow_ups(repo, follow_up())
    _, direct = as_of(repo, "2027-02-01")
    assert codes(direct) == {"follow-up-overdue"}

    declared = declared_check("ps")
    result = subprocess.run(
        [pwsh, "-NoProfile", "-File", *declared, "-AsOf", "2027-02-01", "--repo-root", str(repo)],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == direct


@pytest.mark.parametrize(
    ("script", "command"),
    [("roadmap-check.ps1", "check"), ("release-archive.ps1", "plan")],
)
def test_powershell_wrappers_report_missing_python(repo: Path, tmp_path: Path, script: str, command: str) -> None:
    pwsh = shutil.which("pwsh")
    if not pwsh:
        pytest.skip("pwsh is not installed")

    result = subprocess.run(
        [pwsh, "-NoProfile", "-File", str(ROOT / "scripts" / "powershell" / script), command, "-Json"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env={**os.environ, "PATH": str(tmp_path)},
    )

    assert result.returncode == 2
    assert "Python is required" in result.stderr


def test_bash_wrapper_matches_the_engine(repo: Path) -> None:
    bash = bash_path()
    if not bash:
        pytest.skip("bash is not installed")
    probe = subprocess.run([bash, "-c", "command -v python3 && python3 -c 'import yaml'"], capture_output=True, text=True, timeout=TIMEOUT)
    if probe.returncode != 0:
        pytest.skip("this bash has no python3 with PyYAML")
    prospective(repo / ROADMAP, "ps-001", "base")
    follow_ups(repo, follow_up())
    _, direct = as_of(repo, "2027-02-01")
    assert codes(direct) == {"follow-up-overdue"}

    result = subprocess.run([bash, *declared_check("sh"), "--as-of", "2027-02-01"], cwd=repo, capture_output=True, text=True, timeout=TIMEOUT)

    assert result.returncode == 0, result.stderr
    assert {k: v for k, v in json.loads(result.stdout).items() if k not in ("REPO_ROOT", "ROADMAP_ROOT")} == {
        k: v for k, v in direct.items() if k not in ("REPO_ROOT", "ROADMAP_ROOT")
    }


# Release archival ------------------------------------------------------------------------------------


@pytest.fixture
def release_repo(tmp_path: Path) -> Path:
    repo = new_repo(tmp_path)
    for relative in RELEASE_SCRIPTS:
        target = repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target)
    commit(repo, "scripts")
    git(repo, "tag", "v1.0.0")
    return repo


def release(repo: Path, *args: str, version: str = VERSION, date: str = DATE) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, "scripts/release-archive.py", *args, "--version", version, "--date", date, "--json"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert result.returncode in (0, 1, 2), result.stderr
    return result.returncode, json.loads(result.stdout)


def resolved_roadmap(repo: Path) -> Path:
    root = repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n- [Next](specs/ps-002-next.md)\n\n## Delivered\n\n- ps-001 Base\n")
    prospective(root, "ps-001", "base", "complete", folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    commit(repo, "roadmap")
    return root


def test_release_without_a_roadmap_reports_no_roadmap_work(release_repo: Path) -> None:
    _, payload = release(release_repo, "plan")

    assert payload["ROADMAP_COMPLETED"] == [] and payload["ROADMAP_INCLUDED"] is False
    assert payload["ROADMAP_ROOT"] == "" and payload["ROADMAP_ERROR"] == "" and payload["ROADMAP_RELINK"] == []


def test_release_reports_resolved_items_but_archives_them_only_when_asked(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    staged = f"{ROADMAP}/specs/complete/ps-001-base.md"

    _, plan = release(release_repo, "plan")
    code, applied = release(release_repo, "apply")

    assert plan["ROADMAP_COMPLETED"] == [staged]
    assert not any(item["path"].startswith(ROADMAP) for item in plan["NEEDS_DECISION"])
    assert staged not in {item["original"] for item in plan["TO_ARCHIVE"]}
    assert code == 0 and (root / "specs" / "complete" / "ps-001-base.md").is_file()
    assert staged not in {item["original"] for item in applied["TO_ARCHIVE"]}


def test_release_archives_resolved_items_when_included(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    staged = root / "specs" / "complete" / "ps-001-base.md"
    content = staged.read_bytes()

    _, plan = release(release_repo, "plan", "--include-roadmap")
    code, applied = release(release_repo, "apply", "--include-roadmap")
    validate_code, validated = release(release_repo, "validate")

    assert plan["ROADMAP_INCLUDED"] is True
    assert f"{ROADMAP}/specs/complete/ps-001-base.md" in {item["original"] for item in plan["TO_ARCHIVE"]}
    assert code == 0 and applied["OK"] is True
    archived = release_repo / ".archive" / DATE / "roadmap" / "specs" / "complete" / "ps-001-base.md"
    assert archived.read_bytes() == content and not staged.exists()
    assert (root / "roadmap.md").is_file() and (root / "specs" / "ps-002-next.md").is_file()
    assert validate_code == 0 and validated["OK"] is True


def test_release_leaves_the_roadmap_alone_when_the_archive_is_outside_the_repository(release_repo: Path, tmp_path: Path) -> None:
    root = resolved_roadmap(release_repo)
    store = tmp_path / "store"
    store.mkdir()
    staged = f"{ROADMAP}/specs/complete/ps-001-base.md"
    before = tree(root)

    code, applied = release(release_repo, "apply", "--include-roadmap", "--archive-root", str(store))

    assert code == 0 and applied["ARCHIVE_EXTERNAL"] is True
    assert applied["ROADMAP_COMPLETED"] == [staged] and applied["ROADMAP_INCLUDED"] is True
    assert "inside this repository" in applied["ROADMAP_NOTICE"]
    assert applied["ROADMAP_RELINK"] == [] and applied["ROADMAP_RELINKED"] == []
    assert staged not in {item["original"] for item in applied["TO_ARCHIVE"]}
    assert tree(root) == before and not list(store.rglob("ps-001-base.md"))


def test_release_leaves_an_unclean_staged_item_for_a_decision(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    prospective(root, "ps-003", "wip", "active", folder="specs/complete", delivery=["feature/wip"])
    write(root / "specs" / "complete" / "notes.md", "# not a prospective spec\n")
    commit(release_repo, "unclean staging")

    _, applied = release(release_repo, "apply", "--include-roadmap")

    undecided = {item["path"] for item in applied["NEEDS_DECISION"]}
    assert {f"{ROADMAP}/specs/complete/ps-003-wip.md", f"{ROADMAP}/specs/complete/notes.md"} <= undecided
    assert (root / "specs" / "complete" / "ps-003-wip.md").is_file()
    assert (root / "specs" / "complete" / "notes.md").is_file()


def test_release_never_archives_an_untracked_roadmap_item(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    prospective(root, "ps-004", "untracked", "dropped", folder="specs/complete")

    _, applied = release(release_repo, "apply", "--include-roadmap")

    assert f"{ROADMAP}/specs/complete/ps-004-untracked.md" in {item["path"] for item in applied["NEEDS_DECISION"]}
    assert (root / "specs" / "complete" / "ps-004-untracked.md").is_file()


ARCHIVED_BASE = f".archive/{DATE}/roadmap/specs/complete/ps-001-base.md"
NARRATIVE = (
    "# Roadmap\n\n## Direction\n\nKeep releases small and reversible.\n\n## Themes\n\n"
    "- [ps-001 Base](specs/complete/ps-001-base.md#outcome) laid the foundation.\n"
    "- [ps-002 Next](specs/ps-002-next.md) builds on it.\n- [Guide](https://example.com/guide)\n\n"
    "## Decisions\n\n- Base first, because everything depends on it.\n"
)


def linked_roadmap(repo: Path, root: Path) -> None:
    write(root / "roadmap.md", NARRATIVE)
    prospective(root, "ps-001", "base", "complete", folder="specs/complete", delivery=["main"])
    path = prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    crlf = path.read_text(encoding="utf-8").replace("\n", "\r\n") + "Builds on [base](complete/ps-001-base.md).\r\n"
    path.write_bytes(crlf.encode("utf-8"))
    commit(repo, "linked roadmap")


def test_release_archival_relinks_roadmap_links_and_preserves_everything_else(release_repo: Path) -> None:
    root = release_repo / ROADMAP
    linked_roadmap(release_repo, root)
    next_before = (root / "specs" / "ps-002-next.md").read_bytes().decode("utf-8")

    _, plan = release(release_repo, "plan", "--include-roadmap")
    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert plan["ROADMAP_RELINK"] == [f"{ROADMAP}/roadmap.md", f"{ROADMAP}/specs/ps-002-next.md"]
    assert code == 0 and applied["OK"] is True
    assert applied["ROADMAP_RELINKED"] == plan["ROADMAP_RELINK"]
    overview = (root / "roadmap.md").read_text(encoding="utf-8")
    to_overview = os.path.relpath(release_repo / ARCHIVED_BASE, root).replace(os.sep, "/")
    expected = NARRATIVE.replace("(specs/complete/ps-001-base.md#outcome)", f"({to_overview}#outcome)")
    assert overview == expected + f"\n## Delivered\n\n- [ps-001-base]({to_overview}) — complete; archived with release {VERSION}\n"
    raw = (root / "specs" / "ps-002-next.md").read_bytes().decode("utf-8")
    to_next = os.path.relpath(release_repo / ARCHIVED_BASE, root / "specs").replace(os.sep, "/")
    assert raw == next_before.replace("(complete/ps-001-base.md)", f"({to_next})")
    assert (root / "specs" / to_next).resolve() == (release_repo / ARCHIVED_BASE).resolve()
    assert (release_repo / ARCHIVED_BASE).is_file()
    staged = git(release_repo, "diff", "--cached", "--name-only").split()
    assert {f"{ROADMAP}/roadmap.md", f"{ROADMAP}/specs/ps-002-next.md", ARCHIVED_BASE} <= set(staged)

    checked_code, checked = check(release_repo, "check")
    assert checked_code == 0 and checked["FINDINGS"] == []
    assert checked["ARCHIVED"] == {"ps-001": "complete"} and checked["UNBLOCKED"] == ["ps-002"] and checked["NEXT_ID"] == "ps-003"
    validate_code, validated = release(release_repo, "validate")
    assert validate_code == 0 and validated["STALE_REFERENCES"] == []

    after = tree(release_repo)
    rerun_code, rerun = release(release_repo, "apply", "--include-roadmap")
    assert rerun_code == 0 and rerun["ROADMAP_RELINKED"] == [] and tree(release_repo) == after


def test_release_relinks_follow_ups_and_is_never_blocked_by_them(release_repo: Path) -> None:
    prospective(release_repo / ROADMAP, "ps-001", "outcome", "complete", folder="specs/complete", delivery=["main"])
    path = follow_ups(release_repo, follow_up(status="later", prose="See [the spec](specs/complete/ps-001-outcome.md)."))
    commit(release_repo, "roadmap")

    code, _ = release(release_repo, "apply", "--include-roadmap")
    text = path.read_text(encoding="utf-8")
    assert code == 0 and f".archive/{DATE}/roadmap/specs/complete/ps-001-outcome.md" in text and "status: later" in text


def test_release_records_an_unlinked_archived_item_so_its_id_stays_traceable(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    before = (root / "roadmap.md").read_text(encoding="utf-8")

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["ROADMAP_RELINKED"] == [f"{ROADMAP}/roadmap.md"]
    to_archive = os.path.relpath(release_repo / ARCHIVED_BASE, root).replace(os.sep, "/")
    assert (root / "roadmap.md").read_text(encoding="utf-8") == before + f"- [ps-001-base]({to_archive}) — complete; archived with release {VERSION}\n"
    _, checked = check(release_repo, "check")
    assert checked["OK"] is True and checked["ARCHIVED"] == {"ps-001": "complete"} and checked["UNBLOCKED"] == ["ps-002"]
    _, located = check(release_repo, "locate", "ps-002")
    assert located["DEPENDENCIES"] == {"ps-001": "complete"}

    after = tree(release_repo)
    assert release(release_repo, "apply", "--include-roadmap")[1]["ROADMAP_RELINKED"] == [] and tree(release_repo) == after


def test_an_archived_dropped_item_is_recorded_as_dropped_and_never_satisfies_a_dependency(release_repo: Path) -> None:
    root = release_repo / ROADMAP
    write(root / "roadmap.md", "# Roadmap\n\n- [Next](specs/ps-002-next.md)\n")
    prospective(root, "ps-001", "base", "dropped", folder="specs/complete")
    prospective(root, "ps-002", "next", "proposed", depends_on=["ps-001"])
    commit(release_repo, "roadmap")

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True
    to_archive = os.path.relpath(release_repo / ARCHIVED_BASE, root).replace(os.sep, "/")
    assert f"- [ps-001-base]({to_archive}) — dropped; archived with release {VERSION}\n" in (root / "roadmap.md").read_text(encoding="utf-8")
    _, checked = check(release_repo, "check")
    assert checked["ARCHIVED"] == {"ps-001": "dropped"} and checked["UNBLOCKED"] == []
    assert [f["code"] for f in checked["FINDINGS"]] == ["depends-on-dropped"]
    assert check(release_repo, "locate", "ps-002")[1]["DEPENDENCIES"] == {"ps-001": "dropped"}


def test_archived_dependency_survives_archival_of_its_only_referring_spec(release_repo: Path) -> None:
    root = resolved_roadmap(release_repo)
    overview = root / "roadmap.md"
    write(overview, "# Roadmap\n\n- [Next](specs/ps-002-next.md)\n")
    next_item = root / "specs/ps-002-next.md"
    write(next_item, next_item.read_text(encoding="utf-8") + "\nBuilds on [base](complete/ps-001-base.md).\n")
    commit(release_repo, "reference base only from next")

    code, _ = release(release_repo, "apply", "--include-roadmap")
    assert code == 0
    commit(release_repo, "first archive")
    git(release_repo, "tag", f"v{VERSION}")
    content = next_item.read_text(encoding="utf-8").replace("status: ready", "status: complete\ndelivery: [main]")
    write(next_item, content)
    assert check(release_repo, "repair", "--apply")[0] == 0
    prospective(root, "ps-003", "third", "ready", depends_on=["ps-001"])
    commit(release_repo, "finish next and plan third")

    code, _ = release(release_repo, "apply", "--include-roadmap", version="1.2.0", date="2026-11-02")
    checked_code, checked = check(release_repo, "check")

    assert code == 0 and checked_code == 0
    assert checked["ARCHIVED"] == {"ps-001": "complete", "ps-002": "complete"}
    assert checked["UNBLOCKED"] == ["ps-003"] and checked["FINDINGS"] == []
    assert check(release_repo, "locate", "ps-003")[1]["DEPENDENCIES"] == {"ps-001": "complete"}


@pytest.mark.parametrize("status", ["complete", "dropped"])
def test_release_resumes_live_status_records_from_the_journal(release_repo: Path, status: str) -> None:
    root = release_repo / ROADMAP
    original = "# Roadmap\n\n- [Base](specs/complete/ps-001-base.md)\n"
    write(root / "roadmap.md", original)
    prospective(root, "ps-001", "base", status, folder="specs/complete", delivery=["main"])
    prospective(root, "ps-002", "next", "ready", depends_on=["ps-001"])
    commit(release_repo, "resolved roadmap")
    assert release(release_repo, "apply", "--include-roadmap")[0] == 0
    manifest = release_repo / f".archive/{DATE}/release/archive-manifest-{VERSION}.json"
    assert json.loads(manifest.read_text(encoding="utf-8"))["items"][0]["roadmap_status"] == status

    # Recreate interruption after the move, before the overview rewrite.
    write(root / "roadmap.md", original)
    code, payload = release(release_repo, "apply", "--include-roadmap")
    _, checked = check(release_repo, "check")

    assert code == 0 and payload["ROADMAP_ERROR"] == ""
    assert checked["ARCHIVED"] == {"ps-001": status}
    assert checked["UNBLOCKED"] == (["ps-002"] if status == "complete" else [])
    assert (root / "roadmap.md").read_text(encoding="utf-8").count(f"— {status}; archived") == 1


def test_release_creates_a_live_status_record_when_the_overview_is_missing(release_repo: Path) -> None:
    root = release_repo / ROADMAP
    prospective(root, "ps-007", "base", "complete", folder="specs/complete", delivery=["main"])
    commit(release_repo, "resolved item without overview")

    code, _ = release(release_repo, "apply", "--include-roadmap")
    _, checked = check(release_repo, "check")

    assert code == 0 and checked["ARCHIVED"] == {"ps-007": "complete"} and checked["NEXT_ID"] == "ps-008"
    assert (root / "roadmap.md").is_file()


@pytest.mark.parametrize("configured", ["planning/roadmap", f"{WORK}/plans"])
def test_release_archives_a_configured_internal_roadmap(release_repo: Path, configured: str) -> None:
    write(release_repo / WORK / "devspark.json", json.dumps({"version": 1, "roadmap": {"root": configured}}))
    root = release_repo / configured
    linked_roadmap(release_repo, root)

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True and applied["ROADMAP_ROOT"] == configured
    assert {item["archived"] for item in applied["TO_ARCHIVE"]} == {ARCHIVED_BASE}
    assert (release_repo / ARCHIVED_BASE).is_file() and not (root / "specs" / "complete" / "ps-001-base.md").exists()
    assert applied["ROADMAP_RELINKED"] == [f"{configured}/roadmap.md", f"{configured}/specs/ps-002-next.md"]
    assert not any(item["path"].startswith(configured) for item in applied["NEEDS_DECISION"])
    assert check(release_repo, "check")[1]["OK"] is True


def test_release_never_touches_an_external_roadmap(release_repo: Path, tmp_path: Path) -> None:
    external = tmp_path / "planning" / "roadmap"
    write(external / "roadmap.md", NARRATIVE)
    prospective(external, "ps-001", "base", "complete", folder="specs/complete", delivery=["main"])
    write(release_repo / WORK / "devspark.json", json.dumps({"version": 1, "roadmap": {"root": external.as_posix()}}))
    commit(release_repo, "external roadmap")
    before = tree(external)

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True and applied["ROADMAP_EXTERNAL"] is True
    assert applied["ROADMAP_COMPLETED"] == [] and applied["ROADMAP_RELINKED"] == []
    assert "planning repository" in applied["ROADMAP_NOTICE"]
    assert tree(external) == before


def test_legacy_release_relinks_supporting_files_and_external_consumers_see_archived_status(
    release_repo: Path, tmp_path: Path
) -> None:
    root = release_repo / ROADMAP
    legacy_roadmap(root)
    write(root / "00-roadmap.md", "# Roadmap\n\n[Base](specs/complete/PS-07-main.md)\n")
    commit(release_repo, "legacy shared roadmap")

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True
    assert not (root / "specs/complete/PS-07-main.md").exists()
    support = root / "specs/complete/PS-07-intake.md"
    assert support.is_file() and ".archive/" in support.read_text(encoding="utf-8")
    assert f"{ROADMAP}/specs/complete/PS-07-intake.md" not in {
        item["original"] for item in applied["TO_ARCHIVE"]
    }
    checked_code, checked = check(release_repo, "check")
    assert checked_code == 0 and checked["ARCHIVED"] == {"ps-007": "complete", "ps-024": "dropped"}
    assert checked["UNBLOCKED"] == ["ps-025"]

    consumer_dir = tmp_path / "consumer"
    consumer_dir.mkdir()
    consumer = new_repo(consumer_dir)
    write(consumer / WORK / "devspark.json", json.dumps({"roadmap": {"root": os.path.relpath(root, consumer)}}))
    external_code, external = check(consumer, "locate", "PS-25")
    assert external_code == 0 and external["EXTERNAL"] is True
    assert external["DEPENDENCIES"] == {"ps-007": "complete"}
    assert external["UNBLOCKED"] == ["ps-025"] and external["FINDINGS"] == []


def test_release_preserves_all_published_roadmap_paths(release_repo: Path) -> None:
    root = release_repo / ROADMAP
    legacy_roadmap(root)
    config = root / ".devspark-roadmap.json"
    layout = json.loads(config.read_text(encoding="utf-8"))
    layout["preserve_paths"] = True
    write(config, json.dumps(layout))
    commit(release_repo, "published roadmap")
    before = tree(root)

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["ROADMAP_COMPLETED"] == [] and applied["ROADMAP_RELINKED"] == []
    assert "preserves published paths" in applied["ROADMAP_NOTICE"]
    assert tree(root) == before


def test_release_defers_roadmap_archival_over_uncommitted_roadmap_changes(release_repo: Path) -> None:
    root = release_repo / ROADMAP
    linked_roadmap(release_repo, root)
    edited = NARRATIVE + "\n- Draft thought, not yet committed.\n"
    write(root / "roadmap.md", edited)

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True
    deferred = {item["path"]: item["reason"] for item in applied["NEEDS_DECISION"]}
    assert "uncommitted" in deferred[f"{ROADMAP}/specs/complete/ps-001-base.md"]
    assert (root / "specs" / "complete" / "ps-001-base.md").is_file()
    assert (root / "roadmap.md").read_text(encoding="utf-8") == edited
    assert f"{ROADMAP}/roadmap.md" not in git(release_repo, "diff", "--cached", "--name-only")


def test_release_never_moves_a_symlinked_roadmap_item(release_repo: Path, tmp_path: Path) -> None:
    root = resolved_roadmap(release_repo)
    outside = tmp_path / "elsewhere" / "ps-009-escape.md"
    write(outside, "---\nid: ps-009\ntitle: Escape\nstatus: complete\ndelivery: [main]\n---\n")
    symlink_or_skip(root / "specs" / "complete" / "ps-009-escape.md", outside)
    before = outside.read_bytes()

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0
    deferred = {item["path"]: item["reason"] for item in applied["NEEDS_DECISION"]}
    assert "symbolic link" in deferred[f"{ROADMAP}/specs/complete/ps-009-escape.md"]
    assert (root / "specs" / "complete" / "ps-009-escape.md").is_symlink() and outside.read_bytes() == before


@pytest.mark.parametrize("problem", ["invalid-root", "missing-checker"])
def test_an_unusable_roadmap_never_blocks_the_release(release_repo: Path, problem: str) -> None:
    root = resolved_roadmap(release_repo)
    write(release_repo / WORK / "audit" / "report.md", "# Audit\n")
    if problem == "invalid-root":
        write(release_repo / WORK / "devspark.json", json.dumps({"version": 1, "roadmap": {"root": "."}}))
    else:
        (release_repo / "scripts" / "roadmap-check.py").unlink()
    commit(release_repo, "release work")
    before = tree(root)

    code, applied = release(release_repo, "apply", "--include-roadmap")

    assert code == 0 and applied["OK"] is True and applied["ROADMAP_ERROR"].startswith("roadmap skipped")
    assert f"{WORK}/audit/report.md" in applied["MOVED"]
    assert tree(root) == before


# Prompt surface --------------------------------------------------------------------------------------


def command(name: str) -> str:
    return " ".join((ROOT / "templates" / "commands" / f"{name}.md").read_text(encoding="utf-8").split())


def declared_check(shell: str) -> list[str]:
    raw = (ROOT / "templates/commands/roadmap.md").read_text(encoding="utf-8")
    declaration = yaml.safe_load(raw.split("---", 2)[1])["scripts"][shell]
    assert "$ARGUMENTS" not in declaration, "natural-language requests must not be CLI arguments"
    args = shlex.split(declaration)
    args[0] = (ROOT / args[0].removeprefix(".devspark/")).as_posix()
    return args


def test_roadmap_command_plans_and_never_delivers() -> None:
    raw = (ROOT / "templates" / "commands" / "roadmap.md").read_text(encoding="utf-8")
    frontmatter = raw.split("---", 2)[1]
    text = command("roadmap")

    assert "roadmap-check.sh check --json" in frontmatter and "roadmap-check.ps1 check -Json" in frontmatter
    assert "$ARGUMENTS" not in frontmatter
    assert "Extract only `--root <path>`" in text and "Keep the natural-language request out of the CLI arguments" in text
    assert "send: true" not in frontmatter
    assert "Never invoke `/devspark-specify`" in text
    assert "Write only roadmap artifacts, only inside the resolved roadmap root." in text
    assert "Never search for a nearby planning directory" in text
    assert "--apply" in text and "only after the developer authorizes it" in text


def test_specify_reads_a_prospective_spec_only_when_named() -> None:
    text = command("specify")
    section = text.split("## Prospective Spec Context", 1)[1].split(" ## ", 1)[0]

    assert "only when the developer explicitly names a Prospective Spec" in section
    assert "never search for a roadmap" in section
    assert "roadmap-check.sh locate <id> --json" in section
    assert "It is context, not a gate." in section
    assert "never in shipped code, tests, or `.knowledge/`" in section


def test_release_offers_roadmap_archival_without_blocking() -> None:
    text = command("release")

    assert "--include-roadmap" in text
    assert "never archive them without that agreement" in text
    assert "do not edit these links by hand" in text and "ROADMAP_RELINKED" in text
    assert "never read, archived, or rewritten here" in text and "never blocks a release" in text


def test_configuration_schema_declares_the_optional_roadmap_root() -> None:
    schema = json.loads((ROOT / "templates" / "devspark-config.schema.json").read_text(encoding="utf-8"))

    assert schema["properties"]["roadmap"]["properties"]["root"]["type"] == "string"
    assert "roadmap" not in schema.get("required", [])


def roadmap_section(heading: str) -> str:
    return command("roadmap").split(f"## {heading}", 1)[1].split(" ## ", 1)[0]


def test_vision_is_discovered_collaboratively_and_written_only_after_confirmation() -> None:
    vision = roadmap_section("Vision, Reality, Delta, Journey").split("### 2.", 1)[0]

    for dimension in ("**Purpose**", "**Attributes**", "**Capabilities**", "**Boundaries**", "**Success**"):
        assert dimension in vision
    assert "Contribute, do not transcribe." in vision
    assert "divergent thinking" in vision and "inversion" in vision and "never pad to a count" in vision
    assert "not the limits of the Vision" in vision
    assert "Write `VISION_FILE` only after the developer explicitly confirms it; silence is not approval." in vision
    assert "Do not plan the journey until the destination is sufficiently understood." in vision


def test_reality_delta_and_alternatives_are_grounded_and_proportional() -> None:
    flow = roadmap_section("Vision, Reality, Delta, Journey")

    assert "cite the evidence for every consequential finding" in flow
    assert "Current code outranks outdated documentation." in flow
    assert "For a greenfield product, state that no implementation exists and never invent current-state findings." in flow
    for label in ("**Keep**", "**Improve**", "**Add**", "**Remove**", "**Investigate**"):
        assert label in flow
    assert "The Delta says what must change, not how" in flow
    assert "up to five meaningfully different approaches" in flow and "Apply inversion" in flow
    assert "never a separate alternatives document" in flow
    assert "**evolving**" in flow and "**modernizing selectively**" in flow and "**replacing**" in flow
    assert "A negative answer prompts investigation, not automatic replacement." in flow
    assert "smallest inexpensive experiment" in flow and "Strategy" in flow


def test_the_journey_is_learning_oriented_and_progressively_elaborated() -> None:
    journey = roadmap_section("Vision, Reality, Delta, Journey").split("### 6.", 1)[1]

    assert "the Delta gap it closes" in journey and "what it must teach before later commitments rely on it" in journey
    assert "vertical slices" in journey
    assert "no PS for distant work that is likely to change" in journey


def test_routine_requests_reuse_the_vision_and_change_it_only_deliberately() -> None:
    flow = roadmap_section("Vision, Reality, Delta, Journey")
    requests = roadmap_section("Requests")

    assert "Routine requests" in flow and "skip discovery" in flow
    assert "When `VISION_PRESENT` is `true`, reuse `VISION_FILE`; never rediscover it" in flow
    assert "never because implementation became difficult, and only with the developer's confirmation" in flow
    assert "Leave the Vision unchanged unless the destination itself changed." in requests
    assert "never rewrite the Vision, direction, decisions, or priorities from an automated finding" in requests
    assert "Write it only after the developer confirms." in requests


def test_vision_support_keeps_existing_roadmaps_and_delivery_working() -> None:
    text = command("roadmap")
    template = (ROOT / "templates" / "roadmap-template.md").read_text(encoding="utf-8")

    assert "A roadmap without a Vision remains valid" in text
    assert "An overview written before Vision support" in text and "never just to conform" in text
    assert "tell them to run `/devspark-specify <id>`" in text
    assert "Only the Delivered and Evidence Reviewed sections are read by tooling." in " ".join(template.split())
    vision = template.split("## `vision.md`", 1)[1].split("## `roadmap.md`", 1)[0]
    roadmap = template.split("## `roadmap.md`", 1)[1].split("## Prospective Spec", 1)[0]
    for heading in ("Product Purpose", "Defining Attributes", "Essential Capabilities", "Explicit Exclusions", "Success Criteria"):
        assert f"## {heading}" in vision
    for heading in ("Vision", "Current Reality", "Vision Delta", "Strategy", "Journey", "Open Decisions", "Decisions", "Delivered"):
        assert f"\n## {heading}\n" in roadmap
    assert "[Vision](vision.md)" in roadmap


CLOSING_RULE = (
    "templates/roadmap-template.md",
    "templates/commands/roadmap.md",
    "templates/commands/specify.md",
    "templates/commands/closeout.md",
    "templates/commands/pr-review.md",
    "site/src/guides/roadmap-guide.md",
)


@pytest.mark.parametrize("path", CLOSING_RULE)
def test_merge_is_the_only_closing_condition_and_leftover_wording_agrees(path: str) -> None:
    text = " ".join((ROOT / path).read_text(encoding="utf-8").split())

    assert "never keeps a PS open" in text
    for stale in (
        "post-deploy` item has recorded evidence",
        "recorded evidence for every `stage: post-deploy` item",
        "merged PR plus any `stage: post-deploy` evidence",
        "evidence that must be recorded first",
        "evidence still owed",
        "awaiting <evidence",
    ):
        assert stale not in text
    for disposition in ("`later slice`", "`tracked in <reference>`"):
        assert disposition in text


def test_dependency_guidance_separates_merged_from_live() -> None:
    for path in ("templates/roadmap-template.md", "templates/commands/roadmap.md", "site/src/guides/roadmap-guide.md"):
        text = " ".join((ROOT / path).read_text(encoding="utf-8").split())
        assert "`depends_on` means merged, not live" in text, path


def test_roadmap_guidance_keeps_right_sized_items_proposed() -> None:
    prompt = " ".join(command("roadmap").split())
    template = (ROOT / "templates" / "roadmap-template.md").read_text(encoding="utf-8")
    guide = (ROOT / "site" / "src" / "guides" / "roadmap-guide.md").read_text(encoding="utf-8")

    assert "Keep a PS `proposed` until it is handed to `/devspark-specify`." in prompt
    for text in (template, guide):
        assert "proposed | active | complete | dropped" in text
        assert "`ready`" in text and "existing" in text.lower()
