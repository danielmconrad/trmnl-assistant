import json
from datetime import date, datetime, timedelta

import pytest

from trmnl_assistant.lunch import config, mealviewer
from trmnl_assistant.lunch.build import (
    PayloadTooLargeError,
    build_payload,
    clean_name,
    daily_alternates,
    encode,
)

NOW = datetime(2026, 12, 21, 5, 30, tzinfo=config.TZ)


def test_parse_keeps_only_k8_lunch_and_drops_milk(menus, raw_menu):
    items = menus[date(2027, 1, 5)]
    names = [n for n, _ in items]
    assert "Chili Cheese Dip" in names
    assert not any(kind in config.HIDDEN_TYPES for _, kind in items)
    # Breakfast block exists in the fixture but must be ignored.
    breakfast = {
        f["item_Name"]
        for day in raw_menu["menuSchedules"]
        for b in day["menuBlocks"]
        if "Breakfast" in b["blockName"]
        for line in b["cafeteriaLineList"]["data"]
        for f in line["foodItemList"]["data"]
    }
    lunch = {n for its in menus.values() for n, _ in its}
    assert breakfast - lunch  # some breakfast-only items exist and were not included


def test_parse_empty_days(menus):
    assert menus[date(2027, 1, 4)] == []
    assert menus[date(2026, 12, 25)] == []


def test_parse_dedupes():
    raw = {
        "menuSchedules": [
            {
                "dateInformation": {"dateFull": "2027-01-05T00:00:00"},
                "menuBlocks": [
                    {
                        "blockName": config.BLOCK_NAME,
                        "cafeteriaLineList": {
                            "data": [
                                {
                                    "foodItemList": {
                                        "data": [{"item_Name": "Pizza", "item_Type": "ENTREES"}]
                                    }
                                },
                                {
                                    "foodItemList": {
                                        "data": [{"item_Name": "Pizza", "item_Type": "ENTREES"}]
                                    }
                                },
                            ]
                        },
                    }
                ],
            }
        ]
    }
    assert mealviewer.parse(raw) == {date(2027, 1, 5): [("Pizza", "ENTREES")]}


def test_daily_alternates(menus):
    alts = daily_alternates(menus)
    assert {
        "Yogurt & Cheese Protein Kit",
        "Wowbutter & Jelly Sandwich",
        "Turkey & Cheese Sandwich",
        "Smoked Turkey & Swiss Sandwich",
    } <= alts
    assert "Cheese Pizza" not in alts
    assert "WG Tortilla Chips" not in alts


def test_build_week_of_jan_4(menus):
    p = build_payload(menus, date(2027, 1, 4), NOW)
    assert p["status"] == "ok"
    assert p["week_of"] == "Jan 4"
    assert p["updated"] == "Dec 21"
    assert [d["d"] for d in p["days"]] == ["Mon", "Tue", "Wed", "Thu", "Fri"]
    assert p["days"][0] == {"d": "Mon", "n": 4, "off": True}
    tue = p["days"][1]
    assert tue["m"] == ["Chili Cheese Dip", "Cheese Nachos", "Tortilla Chips"]
    assert tue["s"] == ["Baby Carrots", "Apple Crisps"]
    assert "Yogurt & Cheese Protein Kit" in p["alts"]
    for day in p["days"][1:]:
        assert not set(day["m"]) & set(p["alts"])


def test_build_none():
    p = build_payload({}, None, NOW)
    assert p == {"title": config.SCHOOL_TITLE, "updated": "Dec 21", "status": "none"}


def test_every_fixture_week_fits(menus):
    monday = date(2026, 11, 30)
    while monday <= date(2027, 1, 25):
        p = build_payload(menus, monday, NOW)
        assert len(encode(p)) <= config.MAX_PAYLOAD_BYTES
        for day in p["days"]:
            assert len(day.get("m", [])) <= config.MAX_MAINS
            assert len(day.get("s", [])) <= config.MAX_SIDES
        monday += timedelta(days=7)


def test_encode_limit():
    with pytest.raises(PayloadTooLargeError):
        encode({"x": "a" * 100}, limit=50)
    assert json.loads(encode({"x": "é"})) == {"x": "é"}


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("WG Tortilla Chips", "Tortilla Chips"),
        ("  Cheese   Pizza ", "Cheese Pizza"),
        ("A" * 40, "A" * 31 + "…"),
    ],
)
def test_clean_name(raw, expected):
    assert clean_name(raw) == expected
