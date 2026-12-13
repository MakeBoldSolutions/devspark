# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Guards how conftest.py spreads the suite: a mistake there silently serializes it or skips tests."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.conftest import in_shard

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "tests.yml"


def test_a_test_without_a_shared_repository_fixture_is_free_to_run_on_any_worker(request: pytest.FixtureRequest) -> None:
    assert request.node.get_closest_marker("xdist_group") is None


def test_every_test_runs_in_exactly_one_shard(request: pytest.FixtureRequest) -> None:
    for item in request.session.items:
        assert sum(in_shard(item, f"{index}/2") for index in (1, 2)) == 1, item.nodeid


def test_ci_runs_every_windows_shard() -> None:
    shards = re.findall(r"os: windows-latest.*shard: \"(\d+)/(\d+)\"", WORKFLOW.read_text(encoding="utf-8"))
    count = int(shards[0][1])
    assert sorted(shards) == [(str(index), str(count)) for index in range(1, count + 1)]
