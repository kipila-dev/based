# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
from typing import final, override

from based.codegen.compose import ComposeWriter
from based.codegen.model import Color
from based.core.backend import Backend
from based.core.errors import BasedError
from based.core.io import MemorySink
from based.ir import ArtifactNode, ColorValue, TargetNode, TokenVariant
from based.ir.utils import get_config


def _to_colors(nodes: dict[str, ColorValue]) -> dict[str, Color]:
    return {k: Color.from_value(v) for k, v in nodes.items()}


@final
class Compose(Backend):
    """Generates Jetpack Compose Kotlin files from the build graph."""

    @override
    def codegen(self, target: TargetNode, artifact: ArtifactNode) -> dict[str, bytes]:
        package = get_config(artifact.config, "package", "")
        if not package:
            msg = "Compose backend requires 'package' argument."
            raise BasedError(msg)

        sink = MemorySink()
        color_tokens = [
            t
            for t in target.tokens
            if all(isinstance(value, ColorValue) for _, value in t.entries)
        ]

        if not color_tokens:
            return sink.files

        def get_variant(variant: TokenVariant) -> dict[str, ColorValue]:
            result: dict[str, ColorValue] = {}
            for token in color_tokens:
                value = token.entry_for(variant)
                if isinstance(value, ColorValue):
                    name = token.path.replace(".", "_")
                    result[name] = value
            return result

        light_colors = _to_colors(get_variant(TokenVariant("light", "default")))
        dark_colors = _to_colors(get_variant(TokenVariant("dark", "default")))

        stem = get_config(artifact.config, "stem", "Theme")
        path = Path(artifact.path) / f"{stem}.kt"

        with ComposeWriter(path, package=package, sink=sink) as compose:
            if light_colors:
                with compose.object_("LightColors") as light:
                    light.color(**light_colors)
            if dark_colors:
                with compose.object_("DarkColors") as dark:
                    dark.color(**dark_colors)

        return sink.files
