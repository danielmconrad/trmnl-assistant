# AGENTS.md

This repo holds scripts, TRMNL plugins and automation for one person's TRMNL account
(device "Fridge", a TRMNL OG 2-bit, 800×480, 4 grays, time zone America/Chicago).

## Commands

Always use mise. Don't call tools directly unless no task exists.

| Task | What it does |
|---|---|
| `mise run setup` | Install pinned tools (`mise.toml`/`mise.lock`) and Python deps (`uv.lock`) |
| `mise run ci` | Lint (ruff, actionlint) + tests. Must pass before any PR merges |
| `mise run fmt` | Auto-format and fix lint |
| `mise tasks` | List every task, including plugin tasks such as `lunch:*` |

mise loads `.env`, so tasks see `TRMNL_API_KEY` without sourcing anything. Outside a
task, use `mise exec -- <cmd>`.

## Layout

- `plans/`: numbered plans. Read the relevant plan before larger changes and update it when decisions change.
- `plugins/<name>/`: TRMNL private plugin source (`settings.yml`, `*.liquid`) plus a README with the plugin setting id.
- `src/trmnl_assistant/`: Python, **stdlib only at runtime** (pytest is dev-only).
  - `trmnl.py`: TRMNL API client.
  - `<plugin>/`: data pipeline for each plugin.
- `tests/`: pytest. Fixtures are trimmed real responses in `tests/fixtures/`.
- `.github/workflows/`: CI and scheduled jobs. Actions are pinned to commit SHAs.

## Secrets and privacy

**This repo is public.** Never commit anything that identifies the family: the school
(name, MealViewer id or URL, address), neighborhood or location names, device names
beyond "Fridge", or people's names. These go in `.env` locally and in GitHub secrets
for CI (`MEALVIEWER_SCHOOL`, `LUNCH_TITLE`). Fixtures must be scrubbed the same way.

- `TRMNL_API_KEY` is account-wide. Keep it local in `.env`; never put it in GitHub, logs, fixtures or commits.
- Webhook UUIDs (`TRMNL_*_WEBHOOK_UUID`) are also secret. In CI they come from GitHub secrets.
- Never print secret values. Redact them when showing API output.

## TRMNL

- API base: `https://trmnl.com/api`. Use bearer auth with `TRMNL_API_KEY`. The `trmnl`
  CLI (Homebrew, not managed by mise) wraps the same API.
- Private plugins are `plugin_id: 37`. Their markup is deployed from `plugins/<name>/` with a mise task, never edited in the web UI.
- Design for 2-bit e-ink: use TRMNL Framework classes, keep text large and high-contrast, and check the rendered preview after each markup deploy.
- Calls that change the account (creating or deleting plugin settings, editing playlists, changing devices) need the user's explicit approval unless the current task already grants it.

## Git

- `main` is protected by convention: work on a branch, open a PR, wait for CI to pass, then merge.
- Commit messages are short and imperative.
