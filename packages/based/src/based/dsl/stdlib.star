# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

load("span", "SourceSpan", "SourceSpanRecord")

ArtifactRecord = record(
    platform=str,
    path=str,
    config=list[typing.Any],
    span=SourceSpanRecord | None,
)


def Artifact(platform: str, path: str, **config: dict) -> ArtifactRecord:
    """Create an artifact definition."""
    return ArtifactRecord(
        platform=platform,
        path=path,
        config=[(k, v) for k, v in config.items()],
        span=SourceSpan(call_stack_frame_span(1)),
    )


def target(
    *,
    id: str,
    tokens: list[TokenRecord],
    artifacts: list[ArtifactRecord],
) -> None:
    """Create a new target."""
    _internal_create_target(id, SourceSpan(call_stack_frame_span(1)))
    _internal_target_set_tokens(id, tokens)
    _internal_target_set_artifacts(id, artifacts)
