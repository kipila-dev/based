# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from pathlib import PurePosixPath

import pytest
from based.core.path import normalize_path


def test_normalize_collapses_separators_and_dots() -> None:
    assert normalize_path("./lib.based") == PurePosixPath("lib.based")
    assert normalize_path("sub//dep.based") == PurePosixPath("sub/dep.based")
    assert normalize_path("a/./b.based") == PurePosixPath("a/b.based")
    assert normalize_path("dir/") == PurePosixPath("dir")


def test_normalize_resolves_dotdot_within_root() -> None:
    assert normalize_path("sub/../lib.based") == PurePosixPath("lib.based")
    assert normalize_path("a/b/../../c.based") == PurePosixPath("c.based")


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("../lib.based", "escapes its root"),
        ("a/../../lib.based", "escapes its root"),
        ("/lib.based", "Absolute paths are not allowed"),
        ("sub\\lib.based", "Backslashes are not allowed"),
        ("a\0b", "NUL bytes are not allowed"),
        ("", "must name a file or directory"),
        (".", "must name a file or directory"),
        ("./", "must name a file or directory"),
        ("a/..", "must name a file or directory"),
    ],
)
def test_normalize_rejects_invalid_paths(name: str, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        normalize_path(name)
