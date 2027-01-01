# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

from dataclasses import dataclass, field
from typing import final

from based.ir.span import SourceSpan
from based.ir.token import TokenNode

__all__ = ["ArtifactNode", "BuildGraph", "TargetNode"]


@final
@dataclass(slots=True, frozen=True)
class ArtifactNode:
    """Output configuration for a single platform."""

    platform: str
    path: str
    config: tuple[tuple[str, object], ...] = field(default_factory=tuple)
    span: SourceSpan | None = field(default=None, compare=False)


@final
@dataclass(slots=True, frozen=True)
class TargetNode:
    """A build target."""

    id: str
    tokens: tuple[TokenNode, ...] = field(default_factory=tuple)
    artifacts: tuple[ArtifactNode, ...] = field(default_factory=tuple)
    span: SourceSpan | None = field(default=None, compare=False)


@final
@dataclass(slots=True, frozen=True)
class BuildGraph:
    """The intermediate representation of the build process."""

    targets: tuple[tuple[str, TargetNode], ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if len({key for key, _ in self.targets}) != len(self.targets):
            msg = "BuildGraph targets must not contain duplicate ids."
            raise ValueError(msg)

        for key, target in self.targets:
            if target.id != key:
                msg = (
                    f"BuildGraph target key '{key}' "
                    f"does not match target id '{target.id}'."
                )
                raise ValueError(msg)

        ordered = tuple(sorted(self.targets, key=lambda pair: pair[0]))
        object.__setattr__(self, "targets", ordered)

    def target_for(self, target_id: str) -> TargetNode | None:
        for key, value in self.targets:
            if key == target_id:
                return value
        return None
