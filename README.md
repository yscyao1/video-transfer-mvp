# vtmvp — 自有授权视频搬运 MVP

把**自己拥有版权或已获授权**的视频，整理成可投稿到其他平台的素材包：
导入 → 字幕翻译 → 上传计划（dry-run）。

> ⚠️ 只处理自有/授权内容。本工具不抓取 YouTube/Bilibili 等平台页面，
> 不保存平台 Cookie，不绕过任何平台限制。真实投稿请走各平台官方入口/API。

## 功能（MVP）

- **导入**：本地媒体文件或直链媒体 URL（mp4/mov/mkv/webm，≤500MB），
  必须填写版权方、授权依据并显式确认 `--i-own-rights`，生成带 SHA-256 的 `manifest.json`。
- **字幕翻译**：SRT/VTT 解析；离线词表翻译（零依赖、方便测试），
  或接任意 OpenAI 兼容翻译 API（自己的 key，走环境变量，不落盘）。
- **字幕封装**（可选）：`--mux` 用 ffmpeg 把译好的字幕封装进 mkv。
- **上传骨架**：生成 `upload_plan.json`（dry-run），不真正上传。
  后续接官方 API 时只用官方 OAuth/API 凭证。

## 快速开始

```bash
# 零依赖，Python 3.10+
export PYTHONPATH=src

# 一键 demo（ffmpeg 生成示例视频，跑完整流水线）
python3 -m vtmvp demo --out demo-out

# 处理自己的视频
python3 -m vtmvp pipeline \
  --source ~/Videos/my-video.mp4 \
  --subtitle ~/Videos/my-video.en.srt \
  --out work/my-video \
  --title "我的视频标题" \
  --platform bilibili \
  --glossary examples/glossary.json \
  --rights-owner "YAO" \
  --license "self-owned" \
  --i-own-rights
```

产物在 `work/my-video/`：`video.mp4`、`subtitle.zh.srt`、`manifest.json`、`upload_plan.json`。
然后拿着素材包去平台官方投稿页上传即可。

### 用翻译 API（可选）

```bash
export VTMVP_TRANSLATE_BASE_URL="https://api.example.com/v1"
export VTMVP_TRANSLATE_API_KEY="你的key"   # 只走环境变量，别写进仓库
export VTMVP_TRANSLATE_MODEL="模型名"
python3 -m vtmvp pipeline ... --http
```

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 路线图

- [ ] 语音识别生成字幕（Whisper 本地/云端，可选依赖）
- [ ] 官方 API 上传适配器（Bilibili/AcFun/YouTube，需各自开放平台凭证）
- [ ] Web 管理界面（任务列表、人工审核）
- [ ] 封面/标题/标签 AI 生成（自有内容）

## 许可

MIT。使用者须确保所处理视频为自有或已获授权，并遵守目标平台规则。
