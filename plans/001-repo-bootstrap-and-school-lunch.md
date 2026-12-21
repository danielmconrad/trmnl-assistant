# Plan 001: Repo bootstrap + School Lunch Menu plugin

Status: Phases 0–3 built · Created 2026-12-21 · Updated 2026-12-21

## Goal

1. Set up this repo as the home for scripts and processes that manage the TRMNL account.
2. Ship the first plugin: a private TRMNL plugin that shows a full week (Mon–Fri) of
   lunch at the school (MealViewer `<school-id>`) on the **Fridge** device, a
   TRMNL OG (2-bit, 800×480, 4 grays).

## What I checked (2026-12-21)

### MealViewer
- The public JSON API needs no auth:
  `GET https://api.mealviewer.com/api/v4/school/<school-id>/{MM-DD-YYYY}/{MM-DD-YYYY}/0`
- `menuSchedules[]` has one entry per calendar day: `dateInformation.dateFull` and
  `menuBlocks[]`. A day with no school has `menuBlocks: []`.
- Each school day has 6 blocks: `OKI- K8 Hot Bulk Lunch`, `OKI- PreK Hot Bulk Lunch`,
  `OKI- K-12 Cold Breakfast`, `OKI- Pre-K Cold Breakfast`, `OKI- Afterschool Snack`, `OKI- Pre-K Snack`.
- Items are at `menuBlocks[].cafeteriaLineList.data[].foodItemList.data[]`, with
  `item_Name` and `item_Type` (`ENTREES`, `VEGETABLE`, `FRUIT`, `MILK`, `CONDIMENTS`, …).
- One request can cover a wide range. 12/21/2026 to 2/5/2027 worked, but the response
  is about 3 MB. Days with menus: Jan 5–8, Jan 11–15, Jan 19–22, Jan 25–28. Nothing is
  published past that yet. **Jan 4 (Monday) is empty**, so a week can be partly empty.

### TRMNL
- `TRMNL_API_KEY` (in `.env`) works on `https://trmnl.com/api/*` (`/api/me`, `/api/devices`,
  `/api/plugin_settings`, `/api/playlists/items`). The account time zone is `America/Chicago`.
- Device: "Fridge", `model: og_plus` ("TRMNL OG (2-bit)"), refresh every 3600 s,
  asleep 22:00–05:00.
- Current plugin settings: "2026" (days left), "Family Calendar", "Weather" weather.
  There are no private plugins yet.
- The `trmnl` CLI v0.1.1 (Restish-based, `~/.config/trmnl/restish.json`) has the commands
  this project needs: `create-plugin-setting`, `import-plugin-setting-files` (push
  `settings.yml` + `*.liquid`), `get-plugin-setting-files`, `update-plugin-setting-data`
  (webhook push), `add-device-playlist-item`, `get-playlist-item-preview`.
  - With `TRMNL_API_KEY` in the environment the CLI is fully authed (`trmnl auth inspect`:
    168/168 operations callable; `trmnl get-me` works). mise loads `.env`, so every
    `mise run`/`mise exec` task gets it automatically.
  - The private plugin type is `plugin_id: 37` / `plugin_keyname: private_plugin`.

### GitHub
- `danielmconrad/trmnl-assistant` is **public** (as of 2026-12-21). So:
  - The school id and display title live only in `.env` and GitHub secrets
    (`MEALVIEWER_SCHOOL`, `LUNCH_TITLE`). Before going public, the git history was
    scrubbed with `git filter-repo --replace-text`.
  - Public repos get Actions for free, but scheduled workflows are turned off after 60
    days without repo activity. Dependabot's monthly PRs count as activity; if the job
    still gets disabled, re-enable it in the Actions tab.

## Architecture decision

**GitHub Actions (cron) → TRMNL private plugin with the webhook strategy.** No
Cloudflare and no GitHub Pages.

```
GitHub Actions (daily cron)
  └─ scripts: fetch MealViewer → pick target week → build compact JSON
       └─ POST merge_variables → TRMNL private plugin (webhook strategy)
                                  └─ Liquid markup (versioned in this repo) renders on Fridge
```

Why webhook instead of polling:
- TRMNL never has to reach a public URL, so nothing needs hosting.
- Picking the week ("next week with any menu") is real logic. Liquid handles it badly,
  and the raw MealViewer payload (hundreds of KB) is far too large for TRMNL to poll.
- The data changes about once a day, so a daily push is enough.

Alternative kept in reserve: the same Actions job commits `menu.json` to GitHub Pages
and the plugin uses the **polling** strategy against that URL. Use it only if the webhook
payload limit gets in the way (see Risks). Note: Pages on a private repo needs a paid GitHub
plan (Pro or higher), and the site is still public. A Cloudflare Worker or R2 bucket is
the other way out. Cloudflare isn't needed for either option.

## Week-selection rules

All dates are in `America/Chicago`.

1. `anchor` = Monday of the current week. On **Saturday or Sunday**, use the following
   Monday instead (from Saturday on, show the week that starts in 2 days).
2. For `week = anchor, anchor+7, …` up to 8 weeks: fetch Mon–Fri. If **any** day has at
   least one lunch item, choose that week.
3. Render all 5 days of the chosen week. A day without items shows "No school".
   (Jan 4, 2027 shows that way.)
4. If nothing is found within 8 weeks, push `{ "status": "none" }` and the markup shows
   "No menu published".

Today (Mon Dec 21, 2026) this gives: this week empty, Dec 28 empty, **Jan 4 week**, as
expected.

Fetching: make one range request from `anchor` to `anchor + 8 weeks` and select locally.
That's one HTTP call per run.

## Payload shape (keep it small)

The webhook limit is **5 kB** (10 kB on TRMNL+), per the plugin's strategy form
field. The real payload is about 700 B, and `encode()` refuses anything over 4 kB. The
shape (as built):

```json
{
  "week_of": "Jan 4",
  "updated": "Dec 21",
  "days": [
    {"d": "Mon", "n": 4, "off": true},
    {"d": "Tue", "n": 5, "main": ["Chili Cheese Dip", "Cheese Nachos"], "alt": ["WG Tortilla Chips", "…"], "sides": ["Baby Carrots", "Apple Crisps"]}
  ]
}
```

Filtering (configurable in one place):
- Block: `OKI- K8 Hot Bulk Lunch` only.
- Drop `MILK` and `CONDIMENTS`. Keep `ENTREES`, `VEGETABLE`, `FRUIT`, `GRAIN`, etc.
- Entrees include fixed alternates that repeat daily (sandwiches, protein kit). Move any
  entree that appears on ≥4 of the week's days into a single "Daily alternates" footer
  instead of repeating it in every column. This saves space on screen and in the payload.
- Trim long names, e.g. strip a "WG " prefix. Cap at about 4 entrees and 3 sides per day.

## Display (OG 2-bit, 800×480)

- Use the TRMNL Framework classes (`layout`, `columns`, `column`, `title`, `label`,
  `description`, `title_bar`) so the plugin matches native plugins and dithers cleanly.
- Layout: one row per day (Mon–Fri), all rows the same height: day label | mains (large, joined with " · ") | sides. Long mains get the full width instead of wrapping in narrow columns.
  bold, and the sides in regular weight. An off day gets a gray "No school".
- Footer: the "Daily alternates" line. The title bar reads "School Lunch · Week of Jan 4".
- Ship `full.liquid` first. `half_horizontal`, `half_vertical` and `quadrant` can come
  later for mashups (stubbed as "see full view" at first).
- Check rendering with `mise run lunch:preview` after each markup push. API keys can't
  call `get-playlist-item-preview`, so this uses the plugin screenshot API instead.
  Optional: run `trmnlp` (TRMNL's Ruby preview server) locally for faster iteration.

## Repo layout

```
.
├── AGENTS.md                  # canonical agent instructions (conventions, commands, safety)
├── CLAUDE.md                  # one line: @AGENTS.md
├── README.md
├── .gitignore                 # .env, .env.*, caches, __pycache__, .venv, tmp/, *.zip
├── .env.example               # TRMNL_API_KEY=, LUNCH_WEBHOOK_UUID=, MEALVIEWER_SCHOOL=
├── mise.toml                  # tool pins, env (.env loading), tasks
├── plans/                     # this file and future plans
├── plugins/
│   └── school-lunch/
│       ├── settings.yml       # strategy: webhook, name, refresh
│       ├── full.liquid
│       ├── half_horizontal.liquid / half_vertical.liquid / quadrant.liquid
│       └── README.md          # plugin_setting id, how to deploy
├── src/trmnl_assistant/
│   ├── trmnl.py               # thin TRMNL API client (token from env)
│   └── lunch/
│       ├── mealviewer.py      # fetch + parse
│       ├── select.py          # week-selection rules (pure, tested)
│       └── build.py           # compact payload builder (pure, tested)
├── tests/
│   ├── fixtures/              # trimmed MealViewer JSON, incl. the empty-break + Jan 4 case
│   └── test_select.py, test_build.py
└── .github/
    ├── workflows/
    │   ├── lunch.yml          # cron + workflow_dispatch: fetch → push
    │   └── ci.yml             # lint + tests on PRs
    ├── dependabot.yml         # github-actions ecosystem
    └── pull_request_template.md
```

Stack: **Python 3.12, stdlib only at runtime** (`urllib`, `zoneinfo`, `json`). Dev tools
are `pytest` and `ruff`, run through `uv`. Node isn't installed and nothing needs it. The
lunch script calls the HTTP API directly, so CI doesn't need the `trmnl` CLI. Locally,
the CLI is for setup and inspection, run through mise tasks.

### mise (tools, env, tasks)

[mise](https://github.com/jdx/mise) is the single entry point for local commands and
tool pinning. AGENTS.md says to use `mise run …` rather than calling tools directly.

```toml
# mise.toml
[tools]
python = "3.12"
uv = "latest"        # pin to an exact version at bootstrap
ruff = "latest"      # pin to an exact version at bootstrap

[env]
_.file = ".env"      # TRMNL_API_KEY etc.; missing file is fine in CI (secrets come from env)

[settings]
python.uv_venv_auto = true   # mise creates/activates .venv from uv

[tasks."lunch:build"]
description = "Fetch MealViewer and print the payload (no push)"
run = "uv run python -m trmnl_assistant.lunch build"

[tasks."lunch:push"]
description = "Build the payload and POST it to the TRMNL webhook"
run = "uv run python -m trmnl_assistant.lunch push"

[tasks."lunch:deploy-markup"]
description = "Upload plugins/school-lunch/* to the private plugin"
run = "uv run python -m trmnl_assistant.deploy school-lunch"

[tasks."lunch:preview"]
description = "Fetch the rendered image of the lunch playlist item"
run = "trmnl get-playlist-item-preview {{arg(name='item_id')}} > tmp/lunch.png"

[tasks.test]
run = "uv run pytest"

[tasks.lint]
run = ["ruff check .", "ruff format --check ."]

[tasks.ci]
depends = ["lint", "test"]
```

Notes:
- The `trmnl` CLI comes from Homebrew and isn't in the mise registry. Tasks that use it
  check that it's installed and print an install hint if it isn't. CI doesn't use it.
- `mise.lock` (`mise settings lockfile=true`) is committed so tool versions are exact.
- CI uses `jdx/mise-action` so GitHub Actions runs the same tools and tasks as local:
  `mise run ci` in `ci.yml` and `mise run lunch:push` in `lunch.yml`.
- `deploy` is a short Python module, not a shell pipeline. It reads every file in
  `plugins/<name>/`, builds the `{"files": {...}}` JSON body, and calls
  `import-plugin-setting-files`, so quoting stays sane.

## Phases

### Phase 0: Repo essentials
- [x] `git init`, `main` branch, remote `origin` → `github.com/danielmconrad/trmnl-assistant`
- [x] `.gitignore`. **Confirm `.env` is ignored before the first commit.**
- [x] `.env.example`, `mise.toml`, `pyproject.toml`, `README.md`
- [x] `AGENTS.md` covering:
  - the repo's purpose
  - commands: always via `mise run <task>`; `mise tasks` lists them
  - layout
  - secrets rules: never print or commit `TRMNL_API_KEY` or webhook UUIDs; read them from env
  - TRMNL conventions: plugin markup lives in `plugins/<name>/`; deploy via the mise task
  - the rule that account-changing CLI calls (create/delete settings, playlist edits)
    need explicit user approval
- [x] `CLAUDE.md` → `@AGENTS.md`
- [x] `.github/` (CI workflow, dependabot, PR template)
- [x] `mise trust && mise install`; check that `mise exec -- trmnl get-me` works (auth
      from `.env` through mise)

### Phase 1: Data pipeline (local, no TRMNL writes)
- [x] `mealviewer.py`: one range fetch, parse into `{date: [items]}` for the configured block
- [x] `select.py`: week-selection rules, with injectable `today` for tests
- [x] `build.py`: filtering, daily-alternate extraction, trimming, payload size check
      (fail loudly if over the limit)
- [x] Tests:
  - Sat/Sun roll forward
  - weekday stays on the current week
  - all-empty weeks skipped (fixture from today's data)
  - partial week (Jan 4 off)
  - nothing found in 8 weeks
- [x] `mise run lunch:build` prints a sensible payload for the week of Jan 4

### Phase 2: TRMNL plugin (needs approval for account writes)
- [x] `create-plugin-setting` "School Lunch" with `plugin_id: 37` (private, webhook). Record its id in
      `plugins/school-lunch/README.md` and the webhook UUID in `.env` / GH secret.
- [x] Write `settings.yml` + `full.liquid`, then `mise run lunch:deploy-markup`
- [x] `mise run lunch:push`. Check the preview image and confirm the payload limit.
- [x] `add-device-playlist-item` to put it on Fridge. Record the current playlist
      (`list-device-playlist` → `tmp/fridge-playlist-before.json`), then hide every other
      item with `bulk-update-device-playlist`. Needs explicit user approval when run.

### Phase 3: Automation
- [ ] Add repo secret `TRMNL_LUNCH_WEBHOOK_UUID`. **Blocked:** the API never returns
      the webhook UUID; it's only shown in the TRMNL web UI (plugin settings → Webhook URL).
- [x] `lunch.yml`: `schedule` once a day at about 05:30 Chicago (`30 11 * * *` UTC; GitHub
      cron is UTC and fires late), plus `workflow_dispatch`. Steps: checkout,
      `jdx/mise-action`, `mise run lunch:push`.
  - Retry MealViewer twice. On failure, **don't** push, so the screen keeps the last good week.
- [x] Use the workflow's failure notifications as the alert. TRMNL's
      `stopped_notification_enabled` is a second line of defense.

### Phase 4: Nice-to-haves (later)
- Mashup layouts (half/quadrant)
- Mark today's column (inverted header) when the device renders mid-week
- Allergen/vegetarian badges, if useful
- Reuse the same pattern for future plugins (each gets a `plugins/<name>/` + a `src` module + a workflow)

## Risks

| Risk | Mitigation |
|---|---|
| Webhook payload limit (5 kB) | Compact keys, dedupe alternates, size assert in tests; fall back to Pages + polling |
| MealViewer API is undocumented and may change | Fixture tests, fail without pushing, workflow failure email |
| GH cron delays | Daily cadence tolerates hours of delay |
| 2-bit rendering legibility | Framework classes only, preview after each deploy, ≥16px text |
| Leaking secrets | Private repo; `.gitignore` in the first commit; secrets only via env / GH secrets; AGENTS.md rule |

## Decisions (2026-12-21)

1. **Menu:** `OKI- K8 Hot Bulk Lunch` only. No breakfast, snacks or PreK.
2. **Playlist:** for now, School Lunch is the only visible item on Fridge. The existing
   items ("Weather" weather, "Family Calendar", "2026") are **hidden**
   (`visible: false` via `bulk-update-device-playlist`), not deleted, so they can come
   back with one command. No schedule is needed while it's the only item.
3. **CLI auth:** bearer token from `TRMNL_API_KEY` in `.env`, loaded by mise. Verified working.
4. **Repo:** public, with the school's identifying settings kept in secrets.

## Progress log (2026-12-21)

- **Phase 0:** PR #1. CI couldn't run because GitHub Actions is blocked on the account:
  *"recent account payments have failed or your spending limit needs to be increased."*
- **Phase 1:** PR #2 (stacked). 27 tests on a real fixture (Nov 23 – Feb 12).
- **Phase 2:** PR #3 (stacked). Plugin setting **578021** created (webhook), markup
  deployed, Jan 4 week pushed, Fridge playlist item **956060** added. "Weather"
  (534381) hidden; it was the only other Fridge item. Backup in
  `tmp/fridge-playlist-before.json`.
  - Push paths: `POST /api/plugin_settings/{uuid}/data` (no auth) or `{id}/data` with the API key.
  - `/api/plugin_settings/{id}/configuration` and the playlist preview endpoint reject API keys.
- **Phase 3:** `lunch.yml` (daily at 11:30 UTC + manual). Waiting on the webhook secret
  and on Actions billing. No change-detection cache: one push a day is far under any
  rate limit, and the "updated" date changes daily anyway.
