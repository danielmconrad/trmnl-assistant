"""Upload a plugin's source files (plugins/<name>/) to its TRMNL private plugin.

Usage: python -m trmnl_assistant.deploy <plugin-dir-name>
The plugin setting id is read from the `id:` line of the plugin's settings.yml.
"""

import re
import sys
from pathlib import Path

from . import trmnl

ROOT = Path(__file__).resolve().parents[2]
UPLOADED = {".liquid", ".yml"}


def plugin_files(name: str) -> tuple[int, dict[str, str]]:
    folder = ROOT / "plugins" / name
    files = {p.name: p.read_text() for p in sorted(folder.iterdir()) if p.suffix in UPLOADED}
    if "settings.yml" not in files:
        raise SystemExit(f"{folder}/settings.yml is required")
    m = re.search(r"^id:\s*(\d+)\s*$", files["settings.yml"], re.MULTILINE)
    if not m:
        raise SystemExit(f"{folder}/settings.yml has no numeric `id:`")
    return int(m.group(1)), files


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    setting_id, files = plugin_files(argv[0])
    trmnl.api("PUT", f"/plugin_settings/{setting_id}/files", {"files": files})
    print(f"uploaded {', '.join(files)} to plugin setting {setting_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
