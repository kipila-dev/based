# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

NumberRecord = record(value=int | float)


def Number(value: int | float) -> NumberRecord:
    """Creates a number definition."""
    return NumberRecord(value=value)


number = struct(
    NumberRecord=NumberRecord,
    Number=Number,
)
