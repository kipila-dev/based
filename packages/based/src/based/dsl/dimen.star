# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

_Unit = enum("px", "rem")
Unit = struct(
    Px=_Unit("px"),
    Rem=_Unit("rem"),
)

DimensionRecord = record(value=int | float, unit=_Unit)


def Dimension(
    value: int | float,
    unit: _Unit = _Unit("px"),
) -> DimensionRecord:
    """Creates a dimension definition.

    Args:
        value: The numeric value.
        unit: The unit of measure. Defaults to px.
    """
    return DimensionRecord(value=value, unit=unit)


dimen = struct(
    DimensionRecord=DimensionRecord,
    Dimension=Dimension,
    Unit=Unit,
)
