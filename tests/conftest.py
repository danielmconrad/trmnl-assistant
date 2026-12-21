import json
from pathlib import Path

import pytest

from trmnl_assistant.lunch import mealviewer

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def raw_menu() -> dict:
    # Real MealViewer data, 2026-11-23..2027-02-12, trimmed to two blocks.
    return json.loads((FIXTURES / "mealviewer_2026-11-23_2027-02-12.json").read_text())


@pytest.fixture(scope="session")
def menus(raw_menu):
    return mealviewer.parse(raw_menu)
