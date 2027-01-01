# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import re
from dataclasses import dataclass, field
from typing import Literal, final, get_args

from based.ir.span import SourceSpan

__all__ = ["Contrast", "Theme", "TokenNode", "TokenValue", "TokenVariant"]

_path_re = re.compile(r"\A[a-zA-Z0-9]+(?:\.[a-zA-Z0-9]+)*\Z")

type Theme = Literal["light", "dark"]
type Contrast = Literal["default", "high"]


@dataclass(slots=True, frozen=True)
class TokenValue:
    """Base class for a token value."""

    def __post_init__(self) -> None:
        if type(self) is TokenValue:
            msg = "TokenValue cannot be instantiated directly."
            raise TypeError(msg)


@final
@dataclass(slots=True, frozen=True, order=True)
class TokenVariant:
    """Theme and contrast axes for a token variant."""

    theme: Theme = "light"
    contrast: Contrast = "default"

    def __post_init__(self) -> None:
        valid_themes = get_args(Theme.__value__)
        if self.theme not in valid_themes:
            msg = f"TokenVariant theme must be one of {valid_themes}."
            raise ValueError(msg)
        valid_contrasts = get_args(Contrast.__value__)
        if self.contrast not in valid_contrasts:
            msg = f"TokenVariant contrast must be one of {valid_contrasts}."
            raise ValueError(msg)


@final
@dataclass(slots=True, frozen=True)
class TokenNode[V: TokenValue]:
    """A named design token with one or more variants."""

    path: str
    entries: tuple[tuple[TokenVariant, V], ...]
    annotations: tuple[object, ...] = ()
    span: SourceSpan | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not _path_re.fullmatch(self.path):
            msg = f"Invalid TokenNode path: '{self.path}'."
            raise ValueError(msg)
        if not self.entries:
            msg = "TokenNode requires at least one entry."
            raise ValueError(msg)
        if len({key for key, _ in self.entries}) != len(self.entries):
            msg = "TokenNode entries must not contain duplicate variants."
            raise ValueError(msg)

        ordered = tuple(sorted(self.entries, key=lambda pair: pair[0]))
        object.__setattr__(self, "entries", ordered)

    def entry_for(self, variant: TokenVariant) -> V | None:
        """Return the value for variant, or None if not present."""
        for key, value in self.entries:
            if key == variant:
                return value
        return None
