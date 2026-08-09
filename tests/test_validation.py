"""Unit tests for youtube_downloader.validation.

Run with: pytest
These tests only exercise pure-Python logic and do not require
yt-dlp, customtkinter, or a display — they run anywhere Python does.
"""

from __future__ import annotations

import pytest

from youtube_downloader.validation import (
    ValidationError,
    validate_destination_dir,
    validate_youtube_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtube.com/watch?v=dQw4w9WgXcQ",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "youtube.com/watch?v=dQw4w9WgXcQ",  # scheme-less input is tolerated
        "  https://youtu.be/dQw4w9WgXcQ  ",  # surrounding whitespace
    ],
)
def test_accepts_valid_youtube_urls(url: str) -> None:
    assert validate_youtube_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "not a url",
        "https://example.com/watch?v=abc",
        "https://vimeo.com/12345",
        "https://www.youtube.com/",
        "https://youtu.be/",
        "ftp://youtube.com/watch?v=abc",
    ],
)
def test_rejects_invalid_urls(url: str) -> None:
    with pytest.raises(ValidationError):
        validate_youtube_url(url)


def test_rejects_missing_destination(tmp_path) -> None:
    with pytest.raises(ValidationError):
        validate_destination_dir(str(tmp_path / "does-not-exist"))


def test_rejects_file_as_destination(tmp_path) -> None:
    file_path = tmp_path / "not_a_folder.txt"
    file_path.write_text("hello")
    with pytest.raises(ValidationError):
        validate_destination_dir(str(file_path))


def test_accepts_existing_directory(tmp_path) -> None:
    result = validate_destination_dir(str(tmp_path))
    assert result == tmp_path.resolve()


def test_rejects_blank_destination() -> None:
    with pytest.raises(ValidationError):
        validate_destination_dir("   ")
