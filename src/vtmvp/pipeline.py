from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .manifest import ingest
from .subtitles import load_subtitles, write_srt
from .translate import GlossaryTranslator, HttpTranslator, translate_cues
from .uploaders import plan_upload


def run_pipeline(*, source: str, subtitle: Path | None, out_dir: Path,
                 rights_owner: str, license_name: str, i_own_rights: bool,
                 title: str, platform: str, glossary: Path | None = None,
                 use_http_translator: bool = False,
                 mux_subtitles: bool = False) -> dict:
    manifest = ingest(source, out_dir, rights_owner=rights_owner,
                      license_name=license_name, i_own_rights=i_own_rights,
                      title=title)
    subtitle_name = ""
    if subtitle is not None:
        cues = load_subtitles(subtitle)
        if use_http_translator:
            translator = HttpTranslator()
        elif glossary is not None:
            translator = GlossaryTranslator.from_file(glossary)
        else:
            translator = GlossaryTranslator({})
        translated = translate_cues(cues, translator)
        write_srt(translated, out_dir / "subtitle.zh.srt")
        subtitle_name = "subtitle.zh.srt"
        if mux_subtitles:
            _mux(out_dir / manifest["file"], out_dir / subtitle_name,
                 out_dir / "video_with_subs.mkv")
    plan = plan_upload(out_dir, manifest, platform=platform, title=title,
                       subtitle_file=subtitle_name)
    result = {"manifest": manifest, "upload_plan": plan, "out_dir": str(out_dir)}
    (out_dir / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def _mux(video: Path, subtitle: Path, dest: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("未找到 ffmpeg，无法封装字幕")
    subprocess.run(
        [ffmpeg, "-y", "-i", str(video), "-i", str(subtitle),
         "-c", "copy", "-c:s", "srt", str(dest)],
        check=True, capture_output=True, text=True)
