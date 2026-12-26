# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math
from dataclasses import dataclass
from typing import final

from based.ir.token import TokenNode, TokenValue

__all__ = ["NumberTokenNode", "NumberValue"]


@final
@dataclass(slots=True, frozen=True)
class NumberValue(TokenValue):
    """A number token."""

    value: float

    def __post_init__(self) -> None:
        if type(self.value) is bool:
            msg = "NumberValue does not accept bool."
            raise TypeError(msg)
        if math.isinf(self.value):
            msg = "NumberValue does not accept infinity."
            raise ValueError(msg)
        if math.isnan(self.value):
            msg = "NumberValue does not accept NaN."
            raise ValueError(msg)

        if self.value == 0:
            object.__setattr__(self, "value", 0.0)


NumberTokenNode = TokenNode[NumberValue]
