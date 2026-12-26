# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math
from typing import get_args

import pytest
from based.ir import DimensionValue
from based.ir.dimension import Unit
from hypothesis import given
from hypothesis import strategies as st

_valid_units = get_args(Unit.__value__)


@given(value=st.floats(allow_nan=False, allow_infinity=False))
def test_dimension_accepts_finite_float(value: float):
    dimension = DimensionValue(value, "px")
    assert dimension.value == value
    if value == 0.0:
        assert math.copysign(1.0, dimension.value) == 1.0


@pytest.mark.parametrize("value", [True, False])
def test_dimension_rejects_bool(value: bool):  # noqa: FBT001
    with pytest.raises(TypeError, match="bool"):
        DimensionValue(value, "px")


@given(value=st.floats(allow_nan=False, allow_infinity=True).filter(math.isinf))
def test_dimension_rejects_inf(value: float):
    with pytest.raises(ValueError, match="infinity"):
        DimensionValue(value, "px")


@given(value=st.floats(allow_nan=True, allow_infinity=False).filter(math.isnan))
def test_dimension_rejects_nan(value: float):
    with pytest.raises(ValueError, match="NaN"):
        DimensionValue(value, "px")


@pytest.mark.parametrize("unit", _valid_units)
def test_dimension_accepts_valid_unit(unit: Unit):
    dimension = DimensionValue(1, unit)
    assert dimension.unit == unit


@given(unit=st.text().filter(lambda u: u not in _valid_units))
def test_dimension_rejects_invalid_unit(unit):
    with pytest.raises(ValueError, match="unit"):
        DimensionValue(1, unit)
