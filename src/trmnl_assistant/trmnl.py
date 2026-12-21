"""Minimal TRMNL API client (stdlib only). Never log the API key or webhook UUIDs."""

import json
import os
import urllib.request

BASE = "https://trmnl.com/api"
USER_AGENT = "trmnl-assistant"


class TrmnlError(RuntimeError):
    pass


def _request(method: str, url: str, body: dict | None = None, token: str | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:500]
        # Strip the URL: webhook URLs embed a secret UUID.
        raise TrmnlError(f"{method} failed: HTTP {e.code}: {detail}") from None
    return json.loads(text) if text.strip() else {}


def api(method: str, path: str, body: dict | None = None) -> dict:
    """Call the account API with TRMNL_API_KEY (local use only)."""
    token = os.environ.get("TRMNL_API_KEY")
    if not token:
        raise TrmnlError("TRMNL_API_KEY is not set (run through mise so .env is loaded)")
    return _request(method, f"{BASE}{path}", body, token)


def push_webhook(uuid: str, merge_variables: dict) -> dict:
    """Replace a private plugin's merge variables via its webhook UUID (no API key needed)."""
    body = {"merge_variables": merge_variables}
    return _request("POST", f"{BASE}/plugin_settings/{uuid}/data", body)


def push_data(setting_id: int, merge_variables: dict) -> dict:
    """Same as push_webhook, but by numeric id with TRMNL_API_KEY (local fallback)."""
    return api("POST", f"/plugin_settings/{setting_id}/data", {"merge_variables": merge_variables})
