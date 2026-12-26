# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import pytest
from based.ir import BuildGraph, TargetNode


def _target(target_id: str) -> TargetNode:
    return TargetNode(id=target_id)


def _graph(*target_ids: str) -> BuildGraph:
    return BuildGraph(
        targets=tuple((target_id, _target(target_id)) for target_id in target_ids),
    )


def test_empty_graph_has_no_targets():
    graph = BuildGraph()
    assert graph.targets == ()
    assert graph.target_for("anything") is None


def test_target_for_returns_matching_target():
    targets = {tid: TargetNode(id=tid) for tid in ("gamma", "alpha", "beta")}
    graph = BuildGraph(targets=tuple(targets.items()))
    for target_id, target in targets.items():
        assert graph.target_for(target_id) is target


def test_target_for_returns_none_for_unknown_id():
    graph = _graph("alpha", "beta")
    assert graph.target_for("gamma") is None


def test_targets_stable_order():
    graph = _graph("gamma", "alpha", "beta")
    assert [key for key, _ in graph.targets] == ["alpha", "beta", "gamma"]


@pytest.mark.parametrize(
    "target_ids",
    [
        ("alpha", "alpha"),
        ("alpha", "beta", "alpha"),
        ("alpha", "beta", "gamma", "beta"),
    ],
)
def test_duplicate_target_ids_are_rejected(target_ids):
    with pytest.raises(ValueError, match="duplicate"):
        _graph(*target_ids)


def test_target_key_must_match_target_id():
    with pytest.raises(ValueError, match="does not match"):
        BuildGraph(targets=(("alpha", TargetNode(id="beta")),))
