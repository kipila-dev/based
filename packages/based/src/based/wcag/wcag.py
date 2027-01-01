# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from collections.abc import Generator
from typing import TypeGuard, final, override

import coloraide

from based.core.errors import BasedValidationError
from based.core.pas import Pass
from based.ir import BuildGraph, TargetNode
from based.ir.color import ColorValue
from based.ir.token import TokenNode, TokenVariant
from based.wcag.models import ContrastNode, Level, Role

__all__ = ["WCAGValidation"]

_WCAG_THRESHOLDS: dict[tuple[Role, Level], float] = {
    ("text", "aa"): 4.5,
    ("text", "aaa"): 7.0,
    ("large_text", "aa"): 3.0,
    ("large_text", "aaa"): 4.5,
    ("non_text", "aa"): 3.0,
    ("non_text", "aaa"): 3.0,
}


def _is_color_token(token: TokenNode) -> TypeGuard[TokenNode[ColorValue]]:
    return all(isinstance(value, ColorValue) for _, value in token.entries)


def _walk_wcag_tokens(
    graph: BuildGraph,
) -> Generator[tuple[TargetNode, TokenNode[ColorValue], list[ContrastNode]]]:
    for _, target in graph.targets:
        for token in target.tokens:
            if not _is_color_token(token):
                continue
            wcag_nodes = [n for n in token.annotations if isinstance(n, ContrastNode)]
            if wcag_nodes:
                yield target, token, wcag_nodes


def _resolve(token: TokenNode[ColorValue], variant: TokenVariant) -> ColorValue:
    candidates = [
        variant,
        TokenVariant(theme=variant.theme, contrast="default"),
        TokenVariant(theme="light", contrast="default"),
    ]
    for candidate in dict.fromkeys(candidates):
        value = token.entry_for(candidate)
        if value is not None:
            return value
    msg = f"Token {token.path!r} has no value for variant {variant!r}"
    raise BasedValidationError(msg)


def _to_coloraide_color(node: ColorValue) -> coloraide.Color:
    return coloraide.Color(node.space, node.components, node.alpha)


def _validate_contrast(
    target: TargetNode,
    token: TokenNode[ColorValue],
    contrast: ContrastNode,
) -> list[BasedValidationError]:
    errors: list[BasedValidationError] = []

    variants = {key for key, _ in token.entries} | {
        key for key, _ in contrast.token.entries
    }
    required_contrast = _WCAG_THRESHOLDS[(contrast.role, contrast.level)]

    for variant in sorted(variants):
        token_color = _to_coloraide_color(_resolve(token, variant))
        contrast_color = _to_coloraide_color(_resolve(contrast.token, variant))
        contrast_ratio = token_color.contrast(contrast_color, "wcag21")

        if contrast_ratio < required_contrast:
            msg = (
                f"{target.id}: WCAG {contrast.level.upper()} contrast failure "
                f"({contrast.role}, {variant.theme}/{variant.contrast}): "
                f"'{token.path}' against '{contrast.token.path}' "
                f"is {contrast_ratio:.2f}:1, requires ≥ {required_contrast:.1f}:1"
            )
            errors.append(BasedValidationError(msg, span=contrast.span))

    return errors


@final
class WCAGValidation(Pass):
    """Validates contrast ratios for tokens with WCAG annotations."""

    @override
    def run(self, graph: BuildGraph) -> BuildGraph:
        errors: list[BasedValidationError] = []

        for target, token, wcag_nodes in _walk_wcag_tokens(graph):
            for node in wcag_nodes:
                errors.extend(_validate_contrast(target, token, node))

        if errors:
            msg = "WCAG validation failed"
            raise ExceptionGroup(msg, errors)

        return graph
