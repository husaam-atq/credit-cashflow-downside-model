from __future__ import annotations

import pytest

from src.reporting import generate_reporting_pack


@pytest.fixture(scope="session")
def model_outputs():
    return generate_reporting_pack()

