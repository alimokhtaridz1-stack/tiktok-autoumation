"""Caption wrapping and script card splitting."""

from __future__ import annotations

import re


def wrap_text(text: str, width: int) -> str:
    lines: list[str] = []
    for paragraph in text.replace("\r\n", "\n").split("\n"):
        words = paragraph.split()
        if not words:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        current = ""
        for word in words:
            trial = word if not current else f"{current} {word}"
            if len(trial) <= width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def split_script(text: str) -> list[str]:
    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return []
    if "\n---\n" in f"\n{cleaned}\n":
        parts = [part.strip() for part in re.split(r"\n---\n", cleaned)]
        return [part for part in parts if part]
    blocks = [block.strip() for block in re.split(r"\n\s*\n", cleaned) if block.strip()]
    if len(blocks) > 1:
        return blocks
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", cleaned) if part.strip()]
    if len(sentences) > 1 and len(cleaned) > 90:
        return sentences
    return [cleaned]
