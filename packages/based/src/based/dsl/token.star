# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

load("color", "ColorRecord")
load("dimen", "DimensionRecord")
load("number", "NumberRecord")

_Theme = enum("light", "dark")
Theme = struct(
    Light=_Theme("light"),
    Dark=_Theme("dark"),
)
_Contrast = enum("default", "high")
Contrast = struct(
    Default=_Contrast("default"),
    High=_Contrast("high"),
)

TokenVariantRecord = record(theme=_Theme, contrast=_Contrast)

_VARIANTS = {
    "light": TokenVariantRecord(theme=_Theme("light"), contrast=_Contrast("default")),
    "dark": TokenVariantRecord(theme=_Theme("dark"), contrast=_Contrast("default")),
    "high_contrast_light": TokenVariantRecord(
        theme=_Theme("light"), contrast=_Contrast("high")
    ),
    "high_contrast_dark": TokenVariantRecord(
        theme=_Theme("dark"), contrast=_Contrast("high")
    ),
}

_TokenKind = enum("token.color", "token.dimension", "token.number")

TokenRecord = record(
    path=str,
    entries=list[typing.Any],
    annotations=list[typing.Any],
    kind=_TokenKind,
    provenance=str,
)


def ColorToken(
    path: str,
    entries: list[typing.Any],
    annotations: list[typing.Any],
) -> TokenRecord:
    return TokenRecord(
        path=path,
        entries=entries,
        annotations=annotations,
        kind=_TokenKind("token.color"),
        provenance=call_stack(),
    )


def DimensionToken(
    path: str,
    entries: list[typing.Any],
    annotations: list[typing.Any],
) -> TokenRecord:
    return TokenRecord(
        path=path,
        entries=entries,
        annotations=annotations,
        kind=_TokenKind("token.dimension"),
        provenance=call_stack(),
    )


def NumberToken(
    path: str,
    entries: list[typing.Any],
    annotations: list[typing.Any],
) -> TokenRecord:
    return TokenRecord(
        path=path,
        entries=entries,
        annotations=annotations,
        kind=_TokenKind("token.number"),
        provenance=call_stack(),
    )


def _variant_entries(variants: dict[str, typing.Any]) -> list[typing.Any]:
    entries = []
    for key, value in variants.items():
        if key not in _VARIANTS:
            fail("Unknown variant: '{}'".format(key))
        entries.append((_VARIANTS[key], value))
    return entries


def Token(
    name: str,
    value: typing.Any | None = None,
    annotations: typing.Any | list[typing.Any] | None = None,
    **variants: dict[str, typing.Any],
) -> TokenRecord:
    if isinstance(annotations, list[typing.Any]):
        annotations = annotations
    elif annotations == None:
        annotations = []
    else:
        annotations = [annotations]

    if isinstance(value, ColorRecord):
        return ColorToken(
            path=name,
            entries=[
                (
                    TokenVariantRecord(
                        theme=_Theme("light"), contrast=_Contrast("default")
                    ),
                    value,
                )
            ],
            annotations=annotations,
        )

    if isinstance(value, DimensionRecord):
        return DimensionToken(
            path=name,
            entries=[
                (
                    TokenVariantRecord(
                        theme=_Theme("light"), contrast=_Contrast("default")
                    ),
                    value,
                )
            ],
            annotations=annotations,
        )

    if isinstance(value, NumberRecord):
        return NumberToken(
            path=name,
            entries=[
                (
                    TokenVariantRecord(
                        theme=_Theme("light"), contrast=_Contrast("default")
                    ),
                    value,
                )
            ],
            annotations=annotations,
        )

    if variants:
        if isinstance(variants.values()[0], ColorRecord):
            return ColorToken(
                path=name,
                entries=_variant_entries(variants),
                annotations=annotations,
            )

        if isinstance(variants.values()[0], DimensionRecord):
            return DimensionToken(
                path=name,
                entries=_variant_entries(variants),
                annotations=annotations,
            )

        if isinstance(variants.values()[0], NumberRecord):
            return NumberToken(
                path=name,
                entries=_variant_entries(variants),
                annotations=annotations,
            )

    fail("Token must have a value")
