import json
import tempfile
import unittest
from pathlib import Path

from tiktok_batch.batch import load_batch
from tiktok_batch.media import duration_seconds, require_tools, run, video_size
from tiktok_batch.render import render_batch
from tiktok_batch.review import build_review, write_review


class RenderTests(unittest.TestCase):
    def test_mixed_batch_renders_vertical_mp4(self) -> None:
        require_tools()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            assets = root / "assets"
            assets.mkdir()
            image = assets / "still.png"
            clip = assets / "clip.mp4"
            script = assets / "story.txt"
            run(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=blue:s=640x640:d=1",
                    "-frames:v",
                    "1",
                    str(image),
                ]
            )
            run(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=green:s=640x360:d=1",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(clip),
                ]
            )
            script.write_text("Keep the first cut short.\n", encoding="utf-8")
            batch_path = root / "batch.json"
            batch_path.write_text(
                json.dumps(
                    {
                        "name": "test",
                        "width": 360,
                        "height": 640,
                        "fps": 24,
                        "videos": [
                            {
                                "id": "mixed",
                                "title": "Mixed",
                                "items": [
                                    {"type": "image", "path": str(image), "duration": 0.6},
                                    {
                                        "type": "screen",
                                        "path": str(clip),
                                        "max_seconds": 0.6,
                                    },
                                    {"type": "video", "path": str(clip), "max_seconds": 0.5},
                                    {"type": "script", "path": str(script), "duration": 0.6},
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            batch = load_batch(batch_path, root=root)
            out = root / "out"
            rendered = render_batch(batch, out)
            self.assertEqual(len(rendered), 1)
            width, height = video_size(rendered[0])
            self.assertEqual((width, height), (360, 640))
            self.assertGreater(duration_seconds(rendered[0]), 1.5)
            write_review(
                out,
                build_review("test", out, [("mixed", "Mixed", rendered[0])]),
            )
            review = json.loads((out / "review.json").read_text(encoding="utf-8"))
            self.assertEqual(review["videos"][0]["status"], "pending")
            self.assertTrue((out / "review.html").is_file())


if __name__ == "__main__":
    unittest.main()
