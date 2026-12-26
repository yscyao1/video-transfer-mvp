from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

TIMING_RE = re.compile(
    r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")


@dataclass
class Cue:
    start: str
    end: str
    text: str


def parse_srt(text: str) -> list[Cue]:
    cues: list[Cue] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        idx = 0
        if lines[0].strip().isdigit():
            idx = 1
        if idx >= len(lines):
            continue
        m = TIMING_RE.search(lines[idx])
        if not m:
            continue
        body = "\n".join(lines[idx + 1:]).strip()
        cues.append(Cue(m.group(1).replace(".", ","), m.group(2).replace(".", ","), body))
    return cues


def parse_vtt(text: str) -> list[Cue]:
    # Minimal WebVTT support: drop header/NOTE blocks, reuse SRT timing parse.
    cleaned = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.strip().upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        cleaned.append(line)
    return parse_srt("\n".join(cleaned))


def load_subtitles(path: Path) -> list[Cue]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".vtt":
        return parse_vtt(text)
    return parse_srt(text)


def write_srt(cues: list[Cue], path: Path) -> Path:
    out = []
    for i, cue in enumerate(cues, 1):
        out.append(f"{i}\n{cue.start} --> {cue.end}\n{cue.text}\n")
    path.write_text("\n".join(out), encoding="utf-8")
    return path
