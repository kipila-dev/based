# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
from typing import final, override

from based.codegen.android import ValuesWriter
from based.codegen.model import Color
from based.core.backend import Backend
from based.core.io import MemorySink, WriteSink
from based.ir import ArtifactNode, ColorValue, TargetNode, TokenVariant
from based.ir.utils import get_config


def _write_colors(sink: WriteSink, path: Path, colors: dict[str, ColorValue]) -> None:
    with ValuesWriter(path, sink=sink) as res:
        res.color(**{k: Color.from_value(v) for k, v in colors.items()})


@final
class Android(Backend):
    """Generates Android XML resource files from the build graph."""

    @override
    def codegen(self, target: TargetNode, artifact: ArtifactNode) -> dict[str, bytes]:
        def get_variant(variant: TokenVariant) -> dict[str, ColorValue]:
            color_values: dict[str, ColorValue] = {}
            for token in target.tokens:
                value = token.entry_for(variant)
                if isinstance(value, ColorValue):
                    name = token.path.replace(".", "_")
                    color_values[name] = value
            return color_values

        light = get_variant(TokenVariant("light", "default"))
        dark = get_variant(TokenVariant("dark", "default"))

        sink = MemorySink()
        base_path = Path(artifact.path)
        stem = get_config(artifact.config, "stem", "colors")

        _write_colors(sink, base_path / "values" / f"{stem}.xml", light)
        _write_colors(sink, base_path / "values-night" / f"{stem}.xml", dark)

        return sink.files
