"""Render mixed batch items into vertical MP4 files."""

from __future__ import annotations

import shutil
from pathlib import Path

from tiktok_batch.batch import VIDEO_TYPES, Batch, Item, VideoSpec
from tiktok_batch.fonts import sans_bold, sans_regular
from tiktok_batch.media import duration_seconds, has_audio, run
from tiktok_batch.textutil import split_script, wrap_text

IMAGE_SECONDS = 3.0
SCRIPT_SECONDS = 2.6
MAX_CLIP_SECONDS = 15.0


def render_batch(batch: Batch, out_dir: Path) -> list[Path]:
    videos_dir = out_dir / "videos"
    work_dir = out_dir / ".work"
    videos_dir.mkdir(parents=True, exist_ok=True)
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    rendered: list[Path] = []
    try:
        for video in batch.videos:
            target = videos_dir / f"{video.id}.mp4"
            render_video(batch, video, target, work_dir / video.id)
            rendered.append(target)
            print(f"Rendered {video.id}: {target}")
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)
    return rendered


def render_video(batch: Batch, video: VideoSpec, target: Path, work_dir: Path) -> None:
    work_dir.mkdir(parents=True, exist_ok=True)
    scenes: list[Path] = []
    scene_index = 0
    for item in video.items:
        for scene in _expand_item(item):
            scene_index += 1
            scene_path = work_dir / f"scene-{scene_index:02d}.mp4"
            _render_scene(batch, scene, scene_path, work_dir)
            scenes.append(scene_path)
    if not scenes:
        raise ValueError(f"Video {video.id} produced no scenes.")
    if len(scenes) == 1:
        shutil.copyfile(scenes[0], target)
        return
    _concat(scenes, target, work_dir)


def _expand_item(item: Item) -> list[Item]:
    if item.type != "script":
        return [item]
    text = item.text or ""
    if item.path and item.path.is_file():
        file_text = item.path.read_text(encoding="utf-8").strip()
        text = file_text if not text else f"{text}\n\n{file_text}"
    cards = split_script(text)
    if not cards:
        raise ValueError("Script item is empty.")
    expanded: list[Item] = []
    for card in cards:
        expanded.append(
            Item(
                type="script",
                text=card,
                caption=item.caption,
                seconds_per_card=item.seconds_per_card,
                duration=item.duration,
            )
        )
    return expanded


def _render_scene(batch: Batch, item: Item, target: Path, work_dir: Path) -> None:
    if item.type == "image":
        _render_image(batch, item, target, work_dir)
    elif item.type in VIDEO_TYPES:
        _render_clip(batch, item, target, work_dir)
    elif item.type == "script":
        _render_script(batch, item, target, work_dir)
    else:
        raise ValueError(f"Unsupported item type: {item.type}")


def _fit_filter(width: int, height: int, fit: str) -> str:
    if fit == "contain":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"
        )
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}"
    )


def _default_fit(item: Item) -> str:
    if item.fit:
        return item.fit
    if item.type == "image":
        return "cover"
    if item.type == "generated":
        return "cover"
    # Coding screen recordings and other clips stay fully visible.
    return "contain"


def _caption_filter(batch: Batch, caption: str | None, work_dir: Path, name: str) -> str:
    if not caption:
        return ""
    text_path = work_dir / f"{name}-caption.txt"
    wrapped = wrap_text(caption, 28)
    text_path.write_text(wrapped, encoding="utf-8")
    font = sans_bold()
    size = max(28, int(batch.width * 0.042))
    y = int(batch.height * 0.70)
    return (
        f",drawtext=fontfile={font}:textfile={text_path}:expansion=none:"
        f"fontsize={size}:fontcolor=white:borderw=3:bordercolor=black@0.65:"
        f"box=1:boxcolor=black@0.45:boxborderw=18:"
        f"line_spacing=8:x=(w-text_w)/2:y={y}"
    )


def _encode_args(batch: Batch) -> list[str]:
    return [
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(batch.fps),
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
    ]


def _render_image(batch: Batch, item: Item, target: Path, work_dir: Path) -> None:
    assert item.path is not None
    duration = item.duration or IMAGE_SECONDS
    vf = (
        f"{_fit_filter(batch.width, batch.height, _default_fit(item))},"
        f"fps={batch.fps},format=yuv420p"
        f"{_caption_filter(batch, item.caption, work_dir, target.stem)}"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(item.path),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t",
            f"{duration:.3f}",
            "-vf",
            vf,
            "-shortest",
            *_encode_args(batch),
            str(target),
        ]
    )


def _render_clip(batch: Batch, item: Item, target: Path, work_dir: Path) -> None:
    assert item.path is not None
    source_duration = duration_seconds(item.path)
    limit = item.max_seconds or item.duration or MAX_CLIP_SECONDS
    duration = min(source_duration, limit)
    vf = (
        f"{_fit_filter(batch.width, batch.height, _default_fit(item))},"
        f"fps={batch.fps},format=yuv420p"
        f"{_caption_filter(batch, item.caption, work_dir, target.stem)}"
    )
    command = ["ffmpeg", "-y", "-i", str(item.path)]
    if has_audio(item.path):
        audio_map = ["-map", "0:v:0", "-map", "0:a:0"]
    else:
        command += [
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
        ]
        audio_map = ["-map", "0:v:0", "-map", "1:a:0"]
    run(
        [
            *command,
            "-t",
            f"{duration:.3f}",
            "-vf",
            vf,
            *audio_map,
            "-shortest",
            *_encode_args(batch),
            str(target),
        ]
    )


def _render_script(batch: Batch, item: Item, target: Path, work_dir: Path) -> None:
    text = (item.text or "").strip()
    if item.caption:
        text = f"{item.caption}\n\n{text}" if text else item.caption
    body = wrap_text(text, 24)
    text_path = work_dir / f"{target.stem}-script.txt"
    text_path.write_text(body, encoding="utf-8")
    duration = item.duration or item.seconds_per_card or SCRIPT_SECONDS
    # Longer cards stay on screen a bit longer.
    line_count = max(1, body.count("\n") + 1)
    if item.duration is None and item.seconds_per_card is None:
        duration = min(5.0, SCRIPT_SECONDS + 0.35 * (line_count - 1))
    font = sans_regular()
    size = max(32, int(batch.width * 0.048))
    vf = (
        f"drawtext=fontfile={font}:textfile={text_path}:expansion=none:"
        f"fontsize={size}:fontcolor=white:line_spacing=14:"
        f"x=(w-text_w)/2:y=(h-text_h)/2,"
        f"fps={batch.fps},format=yuv420p"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x111827:s={batch.width}x{batch.height}:d={duration:.3f}",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t",
            f"{duration:.3f}",
            "-vf",
            vf,
            "-shortest",
            *_encode_args(batch),
            str(target),
        ]
    )


def _concat(scenes: list[Path], target: Path, work_dir: Path) -> None:
    list_path = work_dir / "concat.txt"
    lines = []
    for scene in scenes:
        escaped = str(scene.resolve()).replace("'", r"'\''")
        lines.append(f"file '{escaped}'")
    list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_path),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(target),
        ]
    )
