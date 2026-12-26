# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import re
from typing import final, override

from based.codegen.apple import Appearance, AppleColor, AssetCatalog
from based.codegen.model.color import Color
from based.core.backend import Backend
from based.core.io import MemorySink
from based.ir import ArtifactNode, ColorValue, TargetNode, TokenVariant
from based.ir.utils import get_config


def _appearances(variant: TokenVariant) -> list[Appearance]:
    appearances: list[Appearance] = []
    if variant.contrast == "high":
        appearances.append(Appearance.HighContrast)
    if variant.theme == "dark":
        appearances.append(Appearance.Dark)
    elif variant.contrast == "high":
        appearances.append(Appearance.Light)
    return appearances


def _to_pascal_case(value: str) -> str:
    words = re.split(r"[-_.]+", value)
    return "".join(w.capitalize() for w in words if w)


@final
class Apple(Backend):
    """Generates Apple Asset Catalogs from the build graph."""

    @override
    def codegen(self, target: TargetNode, artifact: ArtifactNode) -> dict[str, bytes]:
        color_tokens = (
            t
            for t in target.tokens
            if all(isinstance(value, ColorValue) for _, value in t.entries)
        )
        sink = MemorySink()

        with AssetCatalog(
            artifact.path,
            get_config(artifact.config, "stem", "Assets"),
            sink=sink,
        ) as catalog:
            for token in color_tokens:
                name = _to_pascal_case(token.path)
                apple_colors = [
                    AppleColor(
                        Color.from_value(value),
                        appearances=_appearances(variant),
                    )
                    for variant, value in token.entries
                ]
                catalog.colorset(name, *apple_colors)

        return sink.files
