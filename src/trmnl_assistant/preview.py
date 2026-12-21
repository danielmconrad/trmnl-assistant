"""Render a plugin's current data with TRMNL and save the preview PNG.

Usage: python -m trmnl_assistant.preview <plugin-dir-name> [size] [device_model]
Writes tmp/<plugin>-<size>.png (reduced resolution: for checking layout only).
"""

import base64
import sys
import time

from . import trmnl
from .deploy import ROOT, plugin_files


def render(setting_id: int, size: str, model: str, timeout: float = 90) -> bytes:
    base = f"/plugin_settings/{setting_id}/screenshots"
    job = trmnl.api("POST", base, {"size": size, "device_model": model})["data"]
    deadline = time.monotonic() + timeout
    while job.get("status") != "complete":
        if job.get("status") not in {"pending", "processing", "queued", "running"}:
            raise trmnl.TrmnlError(f"render failed: {job}")
        if time.monotonic() > deadline:
            raise trmnl.TrmnlError("render timed out")
        time.sleep(2)
        job = trmnl.api("GET", f"{base}/{job['job_id']}")["data"]
    return base64.b64decode(job["preview_base64"])


def main(argv: list[str]) -> int:
    if not 1 <= len(argv) <= 3:
        print(__doc__, file=sys.stderr)
        return 2
    name, size, model = (*argv, "markup_full", "og_plus")[:3]
    setting_id, _ = plugin_files(name)
    out = ROOT / "tmp" / f"{name}-{size.removeprefix('markup_')}.png"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(render(setting_id, size, model))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
