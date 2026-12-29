# YouTube Downloader

A small, carefully designed desktop application for downloading a
YouTube video, at the highest resolution available, to a folder of
your choice.

Built with Python and a custom-themed [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
interface on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp) for the
actual video extraction and download.

## Features

- Paste a YouTube video URL and pick a save location
- Downloads the highest resolution available for that video
- Responsive UI — downloading never freezes the window
- A single, always-present status line for progress, success, and
  errors — no raw tracebacks, no disruptive popups
- A restrained visual design: one consistent spacing/color/typography
  system throughout, light and dark mode aware

This app does one thing: download a single YouTube video. It
intentionally does not do playlists, audio-only extraction,
subtitles, batch downloads, or accounts.

## Design

The interface follows a small, explicit design system defined in
`src/youtube_downloader/theme.py`:

- **Spacing** — a single 4px-based scale (`SPACE`), used for every
  margin and gap instead of one-off pixel values
- **Color** — a restrained neutral palette with one accent color and
  desaturated success/error tones, defined separately for light and
  dark mode
- **Typography** — resolved at runtime to the best system font
  actually installed (SF Pro / Segoe UI Variable / Inter / etc.),
  with a small, deliberate type scale
- **Layout** — one primary action, one input pair, and a status rail
  that's always present in the layout so nothing shifts between idle,
  downloading, success, and error states

Nothing here is decorative for its own sake — every choice maps back
to the existing three-step workflow (paste a link, choose a folder,
download).

## Requirements

- **Python 3.11 or newer** (developed and tested against the current
  3.13/3.14 stable releases)
- **[ffmpeg](https://ffmpeg.org/download.html)** — optional, but
  recommended. YouTube serves resolutions above 1080p as separate
  video and audio streams that must be merged; without ffmpeg on your
  `PATH`, the app automatically falls back to the best single
  combined stream it can find (typically up to 1080p).

## Installation

Clone or download this repository, then install it into a virtual
environment:

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install .
```

For development (editable install plus test/lint tooling):

```bash
pip install -e ".[dev]"
```

## Running the app

After installation, either of these works:

```bash
youtube-downloader
```

```bash
python -m youtube_downloader
```

## Usage

1. Paste the YouTube video URL into the **Video URL** field.
2. Confirm or change the **Save to** folder (it defaults to your
   Downloads folder), using **Browse** if you'd like to pick another one.
3. Click **Download Video**.
4. The window stays responsive while the download runs. You'll see a
   progress indicator, then a confirmation dialog once the file is saved.

## Project structure

```
youtube-downloader/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/
│   └── youtube_downloader/
│       ├── __init__.py
│       ├── __main__.py        # `python -m youtube_downloader`
│       ├── app.py             # CustomTkinter GUI
│       ├── theme.py           # Design tokens: spacing, color, type scale
│       ├── downloader.py      # yt-dlp download logic (UI-agnostic)
│       ├── validation.py      # URL / folder input validation
│       ├── config.py          # Constants, default paths
│       ├── logging_config.py  # Logging setup
│       └── assets/
│           └── logo.png
└── tests/
    └── test_validation.py
```

## Testing

```bash
pip install -e ".[dev]"
pytest
```

`test_validation.py` covers URL and destination-folder validation and
has no GUI or network dependencies, so it runs anywhere.

Manual checks worth doing after any change, since download behavior
depends on YouTube's live API and can't be fully covered by
unit tests:

- App launches and the window renders correctly
- A blank URL and a non-YouTube URL are both rejected with a clear message
- A valid URL downloads successfully to the chosen folder
- The window stays responsive during a download
- An invalid destination folder is rejected with a clear message

## Troubleshooting

- **"Couldn't reach YouTube"** — check your internet connection; if it
  persists, YouTube may have changed something server-side. Update
  yt-dlp (`pip install -U yt-dlp`), which ships frequent fixes for
  exactly this.
- **Video downloads but has no sound / low resolution** — install
  ffmpeg and make sure it's on your `PATH`, then try again.
- **"This video is unavailable"** — the video may be private, deleted,
  or region-locked; there's nothing the app can do about that.

## Compatibility

Tested on Windows, macOS, and Linux. The UI, icon loading, and default
download folder are all resolved at runtime — nothing in the app
assumes a specific machine, username, or working directory.

## License

MIT — see [LICENSE](LICENSE).


---

If you found this repository useful, you can support [Shanmukh Sharma’s open-source work](https://buymeacoffee.com/shanmukhsharma).

[![Buy me a coffee](https://img.shields.io/badge/Buy_me_a_coffee-FFDD00?style=flat-square&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/shanmukhsharma)
