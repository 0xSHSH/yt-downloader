"""Application-wide constants and default settings.

Nothing in this module should assume a particular user, operating
system, or filesystem layout — all paths are resolved at runtime.
"""

from __future__ import annotations

from pathlib import Path

APP_NAME = "YouTube Downloader"
APP_VERSION = "2.0.0"

# Directory containing this package (works regardless of the current
# working directory the app was launched from).
PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "logo.png"

# Sensible, portable default: the user's Downloads folder if it exists,
# otherwise their home directory. Never a developer's personal path.
def default_download_dir() -> Path:
    home = Path.home()
    downloads = home / "Downloads"
    return downloads if downloads.is_dir() else home


APPEARANCE_MODE = "System"  # "System" | "Light" | "Dark"
