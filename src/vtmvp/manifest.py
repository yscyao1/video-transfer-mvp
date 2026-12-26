from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

MEDIA_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ingest(source: str, out_dir: Path, *, rights_owner: str, license_name: str,
           i_own_rights: bool, title: str = "") -> dict:
    """Copy/download a media file the user attests they own or are licensed for.

    Only local files and direct media URLs are accepted. Platform page URLs
    (YouTube/Bilibili/etc.) are intentionally not scraped.
    """
    if not i_own_rights:
        raise ValueError("必须确认 --i-own-rights：只处理自有或已获授权的视频")
    if not rights_owner.strip() or not license_name.strip():
        raise ValueError("必须填写 rights_owner 与 license（授权来源）")
    out_dir.mkdir(parents=True, exist_ok=True)

    parsed = urlparse(source)
    if parsed.scheme in {"http", "https"}:
        ext = Path(parsed.path).suffix.lower()
        if ext not in MEDIA_EXTS:
            raise ValueError("只接受直链媒体文件（mp4/mov/mkv/webm），不抓取平台页面")
        dest = out_dir / ("video" + ext)
        req = urllib.request.Request(source, headers={"User-Agent": "vtmvp/0.1"})
        total = 0
        with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as f:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD_BYTES:
                    dest.unlink(missing_ok=True)
                    raise ValueError("文件超过 500MB 上限")
                f.write(chunk)
        origin = source
    else:
        src = Path(source).expanduser()
        if not src.is_file():
            raise FileNotFoundError(f"源文件不存在: {src}")
        if src.suffix.lower() not in MEDIA_EXTS:
            raise ValueError(f"不支持的媒体格式: {src.suffix}")
        dest = out_dir / ("video" + src.suffix.lower())
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        origin = str(src)

    manifest = {
        "title": title or dest.stem,
        "origin": origin,
        "file": dest.name,
        "sha256": sha256_file(dest),
        "size_bytes": dest.stat().st_size,
        "rights": {
            "owner": rights_owner,
            "license": license_name,
            "attested": True,
            "attested_at": datetime.now(timezone.utc).isoformat(),
        },
        "status": "ingested",
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def load_manifest(work_dir: Path) -> dict:
    p = work_dir / "manifest.json"
    if not p.is_file():
        raise FileNotFoundError(f"缺少 manifest.json: {p}")
    return json.loads(p.read_text(encoding="utf-8"))
