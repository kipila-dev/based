# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from collections.abc import Callable, Mapping
from textwrap import dedent

import pytest
from based.core.environment import Environment
from based.core.frontend import evaluate
from based.core.source import DictBuildSource
from based.ir import BuildGraph
from based.ir.span import SourceSpan
from based.pas.resolver import DictResolver
from based.wcag.models import ContrastNode


@pytest.fixture
def build_graph(env: Environment) -> Callable[[Mapping[str, str | bytes]], BuildGraph]:
    def build(files: Mapping[str, str | bytes]) -> BuildGraph:
        build_source = DictBuildSource(files)
        resolver = DictResolver(env)
        return evaluate(env, build_source) | resolver

    return build


def test_factories_capture_call_site(
    build_graph: Callable[[Mapping[str, str | bytes]], BuildGraph],
) -> None:
    build_based = dedent("""\
        load("color", "Color")
        load("wcag", "wcag")

        background = Token("background", Color("#FFFFFF"))
        primary = Token(
            "primary",
            light=Color("#EEEEEE"),
            annotations=wcag.contrast(background),
        )

        target(
            id="acme",
            tokens=[background, primary],
            artifacts=[Artifact("css", "dist/css")],
        )
        """)

    graph = build_graph({"build.based": build_based})

    target_id, target = graph.targets[0]
    assert target_id == "acme"
    assert target.span == SourceSpan("build.based", 11, 1, 15, 2)

    by_path = {t.path: t for t in target.tokens}
    assert by_path["background"].span == SourceSpan("build.based", 4, 14, 4, 51)
    assert by_path["primary"].span == SourceSpan("build.based", 5, 11, 9, 2)

    contrast = next(
        a for a in by_path["primary"].annotations if isinstance(a, ContrastNode)
    )
    assert contrast.span == SourceSpan("build.based", 8, 17, 8, 42)

    artifact = target.artifacts[0]
    assert artifact.span == SourceSpan("build.based", 14, 16, 14, 43)


def test_multi_file_points_to_defining_file(
    build_graph: Callable[[Mapping[str, str | bytes]], BuildGraph],
) -> None:
    lib_based = dedent("""\
        load("color", "Color")
        load("wcag", "wcag")
        load("stdlib", "Token")

        background = Token("background", Color("#FFFFFF"))
        primary = Token(
            "primary",
            light=Color("#EEEEEE"),
            annotations=wcag.contrast(background),
        )
        """)
    build_based = dedent("""\
        load("lib.based", "background", "primary")

        target(
            id="acme",
            tokens=[background, primary],
            artifacts=[Artifact("css", "dist/css")],
        )
        """)

    graph = build_graph({"build.based": build_based, "lib.based": lib_based})

    target_id, target = graph.targets[0]
    assert target_id == "acme"
    assert target.span == SourceSpan("build.based", 3, 1, 7, 2)

    by_path = {t.path: t for t in target.tokens}
    assert by_path["background"].span == SourceSpan("lib.based", 5, 14, 5, 51)
    assert by_path["primary"].span == SourceSpan("lib.based", 6, 11, 10, 2)

    contrast = next(
        a for a in by_path["primary"].annotations if isinstance(a, ContrastNode)
    )
    assert contrast.span == SourceSpan("lib.based", 9, 17, 9, 42)

    artifact = target.artifacts[0]
    assert artifact.span == SourceSpan("build.based", 6, 16, 6, 43)
