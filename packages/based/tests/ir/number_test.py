# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math

import pytest
from based.ir import NumberValue
from hypothesis import given
from hypothesis import strategies as st


@given(value=st.floats(allow_nan=False, allow_infinity=False))
def test_number_accepts_finite_float(value: float):
    number = NumberValue(value)
    assert number.value == value
    if value == 0.0:
        assert math.copysign(1.0, number.value) == 1.0


@pytest.mark.parametrize("value", [True, False])
def test_number_rejects_bool(value: bool):  # noqa: FBT001
    with pytest.raises(TypeError, match="bool"):
        NumberValue(value)


@given(value=st.floats(allow_nan=False, allow_infinity=True).filter(math.isinf))
def test_number_rejects_inf(value: float):
    with pytest.raises(ValueError, match="infinity"):
        NumberValue(value)


@given(value=st.floats(allow_nan=True, allow_infinity=False).filter(math.isnan))
def test_number_rejects_nan(value: float):
    with pytest.raises(ValueError, match="NaN"):
        NumberValue(value)
