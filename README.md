# ytb-audio-asr

`ytb-audio-asr` 是一个面向 agent/自动化调用的 CLI 工具：输入 YouTube 视频地址，自动下载音频、切片转写，并输出结构化 Markdown。

## 核心能力

- **全自动处理**：自动拉取 YouTube 视频音频、音频格式转码、固定时长切片、流式并发转写与 Markdown 文档组装。
- **异常恢复与断点续写**：具备任务状态持久化能力，支持中断后通过 `--resume` 从断点恢复，不重复执行已完成的切片转写。
- **缓存管理机制**：提供完整的缓存与历史任务清理命令，避免长期运行导致存储无限增长。
- **Agent 友好**：支持 `--json` 输出机器可读的结构化数据，提供明确的退出码与具备指导建议的结构化错误信息。

## 快速开始

1) 安装依赖（使用 uv）：

```bash
uv sync
```

2) 配置环境变量（拷贝 `.env.example` 为 `.env` 并填写）：

```bash
cp .env.example .env
```

3) 环境检查：

```bash
uv run ytb-audio-asr doctor
```

## 子命令说明

### 1. 转写 (`transcribe`)
输入 YouTube 视频地址并输出包含转写结果的 Markdown。

```bash
uv run ytb-audio-asr transcribe "https://www.youtube.com/watch?v=VIDEO_ID" \
  --output-dir ./data/output \
  --model gpt-4o-transcribe \
  --language zh \
  --summary
```
**常用参数：**
- `--output-dir`：输出目录
- `--model`：指定模型名称
- `--language`：指定转写语言
- `--summary`：自动生成转写摘要
- `--resume`：中断任务恢复
- `--json`：结构化输出 JSON 结果

### 2. 缓存管理 (`cache`)
管理下载与处理过程中的缓存文件。

- **查看缓存列表**
  ```bash
  uv run ytb-audio-asr cache list
  ```
- **清理缓存**
  ```bash
  uv run ytb-audio-asr cache clean --older-than 7d
  ```
  支持按 `--older-than`（时间）、`--max-size`（大小）、`--video-id`（指定视频 ID）清理，可附加 `--dry-run` 预演操作。

### 3. 任务管理 (`job`)
管理转写任务的中间状态，用于断点续写和历史任务清理。

- **查看任务列表**
  ```bash
  uv run ytb-audio-asr job list
  ```
- **清理任务状态**
  ```bash
  uv run ytb-audio-asr job cleanup --status failed
  ```
  支持按 `--status`（任务状态）或 `--older-than`（时间）清理残留，可附加 `--dry-run` 预演操作。

### 4. 环境检查 (`doctor`)
检查 `ffmpeg`、`yt-dlp` 等底层依赖环境及大模型配置项是否正确就绪。

```bash
uv run ytb-audio-asr doctor
```

## 通用 Tool Runner（给任意 agent 用）

提供一个稳定 JSON 契约的 runner：`ytb-audio-asr-tool-transcribe`（仅暴露 `transcribe` 能力）。

- 输入：stdin JSON（字段白名单），敏感配置只允许来自 `.env`/环境变量或 YAML
- 输出：stdout 永远为单个 JSON 对象（成功包含 `result`，失败包含 `error`）
- SSOT：`skills/manifest.yaml`

使用说明与 schema 位于 [skills/README.md](file:///Users/clawbot/data/workspace/claude-workspace/ytb-audio-asr/skills/README.md)。

常用命令：

```bash
uv run ytb-audio-asr-tool-transcribe --schema
```

## 目录约定

- 运行时数据默认写入 `data/`（缓存、任务状态、输出结果等）
- 源码位于 `src/ytb_audio_asr/`
