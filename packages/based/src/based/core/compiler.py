# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING

from based.core.frontend import evaluate
from based.core.result import CompilationResult, codegen
from based.pas.color_norm import ColorCanonicalizer
from based.pas.resolver import DictResolver
from based.pas.validation import (
    ArtifactValidation,
    PlatformSupport,
    TargetFilter,
    TargetValidation,
    TokenNameValidator,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from based.core.environment import Environment
    from based.core.pas import Pass
    from based.core.source import BuildSource

__all__ = ["compile_source", "standard_pipeline"]


def standard_pipeline(
    env: Environment,
    targets: list[str] | None = None,
) -> Sequence[Pass]:
    """Returns the standard pipeline configuration."""
    return [
        TargetFilter(targets),
        DictResolver(env),
        ColorCanonicalizer(),
        *env.passes,
        TargetValidation(),
        PlatformSupport(env),
        ArtifactValidation(),
        TokenNameValidator(),
    ]


def compile_source(
    env: Environment,
    build_source: BuildSource,
    pipeline: Sequence[Pass],
) -> CompilationResult:
    """Evaluates the build script, runs the pass pipeline, and runs code generation."""
    graph = evaluate(env, build_source)

    for pas in pipeline:
        graph = graph | pas

    return codegen(env, graph)
