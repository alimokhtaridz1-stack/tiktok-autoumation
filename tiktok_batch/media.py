"""ffmpeg and ffprobe helpers."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class MediaError(RuntimeError):
    pass


def require_tools() -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise MediaError(
            "Missing " + " and ".join(missing) + ". Install ffmpeg and try again."
        )


def run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        tail = "\n".join(detail[-20:])
        raise MediaError(f"Command failed: {' '.join(command[:6])} ...\n{tail}")


def probe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise MediaError(f"Could not read {path}: {result.stderr.strip()}")
    return json.loads(result.stdout or "{}")


def duration_seconds(path: Path) -> float:
    data = probe(path)
    raw = (data.get("format") or {}).get("duration")
    if raw is None:
        raise MediaError(f"No duration for {path}")
    return float(raw)


def video_size(path: Path) -> tuple[int, int]:
    data = probe(path)
    for stream in data.get("streams") or []:
        if stream.get("codec_type") == "video":
            return int(stream["width"]), int(stream["height"])
    raise MediaError(f"No video stream in {path}")


def has_audio(path: Path) -> bool:
    data = probe(path)
    return any(stream.get("codec_type") == "audio" for stream in data.get("streams") or [])
