from datetime import date

import pytest

from trmnl_assistant.lunch.select import anchor_monday, choose_week, fetch_window


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2027, 1, 4), date(2027, 1, 4)),  # Monday
        (date(2027, 1, 8), date(2027, 1, 4)),  # Friday stays on this week
        (date(2027, 1, 9), date(2027, 1, 11)),  # Saturday rolls to next week
        (date(2027, 1, 10), date(2027, 1, 11)),  # Sunday rolls to next week
    ],
)
def test_anchor_monday(today, expected):
    assert anchor_monday(today) == expected


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        # Winter break: this week and next are empty, so skip to Jan 4.
        (date(2026, 12, 21), date(2027, 1, 4)),
        (date(2026, 12, 26), date(2027, 1, 4)),
        # Mid-break Saturday still lands on the first school week.
        (date(2027, 1, 2), date(2027, 1, 4)),
        # During school, show the current week.
        (date(2026, 12, 16), date(2026, 12, 14)),
        (date(2027, 1, 13), date(2027, 1, 11)),
        # MLK Monday off: week still shown.
        (date(2027, 1, 18), date(2027, 1, 18)),
        # Saturday shows the coming week.
        (date(2027, 1, 23), date(2027, 1, 25)),
        # Friday Dec 18 is the last school day: still that week.
        (date(2026, 12, 18), date(2026, 12, 14)),
        # Saturday Dec 19: skip the empty break weeks.
        (date(2026, 12, 19), date(2027, 1, 4)),
    ],
)
def test_choose_week(menus, today, expected):
    assert choose_week(menus, today) == expected


def test_choose_week_none_when_nothing_published(menus):
    # Nothing is published after Jan 28 in the fixture.
    assert choose_week(menus, date(2027, 1, 30)) is None


def test_fetch_window():
    start, end = fetch_window(date(2026, 12, 21))
    assert start == date(2026, 11, 23)
    assert end == date(2027, 2, 14)
