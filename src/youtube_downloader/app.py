"""Desktop GUI for the YouTube Downloader.

Built with CustomTkinter (a maintained layer over the standard
library's tkinter) driven entirely by the design tokens in
`youtube_downloader.theme` — no ad-hoc colors, spacing, or font sizes
are chosen inline here. The layout, states, and interaction details
are deliberately restrained: one primary action, one input pair, and
a single always-present status rail that never shifts the layout
between idle / working / done / failed.
"""

from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Optional

import customtkinter as ctk
from PIL import Image

from youtube_downloader import config, theme
from youtube_downloader.downloader import DownloadError, download_highest_resolution
from youtube_downloader.logging_config import configure_logging
from youtube_downloader.validation import ValidationError, validate_destination_dir, validate_youtube_url

logger = logging.getLogger(__name__)


# ------------------------------------------------------------- UI events
# Messages sent from the background download thread to the UI thread.
# Plain data classes — no widget access happens off the main thread.


class _UIEvent:
    class Progress:
        def __init__(self, fraction: Optional[float]) -> None:
            self.fraction = fraction

    class Success:
        def __init__(self, title: str, file_path: Path) -> None:
            self.title = title
            self.file_path = file_path

    class Failure:
        def __init__(self, message: str) -> None:
            self.message = message


class YouTubeDownloaderApp(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode(config.APPEARANCE_MODE)

        self._events: "queue.Queue[object]" = queue.Queue()
        self._download_thread: Optional[threading.Thread] = None

        # Typography is resolved at runtime against the fonts actually
        # installed on this machine (see theme.resolve_font_family).
        self._type = theme.TypeScale(family=theme.resolve_font_family())

        self._configure_window()
        self._build_layout()
        self._apply_appearance()
        self.after(100, self._poll_events)
        self.url_entry.focus_set()

    # --------------------------------------------------------- window

    def _configure_window(self) -> None:
        self.title(config.APP_NAME)
        self.resizable(False, False)

        width, height = theme.WINDOW_SIZE
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 3  # slightly above center, like a launcher dialog
        self.geometry(f"{width}x{height}+{x}+{y}")

        self._set_window_icon()

    def _set_window_icon(self) -> None:
        if not config.ICON_PATH.exists():
            logger.debug("Icon not found at %s — continuing without one.", config.ICON_PATH)
            return
        try:
            icon = tk.PhotoImage(file=str(config.ICON_PATH))
            self.iconphoto(True, icon)
            self._icon_ref = icon  # keep a reference alive
        except tk.TclError:
            logger.debug("Could not load window icon.", exc_info=True)

    def _current_mode(self) -> theme.Mode:
        return "dark" if ctk.get_appearance_mode() == "Dark" else "light"

    def _apply_appearance(self) -> None:
        """Set the window background for the active light/dark mode.

        Every other widget already carries a (light, dark) color tuple
        via `theme.dual(...)` and switches automatically; the root
        window itself needs one concrete color, resolved here.
        """
        p = theme.palette_for(self._current_mode())
        self.configure(fg_color=p.bg)

    # ------------------------------------------------------------ layout

    def _build_layout(self) -> None:
        s = theme.SPACE
        t = self._type

        root = ctk.CTkFrame(self, fg_color="transparent")
        root.pack(fill="both", expand=True, padx=s["xl"], pady=s["xl"])
        root.grid_columnconfigure(0, weight=1)

        self._build_header(root, row=0)
        self._build_field(
            root,
            row=1,
            label="VIDEO URL",
            top_pad=s["xl"],
        )
        self.url_entry = self._make_entry(root, placeholder="https://www.youtube.com/watch?v=…")
        self.url_entry.grid(row=2, column=0, sticky="ew")
        self.url_entry.bind("<Return>", lambda _e: self._on_download_clicked())

        self._build_field(root, row=3, label="SAVE TO", top_pad=s["md"])

        dest_row = ctk.CTkFrame(root, fg_color="transparent")
        dest_row.grid(row=4, column=0, sticky="ew")
        dest_row.grid_columnconfigure(0, weight=1)

        self.path_entry = self._make_entry(dest_row)
        self.path_entry.grid(row=0, column=0, sticky="ew")
        self.path_entry.insert(0, str(config.default_download_dir()))

        self.browse_button = ctk.CTkButton(
            dest_row,
            text="Browse",
            width=theme.BROWSE_BUTTON_WIDTH,
            height=theme.CONTROL_HEIGHT,
            corner_radius=theme.RADIUS["md"],
            font=ctk.CTkFont(family=t.family, size=t.button, weight="normal"),
            fg_color=theme.dual("surface"),
            hover_color=theme.dual("track"),
            text_color=theme.dual("text_primary"),
            border_width=theme.BORDER_WIDTH,
            border_color=theme.dual("border"),
            command=self._on_browse,
        )
        self.browse_button.grid(row=0, column=1, padx=(s["xs"], 0))

        # Primary action
        self.download_button = ctk.CTkButton(
            root,
            text="Download Video",
            height=theme.CONTROL_HEIGHT,
            corner_radius=theme.RADIUS["md"],
            font=ctk.CTkFont(family=t.family, size=t.button, weight="bold"),
            fg_color=theme.dual("accent"),
            hover_color=theme.dual("accent_hover"),
            text_color=theme.dual("on_accent"),
            command=self._on_download_clicked,
        )
        self.download_button.grid(row=5, column=0, sticky="ew", pady=(s["lg"], 0))

        self._build_status_rail(root, row=6)

    def _build_header(self, parent: ctk.CTkFrame, row: int) -> None:
        s = theme.SPACE
        t = self._type

        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.grid(row=row, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        brand_image = self._load_brand_image()
        if brand_image is not None:
            mark = ctk.CTkLabel(header, image=brand_image, text="")
            mark.grid(row=0, column=0, rowspan=2, padx=(0, s["xs"]), sticky="n")

        title = ctk.CTkLabel(
            header,
            text="YouTube Downloader",
            font=ctk.CTkFont(family=t.family, size=t.title, weight="bold"),
            text_color=theme.dual("text_primary"),
            anchor="w",
        )
        title.grid(row=0, column=1, sticky="w")

        subtitle = ctk.CTkLabel(
            header,
            text="Paste a link, choose a folder, download.",
            font=ctk.CTkFont(family=t.family, size=t.subtitle),
            text_color=theme.dual("text_secondary"),
            anchor="w",
        )
        subtitle.grid(row=1, column=1, sticky="w", pady=(2, 0))

    def _build_field(self, parent: ctk.CTkFrame, row: int, label: str, top_pad: int) -> None:
        t = self._type
        lbl = ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(family=t.family, size=t.label, weight="bold"),
            text_color=theme.dual("text_muted"),
            anchor="w",
        )
        lbl.grid(row=row, column=0, sticky="w", pady=(top_pad, theme.SPACE["2xs"]))

    def _make_entry(self, parent: ctk.CTkFrame, placeholder: str = "") -> ctk.CTkEntry:
        t = self._type
        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=theme.CONTROL_HEIGHT,
            corner_radius=theme.RADIUS["md"],
            border_width=theme.BORDER_WIDTH,
            border_color=theme.dual("border"),
            fg_color=theme.dual("surface"),
            text_color=theme.dual("text_primary"),
            placeholder_text_color=theme.dual("text_muted"),
            font=ctk.CTkFont(family=t.family, size=t.body),
        )
        entry.bind("<FocusIn>", lambda _e, w=entry: self._on_entry_focus(w, True))
        entry.bind("<FocusOut>", lambda _e, w=entry: self._on_entry_focus(w, False))
        return entry

    def _on_entry_focus(self, entry: ctk.CTkEntry, focused: bool) -> None:
        color = theme.dual("border_focus") if focused else theme.dual("border")
        entry.configure(border_color=color)

    def _build_status_rail(self, parent: ctk.CTkFrame, row: int) -> None:
        """A persistent progress rail + status line.

        Always present in the layout (never grid_remove'd) so the rest
        of the window never shifts between idle, working, and done.
        """
        s = theme.SPACE
        t = self._type

        rail = ctk.CTkFrame(parent, fg_color="transparent", height=48)
        rail.grid(row=row, column=0, sticky="ew", pady=(s["lg"], 0))
        rail.grid_propagate(False)
        rail.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(
            rail,
            height=4,
            corner_radius=2,
            fg_color=theme.dual("track"),
            progress_color=theme.dual("accent"),
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=0, sticky="ew")

        self.status_label = ctk.CTkLabel(
            rail,
            text="",
            font=ctk.CTkFont(family=t.family, size=t.status),
            text_color=theme.dual("text_secondary"),
            anchor="w",
            justify="left",
        )
        self.status_label.grid(row=1, column=0, sticky="w", pady=(s["xs"], 0))

    def _load_brand_image(self) -> Optional[ctk.CTkImage]:
        if not config.ICON_PATH.exists():
            return None
        try:
            pil_image = Image.open(config.ICON_PATH)
            size = (26, 26)
            return ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=size)
        except Exception:
            logger.debug("Could not load brand image.", exc_info=True)
            return None

    # ----------------------------------------------------------- actions

    def _on_browse(self) -> None:
        chosen = filedialog.askdirectory(
            initialdir=self.path_entry.get() or str(config.default_download_dir()),
            title="Choose a download location",
        )
        if chosen:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, chosen)

    def _on_download_clicked(self) -> None:
        if self._download_thread is not None and self._download_thread.is_alive():
            return  # a download is already running — the button is disabled, but guard anyway

        try:
            url = validate_youtube_url(self.url_entry.get())
            destination = validate_destination_dir(self.path_entry.get())
        except ValidationError as exc:
            self._show_status("error", str(exc))
            return

        self._set_busy(True)
        self._download_thread = threading.Thread(
            target=self._run_download, args=(url, destination), daemon=True
        )
        self._download_thread.start()

    def _run_download(self, url: str, destination: Path) -> None:
        """Runs on a background thread — must not touch Tk widgets directly."""

        def report_progress(fraction: Optional[float]) -> None:
            self._events.put(_UIEvent.Progress(fraction))

        try:
            result = download_highest_resolution(url, destination, on_progress=report_progress)
            self._events.put(_UIEvent.Success(result.title, result.file_path))
        except DownloadError as exc:
            self._events.put(_UIEvent.Failure(str(exc)))

    # --------------------------------------------------------- UI thread

    def _poll_events(self) -> None:
        try:
            while True:
                event = self._events.get_nowait()
                self._handle_event(event)
        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll_events)

    def _handle_event(self, event: object) -> None:
        if isinstance(event, _UIEvent.Progress):
            if event.fraction is None:
                self.progress_bar.configure(mode="indeterminate")
                self.progress_bar.start()
                self._show_status("working", "Downloading…")
            else:
                self.progress_bar.stop()
                self.progress_bar.configure(mode="determinate")
                self.progress_bar.set(event.fraction)
                self._show_status("working", f"Downloading… {event.fraction:.0%}")
        elif isinstance(event, _UIEvent.Success):
            self._set_busy(False)
            self.progress_bar.set(1)
            self._show_status("success", f"Saved “{event.title}” to {event.file_path.parent}")
        elif isinstance(event, _UIEvent.Failure):
            self._set_busy(False)
            self.progress_bar.set(0)
            self._show_status("error", event.message)

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.url_entry.configure(state=state)
        self.path_entry.configure(state=state)
        self.browse_button.configure(state=state)

        if busy:
            self.download_button.configure(
                state="disabled",
                text="Downloading…",
                fg_color=theme.dual("accent_disabled"),
                text_color=theme.dual("text_muted"),
            )
            self.progress_bar.configure(mode="indeterminate")
            self.progress_bar.start()
            self._show_status("working", "Starting download…")
        else:
            self.download_button.configure(
                state="normal",
                text="Download Video",
                fg_color=theme.dual("accent"),
                text_color=theme.dual("on_accent"),
            )
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")

    def _show_status(self, kind: str, message: str) -> None:
        """Update the single status line. `kind` selects the text color:
        'working' | 'success' | 'error' (anything else falls back to
        the neutral secondary color).
        """
        color_key = {
            "success": "success",
            "error": "error",
        }.get(kind, "text_secondary")
        prefix = {"success": "✓  ", "error": "!  "}.get(kind, "")
        self.status_label.configure(text=f"{prefix}{message}", text_color=theme.dual(color_key))


def main() -> None:
    configure_logging()
    app = YouTubeDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
