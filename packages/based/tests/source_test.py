# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import pytest
from based.core.errors import BasedSourceLoadError
from based.core.source import DictBuildSource


def test_dict_source_normalizes_stored_keys() -> None:
    source = DictBuildSource({"./lib.based": "x = 1", "sub//dep.based": "y = 2"})
    assert source.read_text("lib.based") == "x = 1"
    assert source.read_text("./lib.based") == "x = 1"
    assert source.read_text("sub/dep.based") == "y = 2"


def test_dict_source_rejects_colliding_keys() -> None:
    with pytest.raises(ValueError, match="normalizes to"):
        DictBuildSource({"a.based": "x = 1", "./a.based": "y = 2"})


def test_dict_source_resolves_dotdot_within_root() -> None:
    source = DictBuildSource({"lib.based": "x = 1"})
    assert source.read_text("sub/../lib.based") == "x = 1"


@pytest.mark.parametrize("filename", ["../lib.based", "/lib.based"])
def test_dict_source_rejects_invalid_paths(filename: str) -> None:
    source = DictBuildSource({"lib.based": "x = 1"})
    with pytest.raises(BasedSourceLoadError):
        source.read_text(filename)


def test_dict_source_rejects_missing_file() -> None:
    source = DictBuildSource({"lib.based": "x = 1"})
    with pytest.raises(BasedSourceLoadError, match="does not exist"):
        source.read_text("missing.based")
