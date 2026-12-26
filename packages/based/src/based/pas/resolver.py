# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import dataclasses
from collections.abc import Mapping
from typing import cast, final, get_origin, override

import msgspec

from based.core.environment import Environment
from based.core.errors import BasedValidationError
from based.core.pas import Pass
from based.ir import BuildGraph
from based.ir.token import TokenNode
from based.ir.utils import walk_build_graph

__all__ = ["DictResolver"]


@final
class DictResolver(Pass):
    """Resolves raw dictionaries with registered types into typed objects."""

    def __init__(self, env: Environment) -> None:
        self._env = env

    @override
    def run(self, graph: BuildGraph) -> BuildGraph:
        return walk_build_graph(graph, self._maybe_resolve_dict)

    def _maybe_resolve_dict(self, obj: object) -> object:
        if not isinstance(obj, Mapping):
            return obj

        obj = cast("Mapping[object, object]", obj)

        if "kind" in obj:
            return self._resolve_token(obj)

        matches: list[object] = []
        for type_ in self._env.types.values():
            if not self._has_only_known_keys(type_, obj):
                continue
            try:
                matches.append(msgspec.convert(obj, type_))
            except msgspec.ValidationError as e:
                if e.__cause__ is not None:
                    raise BasedValidationError(str(e)) from e
                continue

        if not matches:
            return obj

        if len(matches) > 1:
            names = ", ".join(type(m).__name__ for m in matches)
            msg = f"Entry matches multiple registered types: {names}"
            raise BasedValidationError(msg)

        return matches[0]

    def _resolve_token(self, obj: Mapping[object, object]) -> object:
        kind = obj.get("kind")
        if not isinstance(kind, str) or kind not in self._env.types:
            msg = f"No registered type for token kind: {kind!r}"
            raise BasedValidationError(msg)

        candidate = self._env.types[kind]
        payload = {k: v for k, v in obj.items() if k != "kind"}
        if not self._has_only_known_keys(candidate, payload):
            known = {f.name for f in dataclasses.fields(TokenNode)}
            unknown = sorted(str(k) for k in set(payload) - known)
            msg = (
                f"Token {payload.get('path')!r} has unknown keys: {', '.join(unknown)}"
            )
            raise BasedValidationError(msg)
        try:
            return msgspec.convert(payload, candidate)
        except msgspec.ValidationError as e:
            raise BasedValidationError(str(e)) from e

    @staticmethod
    def _has_only_known_keys(type_: object, obj: Mapping[object, object]) -> bool:
        origin = get_origin(type_) or type_
        if not dataclasses.is_dataclass(origin):
            return True
        return set(obj) <= {f.name for f in dataclasses.fields(origin)}
