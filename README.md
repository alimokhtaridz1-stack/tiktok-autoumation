# TikTok Video Maker

Local tool for a batch of vertical 9:16 TikTok videos. It renders MP4 files, then lists each one so you can approve or reject it. Nothing is uploaded.

## Requirements

- Python 3.10 or newer
- `ffmpeg` and `ffprobe` on your PATH

No Python packages are required.

## Run the sample batch

From the repository root:

```bash
python3 -m tiktok_batch sample
```

That command creates placeholder assets if they are missing, then writes:

- `output/sample/videos/tip-cards.mp4`
- `output/sample/videos/desk-story.mp4`
- `output/sample/videos/coding-mix.mp4`
- `output/sample/review.json`
- `output/sample/review.html`

The sample batch mixes a text script, still images, a coding screen recording, and a generated clip.

## Review before any upload

```bash
python3 -m tiktok_batch review --list
python3 -m tiktok_batch review
```

Interactive review asks you to approve or reject each pending video. You can also decide one file at a time:

```bash
python3 -m tiktok_batch review --approve tip-cards
python3 -m tiktok_batch review --reject desk-story --reason "caption is wrong"
```

Open `output/sample/review.html` in a browser to watch the files.

## Upload stub

```bash
python3 -m tiktok_batch upload
```

This command does not contact TikTok. It refuses to run while any video is still pending, and it also refuses if none were approved. After a full review, it only lists the approved files. A later upload step should use `tiktok_batch.upload.approved_videos` and send only that list.

## Add real assets

1. Put your files in a folder, for example `assets/mine/`.
2. Copy `batches/sample.json` to `batches/mine.json`.
3. Point each item at your file. Paths can be relative to the repository root.

Supported item types in one batch:

| Type | Use |
| --- | --- |
| `image` | Still image. Optional `duration` in seconds and `caption`. |
| `video` or `clip` | Existing video file, including a phone clip. |
| `screen` | Coding screen recording. Defaults to `fit: contain` so code stays readable. |
| `generated` | A generated or other video file you drop in. |
| `script` | A story or information script. Use `path` to a `.txt` file, or inline `text`. |

Separate script cards with a blank line, or with a line that contains only `---`.

Optional fields:

- `fit`: `cover` fills the 9:16 frame; `contain` keeps the whole picture and adds bars.
- `max_seconds`: trim a clip. The default cap is 15 seconds.
- `caption`: short text drawn on an image or clip.

Render your batch:

```bash
python3 -m tiktok_batch render --batch batches/mine.json --out output/mine
python3 -m tiktok_batch review --out output/mine
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```
