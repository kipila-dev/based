# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import re
from collections.abc import Callable
from textwrap import dedent

import pytest
from based.core.environment import Environment
from based.core.frontend import evaluate
from based.core.source import BUILD_FILE_NAME, DictBuildSource
from based.ir import ArtifactNode, BuildGraph, ColorValue, TargetNode, TokenNode
from based.ir.token import TokenVariant
from based.pas.resolver import DictResolver
from based.wcag.models import ContrastNode

_first_frame_re = re.compile(r"^\*\s+(.+):(\d+), in ")


def _first_frame(provenance: str) -> tuple[str, int]:
    match = _first_frame_re.match(provenance.splitlines()[1].strip())
    assert match is not None
    return match.group(1), int(match.group(2))


def _captured_source_line(provenance: str) -> str:
    return provenance.splitlines()[2].strip()


@pytest.fixture
def build_graph(env: Environment) -> Callable[[dict[str, str]], BuildGraph]:
    def build(files: dict[str, str]) -> BuildGraph:
        return evaluate(env, DictBuildSource(files)) | DictResolver(env)

    return build


def test_factories_capture_call_site(
    build_graph: Callable[[dict[str, str]], BuildGraph],
) -> None:
    source = dedent("""\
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
    graph = build_graph({BUILD_FILE_NAME: source})
    lines = source.splitlines()
    (target_id, target) = graph.targets[0]
    assert target_id == "acme"
    assert _first_frame(target.provenance or "") == (BUILD_FILE_NAME, 11)
    assert _captured_source_line(target.provenance or "") == lines[10].strip()

    by_path = {t.path: t for t in target.tokens}
    assert _first_frame(by_path["background"].provenance or "") == (BUILD_FILE_NAME, 4)
    assert (
        _captured_source_line(by_path["background"].provenance or "")
        == lines[3].strip()
    )
    assert _first_frame(by_path["primary"].provenance or "") == (BUILD_FILE_NAME, 5)
    assert (
        _captured_source_line(by_path["primary"].provenance or "") == lines[4].strip()
    )

    (annotation,) = [
        a for a in by_path["primary"].annotations if isinstance(a, ContrastNode)
    ]
    assert _first_frame(annotation.provenance or "") == (BUILD_FILE_NAME, 8)
    assert _captured_source_line(annotation.provenance or "") == lines[7].strip()

    (artifact,) = target.artifacts
    assert _first_frame(artifact.provenance or "") == (BUILD_FILE_NAME, 14)
    assert _captured_source_line(artifact.provenance or "") == lines[13].strip()


def test_multi_file_points_to_defining_file(
    build_graph: Callable[[dict[str, str]], BuildGraph],
) -> None:
    lib = dedent("""\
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
    main = dedent("""\
        load("lib.based", "background", "primary")

        target(
            id="acme",
            tokens=[background, primary],
            artifacts=[Artifact("css", "dist/css")],
        )
        """)
    graph = build_graph({BUILD_FILE_NAME: main, "lib.based": lib})
    target = graph.targets[0][1]
    by_path = {t.path: t for t in target.tokens}
    assert _first_frame(by_path["background"].provenance or "") == ("lib.based", 5)
    assert _first_frame(by_path["primary"].provenance or "") == ("lib.based", 6)
    (annotation,) = [
        a for a in by_path["primary"].annotations if isinstance(a, ContrastNode)
    ]
    assert _first_frame(annotation.provenance or "") == ("lib.based", 9)
    assert _first_frame(target.provenance or "") == (BUILD_FILE_NAME, 3)
    assert _first_frame(target.artifacts[0].provenance or "") == (BUILD_FILE_NAME, 6)


@pytest.mark.parametrize(
    ("make", "make_with_provenance"),
    [
        (
            lambda: TargetNode(id="acme"),
            lambda: TargetNode(id="acme", provenance="build.based:6"),
        ),
        (
            lambda: ArtifactNode(platform="css", path="dist"),
            lambda: ArtifactNode(
                platform="css",
                path="dist",
                provenance="build.based:9",
            ),
        ),
        (
            lambda: TokenNode(
                "primary",
                ((TokenVariant(), ColorValue((0.5, 0.1, 0.2))),),
            ),
            lambda: TokenNode(
                "primary",
                ((TokenVariant(), ColorValue((0.5, 0.1, 0.2))),),
                provenance="build.based:4",
            ),
        ),
        (
            lambda: ContrastNode(
                token=TokenNode(
                    "background",
                    ((TokenVariant(), ColorValue((1.0, 1.0, 1.0))),),
                ),
            ),
            lambda: ContrastNode(
                token=TokenNode(
                    "background",
                    ((TokenVariant(), ColorValue((1.0, 1.0, 1.0))),),
                ),
                provenance="build.based:8",
            ),
        ),
    ],
    ids=["TargetNode", "ArtifactNode", "TokenNode", "ContrastNode"],
)
def test_provenance_excluded_from_equality_and_hash(
    make: Callable[[], object],
    make_with_provenance: Callable[[], object],
) -> None:
    plain = make()
    with_provenance = make_with_provenance()
    assert plain == with_provenance
    assert hash(plain) == hash(with_provenance)
