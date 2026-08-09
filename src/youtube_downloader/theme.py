"""Design tokens for the application's visual language.

Every spacing, color, radius, and font decision in the UI is defined
here once and referenced everywhere else. This keeps the interface
visually consistent and makes future refinements a one-place edit
instead of a hunt through widget constructor calls.
"""

from __future__ import annotations

import tkinter.font as tkfont
from dataclasses import dataclass
from typing import Literal

Mode = Literal["light", "dark"]

# ---------------------------------------------------------------- spacing
# A single 4px-based scale. Every margin, gap, and padding value in the
# UI should come from here rather than an arbitrary number.
SPACE = {
    "3xs": 2,
    "2xs": 4,
    "xs": 8,
    "sm": 12,
    "md": 16,
    "lg": 24,
    "xl": 32,
    "2xl": 48,
}

# ------------------------------------------------------------------ radii
RADIUS = {
    "sm": 8,
    "md": 12,
    "lg": 16,
}

# ------------------------------------------------------------- dimensions
CONTROL_HEIGHT = 44  # shared by the URL/path inputs and the primary button
BROWSE_BUTTON_WIDTH = 96
WINDOW_SIZE = (560, 400)
BORDER_WIDTH = 1

# --------------------------------------------------------------- palette
# A restrained, low-saturation palette: near-neutral surfaces with a
# single accent hue, and desaturated semantic colors for success/error
# so they read clearly without shouting.
_LIGHT = {
    "bg": "#FAFAF9",
    "surface": "#FFFFFF",
    "border": "#E3E2E0",
    "border_focus": "#2F6FED",
    "text_primary": "#18181B",
    "text_secondary": "#52525B",
    "text_muted": "#A1A1AA",
    "accent": "#2F6FED",
    "accent_hover": "#2A63D6",
    "accent_pressed": "#2557BF",
    "accent_disabled": "#C7D6FB",
    "on_accent": "#FFFFFF",
    "success": "#1A7F4E",
    "success_bg": "#EAF7EF",
    "error": "#B3261E",
    "error_bg": "#FCEBEA",
    "track": "#ECECEA",
}

_DARK = {
    "bg": "#121213",
    "surface": "#1B1B1D",
    "border": "#2C2C2F",
    "border_focus": "#5B8DEF",
    "text_primary": "#F4F4F5",
    "text_secondary": "#A6A6AC",
    "text_muted": "#6C6C72",
    "accent": "#5B8DEF",
    "accent_hover": "#6C99F2",
    "accent_pressed": "#4A7BDB",
    "accent_disabled": "#33415F",
    "on_accent": "#0B0E14",
    "success": "#4ADE9A",
    "success_bg": "#12271D",
    "error": "#F27E77",
    "error_bg": "#2B1616",
    "track": "#232326",
}


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    border: str
    border_focus: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_disabled: str
    on_accent: str
    success: str
    success_bg: str
    error: str
    error_bg: str
    track: str


LIGHT = Palette(**_LIGHT)
DARK = Palette(**_DARK)


def palette_for(mode: Mode) -> Palette:
    return LIGHT if mode == "light" else DARK


def dual(light_key: str, dark_key: str | None = None) -> tuple[str, str]:
    """Build a (light, dark) color tuple for CTk's appearance-mode-aware
    color parameters, e.g. dual("accent") -> (LIGHT.accent, DARK.accent).
    """
    dark_key = dark_key or light_key
    return (getattr(LIGHT, light_key), getattr(DARK, dark_key))


# ------------------------------------------------------------- typography
_FONT_CANDIDATES = [
    "SF Pro Text",
    "Segoe UI Variable Text",
    "Segoe UI",
    "Inter",
    "Helvetica Neue",
    "Roboto",
    "Ubuntu",
    "Arial",
]


def resolve_font_family() -> str:
    """Pick the best-looking font actually installed on this system.

    Must be called after a Tk root window exists (tkfont needs one).
    Falls back to Tk's own default if none of the preferred fonts are
    available, so the app never errors out over typography.
    """
    try:
        available = set(tkfont.families())
    except Exception:
        return "TkDefaultFont"

    for candidate in _FONT_CANDIDATES:
        if candidate in available:
            return candidate
    return "TkDefaultFont"


@dataclass(frozen=True)
class TypeScale:
    family: str
    title: int = 19
    subtitle: int = 13
    label: int = 12
    body: int = 14
    button: int = 14
    status: int = 12
    caption: int = 11
