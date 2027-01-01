# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING, overload

import starlark

from based.core.context import context_scope
from based.core.dsl import Module
from based.core.errors import (
    BasedError,
    BasedEvalError,
    BasedParseError,
    BasedSourceLoadError,
)
from based.core.source import BUILD_FILE_NAME, BuildSource

if TYPE_CHECKING:
    from collections.abc import Callable

    from based.core.environment import Environment
    from based.ir import BuildGraph

__all__ = ["evaluate"]


_DIALECT = starlark.Dialect.extended()
_DIALECT.enable_f_strings = True

_GLOBALS = starlark.Globals.standard().extended_by(
    [
        starlark.LibraryExtension.CallStack,
        starlark.LibraryExtension.CallStackSpan,
        starlark.LibraryExtension.EnumType,
        starlark.LibraryExtension.Filter,
        starlark.LibraryExtension.Json,
        starlark.LibraryExtension.Map,
        starlark.LibraryExtension.Partial,
        starlark.LibraryExtension.Pprint,
        starlark.LibraryExtension.Print,
        starlark.LibraryExtension.RecordType,
        starlark.LibraryExtension.RustDecimal,
        starlark.LibraryExtension.StructType,
        starlark.LibraryExtension.Typing,
    ],
)


class _ErrorSlot:
    error: BasedError | None = None

    def record(self, error: BasedError) -> None:
        if self.error is None:
            self.error = error


@overload
def _build_module(
    module: Module,
    loader: Callable[..., starlark.FrozenModule],
    into: starlark.Module,
) -> starlark.Module: ...


@overload
def _build_module(
    module: Module,
    loader: Callable[..., starlark.FrozenModule],
    into: None = None,
) -> starlark.FrozenModule: ...


def _build_module(
    module: Module,
    loader: Callable[..., starlark.FrozenModule],
    into: starlark.Module | None = None,
) -> starlark.Module | starlark.FrozenModule:
    mod = starlark.Module() if into is None else into

    for name, value in module.python.items():
        if callable(value):
            mod.add_callable(name, value)
        else:
            mod[name] = value

    for script in module.starlark:
        _parse_and_eval(
            (module.name or "").strip() or BUILD_FILE_NAME,
            script,
            mod,
            loader,
        )

    return mod.freeze() if into is None else mod


def _build_dsl(
    env: Environment,
    build_source: BuildSource,
    error_slot: _ErrorSlot,
) -> tuple[starlark.Module, Callable[..., starlark.FrozenModule]]:

    modules: dict[str, starlark.FrozenModule] = {}
    loading: list[str] = []
    default_module = starlark.Module()

    def loader(filename: str) -> starlark.FrozenModule:
        # If the filename matches a known module (built-in or from a plugin), load it.
        if filename in modules:
            return modules[filename]

        try:
            # Reject cycles.
            key = build_source.canonicalize(filename)
            if key in loading:
                cycle = " -> ".join([*loading[loading.index(key) :], key])
                msg = f"Circular load detected: {cycle}"
                raise BasedSourceLoadError(msg)

            # Attempt to load a Starlark file from BuildSource.
            content = build_source.read_text(filename)
            loading.append(key)
            try:
                module = Module(name=key)
                module.starlark.append(content)
                return _build_module(module, loader)
            finally:
                loading.pop()
        except BasedError as e:
            error_slot.record(e)
            raise starlark.StarlarkError(str(e)) from e

    for module in env.modules:
        if module.name is None:
            _build_module(module, loader, into=default_module)
        else:
            modules[module.name] = _build_module(module, loader)

    return default_module, loader


def _parse_and_eval(
    filename: str,
    content: str,
    module: starlark.Module,
    loader: Callable[..., starlark.FrozenModule],
) -> None:
    try:
        ast = starlark.parse(filename, content, dialect=_DIALECT)
    except starlark.StarlarkError as e:
        raise BasedParseError(str(e)) from e

    try:
        starlark.eval(module, ast, _GLOBALS, starlark.FileLoader(loader))
    except starlark.StarlarkError as e:
        raise BasedEvalError(str(e)) from e


def evaluate(env: Environment, build_source: BuildSource) -> BuildGraph:
    """Evaluate a build script.

    Raises:
        BasedSourceLoadError: If an error occurs during Starlark source loading.
        BasedParseError: If the source contains a Starlark syntax error.
        BasedEvalError: If the source fails during Starlark evaluation.
    """
    with context_scope() as ctx:
        error_slot = _ErrorSlot()
        try:
            module, loader = _build_dsl(env, build_source, error_slot)
            content = build_source.read_text(BUILD_FILE_NAME)
            _parse_and_eval(BUILD_FILE_NAME, content, module, loader)
        except BasedError:
            if error_slot.error is not None:
                raise error_slot.error from None
            raise
        return ctx.graph
