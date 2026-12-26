# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import math
from dataclasses import dataclass
from typing import Literal, final, get_args

from based.ir.token import TokenNode, TokenValue

__all__ = ["ColorSpace", "ColorTokenNode", "ColorValue"]


type ColorSpace = Literal["display-p3", "oklch", "srgb", "xyz-d65"]


@final
@dataclass(slots=True, frozen=True)
class ColorValue(TokenValue):
    """A color token."""

    components: tuple[float, float, float]
    space: ColorSpace = "srgb"
    alpha: float = 1.0

    def __post_init__(self) -> None:
        for component in self.components:
            self._validate_finite(component)
        object.__setattr__(
            self,
            "components",
            tuple(0.0 if c == 0 else c for c in self.components),
        )

        valid_spaces = get_args(ColorSpace.__value__)
        if self.space not in valid_spaces:
            msg = f"ColorValue space must be one of {valid_spaces}."
            raise ValueError(msg)

        self._validate_finite(self.alpha)
        if not 0 <= self.alpha <= 1:
            msg = "ColorValue alpha must be in [0.0, 1.0]."
            raise ValueError(msg)
        if self.alpha == 0:
            object.__setattr__(self, "alpha", 0.0)

    @staticmethod
    def _validate_finite(value: float) -> None:
        if type(value) is bool:
            msg = "ColorValue does not accept bool."
            raise TypeError(msg)
        if math.isinf(value):
            msg = "ColorValue does not accept infinity."
            raise ValueError(msg)
        if math.isnan(value):
            msg = "ColorValue does not accept NaN."
            raise ValueError(msg)


ColorTokenNode = TokenNode[ColorValue]
