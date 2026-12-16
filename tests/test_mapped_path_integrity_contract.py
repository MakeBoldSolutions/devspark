# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""`knowledge-integrity.py` reports flat-document claims that match nothing in the repository."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_knowledge_integrity_contract import _findings_by_category, _run, _write_doc


@pytest.mark.parametrize("field", ["appliesTo", "source_of_truth"])
@pytest.mark.parametrize("claim", ["src/gone.py", "src/gone/**", "lib/*.ts"])
def test_a_claim_matching_nothing_is_advisory(field: str, claim: str, tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    _write_doc(tmp_path, ".knowledge/architecture/app.md", extra={field: ["src/app.py", claim]})

    code, payload = _run(tmp_path)

    findings = _findings_by_category(payload, "missing-mapping")
    assert [f["subject"] for f in findings] == [f"app:{claim}"]
    assert findings[0]["evidence"][1] == {"type": "missing-path", "field": field, "pattern": claim}
    assert (code, payload["SUMMARY"]["hard_failures"]) == (0, 0)


def test_files_directories_globs_and_urls_that_resolve_are_accepted(tmp_path: Path) -> None:
    (tmp_path / "src" / "api").mkdir(parents=True)
    (tmp_path / "src" / "api" / "app.py").write_text("x = 1\n", encoding="utf-8")
    claims = ["src/api/app.py", "src/api", "src/api/", "src/**", "src/**/*.py", "https://example.com/spec"]
    _write_doc(tmp_path, ".knowledge/architecture/app.md", extra={"appliesTo": claims})

    _code, payload = _run(tmp_path)

    assert _findings_by_category(payload, "missing-mapping") == []
