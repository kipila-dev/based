# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import itertools
from dataclasses import dataclass
from typing import final, get_args

import pytest
from based.ir import Contrast, Theme, TokenNode, TokenValue, TokenVariant
from based.ir.span import SourceSpan
from hypothesis import given
from hypothesis import strategies as st

_valid_themes = get_args(Theme.__value__)
_valid_contrasts = get_args(Contrast.__value__)


@final
@dataclass(slots=True, frozen=True)
class _DummyValue(TokenValue):
    value: str = ""


def test_token_value_rejects_direct_instantiation():
    with pytest.raises(TypeError, match="cannot be instantiated"):
        TokenValue()


@pytest.mark.parametrize(
    ("theme", "contrast"),
    tuple(itertools.product(_valid_themes, _valid_contrasts)),
)
def test_token_variant_accepts_valid_theme_and_contrast(
    theme: Theme,
    contrast: Contrast,
):
    variant = TokenVariant(theme, contrast)
    assert variant.theme == theme
    assert variant.contrast == contrast


@given(
    theme=st.text().filter(lambda t: t not in _valid_themes),
    contrast=st.sampled_from(_valid_contrasts),
)
def test_token_variant_rejects_invalid_theme(theme, contrast):
    with pytest.raises(ValueError, match="theme"):
        TokenVariant(theme, contrast)


@given(
    theme=st.sampled_from(_valid_themes),
    contrast=st.text().filter(lambda c: c not in _valid_contrasts),
)
def test_token_variant_rejects_invalid_contrast(theme, contrast):
    with pytest.raises(ValueError, match="contrast"):
        TokenVariant(theme, contrast)


@pytest.mark.parametrize(
    "path",
    [
        "a",
        "9",
        "color",
        "color.primary",
        "brand.surface.background",
        "Token1.v2",
    ],
)
def test_token_node_accepts_valid_path(path: str):
    token = TokenNode(path, ((TokenVariant(), _DummyValue()),))
    assert token.path == path


@pytest.mark.parametrize(
    "path",
    [
        "",
        " ",
        ".",
        ".color",
        "color.",
        "color..primary",
        "color-primary",
        "color_primary",
        "color/primary",
        "🗿",
    ],
)
def test_token_node_rejects_invalid_path(path: str):
    with pytest.raises(ValueError, match="path"):
        TokenNode(path, ((TokenVariant(), _DummyValue()),))


def test_token_node_rejects_zero_entries():
    with pytest.raises(ValueError, match="at least one"):
        TokenNode("primary", ())


def test_token_node_rejects_duplicate_variants():
    with pytest.raises(ValueError, match="duplicate variants"):
        TokenNode(
            "primary",
            ((TokenVariant(), _DummyValue()), (TokenVariant(), _DummyValue())),
        )


def test_token_node_entry_for_returns_entry_or_none():
    token = TokenNode(
        "primary",
        (
            (TokenVariant("light", "default"), _DummyValue("light_default")),
            (TokenVariant("dark", "default"), _DummyValue("dark_default")),
        ),
    )

    assert (entry := token.entry_for(TokenVariant("light", "default"))) is not None
    assert entry.value == "light_default"

    assert (entry := token.entry_for(TokenVariant("dark", "default"))) is not None
    assert entry.value == "dark_default"

    assert token.entry_for(TokenVariant("dark", "high")) is None


@given(perm=st.permutations(tuple(itertools.product(_valid_themes, _valid_contrasts))))
def test_token_node_normalizes_entry_order(perm: tuple[tuple[Theme, Contrast]]):
    variants = tuple(TokenVariant(theme, contrast) for theme, contrast in perm)
    values = {v: _DummyValue(f"{v.theme}_{v.contrast}") for v in variants}
    entries = tuple((v, values[v]) for v in variants)

    node = TokenNode("color.primary", entries)
    expected_entries = tuple(sorted(entries, key=lambda pair: pair[0]))

    assert node.entries == expected_entries
    for variant, value in expected_entries:
        assert node.entry_for(variant) is value


def test_token_node_span_excluded_from_equality_and_hash():
    plain = TokenNode(
        "primary",
        ((TokenVariant(), _DummyValue()),),
    )
    with_span = TokenNode(
        "primary",
        ((TokenVariant(), _DummyValue()),),
        span=SourceSpan("build.based", 0, 0, 0, 0),
    )
    assert plain == with_span
    assert hash(plain) == hash(with_span)
