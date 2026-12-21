"""CLI: python -m trmnl_assistant.lunch {build,push} [--today YYYY-MM-DD]."""

import argparse
import json
import os
import sys
import time
from datetime import date, datetime

from .. import trmnl
from . import config, mealviewer
from .build import build_payload, encode
from .select import choose_week, fetch_window


def fetch_with_retry(start: date, end: date, attempts: int = 3) -> dict:
    for i in range(attempts):
        try:
            return mealviewer.fetch(start, end)
        except OSError as e:  # URLError, HTTPError, timeouts
            if i == attempts - 1:
                raise
            print(f"MealViewer fetch failed ({e}); retrying", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise AssertionError("unreachable")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lunch")
    p.add_argument("command", choices=["build", "push"])
    p.add_argument("--today", type=date.fromisoformat, help="pretend today is this date")
    args = p.parse_args(argv)

    now = datetime.now(config.TZ)
    today = args.today or now.date()
    start, end = fetch_window(today)
    menus = mealviewer.parse(fetch_with_retry(start, end))
    monday = choose_week(menus, today)
    payload = build_payload(menus, monday, now)
    body = encode(payload)  # also enforces the size limit
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"{len(body)} bytes", file=sys.stderr)

    if args.command == "push":
        # CI uses the webhook UUID (no account key). Locally, fall back to the API key.
        if uuid := os.environ.get("TRMNL_LUNCH_WEBHOOK_UUID"):
            result = trmnl.push_webhook(uuid, payload)
        elif os.environ.get("TRMNL_API_KEY"):
            result = trmnl.push_data(config.PLUGIN_SETTING_ID, payload)
        else:
            print("Set TRMNL_LUNCH_WEBHOOK_UUID (or TRMNL_API_KEY locally)", file=sys.stderr)
            return 2
        if result.get("error"):
            print(f"TRMNL rejected the payload: {result['error']}", file=sys.stderr)
            return 1
        print("pushed", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
