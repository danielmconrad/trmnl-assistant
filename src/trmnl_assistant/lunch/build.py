"""Turn parsed menus into the compact merge variables the TRMNL markup renders."""

import json
from collections import Counter
from datetime import date, datetime

from . import config
from .mealviewer import Menus
from .select import weekdays


class PayloadTooLargeError(ValueError):
    pass


def clean_name(name: str) -> str:
    name = " ".join(name.split())
    if name.startswith("WG "):
        name = name[3:]
    if len(name) > config.MAX_NAME_LEN:
        name = name[: config.MAX_NAME_LEN - 1].rstrip() + "…"
    return name


def daily_alternates(menus: Menus) -> set[str]:
    """Entrees served on most school days (protein kit, PB&J, deli sandwiches, ...)."""
    school_days = [items for items in menus.values() if items]
    if not school_days:
        return set()
    counts = Counter(
        name for items in school_days for name, kind in items if kind in config.MAIN_TYPES
    )
    return {
        name
        for name, n in counts.items()
        if n >= config.MIN_ALTERNATE_DAYS and n / len(school_days) >= config.ALTERNATE_SHARE
    }


def build_payload(menus: Menus, monday: date | None, now: datetime) -> dict:
    base = {"title": config.SCHOOL_TITLE, "updated": f"{now:%b} {now.day}"}
    if monday is None:
        return {**base, "status": "none"}

    alternates = daily_alternates(menus)
    week_alts: list[str] = []
    days = []
    for d in weekdays(monday):
        items = menus.get(d) or []
        day: dict = {"d": f"{d:%a}", "n": d.day}
        if not items:
            day["off"] = True
            days.append(day)
            continue
        mains, sides = [], []
        for name, kind in items:
            if name in alternates:
                if name not in week_alts:
                    week_alts.append(name)
            elif kind in config.MAIN_TYPES:
                mains.append(clean_name(name))
            else:
                sides.append(clean_name(name))
        day["m"] = mains[: config.MAX_MAINS]
        day["s"] = sides[: config.MAX_SIDES]
        days.append(day)

    return {
        **base,
        "status": "ok",
        "week_of": f"{monday:%b} {monday.day}",
        "days": days,
        "alts": [clean_name(n) for n in week_alts],
    }


def encode(payload: dict, limit: int = config.MAX_PAYLOAD_BYTES) -> bytes:
    """Compact JSON for the webhook body's merge_variables; raises if over the limit."""
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
    if len(data) > limit:
        raise PayloadTooLargeError(f"payload is {len(data)} bytes; limit is {limit}")
    return data
