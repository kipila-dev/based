# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING

import starlark

from based.core.context import context_scope
from based.core.dsl import Module
from based.core.errors import BasedEvalError, BasedParseError, BasedSourceLoadError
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
) -> tuple[starlark.Module, Callable[..., starlark.FrozenModule]]:

    modules: dict[str, starlark.FrozenModule] = {}
    default_module = starlark.Module()

    def loader(filename: str) -> starlark.FrozenModule:
        # If the filename matches a known module (built-in or from a plugin), load it.
        if filename in modules:
            return modules[filename]

        # Otherwise, attempt to load a Starlark file from BuildSource.
        content = build_source.read_text(filename)
        module = Module(filename)
        module.starlark.append(content)
        mod = _build_module(module, loader)
        if isinstance(mod, starlark.FrozenModule):
            return mod

        raise BasedSourceLoadError

    for module in env.modules:
        if module.name is None:
            _build_module(module, loader, into=default_module)
        else:
            mod = _build_module(module, loader)
            if isinstance(mod, starlark.FrozenModule):
                modules[module.name] = mod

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
        module, loader = _build_dsl(env, build_source)
        content = build_source.read_text(BUILD_FILE_NAME)
        _parse_and_eval(BUILD_FILE_NAME, content, module, loader)
        return ctx.graph
