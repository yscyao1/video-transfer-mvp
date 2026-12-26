from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

from .subtitles import Cue


class GlossaryTranslator:
    """Offline demo translator: longest-phrase glossary replacement.

    Good enough to test the pipeline end-to-end without any API key.
    For real translation, plug in HttpTranslator with your own key.
    """

    def __init__(self, glossary: dict[str, str]):
        self.items = sorted(glossary.items(), key=lambda kv: -len(kv[0]))

    @classmethod
    def from_file(cls, path: Path) -> "GlossaryTranslator":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def translate(self, text: str) -> str:
        result = text
        for src, dst in self.items:
            result = re.sub(re.escape(src), dst, result, flags=re.IGNORECASE)
        return result


class HttpTranslator:
    """OpenAI-compatible chat-completions translator (bring your own key).

    Env: VTMVP_TRANSLATE_BASE_URL, VTMVP_TRANSLATE_API_KEY, VTMVP_TRANSLATE_MODEL
    The key is read from the environment only and never written to disk.
    """

    def __init__(self, target_lang: str = "简体中文"):
        self.base = os.environ.get("VTMVP_TRANSLATE_BASE_URL", "").rstrip("/")
        self.key = os.environ.get("VTMVP_TRANSLATE_API_KEY", "")
        self.model = os.environ.get("VTMVP_TRANSLATE_MODEL", "")
        self.target_lang = target_lang
        if not (self.base and self.key and self.model):
            raise ValueError("未配置 VTMVP_TRANSLATE_BASE_URL/API_KEY/MODEL 环境变量")

    def translate(self, text: str) -> str:
        payload = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": f"把字幕翻译成{self.target_lang}，只输出译文，保留换行。"},
                {"role": "user", "content": text},
            ],
            "temperature": 0.2,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base}/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()


def translate_cues(cues: list[Cue], translator) -> list[Cue]:
    return [Cue(c.start, c.end, translator.translate(c.text)) for c in cues]
