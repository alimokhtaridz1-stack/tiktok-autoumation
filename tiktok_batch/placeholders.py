"""Create placeholder images, clips, and scripts for the sample batch."""

from __future__ import annotations

from pathlib import Path

from tiktok_batch.fonts import mono, sans_bold
from tiktok_batch.media import run


PLACEHOLDER_FILES = {
    "images/desk.png": None,
    "images/notes.png": None,
    "images/ship.png": None,
    "clips/coding-screen.mp4": None,
    "generated/broll.mp4": None,
    "scripts/tip-cards.txt": None,
    "scripts/desk-story.txt": None,
    "scripts/build-log.txt": None,
}


def placeholders_ready(directory: Path) -> bool:
    return all((directory / relative).is_file() for relative in PLACEHOLDER_FILES)


def ensure_placeholders(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "images").mkdir(exist_ok=True)
    (directory / "clips").mkdir(exist_ok=True)
    (directory / "generated").mkdir(exist_ok=True)
    (directory / "scripts").mkdir(exist_ok=True)

    _image(directory / "images/desk.png", "0x1d4e89", "PLACEHOLDER", "Desk still")
    _image(directory / "images/notes.png", "0x0f766e", "PLACEHOLDER", "Notes still")
    _image(directory / "images/ship.png", "0x9a3412", "PLACEHOLDER", "Ship still")
    _coding_screen(directory / "clips/coding-screen.mp4")
    _broll(directory / "generated/broll.mp4")
    _write_scripts(directory / "scripts")
    return directory


def _image(path: Path, color: str, kicker: str, label: str) -> None:
    if path.is_file():
        return
    font = sans_bold()
    vf = (
        f"drawtext=fontfile={font}:text='{kicker}':expansion=none:fontsize=42:"
        f"fontcolor=white@0.85:x=(w-text_w)/2:y=h*0.38,"
        f"drawtext=fontfile={font}:text='{label}':expansion=none:fontsize=64:"
        f"fontcolor=white:x=(w-text_w)/2:y=h*0.46"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={color}:s=1080x1920:d=1",
            "-vf",
            vf,
            "-frames:v",
            "1",
            str(path),
        ]
    )


def _coding_screen(path: Path) -> None:
    if path.is_file():
        return
    font = mono()
    title = sans_bold()
    code_path = path.with_suffix(".txt")
    code_path.write_text(
        "def greet(name):\n"
        "    message = 'Hello, ' + name\n"
        "    print(message)\n"
        "    return message\n"
        "\n"
        "greet('batch')\n",
        encoding="utf-8",
    )
    filters = [
        f"drawtext=fontfile={title}:text='PLACEHOLDER SCREEN RECORDING':expansion=none:"
        "fontsize=28:fontcolor=0x9ca3af:x=48:y=36",
        f"drawtext=fontfile={title}:text='editor.py':expansion=none:"
        "fontsize=26:fontcolor=0xe5e7eb:x=48:y=84",
        f"drawtext=fontfile={font}:textfile={code_path}:expansion=none:fontsize=32:"
        "fontcolor=0xd1fae5:line_spacing=16:x=64:y=150",
        # A simple moving caret so the clip reads as a recording, not a still.
        "drawbox=x=64:y=500:w=18:h=36:color=0xfbbf24:t=fill:enable='lt(mod(t,1),0.5)'",
    ]
    try:
        run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "color=c=0x111827:s=1280x720:d=4",
                "-vf",
                ",".join(filters),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(path),
            ]
        )
    finally:
        if code_path.exists():
            code_path.unlink()


def _broll(path: Path) -> None:
    if path.is_file():
        return
    font = sans_bold()
    vf = (
        f"drawtext=fontfile={font}:text='PLACEHOLDER':expansion=none:fontsize=48:"
        "fontcolor=white:x=(w-text_w)/2:y=h*0.42,"
        f"drawtext=fontfile={font}:text='Generated clip':expansion=none:fontsize=64:"
        "fontcolor=white:x=(w-text_w)/2:y=h*0.50,"
        "drawbox=x='(w-220)/2+80*sin(2*PI*t/3)':y=h*0.62:w=220:h=18:color=white@0.8:t=fill"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x312e81:s=1080x1920:d=4",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ]
    )


def _write_scripts(directory: Path) -> None:
    scripts = {
        "tip-cards.txt": (
            "Ship one small change.\n\n"
            "Name the behavior you want.\n\n"
            "Check it before you move on.\n"
        ),
        "desk-story.txt": (
            "A useful TikTok starts with one clear idea.\n\n"
            "Show the still, then say what to notice.\n\n"
            "End with the next step.\n"
        ),
        "build-log.txt": (
            "This cut mixes a still, a screen recording, and a generated clip.\n\n"
            "Replace the placeholders with your own files.\n\n"
            "Review every video before any upload.\n"
        ),
    }
    for name, text in scripts.items():
        path = directory / name
        if not path.is_file():
            path.write_text(text, encoding="utf-8")
