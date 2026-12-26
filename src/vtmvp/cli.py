from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .manifest import ingest, load_manifest
from .pipeline import run_pipeline
from .subtitles import load_subtitles, write_srt
from .translate import GlossaryTranslator, HttpTranslator, translate_cues
from .uploaders import plan_upload

ROOT = Path(__file__).resolve().parents[2]


def _add_rights(p: argparse.ArgumentParser) -> None:
    p.add_argument("--rights-owner", required=True, help="版权方/授权方")
    p.add_argument("--license", required=True, dest="license_name",
                   help="授权依据，如 self-owned / CC-BY-4.0 / 书面授权")
    p.add_argument("--i-own-rights", action="store_true",
                   help="确认：该视频为自有或已获授权")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vtmvp", description="自有授权视频搬运 MVP（导入/字幕翻译/上传计划）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ingest", help="导入本地文件或直链媒体")
    p.add_argument("--source", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--title", default="")
    _add_rights(p)

    p = sub.add_parser("translate-subs", help="翻译 SRT/VTT 字幕")
    p.add_argument("--subtitle", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--glossary", type=Path, help="离线词表 JSON")
    p.add_argument("--http", action="store_true", help="用环境变量配置的翻译 API")

    p = sub.add_parser("plan-upload", help="生成 dry-run 上传计划（不真正上传）")
    p.add_argument("--work-dir", required=True, type=Path)
    p.add_argument("--platform", default="generic")
    p.add_argument("--title", default="")
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="", help="逗号分隔")

    p = sub.add_parser("pipeline", help="一键：导入→译字幕→上传计划")
    p.add_argument("--source", required=True)
    p.add_argument("--subtitle", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--title", default="")
    p.add_argument("--platform", default="generic")
    p.add_argument("--glossary", type=Path)
    p.add_argument("--http", action="store_true")
    p.add_argument("--mux", action="store_true", help="用 ffmpeg 把字幕封装进 mkv")
    _add_rights(p)

    p = sub.add_parser("demo", help="生成示例视频并跑完整流水线")
    p.add_argument("--out", type=Path, default=Path("demo-out"))
    return parser


def _demo(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    sample_video = out / "_sample_source.mp4"
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("demo 需要 ffmpeg 生成示例视频")
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i",
         "testsrc=duration=2:size=320x240:rate=10",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", str(sample_video)],
        check=True, capture_output=True, text=True)
    return run_pipeline(
        source=str(sample_video),
        subtitle=ROOT / "examples" / "sample.srt",
        out_dir=out / "work",
        rights_owner="demo (self-generated test pattern)",
        license_name="self-owned",
        i_own_rights=True,
        title="Demo 自有授权视频",
        platform="generic",
        glossary=ROOT / "examples" / "glossary.json",
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "ingest":
            result = ingest(args.source, args.out, rights_owner=args.rights_owner,
                            license_name=args.license_name,
                            i_own_rights=args.i_own_rights, title=args.title)
        elif args.cmd == "translate-subs":
            translator = (HttpTranslator() if args.http else
                          GlossaryTranslator.from_file(args.glossary)
                          if args.glossary else GlossaryTranslator({}))
            cues = translate_cues(load_subtitles(args.subtitle), translator)
            write_srt(cues, args.out)
            result = {"cues": len(cues), "out": str(args.out)}
        elif args.cmd == "plan-upload":
            manifest = load_manifest(args.work_dir)
            result = plan_upload(
                args.work_dir, manifest, platform=args.platform,
                title=args.title, description=args.description,
                tags=[t.strip() for t in args.tags.split(",") if t.strip()])
        elif args.cmd == "pipeline":
            result = run_pipeline(
                source=args.source, subtitle=args.subtitle, out_dir=args.out,
                rights_owner=args.rights_owner, license_name=args.license_name,
                i_own_rights=args.i_own_rights, title=args.title,
                platform=args.platform, glossary=args.glossary,
                use_http_translator=args.http, mux_subtitles=args.mux)
        elif args.cmd == "demo":
            result = _demo(args.out)
        else:  # pragma: no cover
            raise AssertionError(args.cmd)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
