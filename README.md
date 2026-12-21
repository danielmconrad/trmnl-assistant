# trmnl-assistant

Scripts, plugins and automation for managing my [TRMNL](https://trmnl.com) account.

## Setup

```sh
brew install mise          # if needed; then `mise activate` in your shell
cp .env.example .env       # fill in TRMNL_API_KEY
mise trust && mise run setup
mise run ci
```

See [AGENTS.md](AGENTS.md) for conventions and [plans/](plans/) for what's planned.
