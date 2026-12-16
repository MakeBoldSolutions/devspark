# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Contract tests for project commands: team prompts that have no stock command.

The first half checks that every quickstart and the upgrade command state the same create, keep and
report rules. The second half runs those rules, as encoded in the test-only oracles, over Markdown,
TOML and native-skill agents.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import tests.legacy_retirement_oracle as retirement
import tests.project_command_oracle as oracle
from tests.consumer_skill_helpers import CONSUMER_SKILLS, expected_resolution, resolution_paths, split_skill

ROOT = Path(__file__).resolve().parent.parent
UPGRADE_PROMPT = ROOT / "templates" / "commands" / "upgrade.md"
QUICKSTARTS = sorted((ROOT / "quickstart").glob("devspark_quickstart_*.md"))
ENTRY_PATH = {
    "antigravity": ".gemini/commands/devspark-<name>.md",
    "claudecode": ".claude/commands/devspark-<name>.md",
    "codex": ".codex/prompts/devspark-<name>.md",
    "copilot": ".github/skills/devspark-<name>/SKILL.md",
    "cursor": ".cursor/commands/devspark-<name>.md",
    "generic": "{agent-shim-directory}/devspark-<name>.<ext>",
}
TEAM = ".devspark.work/commands/"
PERSONAL = ".devspark.work/{git-user}/commands/"

each_quickstart = pytest.mark.parametrize("path", QUICKSTARTS, ids=lambda p: p.stem.rsplit("_", 1)[1])
each_surface = pytest.mark.parametrize("path", [*QUICKSTARTS, UPGRADE_PROMPT], ids=lambda p: p.stem.rsplit("_", 1)[-1])
each_agent = pytest.mark.parametrize("key", ["claude", "gemini", "copilot"])


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _project_section(path: Path) -> str:
    found = re.findall(r"^#{3,4} Project Commands\n(.*?)(?=^#{1,4} |^---$)", _read(path), re.MULTILINE | re.DOTALL)
    assert len(found) == 1, f"{path.name} needs exactly one Project Commands section"
    return found[0]


def _bullets(path: Path, title: str) -> list[str]:
    return re.findall(rf"^\s*- \*\*{title}\*\* — .*$", _read(path), re.MULTILINE)


# --- the written procedure ---------------------------------------------------------------------


def test_every_quickstart_states_the_same_rules_for_its_own_entry_point() -> None:
    seen = {}
    for path in QUICKSTARTS:
        key = path.stem.rsplit("_", 1)[1]
        section = _project_section(path)
        assert ENTRY_PATH[key] in section, path.name
        seen[key] = section.replace(ENTRY_PATH[key], "<entry point>")
    assert len(set(seen.values())) == 1, "the Project Commands rules differ between quickstarts"


@each_surface
def test_rules_define_stock_by_the_manifest_and_keep_team_edits(path: Path) -> None:
    section = _project_section(path)
    assert TEAM + "devspark.<name>.md" in section
    assert "manifest" in section and "Step 9.5" in section
    assert re.search(r"no `description`", section)
    assert re.search(r"leave it unchanged", section)
    assert PERSONAL in section
    assert re.search(r"hides", section) and re.search(r"formerly stock", section, re.IGNORECASE)


@each_surface
def test_an_orphan_entry_point_has_no_prompt_behind_it(path: Path) -> None:
    rules = _bullets(path, r"Orphan(?:s| entry points| managed skills)")
    assert rules
    for rule in rules:
        assert "generated" in rule, rule
        assert TEAM in rule and PERSONAL in rule, rule


@each_surface
def test_command_prompts_are_never_reported_as_orphaned_overrides(path: Path) -> None:
    text = _read(path)
    if path == UPGRADE_PROMPT:
        section = text.split("#### Orphaned overrides", 1)[1].split("\n#### ", 1)[0]
        assert "| `.devspark.work/commands/" not in section
        assert "| `.devspark.work/{git-user}/commands/" not in section
    else:
        (section,) = _bullets(path, "Orphaned overrides")
        assert TEAM not in section and PERSONAL not in section
    assert re.search(r"project commands?, not orphan", section)


@each_quickstart
def test_a_missing_project_entry_point_triggers_repair(path: Path) -> None:
    (row,) = re.findall(r"^\| Same as latest \|.*$", _read(path), re.MULTILINE)
    assert "project command" in row and "repair mode" in row


@each_quickstart
def test_update_and_repair_both_run_the_project_command_rules(path: Path) -> None:
    text = _read(path)
    update = text.split("#### Update Mode", 1)[1].split("#### Repair Mode", 1)[0]
    repair = text.split("#### Repair Mode", 1)[1].split("\n---\n", 1)[0]
    assert "Project Commands" in update and "Project Commands" in repair
    assert re.search(r"Before Step 4.*note the command names", update)


# --- the rules in action -----------------------------------------------------------------------


def _prompt(root: Path, name: str, folder: str = "commands", front: str = "description: Team audit") -> Path:
    prompt = root / ".devspark.work" / folder / f"devspark.{name}.md"
    prompt.parent.mkdir(parents=True, exist_ok=True)
    prompt.write_bytes(f"---\n{front}\n---\n\nDo the work.\n".encode())
    return prompt


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_the_rendered_skill_matches_the_shipped_form() -> None:
    shipped = (CONSUMER_SKILLS / "devspark-plan" / "SKILL.md").read_text(encoding="utf-8")
    description = split_skill(shipped)[0]["description"]
    assert oracle.render(oracle.agent("copilot"), "plan", description) == shipped


@each_agent
def test_project_command_gets_an_entry_point_that_survives_three_runs(tmp_path: Path, key: str) -> None:
    target = oracle.agent(key)
    prompt = _prompt(tmp_path, "team-audit", front='description: "Audit: the \\"team\\" way"')
    before = prompt.read_bytes()
    assert oracle.reconcile(tmp_path, target).created == ["team-audit"]
    entry = tmp_path / target.path("team-audit")
    text = entry.read_text(encoding="utf-8")
    assert oracle.is_generated(target, "team-audit", text)
    assert resolution_paths(text, "team-audit") == expected_resolution("team-audit")
    first = _tree(tmp_path)
    for _ in range(3):
        result = retirement.apply(tmp_path)
        assert result.delete == [] and result.quarantine == [] and result.report == []
        assert oracle.reconcile(tmp_path, target).refreshed == ["team-audit"]
        assert _tree(tmp_path) == first
    assert prompt.read_bytes() == before


@each_agent
def test_generated_entry_point_without_any_prompt_is_still_an_orphan(tmp_path: Path, key: str) -> None:
    target = oracle.agent(key)
    entry = tmp_path / target.path("team-audit")
    entry.parent.mkdir(parents=True)
    entry.write_text(oracle.render(target, "team-audit", "x"), encoding="utf-8")
    listed = Path(target.path("team-audit"))
    expected = listed.parent if target.ext == "skill" else listed
    assert retirement.plan(tmp_path).report == [expected.as_posix()]


@each_agent
def test_edited_entry_point_is_left_alone(tmp_path: Path, key: str) -> None:
    target = oracle.agent(key)
    _prompt(tmp_path, "team-audit")
    entry = tmp_path / target.path("team-audit")
    entry.parent.mkdir(parents=True)
    entry.write_bytes(b"Our own wording.\r\n")
    assert oracle.reconcile(tmp_path, target).kept == ["team-audit"]
    assert retirement.plan(tmp_path).report == []
    assert entry.read_bytes() == b"Our own wording.\r\n"


@each_agent
def test_personal_only_prompt_protects_but_does_not_create(tmp_path: Path, key: str) -> None:
    target = oracle.agent(key)
    _prompt(tmp_path, "my-notes", folder="jdoe/commands")
    assert oracle.reconcile(tmp_path, target) == oracle.Report()
    entry = tmp_path / target.path("my-notes")
    assert not entry.exists()
    entry.parent.mkdir(parents=True)
    entry.write_text(oracle.render(target, "my-notes", "x"), encoding="utf-8")
    assert retirement.plan(tmp_path).report == []


def test_prompt_without_a_description_is_skipped_and_the_rest_continue(tmp_path: Path) -> None:
    target = oracle.agent("claude")
    _prompt(tmp_path, "aaa-broken", front="title: none")
    _prompt(tmp_path, "team-audit")
    report = oracle.reconcile(tmp_path, target)
    assert (report.skipped, report.created) == (["aaa-broken"], ["team-audit"])
    assert not (tmp_path / target.path("aaa-broken")).exists()


def test_update_reports_a_hidden_new_stock_command_and_a_formerly_stock_one(tmp_path: Path) -> None:
    target = oracle.agent("claude")
    _prompt(tmp_path, "plan")
    _prompt(tmp_path, "retired-demo")
    previous = (set(retirement.stock_commands()) - {"plan"}) | {"retired-demo"}
    report = oracle.reconcile(tmp_path, target, previous)
    assert (report.hides_new_stock, report.formerly_stock) == (["plan"], ["retired-demo"])
    assert report.created == ["retired-demo"], "a stock name is installed by the stock step, not here"
    assert retirement.plan(tmp_path).report == []


def test_repository_without_project_commands_sees_nothing(tmp_path: Path) -> None:
    _prompt(tmp_path, "plan")
    before = _tree(tmp_path)
    assert oracle.reconcile(tmp_path, oracle.agent("claude")) == oracle.Report()
    assert _tree(tmp_path) == before
