# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from pathlib import PurePosixPath

__all__ = ["normalize_path"]


def normalize_path(name: str) -> PurePosixPath:
    """Normalizes a path string."""
    if "\\" in name:
        msg = f"Invalid path: '{name}'. Backslashes are not allowed."
        raise ValueError(msg)
    if name.startswith("/"):
        msg = f"Invalid path: '{name}'. Absolute paths are not allowed."
        raise ValueError(msg)
    if "\0" in name:
        msg = f"Invalid path: {name!r}. NUL bytes are not allowed."
        raise ValueError(msg)

    stack: list[str] = []
    for part in name.split("/"):
        if part in ("", "."):
            continue
        if part != "..":
            stack.append(part)
        elif stack:
            stack.pop()
        else:
            msg = f"Invalid path: '{name}'. Path escapes its root."
            raise ValueError(msg)

    if not stack:
        msg = f"Invalid path: '{name}'. Path must name a file or directory."
        raise ValueError(msg)

    return PurePosixPath(*stack)
