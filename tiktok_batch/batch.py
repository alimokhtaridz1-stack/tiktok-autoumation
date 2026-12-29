"""Load and validate a batch manifest."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

VIDEO_TYPES = {"video", "clip", "screen", "generated"}
ITEM_TYPES = {"image", "script"} | VIDEO_TYPES
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
DEFAULT_FPS = 30


@dataclass
class Item:
    type: str
    path: Path | None = None
    text: str | None = None
    duration: float | None = None
    max_seconds: float | None = None
    caption: str | None = None
    fit: str | None = None
    seconds_per_card: float | None = None


@dataclass
class VideoSpec:
    id: str
    title: str
    items: list[Item]


@dataclass
class Batch:
    name: str
    width: int
    height: int
    fps: int
    videos: list[VideoSpec]
    source: Path
    root: Path = field(default_factory=Path)


def _resolve(root: Path, batch_dir: Path, raw: str) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    candidates = [root / path, batch_dir / path]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return root / path


def load_batch(path: Path, root: Path | None = None) -> Batch:
    source = path.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Batch file not found: {source}")
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Batch file must be a JSON object.")

    project_root = (root or source.parent.parent).resolve()
    name = str(data.get("name") or source.stem)
    width = int(data.get("width") or DEFAULT_WIDTH)
    height = int(data.get("height") or DEFAULT_HEIGHT)
    fps = int(data.get("fps") or DEFAULT_FPS)
    if width <= 0 or height <= 0 or fps <= 0:
        raise ValueError("width, height, and fps must be positive.")
    if abs((width / height) - (9 / 16)) > 0.02:
        raise ValueError(f"Batch size {width}x{height} is not 9:16.")

    raw_videos = data.get("videos")
    if not isinstance(raw_videos, list) or not raw_videos:
        raise ValueError("Batch needs a non-empty videos list.")

    videos: list[VideoSpec] = []
    seen: set[str] = set()
    for index, raw_video in enumerate(raw_videos, start=1):
        if not isinstance(raw_video, dict):
            raise ValueError(f"Video {index} must be an object.")
        video_id = str(raw_video.get("id") or f"video-{index}").strip()
        if not video_id or any(ch in video_id for ch in r'\/:*?"<>|'):
            raise ValueError(f"Video id is not a safe filename: {video_id!r}")
        if video_id in seen:
            raise ValueError(f"Duplicate video id: {video_id}")
        seen.add(video_id)
        title = str(raw_video.get("title") or video_id)
        raw_items = raw_video.get("items")
        if not isinstance(raw_items, list) or not raw_items:
            raise ValueError(f"Video {video_id} needs a non-empty items list.")
        items = [_parse_item(raw_item, video_id, project_root, source.parent) for raw_item in raw_items]
        videos.append(VideoSpec(id=video_id, title=title, items=items))

    return Batch(
        name=name,
        width=width,
        height=height,
        fps=fps,
        videos=videos,
        source=source,
        root=project_root,
    )


def _parse_item(raw: object, video_id: str, root: Path, batch_dir: Path) -> Item:
    if not isinstance(raw, dict):
        raise ValueError(f"Video {video_id} has an item that is not an object.")
    item_type = str(raw.get("type") or "").strip().lower()
    if item_type not in ITEM_TYPES:
        allowed = ", ".join(sorted(ITEM_TYPES))
        raise ValueError(f"Video {video_id} has unknown item type {item_type!r}. Use: {allowed}")

    fit = raw.get("fit")
    if fit is not None:
        fit = str(fit).strip().lower()
        if fit not in {"cover", "contain"}:
            raise ValueError(f"Video {video_id} fit must be cover or contain.")

    caption = raw.get("caption")
    caption_text = str(caption).strip() if caption else None

    if item_type == "script":
        text = raw.get("text")
        path_value = raw.get("path")
        script_text = str(text).strip() if text else None
        script_path = _resolve(root, batch_dir, str(path_value)) if path_value else None
        if not script_text and not script_path:
            raise ValueError(f"Video {video_id} script item needs text or path.")
        if script_path and not script_path.is_file() and not script_text:
            raise FileNotFoundError(f"Script not found for {video_id}: {script_path}")
        return Item(
            type="script",
            path=script_path,
            text=script_text,
            caption=caption_text,
            seconds_per_card=_optional_float(raw.get("seconds_per_card"), video_id),
        )

    path_value = raw.get("path")
    if not path_value:
        raise ValueError(f"Video {video_id} {item_type} item needs a path.")
    media_path = _resolve(root, batch_dir, str(path_value))
    if not media_path.is_file():
        raise FileNotFoundError(f"Missing {item_type} for {video_id}: {media_path}")

    return Item(
        type=item_type,
        path=media_path,
        duration=_optional_float(raw.get("duration"), video_id),
        max_seconds=_optional_float(raw.get("max_seconds"), video_id),
        caption=caption_text,
        fit=fit,
    )


def _optional_float(value: object, video_id: str) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Video {video_id} has a non-numeric duration.") from exc
    if number <= 0:
        raise ValueError(f"Video {video_id} durations must be positive.")
    return number
