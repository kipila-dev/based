# SPDX-FileCopyrightText: 2027 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from dataclasses import dataclass

__all__ = ["SourceSpan"]


@dataclass(slots=True, frozen=True)
class SourceSpan:
    """A 1-indexed source position."""

    filename: str
    start_line: int
    start_column: int
    end_line: int
    end_column: int
