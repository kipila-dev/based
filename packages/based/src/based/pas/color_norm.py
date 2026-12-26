# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import dataclasses
from typing import final, override

import coloraide

from based.core.pas import Pass
from based.ir import BuildGraph, ColorValue
from based.ir.utils import walk_build_graph

__all__ = ["ColorCanonicalizer"]


def _normalize_color_node(node: object) -> object:
    if not isinstance(node, ColorValue) or node.space == "xyz-d65":
        # Not a color or already normalized.
        return node

    color = coloraide.Color(
        node.space,
        node.components,
        alpha=node.alpha,
    ).convert("xyz-d65")

    components = color.coords()

    changes = {
        "components": (components[0], components[1], components[2]),
        "alpha": color.alpha(),
        "space": "xyz-d65",
    }

    return dataclasses.replace(node, **changes)


@final
class ColorCanonicalizer(Pass):
    """Normalizes all color nodes in the build graph into xyz-d65 color space."""

    @override
    def run(self, graph: BuildGraph) -> BuildGraph:
        return walk_build_graph(graph, _normalize_color_node)
