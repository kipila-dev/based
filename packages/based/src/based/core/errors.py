# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from based.ir.span import SourceSpan

__all__ = [
    "BasedError",
    "BasedEvalError",
    "BasedParseError",
    "BasedPluginLoadError",
    "BasedSourceLoadError",
    "BasedValidationError",
]


class BasedError(Exception):
    """Base class for all errors."""

    def __init__(self, message: str, *, span: SourceSpan | None = None) -> None:
        super().__init__(message)
        self.span = span


class BasedPluginLoadError(BasedError):
    """Error while loading external plugin."""


class BasedSourceLoadError(BasedError):
    """Error while loading source file."""


class BasedParseError(BasedError):
    """Starlark parse error in build script."""


class BasedEvalError(BasedError):
    """Starlark evaluation error in build script."""


class BasedValidationError(BasedError):
    """Domain constraint violation."""
