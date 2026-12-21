"""Settings for the School Lunch plugin. Change these here, not in the pipeline code."""

import os
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")

# The school is private: it comes from the environment (.env locally, GitHub secrets
# in CI) and must never be committed. MEALVIEWER_SCHOOL is the id at the end of
# https://schools.mealviewer.com/school/<id>.
SCHOOL_ID = os.environ.get("MEALVIEWER_SCHOOL", "")
SCHOOL_TITLE = os.environ.get("LUNCH_TITLE") or "School Lunch"

# The menu block to show; the others (breakfast, PreK, snacks) are ignored.
BLOCK_NAME = "OKI- K8 Hot Bulk Lunch"

# Item types that are never shown.
HIDDEN_TYPES = frozenset({"MILK", "CONDIMENTS"})
MAIN_TYPES = frozenset({"ENTREES"})

# How far ahead to search for a week with any menu, and how much history to fetch
# (history helps spot the fixed daily alternates when only one week is published).
LOOKAHEAD_WEEKS = 8
HISTORY_WEEKS = 4

# An entree served on at least this share of school days (and on MIN_ALTERNATE_DAYS
# or more) counts as a daily alternate. It goes in the footer, not in each column.
ALTERNATE_SHARE = 0.30
MIN_ALTERNATE_DAYS = 3

# Display limits per day column.
MAX_MAINS = 4
MAX_SIDES = 3
MAX_NAME_LEN = 32

# TRMNL private plugin "School Lunch" (see plugins/school-lunch/settings.yml).
PLUGIN_SETTING_ID = 578021

# TRMNL caps webhook payloads at 5 kB (10 kB on TRMNL+). Stay well under it.
MAX_PAYLOAD_BYTES = 4000
