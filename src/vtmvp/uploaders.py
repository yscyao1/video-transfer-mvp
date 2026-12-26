from __future__ import annotations

import json
from pathlib import Path

PLATFORMS = {"bilibili", "acfun", "youtube", "generic"}


def plan_upload(work_dir: Path, manifest: dict, *, platform: str, title: str,
                description: str = "", tags: list[str] | None = None,
                subtitle_file: str = "") -> dict:
    """Build a dry-run upload plan. Never uploads anything by itself."""
    if platform not in PLATFORMS:
        raise ValueError(f"不支持的平台: {platform}（可选 {sorted(PLATFORMS)}）")
    rights = manifest.get("rights", {})
    if not rights.get("attested"):
        raise ValueError("manifest 未记录授权确认，拒绝生成上传计划")
    plan = {
        "mode": "dry-run",
        "platform": platform,
        "title": title or manifest.get("title", ""),
        "description": description,
        "tags": tags or [],
        "video_file": manifest.get("file", ""),
        "subtitle_file": subtitle_file,
        "sha256": manifest.get("sha256", ""),
        "rights": rights,
        "next_step": "使用平台官方投稿入口/API 上传，并保留授权凭证；本工具不保存平台 Cookie。",
    }
    (work_dir / "upload_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return plan


def real_upload(*_args, **_kwargs):
    raise NotImplementedError(
        "真实上传未实现：请走平台官方 API/投稿入口。"
        "接入时只用官方 OAuth/API 凭证（环境变量注入），不要用 Cookie 抓取方案。")
