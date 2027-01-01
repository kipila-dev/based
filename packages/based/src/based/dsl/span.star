# SPDX-FileCopyrightText: 2027 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

SourceSpanRecord = record(
    filename=str, start_line=int, start_column=int, end_line=int, end_column=int
)


def SourceSpan(span: typing.Any | None):
    """Create a source span definition."""
    if span == None:
        return None
    return SourceSpanRecord(
        filename=span.file,
        start_line=span.start_line,
        start_column=span.start_column,
        end_line=span.end_line,
        end_column=span.end_column,
    )
