"""Input validation for user-supplied data (URL, destination folder)."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

_VALID_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


class ValidationError(ValueError):
    """Raised when user input fails validation, with a user-facing message."""


def validate_youtube_url(raw_url: str) -> str:
    """Validate and normalize a YouTube URL.

    Returns the trimmed URL if valid, otherwise raises ValidationError
    with a message suitable for showing directly to the user.
    """
    url = raw_url.strip()

    if not url:
        raise ValidationError("Please paste a YouTube URL first.")

    parsed = urlparse(url if "://" in url else f"https://{url}")

    if parsed.scheme not in ("http", "https"):
        raise ValidationError("The URL must start with http:// or https://")

    host = parsed.netloc.lower()
    if host not in _VALID_HOSTS:
        raise ValidationError("That doesn't look like a YouTube link.")

    if parsed.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if parsed.path != "/watch" or "v=" not in parsed.query:
            raise ValidationError(
                "That looks like a YouTube link, but not a single video link."
            )
    elif parsed.hostname in ("youtu.be", "www.youtu.be"):
        if len(parsed.path.strip("/")) == 0:
            raise ValidationError("That YouTube link is missing a video ID.")

    return url


def validate_destination_dir(raw_path: str) -> Path:
    """Validate the chosen download folder.

    Returns a resolved Path if valid, otherwise raises ValidationError.
    """
    text = raw_path.strip()
    if not text:
        raise ValidationError("Please choose a download location first.")

    path = Path(text).expanduser()

    if not path.exists():
        raise ValidationError(f"This folder doesn't exist:\n{path}")
    if not path.is_dir():
        raise ValidationError(f"This isn't a folder:\n{path}")

    return path.resolve()
