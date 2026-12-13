# DevSpark - (c) 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com
"""Guards the worker grouping in conftest.py: one mistake there silently serializes the suite."""

from __future__ import annotations

import pytest


def test_a_test_without_a_shared_repository_fixture_is_free_to_run_on_any_worker(request: pytest.FixtureRequest) -> None:
    assert request.node.get_closest_marker("xdist_group") is None
