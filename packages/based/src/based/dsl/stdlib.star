# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

ArtifactRecord = record(
    platform=str,
    path=str,
    config=list[typing.Any],
    provenance=str,
)


def Artifact(platform: str, path: str, **config: dict) -> ArtifactRecord:
    """Creates an artifact definition."""
    return ArtifactRecord(
        platform=platform,
        path=path,
        config=[(k, v) for k, v in config.items()],
        provenance=call_stack(),
    )


def target(
    *,
    id: str,
    tokens: list[TokenRecord],
    artifacts: list[ArtifactRecord],
) -> None:
    _internal_create_target(id, call_stack())
    _internal_target_set_tokens(id, tokens)
    _internal_target_set_artifacts(id, artifacts)
