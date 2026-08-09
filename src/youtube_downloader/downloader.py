"""Video download logic, built on yt-dlp (the actively maintained
successor to youtube-dl / pytube for extracting and downloading
YouTube media as of 2026).

This module knows nothing about the GUI: it exposes a single
`download_highest_resolution` function plus a small result/error
vocabulary that the UI layer translates into user-facing messages.
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import yt_dlp

logger = logging.getLogger(__name__)

# Called with a float in [0, 1] for known-size progress, or None while
# the size is still being determined.
ProgressCallback = Callable[[Optional[float]], None]


class DownloadError(Exception):
    """A download failed for a reason we can explain to the user."""


@dataclass(frozen=True)
class DownloadResult:
    title: str
    file_path: Path


def _format_selector() -> str:
    """Prefer the highest-resolution video merged with the best audio.

    YouTube serves resolutions above 1080p as separate video/audio
    streams, so reaching the true "highest resolution" requires
    merging them (via ffmpeg). If ffmpeg isn't available, yt-dlp
    automatically falls back to the best single progressive stream.
    """
    if shutil.which("ffmpeg"):
        return "bestvideo+bestaudio/best"
    return "best"


def download_highest_resolution(
    url: str,
    destination: Path,
    *,
    on_progress: Optional[ProgressCallback] = None,
) -> DownloadResult:
    """Download the highest-resolution stream of a single YouTube video.

    Raises DownloadError with a human-readable message on failure.
    Safe to call from a background thread; does not touch any UI state.
    """

    def _hook(status: dict) -> None:
        if on_progress is None:
            return
        if status.get("status") != "downloading":
            return
        total = status.get("total_bytes") or status.get("total_bytes_estimate")
        downloaded = status.get("downloaded_bytes", 0)
        on_progress((downloaded / total) if total else None)

    options = {
        "format": _format_selector(),
        "merge_output_format": "mp4",
        "outtmpl": str(destination / "%(title)s.%(ext)s"),
        "restrictfilenames": True,
        "noplaylist": True,
        "progress_hooks": [_hook],
        "quiet": True,
        "no_warnings": True,
        "logger": logger,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            file_path = Path(ydl.prepare_filename(info))
            # If ffmpeg merged into .mp4, prepare_filename may still report
            # the pre-merge extension — resolve to what was actually written.
            if not file_path.exists():
                candidate = file_path.with_suffix(".mp4")
                if candidate.exists():
                    file_path = candidate
            return DownloadResult(title=info.get("title", "video"), file_path=file_path)

    except yt_dlp.utils.DownloadError as exc:
        logger.warning("Download failed for %s: %s", url, exc)
        raise DownloadError(_friendly_message(str(exc))) from exc
    except OSError as exc:
        logger.exception("Filesystem error while downloading %s", url)
        raise DownloadError(f"A filesystem error occurred: {exc.strerror or exc}") from exc
    except Exception as exc:  # pragma: no cover - defensive catch-all
        logger.exception("Unexpected error while downloading %s", url)
        raise DownloadError("An unexpected error occurred. Check the logs for details.") from exc


def _friendly_message(raw_message: str) -> str:
    """Map common yt-dlp failure text to a short, user-facing message."""
    lowered = raw_message.lower()
    if "private video" in lowered:
        return "This video is private and can't be downloaded."
    if "video unavailable" in lowered:
        return "This video is unavailable. It may have been removed."
    if "sign in" in lowered or "age" in lowered and "restrict" in lowered:
        return "This video is age-restricted and can't be downloaded without an account."
    if "unable to download webpage" in lowered or "urlopen error" in lowered or "timed out" in lowered:
        return "Couldn't reach YouTube. Check your internet connection and try again."
    if "unsupported url" in lowered:
        return "That link isn't a supported YouTube video URL."
    return "The video couldn't be downloaded. It may be unavailable or region-locked."
