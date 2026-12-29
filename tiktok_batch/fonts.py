"""Find fonts that ffmpeg drawtext can use."""

from __future__ import annotations

import os
from pathlib import Path

_SANS = [
    "/usr/share/fonts/truetype/macos/Inter-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
]

_SANS_REGULAR = [
    "/usr/share/fonts/truetype/macos/Inter-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
]

_MONO = [
    "/usr/share/fonts/truetype/macos/JetBrainsMono-Regular.ttf",
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "/System/Library/Fonts/Supplemental/Courier New.ttf",
]


def _first_existing(paths: list[str]) -> Path | None:
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            return path
    return None


def sans_bold() -> Path:
    override = os.environ.get("TIKTOK_FONT")
    if override and Path(override).is_file():
        return Path(override)
    found = _first_existing(_SANS) or _first_existing(_SANS_REGULAR)
    if not found:
        raise FileNotFoundError(
            "No usable font found. Set TIKTOK_FONT to a .ttf or .otf file."
        )
    return found


def sans_regular() -> Path:
    override = os.environ.get("TIKTOK_FONT")
    if override and Path(override).is_file():
        return Path(override)
    found = _first_existing(_SANS_REGULAR) or _first_existing(_SANS)
    if not found:
        raise FileNotFoundError(
            "No usable font found. Set TIKTOK_FONT to a .ttf or .otf file."
        )
    return found


def mono() -> Path:
    found = _first_existing(_MONO)
    return found or sans_regular()
