# School Lunch

Shows the K-8 hot lunch menu for a whole school week (Mon–Fri) from MealViewer. The
school (`MEALVIEWER_SCHOOL`) and display title (`LUNCH_TITLE`) come from `.env` locally
and from GitHub secrets in CI. They're never committed. Built for the TRMNL OG (2-bit, 800×480).

- TRMNL private plugin setting: **578021** ("School Lunch", webhook strategy)
- Fridge playlist item: **956060**
- Data: `src/trmnl_assistant/lunch/`; settings in `config.py`
- Schedule: `.github/workflows/lunch.yml` (daily). Secrets: `TRMNL_LUNCH_WEBHOOK_UUID`,
  `MEALVIEWER_SCHOOL`, `LUNCH_TITLE`

## Which week

Weekdays show the current week; from Saturday on, the next week. If that week has no
lunch at all (a break), it moves forward to the first week with any menu, up to 8 weeks
ahead. Days without a menu show "No school".

## Tasks

| Task | What |
|---|---|
| `mise run lunch:build` | Fetch and print the payload (no push) |
| `mise run lunch:push` | Push the payload (webhook UUID, or API key locally) |
| `mise run lunch:deploy-markup` | Upload `settings.yml` + `*.liquid` |
| `mise run lunch:preview` | Render with TRMNL → `tmp/school-lunch-full.png` |

Only `full.liquid` exists. Add `half_*.liquid`/`quadrant.liquid` before using this in a mashup.
