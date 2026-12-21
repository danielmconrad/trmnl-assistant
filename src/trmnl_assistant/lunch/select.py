"""Pick which school week to show."""

from datetime import date, timedelta

from . import config
from .mealviewer import Menus


def anchor_monday(today: date) -> date:
    """Monday of the current week, or of next week from Saturday on."""
    monday = today - timedelta(days=today.weekday())
    if today.weekday() >= 5:  # Sat, Sun
        monday += timedelta(days=7)
    return monday


def weekdays(monday: date) -> list[date]:
    return [monday + timedelta(days=i) for i in range(5)]


def choose_week(menus: Menus, today: date, lookahead: int = config.LOOKAHEAD_WEEKS) -> date | None:
    """First Monday from the anchor whose Mon-Fri has any lunch item, or None."""
    monday = anchor_monday(today)
    for _ in range(lookahead):
        if any(menus.get(d) for d in weekdays(monday)):
            return monday
        monday += timedelta(days=7)
    return None


def fetch_window(today: date) -> tuple[date, date]:
    """Date range to fetch: some history (for alternates) through the lookahead."""
    monday = anchor_monday(today)
    start = monday - timedelta(weeks=config.HISTORY_WEEKS)
    end = monday + timedelta(weeks=config.LOOKAHEAD_WEEKS) - timedelta(days=1)
    return start, end
