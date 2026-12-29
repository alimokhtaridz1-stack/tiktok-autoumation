import json
import tempfile
import unittest
from pathlib import Path

from tiktok_batch.review import set_status, write_review
from tiktok_batch.upload import UploadBlocked, approved_videos, upload_approved


def _payload() -> dict:
    return {
        "batch": "sample",
        "upload_enabled": False,
        "videos": [
            {
                "id": "tip-cards",
                "title": "Tips",
                "file": "videos/tip-cards.mp4",
                "duration_seconds": 4.0,
                "width": 1080,
                "height": 1920,
                "status": "pending",
                "reason": None,
                "reviewed_at": None,
            },
            {
                "id": "desk-story",
                "title": "Story",
                "file": "videos/desk-story.mp4",
                "duration_seconds": 5.0,
                "width": 1080,
                "height": 1920,
                "status": "pending",
                "reason": None,
                "reviewed_at": None,
            },
        ],
    }


class ReviewUploadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        write_review(self.out, _payload())

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_upload_blocked_while_pending(self) -> None:
        with self.assertRaises(UploadBlocked):
            approved_videos(self.out)

    def test_upload_blocked_when_all_rejected(self) -> None:
        set_status(self.out, "tip-cards", "rejected", "too plain")
        set_status(self.out, "desk-story", "rejected")
        with self.assertRaises(UploadBlocked):
            upload_approved(self.out)

    def test_stub_lists_only_approved_after_full_review(self) -> None:
        set_status(self.out, "tip-cards", "approved")
        set_status(self.out, "desk-story", "rejected", "caption miss")
        message = upload_approved(self.out)
        self.assertIn("tip-cards", message)
        self.assertIn("desk-story", message)
        self.assertIn("No files were sent to TikTok.", message)
        saved = json.loads((self.out / "review.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["videos"][0]["status"], "approved")
        self.assertEqual(saved["videos"][1]["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
