"""Logging configuration for the application.

Logs go to the console for developers; the GUI never shows raw
tracebacks to the end user (see gui_helpers / app for that layer).
"""

from __future__ import annotations

import logging


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root logging once, idempotently."""
    root = logging.getLogger()
    if root.handlers:
        # Already configured (e.g. re-entrant call) — avoid duplicate handlers.
        return

    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )
    )
    root.addHandler(handler)

    # Silence noisy third-party debug chatter unless explicitly requested.
    logging.getLogger("yt_dlp").setLevel(logging.WARNING)
