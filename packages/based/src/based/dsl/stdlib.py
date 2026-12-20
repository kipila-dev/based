# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import dataclasses

from based.core.context import context
from based.core.dsl import Module
from based.core.errors import BasedValidationError
from based.ir import TargetNode, artifact_adapter, token_adapter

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
def create_target(target_id: str) -> None:
    new_target = TargetNode(id=target_id)
    if target_id in context.graph.targets:
        msg = f"Duplicate target: {target_id}"
        raise BasedValidationError(msg)
    updated_targets = {**context.graph.targets, target_id: new_target}
    context.graph = dataclasses.replace(context.graph, targets=updated_targets)


@module.export(name="_internal_target_set_tokens")
def target_set_tokens(target_id: str, tokens: list[dict[str, object]]) -> None:
    try:
        target = context.graph.targets[target_id]
    except LookupError:
        msg = f"Invalid target: {target_id}"
        raise BasedValidationError(msg) from None
    updated_tokens = dict(target.tokens)
    for token in tokens:
        new_token = token_adapter.validate_python(token)
        updated_tokens[new_token.name] = new_token
    updated_target = dataclasses.replace(target, tokens=updated_tokens)
    updated_targets = {**context.graph.targets, target_id: updated_target}
    context.graph = dataclasses.replace(context.graph, targets=updated_targets)


@module.export(name="_internal_target_set_artifacts")
def target_set_artifacts(target_id: str, artifacts: list[dict[str, object]]) -> None:
    try:
        target = context.graph.targets[target_id]
    except LookupError:
        msg = f"Invalid target: {target_id}"
        raise BasedValidationError(msg) from None
    validated = [artifact_adapter.validate_python(artifact) for artifact in artifacts]
    updated_target = dataclasses.replace(
        target,
        artifacts=(*target.artifacts, *validated),
    )
    updated_targets = {**context.graph.targets, target_id: updated_target}
    context.graph = dataclasses.replace(context.graph, targets=updated_targets)
