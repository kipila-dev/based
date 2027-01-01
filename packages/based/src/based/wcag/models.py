# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from dataclasses import dataclass, field
from typing import Literal, final, get_args

from based.ir.color import ColorValue
from based.ir.span import SourceSpan
from based.ir.token import TokenNode

__all__ = ["ContrastNode", "Level", "Role"]

type Role = Literal["text", "large_text", "non_text"]
type Level = Literal["aa", "aaa"]


@final
@dataclass(slots=True, frozen=True)
class ContrastNode:
    """A WCAG contrast requirement."""

    token: TokenNode[ColorValue]
    role: Role = "text"
    level: Level = "aa"
    span: SourceSpan | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        valid_roles = get_args(Role.__value__)
        if self.role not in valid_roles:
            msg = f"ContrastNode role must be one of {valid_roles}."
            raise ValueError(msg)
        valid_levels = get_args(Level.__value__)
        if self.level not in valid_levels:
            msg = f"ContrastNode level must be one of {valid_levels}."
            raise ValueError(msg)
