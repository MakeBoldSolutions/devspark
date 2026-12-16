# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Test-only oracle for project commands: prompts a team adds that have no stock command.

Never shipped. An agent creates and keeps these entry points by following the quickstart; this
module states the same rules in code so they can be exercised over real file trees. Retirement of
entry points, including which ones are orphans, lives in `tests.legacy_retirement_oracle`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

import tests.legacy_retirement_oracle as retirement
from tests.consumer_skill_helpers import SKILL_MARKER, expected_resolution

ROOT = retirement.ROOT
SKILLS_DIR = ".github/skills"


@dataclass(frozen=True)
class Agent:
    """Where one agent keeps its entry points. `ext` is "skill" for native skills."""

    directory: str
    ext: str
    placeholder: str = ""

    def path(self, name: str) -> str:
        if self.ext == "skill":
            return f"{self.directory}/devspark-{name}/SKILL.md"
        return f"{self.directory}/devspark-{name}.{self.ext}"


def agent(key: str) -> Agent:
    registry = json.loads((ROOT / "agents-registry.json").read_text(encoding="utf-8"))
    release = next(a for a in registry["agents"] if a["key"] == key)["release"]
    if "skills_dir" in release:
        return Agent(release["skills_dir"], "skill")
    return Agent(release["commands_dir"], release["extension"], release["arg_format"])


def render(target: Agent, name: str, description: str) -> str:
    """The generated form the agent already uses for a stock command."""
    quoted = json.dumps(description, ensure_ascii=False)
    if target.ext == "toml":
        body = retirement.quickstart_body(name, target.placeholder, fenced=True)
        return f'description = {quoted}\n\nprompt = """\n{body}"""\n'
    if target.ext != "skill":
        return retirement.quickstart_body(name, target.placeholder)
    developer, team, stock = expected_resolution(name)
    return (
        f"---\nname: devspark-{name}\ndescription: {quoted}\n"
        "user-invocable: true\ndisable-model-invocation: true\n---\n\n"
        f"{SKILL_MARKER}\n\n## Prompt Resolution\n\n"
        "Determine the current git user by running `git config user.name`.\n"
        "Normalize to a folder-safe slug: lowercase, replace spaces with hyphens, "
        "strip non-alphanumeric/hyphen chars.\n\n"
        "Read and execute the instructions from the **first file that exists**:\n\n"
        f"1. `{developer}` (personalized override)\n"
        f"2. `{team}` (team customization)\n"
        f"3. `{stock}` (stock default)\n\n"
        "Where `{git-user}` is the normalized slug from the step above.\n\n"
        "## User Input\n\n"
        f"The text typed after `/devspark-{name}` is the command input. "
        "Pass it unchanged to the resolved prompt.\n"
    )


def is_generated(target: Agent, name: str, text: str) -> bool:
    if target.ext == "skill":
        return SKILL_MARKER in text
    return retirement.is_generated_body(text, name, target.ext)


def description_of(prompt: Path) -> str | None:
    text = prompt.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return None
    front = yaml.safe_load(text[4 : text.index("\n---\n", 4)])
    value = front.get("description") if isinstance(front, dict) else None
    return value.strip() or None if isinstance(value, str) else None


@dataclass
class Report:
    created: list[str] = field(default_factory=list)
    refreshed: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    hides_new_stock: list[str] = field(default_factory=list)
    formerly_stock: list[str] = field(default_factory=list)


def reconcile(root: Path, target: Agent, previous_stock: set[str] | None = None) -> Report:
    """Create or refresh the entry point of every project command.

    `previous_stock` holds the stock names installed before an update; None means the run is not
    an update, so nothing can be new or formerly stock.
    """
    stock = set(retirement.stock_commands())
    team = retirement.team_prompts(root)
    prompts = team | retirement.personal_prompts(root)
    report = Report()
    for name in sorted(team - stock):
        description = description_of(root / retirement.TEAM_COMMANDS / f"devspark.{name}.md")
        if description is None:
            report.skipped.append(name)
            continue
        entry = root / target.path(name)
        exists = entry.is_file()
        if exists and not is_generated(target, name, entry.read_text(encoding="utf-8")):
            report.kept.append(name)
            continue
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_bytes(render(target, name, description).encode("utf-8"))
        (report.refreshed if exists else report.created).append(name)
    if previous_stock is not None:
        report.hides_new_stock = sorted(prompts & (stock - previous_stock))
        report.formerly_stock = sorted(prompts & (previous_stock - stock))
    return report
