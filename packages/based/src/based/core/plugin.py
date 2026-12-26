# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import importlib.metadata
from collections.abc import Callable
from typing import Any, TypeGuard, cast, get_origin

from based.core.backend import Backend
from based.core.dsl import Module
from based.core.errors import BasedPluginLoadError
from based.core.pas import Pass

__all__ = ["load_plugins"]


def _is_type(obj: object) -> TypeGuard[Any]:
    return isinstance(obj, type) or get_origin(obj) is not None


def _load[T](
    group: str,
    expected_type: type[T] | None = None,
    *,
    validator: Callable[[object], TypeGuard[T]] | None = None,
    description: str | None = None,
    instantiate: bool = False,
) -> list[tuple[str, T]]:
    results: list[tuple[str, T]] = []

    for ep in importlib.metadata.entry_points(group=group):
        try:
            loaded = cast("object", ep.load())
            if instantiate:
                loaded = cast("Callable[[], object]", loaded)()
        except Exception as e:
            msg = f"Failed to resolve entry point '{ep.name}': {e}"
            raise BasedPluginLoadError(msg) from e

        if validator is not None:
            if not validator(loaded):
                if description is not None:
                    label = description
                elif expected_type is not None:
                    label = f"{expected_type.__name__} instance"
                else:
                    label = "valid value"
                msg = f"Invalid entry point '{ep.name}': must resolve to a {label}"
                raise BasedPluginLoadError(msg)
        elif expected_type is not None:
            if not isinstance(loaded, expected_type):
                msg = (
                    f"Invalid entry point '{ep.name}': "
                    f"must resolve to a {expected_type.__name__} instance"
                )
                raise BasedPluginLoadError(msg)
        else:
            msg = "Either expected_type or validator is required"
            raise ValueError(msg)

        results.append((ep.name, loaded))

    return results


def load_plugins() -> tuple[
    list[Module],
    dict[str, Any],
    list[Pass],
    dict[str, Backend],
]:
    """Discovers and loads all registered plugins.

    Raises:
        BasedPluginLoadError: If a plugin fails to resolve, fails to
            instantiate, or does not match the expected type.
    """
    modules = [m for _, m in _load("based.dsl", Module)]
    modules.sort(key=lambda m: m.priority)

    types = dict(_load("based.type", validator=_is_type, description="type"))

    passes = [p for _, p in _load("based.pass", Pass, instantiate=True)]
    passes.sort(key=lambda p: p.priority)

    backends = dict(_load("based.backend", Backend, instantiate=True))

    return modules, types, passes, backends
