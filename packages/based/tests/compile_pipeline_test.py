# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import pytest
from based.core.compiler import compile_source, standard_pipeline
from based.core.environment import Environment
from based.core.errors import BasedError
from based.core.loader import load_plugins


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
    result = compile_source(_SOURCE, env, standard_pipeline(env, None))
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
    result = compile_source(_MULTI_TARGET_SOURCE, env, standard_pipeline(env, None))

    assert set(result.outputs) == {"alpha", "beta"}
    assert "dist/alpha/css/tokens.css" in result.outputs["alpha"]["css"]
    assert "dist/beta/css/tokens.css" in result.outputs["beta"]["css"]


def test_pipeline_can_restrict_targets(env: Environment) -> None:
    result = compile_source(
        _MULTI_TARGET_SOURCE,
        env,
        standard_pipeline(env, ["beta"]),
    )

    assert set(result.outputs) == {"beta"}


def test_pipeline_rejects_unknown_target(env: Environment) -> None:
    with pytest.raises(BasedError, match="Unknown target"):
        compile_source(_MULTI_TARGET_SOURCE, env, standard_pipeline(env, ["gamma"]))
