# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math
from dataclasses import dataclass
from typing import Literal, final, get_args

from based.ir.token import TokenNode, TokenValue

__all__ = ["DimensionTokenNode", "DimensionValue", "Unit"]

type Unit = Literal["px", "rem"]


@final
@dataclass(slots=True, frozen=True)
class DimensionValue(TokenValue):
    """A dimension token."""

    value: float
    unit: Unit

    def __post_init__(self) -> None:
        if type(self.value) is bool:
            msg = "DimensionValue does not accept bool."
            raise TypeError(msg)
        if math.isinf(self.value):
            msg = "DimensionValue does not accept infinity."
            raise ValueError(msg)
        if math.isnan(self.value):
            msg = "DimensionValue does not accept NaN."
            raise ValueError(msg)

        if self.value == 0:
            object.__setattr__(self, "value", 0.0)

        valid_units = get_args(Unit.__value__)
        if self.unit not in valid_units:
            msg = f"DimensionValue unit must be one of {valid_units}."
            raise ValueError(msg)


DimensionTokenNode = TokenNode[DimensionValue]
