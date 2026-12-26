import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vtmvp.manifest import ingest  # noqa: E402
from vtmvp.pipeline import run_pipeline  # noqa: E402
from vtmvp.subtitles import parse_srt, parse_vtt  # noqa: E402
from vtmvp.translate import GlossaryTranslator, translate_cues  # noqa: E402
from vtmvp.uploaders import plan_upload  # noqa: E402

SRT = "1\n00:00:00,000 --> 00:00:01,000\nHello world\n"


class SubtitleTests(unittest.TestCase):
    def test_parse_and_translate(self):
        cues = parse_srt(SRT)
        self.assertEqual(len(cues), 1)
        out = translate_cues(cues, GlossaryTranslator({"Hello world": "你好，世界"}))
        self.assertEqual(out[0].text, "你好，世界")

    def test_parse_vtt(self):
        cues = parse_vtt("WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nHi\n")
        self.assertEqual(cues[0].text, "Hi")
        self.assertEqual(cues[0].start, "00:00:00,000")


class RightsTests(unittest.TestCase):
    def test_ingest_requires_attestation(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "a.mp4"
            src.write_bytes(b"fake")
            with self.assertRaises(ValueError):
                ingest(str(src), Path(td) / "out", rights_owner="me",
                       license_name="self-owned", i_own_rights=False)

    def test_platform_page_url_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                ingest("https://www.youtube.com/watch?v=abc", Path(td),
                       rights_owner="me", license_name="self-owned",
                       i_own_rights=True)

    def test_plan_requires_attested_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                plan_upload(Path(td), {"rights": {"attested": False}},
                            platform="generic", title="x")


class PipelineTests(unittest.TestCase):
    def test_pipeline_dry_run(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "mine.mp4"
            src.write_bytes(b"\x00" * 1024)
            srt = td / "in.srt"
            srt.write_text(SRT, encoding="utf-8")
            glossary = td / "g.json"
            glossary.write_text(json.dumps({"Hello world": "你好，世界"}),
                                encoding="utf-8")
            result = run_pipeline(
                source=str(src), subtitle=srt, out_dir=td / "work",
                rights_owner="me", license_name="self-owned",
                i_own_rights=True, title="我的视频", platform="bilibili",
                glossary=glossary)
            self.assertEqual(result["upload_plan"]["mode"], "dry-run")
            self.assertTrue((td / "work" / "manifest.json").is_file())
            self.assertIn("你好，世界",
                          (td / "work" / "subtitle.zh.srt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
