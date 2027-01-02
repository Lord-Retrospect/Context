from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image

DESKTOP_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = DESKTOP_ROOT.parent
RESOURCE_APP = DESKTOP_ROOT / "resources" / "app"
TAURI_ROOT = DESKTOP_ROOT / "src-tauri"
ICON_ROOT = TAURI_ROOT / "icons"

EXCLUDED_DIRS = {"Tests", "Docs", "desktop", "data", "__pycache__", ".git", ".pytest_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".env", ".pem", ".key"}


def copy_application_resources() -> None:
    if RESOURCE_APP.exists():
        shutil.rmtree(RESOURCE_APP)
    RESOURCE_APP.mkdir(parents=True)
    for source in APP_ROOT.iterdir():
        if source.name in EXCLUDED_DIRS or source.name.startswith("."):
            continue
        destination = RESOURCE_APP / source.name
        if source.is_dir():
            shutil.copytree(
                source,
                destination,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.env", "*.pem", "*.key"),
            )
        elif source.suffix.lower() not in EXCLUDED_SUFFIXES or source.name == "cacert.pem":
            shutil.copy2(source, destination)

    required = [
        RESOURCE_APP / "index.html",
        RESOURCE_APP / "app.js",
        RESOURCE_APP / "server.py",
        RESOURCE_APP / "global_data.py",
        RESOURCE_APP / "bulk_acquisition.py",
        RESOURCE_APP / "netutil.py",
        RESOURCE_APP / "global_master.py",
        RESOURCE_APP / "global-download.js",
        RESOURCE_APP / "historic.mjs",
        RESOURCE_APP / "page-datasets.mjs",
        RESOURCE_APP / "cacert.pem",
        RESOURCE_APP / "assets" / "cliopatria-manifest.json",
        RESOURCE_APP / "empire_data.py",
        RESOURCE_APP / "spaceport_data.py",
        RESOURCE_APP / "size_estimates.py",
        RESOURCE_APP / "empire_package.py",
        RESOURCE_APP / "naval_assets.py",
        RESOURCE_APP / "assets" / "icons" / "naval" / "manifest.json",
        RESOURCE_APP / "VERSION.txt",
        RESOURCE_APP / "assets" / "context-map-icons.png",
    ]
    missing = [str(path.relative_to(RESOURCE_APP)) for path in required if not path.is_file()]
    if missing:
        raise RuntimeError(f"Desktop resource staging is incomplete: {missing}")
    naval_manifest = json.loads((RESOURCE_APP / "assets" / "icons" / "naval" / "manifest.json").read_text(encoding="utf-8"))
    missing_naval_icons = [
        entry.get("file") for entry in naval_manifest.values()
        if not entry.get("file") or not (RESOURCE_APP / "assets" / "icons" / "naval" / entry["file"]).is_file()
    ]
    if missing_naval_icons:
        raise RuntimeError(f"Desktop resource staging is missing supplied naval icons: {missing_naval_icons}")
    version = (RESOURCE_APP / "VERSION.txt").read_text(encoding="utf-8").strip()
    if version != "1.3.1":
        raise RuntimeError(f"Expected Context 1.3.1 resources, found {version!r}")


def build_windows_icons() -> None:
    approved_logo = APP_ROOT / "assets" / "context-logo-outline.png"
    if not approved_logo.is_file():
        raise FileNotFoundError(f"Approved Context logo not found: {approved_logo}")
    ICON_ROOT.mkdir(parents=True, exist_ok=True)

    with Image.open(approved_logo) as source:
        artwork = source.convert("RGBA")
        canvas = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        artwork.thumbnail((220, 220), Image.Resampling.LANCZOS)
        x = (256 - artwork.width) // 2
        y = (256 - artwork.height) // 2
        canvas.alpha_composite(artwork, (x, y))
        canvas.save(ICON_ROOT / "icon.png", format="PNG")
        canvas.save(
            ICON_ROOT / "icon.ico",
            format="ICO",
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )


def main() -> None:
    copy_application_resources()
    build_windows_icons()
    print(f"Staged Context { (RESOURCE_APP / 'VERSION.txt').read_text(encoding='utf-8').strip() } resources.")
    print("Generated PNG/ICO containers from the approved outline logo; no artwork was redrawn.")


if __name__ == "__main__":
    main()
