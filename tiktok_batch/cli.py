"""Command line for the local batch maker."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tiktok_batch.batch import load_batch
from tiktok_batch.media import MediaError, require_tools
from tiktok_batch.placeholders import ensure_placeholders, placeholders_ready
from tiktok_batch.render import render_batch
from tiktok_batch.review import (
    build_review,
    interactive_review,
    list_videos,
    set_status,
    write_review,
)
from tiktok_batch.upload import UploadBlocked, upload_approved

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_BATCH = ROOT / "batches" / "sample.json"
PLACEHOLDER_DIR = ROOT / "assets" / "placeholders"
DEFAULT_OUT = ROOT / "output" / "sample"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m tiktok_batch",
        description="Make a batch of vertical TikTok videos and review them locally.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sample = sub.add_parser("sample", help="Render the placeholder sample batch.")
    sample.add_argument("--out", type=Path, default=DEFAULT_OUT)

    render = sub.add_parser("render", help="Render a batch manifest to MP4 files.")
    render.add_argument("--batch", type=Path, required=True)
    render.add_argument("--out", type=Path, required=True)

    review = sub.add_parser("review", help="List videos and approve or reject them.")
    review.add_argument("--out", type=Path, default=DEFAULT_OUT)
    review.add_argument("--list", action="store_true", help="Print the review list and exit.")
    review.add_argument("--approve", metavar="ID")
    review.add_argument("--reject", metavar="ID")
    review.add_argument("--reason", default=None)

    upload = sub.add_parser("upload", help="Stub: show approved videos. Does not upload.")
    upload.add_argument("--out", type=Path, default=DEFAULT_OUT)

    placeholders = sub.add_parser("placeholders", help="Create placeholder sample assets.")
    placeholders.add_argument("--dir", type=Path, default=PLACEHOLDER_DIR)

    args = parser.parse_args(argv)
    try:
        if args.command == "placeholders":
            require_tools()
            ensure_placeholders(args.dir)
            print(f"Placeholders ready in {args.dir.resolve()}")
            return 0
        if args.command == "sample":
            require_tools()
            if not placeholders_ready(PLACEHOLDER_DIR):
                ensure_placeholders(PLACEHOLDER_DIR)
            return _render(SAMPLE_BATCH, args.out)
        if args.command == "render":
            require_tools()
            return _render(args.batch, args.out)
        if args.command == "review":
            return _review(args)
        if args.command == "upload":
            print(upload_approved(args.out))
            return 0
    except (MediaError, UploadBlocked, FileNotFoundError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 1


def _render(batch_path: Path, out_dir: Path) -> int:
    batch = load_batch(batch_path, root=ROOT)
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered = render_batch(batch, out_dir)
    titles = {video.id: video.title for video in batch.videos}
    records = [(path.stem, titles.get(path.stem, path.stem), path) for path in rendered]
    write_review(out_dir, build_review(batch.name, out_dir, records))
    print()
    print(list_videos(out_dir))
    print()
    print(f"Watch the files, then review with: python3 -m tiktok_batch review --out {out_dir}")
    print("Upload stays off. The upload command is a stub and runs only after approval.")
    return 0


def _review(args: argparse.Namespace) -> int:
    if args.approve and args.reject:
        print("Use either --approve or --reject, not both.", file=sys.stderr)
        return 1
    if args.approve:
        set_status(args.out, args.approve, "approved")
        print(list_videos(args.out))
        return 0
    if args.reject:
        set_status(args.out, args.reject, "rejected", args.reason)
        print(list_videos(args.out))
        return 0
    if args.list or not sys.stdin.isatty():
        print(list_videos(args.out))
        return 0
    interactive_review(args.out)
    return 0
