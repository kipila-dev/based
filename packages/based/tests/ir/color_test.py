# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math
from typing import get_args

import pytest
from based.ir import ColorSpace, ColorValue
from hypothesis import given
from hypothesis import strategies as st

_valid_spaces = get_args(ColorSpace.__value__)


@given(
    components=st.tuples(
        st.floats(allow_nan=False, allow_infinity=False),
        st.floats(allow_nan=False, allow_infinity=False),
        st.floats(allow_nan=False, allow_infinity=False),
    ),
    space=st.sampled_from(_valid_spaces),
)
def test_color_value_accepts_valid_components(components, space):
    color = ColorValue(components, space)
    assert color.components == components
    assert color.space == space
    assert color.alpha == 1.0
    for component in color.components:
        if component == 0.0:
            assert math.copysign(1.0, component) == 1.0


@given(space=st.text().filter(lambda s: s not in _valid_spaces))
def test_color_value_rejects_invalid_space(space):
    with pytest.raises(ValueError, match="space"):
        ColorValue((0.0, 0.0, 0.0), space)


@pytest.mark.parametrize("value", [True, False])
def test_color_value_rejects_bool_component(value):
    with pytest.raises(TypeError, match="bool"):
        ColorValue((value, 0.0, 0.0), "srgb")


@given(value=st.floats(allow_nan=False, allow_infinity=True).filter(math.isinf))
def test_color_value_rejects_inf_component(value):
    with pytest.raises(ValueError, match="infinity"):
        ColorValue((value, 0.0, 0.0), "srgb")


@given(value=st.floats(allow_nan=True, allow_infinity=False).filter(math.isnan))
def test_color_value_rejects_nan_component(value):
    with pytest.raises(ValueError, match="NaN"):
        ColorValue((value, 0.0, 0.0), "srgb")


@given(
    alpha=st.floats(
        min_value=0.0,
        max_value=1.0,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_color_value_accepts_alpha_in_range(alpha):
    color = ColorValue((0.0, 0.0, 0.0), "srgb", alpha=alpha)
    assert color.alpha == alpha


@given(
    alpha=st.floats(allow_nan=False, allow_infinity=False).filter(
        lambda a: a < 0 or a > 1,
    ),
)
def test_color_value_rejects_out_of_range_alpha(alpha):
    with pytest.raises(ValueError, match="alpha"):
        ColorValue((0.0, 0.0, 0.0), "srgb", alpha=alpha)


@pytest.mark.parametrize("value", [True, False])
def test_color_value_rejects_bool_alpha(value):
    with pytest.raises(TypeError, match="bool"):
        ColorValue((0.0, 0.0, 0.0), "srgb", alpha=value)


@given(alpha=st.floats(allow_nan=False, allow_infinity=True).filter(math.isinf))
def test_color_value_rejects_inf_alpha(alpha):
    with pytest.raises(ValueError, match="infinity"):
        ColorValue((0.0, 0.0, 0.0), "srgb", alpha=alpha)


@given(alpha=st.floats(allow_nan=True, allow_infinity=False).filter(math.isnan))
def test_color_value_rejects_nan_alpha(alpha):
    with pytest.raises(ValueError, match="NaN"):
        ColorValue((0.0, 0.0, 0.0), "srgb", alpha=alpha)


def test_color_value_normalizes_negative_zero():
    color = ColorValue((-0.0, 0.0, 1.0), "srgb", alpha=-0.0)
    assert math.copysign(1.0, color.components[0]) == 1.0
    assert math.copysign(1.0, color.alpha) == 1.0
