"""Upload stub. TikTok publishing is intentionally not implemented.

Later upload code must call `approved_videos` and send only that list.
Pending or rejected videos stay local.
"""

from __future__ import annotations

from pathlib import Path

from tiktok_batch.review import load_review


class UploadBlocked(RuntimeError):
    pass


def approved_videos(out_dir: Path) -> list[dict]:
    payload = load_review(out_dir)
    pending = [video["id"] for video in payload["videos"] if video["status"] == "pending"]
    if pending:
        raise UploadBlocked(
            "Review every video before upload. Still pending: " + ", ".join(pending)
        )
    approved = [video for video in payload["videos"] if video["status"] == "approved"]
    if not approved:
        raise UploadBlocked("No approved videos. Nothing is eligible for upload.")
    return approved


def upload_approved(out_dir: Path) -> str:
    """Stub for a later TikTok upload step.

    This function only returns after every video has a decision and at least
    one video is approved. It does not contact TikTok.
    """
    approved = approved_videos(out_dir)
    payload = load_review(out_dir)
    rejected = [video["id"] for video in payload["videos"] if video["status"] == "rejected"]
    lines = [
        "TikTok upload is not enabled in this version.",
        "This stub runs only after review, and only approved videos would be sent later.",
        "",
        "Approved and held for a later upload step:",
    ]
    for video in approved:
        lines.append(f"  - {video['id']}: {(out_dir / video['file']).resolve()}")
    if rejected:
        lines.append("")
        lines.append("Rejected and kept out of upload:")
        for video_id in rejected:
            lines.append(f"  - {video_id}")
    lines.append("")
    lines.append("No files were sent to TikTok.")
    return "\n".join(lines)
