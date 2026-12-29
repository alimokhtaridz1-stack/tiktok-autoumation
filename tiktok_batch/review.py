"""List rendered videos and record approve or reject decisions."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from tiktok_batch.media import duration_seconds, video_size

STATUSES = {"pending", "approved", "rejected"}


def review_path(out_dir: Path) -> Path:
    return out_dir / "review.json"


def load_review(out_dir: Path) -> dict:
    path = review_path(out_dir)
    if not path.is_file():
        raise FileNotFoundError(
            f"No review file at {path}. Render a batch before reviewing."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def write_review(out_dir: Path, payload: dict) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = review_path(out_dir)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _write_listing(out_dir, payload)
    _write_html(out_dir, payload)
    return path


def build_review(batch_name: str, out_dir: Path, videos: list[tuple[str, str, Path]]) -> dict:
    records = []
    for video_id, title, file_path in videos:
        width, height = video_size(file_path)
        records.append(
            {
                "id": video_id,
                "title": title,
                "file": str(file_path.relative_to(out_dir)),
                "duration_seconds": round(duration_seconds(file_path), 2),
                "width": width,
                "height": height,
                "status": "pending",
                "reason": None,
                "reviewed_at": None,
            }
        )
    return {
        "batch": batch_name,
        "upload_enabled": False,
        "videos": records,
    }


def set_status(out_dir: Path, video_id: str, status: str, reason: str | None = None) -> dict:
    if status not in {"approved", "rejected"}:
        raise ValueError("Status must be approved or rejected.")
    payload = load_review(out_dir)
    found = False
    for video in payload["videos"]:
        if video["id"] == video_id:
            video["status"] = status
            video["reason"] = reason if status == "rejected" else None
            video["reviewed_at"] = datetime.now(timezone.utc).isoformat()
            found = True
            break
    if not found:
        known = ", ".join(video["id"] for video in payload["videos"])
        raise KeyError(f"Unknown video id {video_id!r}. Known ids: {known}")
    write_review(out_dir, payload)
    return payload


def list_videos(out_dir: Path) -> str:
    payload = load_review(out_dir)
    lines = [
        f"Review list for batch {payload.get('batch', '')}",
        f"Folder: {out_dir.resolve()}",
        "",
    ]
    for index, video in enumerate(payload["videos"], start=1):
        file_path = (out_dir / video["file"]).resolve()
        reason = f" ({video['reason']})" if video.get("reason") else ""
        lines.append(
            f"{index}. {video['id']}  [{video['status']}{reason}]"
        )
        lines.append(f"   {video['title']}")
        lines.append(
            f"   {video['width']}x{video['height']}  {video['duration_seconds']}s"
        )
        lines.append(f"   {file_path}")
        lines.append("")
    pending = sum(1 for video in payload["videos"] if video["status"] == "pending")
    approved = sum(1 for video in payload["videos"] if video["status"] == "approved")
    rejected = sum(1 for video in payload["videos"] if video["status"] == "rejected")
    lines.append(f"Pending {pending}  Approved {approved}  Rejected {rejected}")
    lines.append("Approve or reject each video before any upload.")
    return "\n".join(lines)


def interactive_review(out_dir: Path) -> dict:
    payload = load_review(out_dir)
    print(list_videos(out_dir))
    if not sys.stdin.isatty():
        print("Not a terminal. Re-run with --approve ID or --reject ID.")
        return payload
    for video in payload["videos"]:
        if video["status"] != "pending":
            continue
        file_path = (out_dir / video["file"]).resolve()
        print(f"\n{video['id']}: {video['title']}")
        print(file_path)
        while True:
            choice = input("Approve [a], reject [r], skip [s], quit [q]: ").strip().lower()
            if choice in {"a", "approve"}:
                set_status(out_dir, video["id"], "approved")
                break
            if choice in {"r", "reject"}:
                reason = input("Reason (optional): ").strip() or None
                set_status(out_dir, video["id"], "rejected", reason)
                break
            if choice in {"s", "skip", ""}:
                break
            if choice in {"q", "quit"}:
                print(list_videos(out_dir))
                return load_review(out_dir)
            print("Enter a, r, s, or q.")
    print()
    print(list_videos(out_dir))
    return load_review(out_dir)


def _write_listing(out_dir: Path, payload: dict) -> None:
    (out_dir / "review.txt").write_text(list_videos_from_payload(out_dir, payload), encoding="utf-8")


def list_videos_from_payload(out_dir: Path, payload: dict) -> str:
    # list_videos reads the file; write a stable listing from the payload being saved.
    lines = [f"Review list for batch {payload.get('batch', '')}", ""]
    for index, video in enumerate(payload["videos"], start=1):
        lines.append(f"{index}. {video['id']} [{video['status']}] {video['title']}")
        lines.append(f"   {(out_dir / video['file']).resolve()}")
    lines.append("")
    return "\n".join(lines) + "\n"


def _write_html(out_dir: Path, payload: dict) -> None:
    cards = []
    for video in payload["videos"]:
        cards.append(
            "<article>"
            f"<h2>{_escape(video['id'])} <small>{_escape(video['status'])}</small></h2>"
            f"<p>{_escape(video['title'])}</p>"
            f"<video controls src=\"{_escape(video['file'])}\"></video>"
            f"<p>{video['width']}x{video['height']} · {video['duration_seconds']}s</p>"
            "</article>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Review { _escape(str(payload.get("batch", ""))) }</title>
  <style>
    body {{ font-family: sans-serif; background: #0b1020; color: #f8fafc; margin: 24px; }}
    main {{ display: grid; gap: 24px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }}
    video {{ width: 100%; background: #000; aspect-ratio: 9 / 16; }}
    small {{ color: #fbbf24; font-weight: 600; }}
  </style>
</head>
<body>
  <h1>Review before upload</h1>
  <p>Watch each video, then approve or reject it with <code>python3 -m tiktok_batch review</code>. Upload stays off until that step is added later.</p>
  <main>
    {''.join(cards)}
  </main>
</body>
</html>
"""
    (out_dir / "review.html").write_text(html, encoding="utf-8")


def _escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
