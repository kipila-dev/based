# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import pytest
from based.core.environment import Environment
from based.core.loader import load_plugins


@pytest.fixture(scope="module")
def env() -> Environment:
    return Environment(*load_plugins())
