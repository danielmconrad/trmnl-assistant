"""Fetch and parse MealViewer menus (undocumented public JSON API)."""

import json
import urllib.request
from datetime import date

from . import config

API = "https://api.mealviewer.com/api/v4/school/{school}/{start}/{end}/0"

type Item = tuple[str, str]  # (name, item_type)
type Menus = dict[date, list[Item]]


def fetch(start: date, end: date, school: str = config.SCHOOL_ID, timeout: float = 30) -> dict:
    if not school:
        raise RuntimeError("MEALVIEWER_SCHOOL is not set (see .env.example)")
    url = API.format(school=school, start=start.strftime("%m-%d-%Y"), end=end.strftime("%m-%d-%Y"))
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def parse(raw: dict, block_name: str = config.BLOCK_NAME) -> Menus:
    """Map each calendar date to its visible items in the given block, in menu order.

    Dates with no items (weekends, breaks, holidays) are included with an empty list.
    """
    menus: Menus = {}
    for day in raw.get("menuSchedules") or []:
        d = date.fromisoformat(day["dateInformation"]["dateFull"][:10])
        items: list[Item] = []
        seen: set[str] = set()
        for block in day.get("menuBlocks") or []:
            if block.get("blockName") != block_name:
                continue
            for line in (block.get("cafeteriaLineList") or {}).get("data") or []:
                for food in (line.get("foodItemList") or {}).get("data") or []:
                    name = (food.get("item_Name") or "").strip()
                    kind = (food.get("item_Type") or "").strip().upper()
                    if not name or kind in config.HIDDEN_TYPES or name in seen:
                        continue
                    seen.add(name)
                    items.append((name, kind))
        menus[d] = items
    return menus
