# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import pytest
from based.core.compiler import compile_source, standard_pipeline
from based.core.environment import Environment
from based.core.errors import BasedError, BasedSourceLoadError
from based.core.loader import load_plugins
from based.core.source import BUILD_FILE_NAME, DictBuildSource


@pytest.fixture(scope="module")
def env() -> Environment:
    return Environment(*load_plugins())


_SOURCE = """\
palette = struct(primary=color.Oklch(0.5, 0.134, 242.749))
tokens = [
    Token("primary", light=palette.primary),
    Token("button.primary", light=palette.primary),
]
target(
    id="acme",
    tokens=tokens,
    artifacts=[
        Artifact("css", "dist/acme/css"),
        Artifact("android", "dist/acme/android"),
        Artifact("apple", "dist/acme/apple"),
        Artifact("compose", "dist/acme/compose", package="com.acme.theme")
    ]
)
"""

_EXPECTED: list[tuple[str, str, list[str]]] = [
    (
        "css",
        "dist/acme/css/tokens.css",
        [
            "--color-primary: rgb(0 105 168);",
            "--color-button-primary: rgb(0 105 168);",
            "oklch(0.5 0.134 242.749)",
        ],
    ),
    (
        "android",
        "dist/acme/android/values/colors.xml",
        [
            '<color name="primary">#FF0069A8</color>',
            '<color name="button_primary">#FF0069A8</color>',
        ],
    ),
    (
        "apple",
        "dist/acme/apple/Assets.xcassets/Primary.colorset/Contents.json",
        ['"color-space": "srgb"', '"color-space": "display-p3"'],
    ),
    (
        "apple",
        "dist/acme/apple/Assets.xcassets/ButtonPrimary.colorset/Contents.json",
        ['"color-space": "srgb"', '"color-space": "display-p3"'],
    ),
    (
        "compose",
        "dist/acme/compose/Theme.kt",
        [
            "package com.acme.theme",
            "val primary: Color",
            "val button_primary: Color",
        ],
    ),
]


def test_compiles_all_expected_outputs(env: Environment) -> None:
    build_source = DictBuildSource({BUILD_FILE_NAME: _SOURCE})
    result = compile_source(env, build_source, standard_pipeline(env, None))
    outputs = result.outputs["acme"]

    for platform, path, markers in _EXPECTED:
        assert platform in outputs
        assert path in outputs[platform]
        text = outputs[platform][path].decode("utf-8")
        for marker in markers:
            assert marker in text


_MULTI_TARGET_SOURCE = """\
target(id="alpha", tokens=[Token("primary", light=color.Srgb(1, 0, 0))],
       artifacts=[Artifact("css", "dist/alpha/css")])
target(id="beta", tokens=[Token("primary", light=color.Srgb(1, 0, 0))],
       artifacts=[Artifact("css", "dist/beta/css")])
"""


def test_multiple_targets_compile_independently(env: Environment) -> None:
    build_source = DictBuildSource({BUILD_FILE_NAME: _MULTI_TARGET_SOURCE})
    result = compile_source(env, build_source, standard_pipeline(env, None))

    assert set(result.outputs) == {"alpha", "beta"}
    assert "dist/alpha/css/tokens.css" in result.outputs["alpha"]["css"]
    assert "dist/beta/css/tokens.css" in result.outputs["beta"]["css"]


def test_pipeline_can_restrict_targets(env: Environment) -> None:
    build_source = DictBuildSource({BUILD_FILE_NAME: _MULTI_TARGET_SOURCE})
    result = compile_source(env, build_source, standard_pipeline(env, ["beta"]))

    assert set(result.outputs) == {"beta"}


def test_pipeline_rejects_unknown_target(env: Environment) -> None:
    build_source = DictBuildSource({BUILD_FILE_NAME: _MULTI_TARGET_SOURCE})
    with pytest.raises(BasedError, match="Unknown target"):
        compile_source(env, build_source, standard_pipeline(env, ["gamma"]))


_BASE = "red = (1.0, 0.0, 0.0)"
_LIB = """\
load("base.based", "red")
primary = struct(r=red[0], g=red[1], b=red[2])
"""
_BUILD_WITH_LOAD = """\
load("lib.based", "primary")
target(
    id="acme",
    tokens=[Token("primary", light=color.Srgb(primary.r, primary.g, primary.b))],
    artifacts=[Artifact("css", "dist/acme/css")],
)
"""


def test_build_script_loads_transitive_files(env: Environment) -> None:
    build_source = DictBuildSource(
        {
            "base.based": _BASE,
            "lib.based": _LIB,
            BUILD_FILE_NAME: _BUILD_WITH_LOAD,
        },
    )
    result = compile_source(env, build_source, standard_pipeline(env, None))

    outputs = result.outputs["acme"]["css"]
    assert "dist/acme/css/tokens.css" in outputs
    text = outputs["dist/acme/css/tokens.css"].decode("utf-8")
    assert "--color-primary: rgb(255 0 0);" in text


def test_circular_load_is_rejected(env: Environment) -> None:
    build_source = DictBuildSource(
        {
            "a.based": 'load("b.based", "y")\nx = 1',
            "b.based": 'load("a.based", "z")\ny = 1',
            BUILD_FILE_NAME: 'load("a.based", "x")',
        },
    )
    with pytest.raises(BasedSourceLoadError, match="Circular load"):
        compile_source(env, build_source, standard_pipeline(env, None))


def test_aliased_circular_load_is_rejected(env: Environment) -> None:
    build_source = DictBuildSource(
        {
            "a.based": 'load("b.based", "y")\nx = 1',
            "b.based": 'load("a.based", "z")\ny = 1',
            BUILD_FILE_NAME: 'load("./a.based", "x")',
        },
    )
    with pytest.raises(
        BasedSourceLoadError,
        match=r"Circular load detected: a.based -> b.based -> a.based",
    ):
        compile_source(env, build_source, standard_pipeline(env, None))


_SHARED = "shared = 1.0\n"
_DIAMOND_A = """\
load("d.based", "shared")
x = (shared, 0, 0)
"""
_DIAMOND_B = """\
load("d.based", "shared")
y = (shared, 0, 0)
"""
_DIAMOND_BUILD = """\
load("a.based", "x")
load("b.based", "y")
target(
    id="acme",
    tokens=[Token("primary", light=color.Srgb(x[0], x[1], x[2]))],
    artifacts=[Artifact("css", "dist/acme/css")],
)
"""


def test_diamond_load_is_not_rejected(env: Environment) -> None:
    build_source = DictBuildSource(
        {
            "d.based": _SHARED,
            "a.based": _DIAMOND_A,
            "b.based": _DIAMOND_B,
            BUILD_FILE_NAME: _DIAMOND_BUILD,
        },
    )
    result = compile_source(env, build_source, standard_pipeline(env, None))

    outputs = result.outputs["acme"]["css"]
    assert "dist/acme/css/tokens.css" in outputs
    text = outputs["dist/acme/css/tokens.css"].decode("utf-8")
    assert "--color-primary: rgb(255 0 0);" in text
