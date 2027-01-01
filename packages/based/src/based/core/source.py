# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol, runtime_checkable

from based.core.errors import BasedSourceLoadError
from based.core.path import normalize_path

__all__ = [
    "BUILD_FILE_NAME",
    "BUILD_FILE_SUFFIX",
    "BuildSource",
    "DictBuildSource",
    "FileSystemBuildSource",
]

BUILD_FILE_SUFFIX = ".based"
BUILD_FILE_NAME = f"build{BUILD_FILE_SUFFIX}"


@runtime_checkable
class BuildSource(Protocol):
    """A source of build files addressable by filename."""

    def canonicalize(self, filename: str) -> str:
        """Return a canonical key for the given filename.

        Two filenames addressing the same file must produce the same keys.
        Two filenames addressing distinct files must produce distinct keys.

        Raises:
            BasedSourceLoadError: If the filename does not reference a build
            file in this source.
        """

    def read_text(self, filename: str) -> str:
        """Read the content of a build file.

        Raises:
            BasedSourceLoadError: If an error occurs while attempting to read
            from this source.
        """


class FileSystemBuildSource(BuildSource):
    """Reads build files from the filesystem."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def _target(self, filename: str) -> Path:
        try:
            path = normalize_path(filename)
        except ValueError as e:
            raise BasedSourceLoadError(str(e)) from e

        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root):
            msg = (
                f"Invalid path: '{target}'. "
                "Target path must be relative to the root path."
            )
            raise BasedSourceLoadError(msg)
        if not target.is_file():
            msg = f"Invalid path: '{target}'. Target path must be a file."
            raise BasedSourceLoadError(msg)
        return target

    def canonicalize(self, filename: str) -> str:
        return self._target(filename).relative_to(self.root).as_posix()

    def read_text(self, filename: str) -> str:
        target = self._target(filename)
        try:
            return target.read_text("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            msg = f"Could not read '{target}': {e}"
            raise BasedSourceLoadError(msg) from e


class DictBuildSource(BuildSource):
    """Reads build files from an in-memory dictionary."""

    def __init__(self, files: Mapping[str, str | bytes]) -> None:
        self._files: dict[str, bytes] = {}
        for name, content in files.items():
            key = self._key(name)
            if key in self._files:
                msg = f"Duplicate file: '{name}' normalizes to '{key}'."
                raise ValueError(msg)
            encoded = content.encode("utf-8") if isinstance(content, str) else content
            self._files[key] = encoded

    @staticmethod
    def _key(name: str) -> str:
        return normalize_path(name).as_posix()

    def canonicalize(self, filename: str) -> str:
        try:
            key = self._key(filename)
        except ValueError as e:
            raise BasedSourceLoadError(str(e)) from e
        if key not in self._files:
            msg = f"File '{filename}' does not exist."
            raise BasedSourceLoadError(msg)
        return key

    def read_text(self, filename: str) -> str:
        target = self.canonicalize(filename)
        try:
            return self._files[target].decode("utf-8")
        except UnicodeDecodeError as e:
            msg = f"Could not read '{target}': {e}"
            raise BasedSourceLoadError(msg) from e
