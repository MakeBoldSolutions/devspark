"""Exercise the optional consumer publisher without contacting a live service."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("mkdocs") is None,
    reason="optional consumer publisher: install mkdocs==1.6.1 to exercise the site build",
)


@pytest.fixture
def publication(tmp_path: Path) -> Path:
    starters = ROOT / "templates/documentation"
    (tmp_path / "docs").mkdir()
    shutil.copyfile(starters / "index-template.md", tmp_path / "docs/index.md")
    config = (starters / "mkdocs-template.yml").read_text(encoding="utf-8")
    for key, value in {
        "SITE_NAME": "Operations handbook",
        "SITE_URL": "https://example.invalid/handbook/",
        "REPOSITORY_URL": "https://github.com/example/handbook",
    }.items():
        config = config.replace("{{" + key + "}}", value)
    parsed = yaml.safe_load(config)
    parsed["nav"].append({"Guide": "guide.md"})
    (tmp_path / "mkdocs.yml").write_text(yaml.safe_dump(parsed), encoding="utf-8")
    (tmp_path / "docs/index.md").write_text(
        "# Operations handbook\n\n[Read the guide](guide.md#guide)\n", encoding="utf-8"
    )
    (tmp_path / "docs/guide.md").write_text(
        "# Guide\n\nApproved operating instructions.\n", encoding="utf-8"
    )
    for directory in ("docs/drafts", "docs/internal", ".knowledge"):
        folder = tmp_path / directory
        folder.mkdir(parents=True)
        (folder / "private.md").write_text("# Unapproved private material\n", encoding="utf-8")
    return tmp_path


def build(repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "--strict"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=45,
    )


def test_publisher_builds_project_site_and_excludes_unapproved_content(publication: Path) -> None:
    result = build(publication)
    assert result.returncode == 0, result.stdout + result.stderr
    site = publication / ".site/documentation"
    index = (site / "index.html").read_text(encoding="utf-8")
    guide = (site / "guide/index.html").read_text(encoding="utf-8")
    search = (site / "search/search_index.json").read_text(encoding="utf-8")
    assert 'https://example.invalid/handbook/' in index
    assert 'guide/#guide' in index
    assert 'Approved operating instructions.' in guide
    assert 'Approved operating instructions.' in search
    assert 'Unapproved private material' not in search
    assert not (site / "internal").exists()
    assert not (site / "drafts").exists()
    assert not (site / ".knowledge").exists()


def test_publisher_rejects_a_publishable_document_missing_from_navigation(publication: Path) -> None:
    (publication / "docs/forgotten.md").write_text("# Forgotten document\n", encoding="utf-8")
    result = build(publication)
    assert result.returncode != 0
    assert "forgotten.md" in result.stdout + result.stderr


def test_publisher_rejects_a_broken_document_link(publication: Path) -> None:
    (publication / "docs/guide.md").write_text(
        "# Guide\n\n[Missing reference](missing.md)\n", encoding="utf-8"
    )
    result = build(publication)
    assert result.returncode != 0
    assert "missing.md" in result.stdout + result.stderr
