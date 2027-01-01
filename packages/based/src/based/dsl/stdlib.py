# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import dataclasses
from collections.abc import Callable
from typing import Any

from based.core.context import context
from based.core.dsl import Module
from based.core.errors import BasedValidationError
from based.ir import BuildGraph, TargetNode
from based.ir.span import SourceSpan

__all__ = ["module"]

module = (
    Module(name="stdlib", priority=-999)
    .export_starlark(
        package=__name__,
        resource_name="token.star",
    )
    .export_starlark(
        package=__name__,
        resource_name="stdlib.star",
    )
)


@module.export(name="_internal_create_target")
def create_target(target_id: str, span: dict[str, Any] | None) -> None:
    if context.graph.target_for(target_id) is not None:
        msg = f"Duplicate target: '{target_id}'."
        raise BasedValidationError(msg)
    parsed = SourceSpan(**span) if span is not None else None
    context.graph = dataclasses.replace(
        context.graph,
        targets=(
            *context.graph.targets,
            (target_id, TargetNode(id=target_id, span=parsed)),
        ),
    )


@module.export(name="_internal_target_set_tokens")
def target_set_tokens(target_id: str, tokens: list[dict[str, object]]) -> None:
    context.graph = _update_target(
        target_id,
        lambda t: dataclasses.replace(t, tokens=(*t.tokens, *tokens)),
    )


@module.export(name="_internal_target_set_artifacts")
def target_set_artifacts(target_id: str, artifacts: list[dict[str, object]]) -> None:
    context.graph = _update_target(
        target_id,
        lambda t: dataclasses.replace(t, artifacts=(*t.artifacts, *artifacts)),
    )


def _update_target(
    target_id: str,
    update: Callable[[TargetNode], TargetNode],
) -> BuildGraph:
    graph = context.graph
    if graph.target_for(target_id) is None:
        msg = f"Invalid target: '{target_id}'."
        raise BasedValidationError(msg)

    targets = tuple(
        (tid, update(target) if tid == target_id else target)
        for tid, target in graph.targets
    )
    return dataclasses.replace(graph, targets=targets)
