# ytb-audio-asr Project Spec

## 1. 项目概述

`ytb-audio-asr` 是一个面向 Claude Code、通用 agent 与大模型调用场景的 CLI 工具：输入 YouTube 视频地址，自动下载音频、执行流式转写与结构化整理，最终输出可复用的 Markdown 文档。

该项目的目标不是只做一个“脚本”，而是做一个可以被其他 agent 稳定调用的 `skill-ready` 命令行工具，因此需要优先保证以下特性：

- 命令稳定，参数清晰，适合被自动化调用。
- 输出结构固定，便于 agent 继续消费。
- 具备缓存、清理、异常恢复、断点重试等基础工程能力。
- 文件结构明确，避免后续自动代码生成时文件散落在仓库根目录。

---

## 2. 技术栈 (Tech Stack)

### 2.1 基础约束

- Python: `3.12`
- 依赖管理: `uv`
- 包管理与构建: `pyproject.toml`
- CLI 框架: `Typer`
- 数据模型与配置校验: `Pydantic v2`
- 日志: `structlog` 或标准库 `logging` + JSON formatter
- HTTP 客户端: `httpx`
- 下载器: `yt-dlp`
- 音频处理: `ffmpeg` / `ffprobe`
- 重试策略: `tenacity`
- 测试框架: `pytest`

### 2.2 外部依赖

- 系统需安装 `ffmpeg`
- 系统需安装或由 Python 依赖拉起 `yt-dlp`
- 至少支持一种可流式输出的大模型接口
- 当前只要求适配 `OpenAI-compatible` 接口，不额外扩展多供应商抽象
- 转写模型供应商必须可控可调，至少允许显式指定：
  - `base_url`
  - `api_key`
  - `model`

### 2.3 建议运行环境

- macOS / Linux 优先
- 默认以 CLI 模式运行
- 后续可选封装为 skill，但核心实现必须先围绕 CLI 保持稳定

---

## 3. 核心功能清单

### 3.1 输入

- 接收一个或多个 YouTube 视频地址
- 支持标准视频链接、短链接、播放列表中的单视频链接
- 支持通过参数指定输出目录、语言、模型、缓存策略

### 3.2 音频下载

- 基于 `yt-dlp` 下载音频
- 默认只下载音频，不保留完整视频
- 支持下载缓存，避免重复拉取相同视频
- 使用视频 ID 作为核心缓存键
- 支持下载后校验文件是否完整可读

### 3.3 音频预处理

- 统一转为适合上传或转写的格式，如 `mp3` / `m4a` / `wav`
- 提供音频时长、码率、大小、声道等元信息采集
- 当文件过大时可按固定时长切片
- 切片规则必须稳定，便于失败后断点续跑

### 3.4 流式转写与 Markdown 生成

- 使用支持流式响应的大模型或语音模型进行转写
- 转写输出必须边生成边落盘，避免长任务全量丢失
- 最终产物为 Markdown 文档，至少包含：
  - 标题
  - 来源 URL
  - 视频基础信息
  - 转写正文
  - 可选摘要
  - 可选时间段分块
- 支持将原始转写结果和整理后的 Markdown 分开保存

### 3.5 缓存管理

- 下载缓存
- 音频切片缓存
- 模型请求中间结果缓存
- 任务状态缓存
- 支持查看缓存、按视频删除缓存、按过期时间清理缓存

### 3.6 文件清理

- 支持仅保留最终 Markdown
- 支持保留音频但清理临时切片
- 支持清空失败任务的临时文件
- 支持按大小阈值或过期时间清理缓存目录

### 3.7 异常重拾

- 下载中断后可重试
- 音频切片到一半失败可从最近成功片段恢复
- 大模型流式返回中断时，可按片段或任务状态恢复
- 已完成的步骤不重复执行，除非显式传入 `--force`

### 3.8 Agent 友好能力

- 支持 `--json` 输出机器可读结果
- 提供明确退出码
- 错误信息包含错误类型、阶段、建议修复动作
- 日志可选择人类可读模式或 JSON 模式
- 配置缺失时必须快速失败，不能等到执行到模型调用阶段才暴露问题

---

## 4. 文件结构预测

以下目录结构为强约束，后续 Claude Code 或其他 agent 实现时应尽量遵守，不要把核心逻辑散落在仓库根目录。

```text
ytb-audio-asr/
├── pyproject.toml
├── README.md
├── pro_spec.md
├── .env.example
├── src/
│   └── ytb_audio_asr/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── config.py
│       ├── constants.py
│       ├── exceptions.py
│       ├── logging.py
│       ├── sandbox/
│       │   ├── __init__.py
│       │   ├── argv.py
│       │   ├── config.py
│       │   ├── local.py
│       │   ├── provider.py
│       │   └── runner.py
│       ├── tools/
│       │   ├── __init__.py
│       │   └── transcribe_tool.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── job.py
│       │   ├── media.py
│       │   ├── transcript.py
│       │   └── result.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── downloader.py
│       │   ├── audio_processor.py
│       │   ├── transcriber.py
│       │   ├── markdown_writer.py
│       │   ├── cache_manager.py
│       │   └── recovery.py
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── paths.py
│       │   ├── state_store.py
│       │   └── metadata_store.py
│       └── utils/
│           ├── __init__.py
│           ├── hashing.py
│           ├── parse.py
│           ├── time.py
│           └── validators.py
├── tests/
│   ├── test_cli.py
│   ├── test_cache_manager.py
│   ├── test_recovery.py
│   └── fixtures/
├── scripts/
│   └── dev.sh
├── data/
│   ├── cache/
│   ├── jobs/
│   ├── output/
│   └── tmp/
└── skills/
    ├── README.md
    ├── ytb-audio-asr-tool-transcribe.py
    └── ytb-audio-asr-tool-transcribe.schema.json
```

### 4.1 目录职责

- `src/ytb_audio_asr/cli.py`: CLI 入口和命令声明
- `services/`: 核心业务逻辑，不要把复杂逻辑写进 CLI 文件
- `models/`: Pydantic 数据结构定义
- `storage/`: 路径、状态文件、索引文件读写
- `data/cache/`: 可重复利用的下载和中间产物
- `data/jobs/`: 任务状态快照，用于恢复
- `data/output/`: 最终 Markdown 输出
- `data/tmp/`: 临时文件，允许清理
- `skills/`: 后续给 Claude/agent 使用的 skill 文档，不与 Python 源码混放

### 4.2 文件放置规则

- 根目录只允许放项目级文件，不放业务模块脚本
- 所有可执行 Python 逻辑进入 `src/ytb_audio_asr/`
- 测试文件统一进入 `tests/`
- 临时调试脚本优先放 `scripts/`
- 运行数据不得写入源码目录

---

## 5. 交互逻辑 / 接口定义

## 5.0 配置来源与优先级

配置系统必须同时支持以下三种来源：

- CLI 参数
- YAML 配置文件
- `.env` 环境变量文件

优先级必须固定为：

```text
CLI 参数 > YAML 配置 > .env / 环境变量
```

约束：

- CLI 命令规则校验优先级最高
- 只要 CLI 显式传参，就必须覆盖 YAML 和 `.env`
- YAML 用于项目级默认配置
- `.env` 用于敏感配置和本地环境注入
- 若这三层都未提供关键配置，命令必须直接报错并退出

关键配置项至少包括：

- `provider.base_url`
- `provider.api_key`
- `provider.model`

补充说明：

- 当前 `provider` 逻辑只需要适配 `openai`
- 这里的“供应商可控可调整”主要体现在 `base_url`、`api_key`、`model` 可在运行时替换
- 不要求现在实现复杂的多供应商插件系统

建议环境变量命名：

- `OPENAI_BASE_URL`
- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OPENAI_AUDIO_TRANSCRIPTIONS_PATH`（默认 `/audio/transcriptions`）
- `OPENAI_AUDIO_RESPONSE_FORMAT`（可选，如 `json` / `verbose_json`，取决于供应商兼容性）

## 5.1 CLI 命令集合

统一主命令建议为：

```bash
ytb-audio-asr [COMMAND] [OPTIONS]
```

建议提供以下命令：

### `transcribe`

输入 YouTube 地址并输出 Markdown。

```bash
ytb-audio-asr transcribe "https://www.youtube.com/watch?v=VIDEO_ID" \
  --output-dir ./data/output \
  --model gpt-4o-transcribe \
  --language zh \
  --summary \
  --json
```

参数建议：

- `url: str` 必填，YouTube 视频地址
- `--output-dir: Path` 输出目录
- `--provider: str` 默认仅允许 `openai`
- `--base-url: str` OpenAI-compatible 接口地址
- `--api-key: str` 模型接口密钥
- `--model: str` 指定转写模型
- `--language: str | None` 指定语言，可空
- `--config: Path | None` YAML 配置文件路径
- `--summary / --no-summary` 是否附带摘要
- `--keep-audio / --no-keep-audio` 是否保留下载音频
- `--download-proxy: str | None` 下载阶段代理（等价配置 `download.proxy` / `YTDLP_PROXY`）
- `--download-force-ipv4 / --no-download-force-ipv4` 下载阶段强制 IPv4（等价配置 `download.force_ipv4`）
- `--download-insecure / --no-download-insecure` 下载阶段跳过证书校验（等价配置 `download.insecure`）
- `--force` 忽略已有缓存重新执行
- `--resume` 遇到存在任务状态时尝试恢复
- `--json` 输出 JSON 结果
- `--log-format [text|json]`

### `cache list`

列出缓存条目和大小。

```bash
ytb-audio-asr cache list
```

### `cache clean`

清理缓存。

```bash
ytb-audio-asr cache clean --older-than 7d --dry-run
```

参数建议：

- `--older-than: str` (例如 `7d`, `24h`) 清理早于指定时间的缓存文件
- `--max-size: str` (例如 `1GB`, `500MB`) 当缓存总大小超过此阈值时，按时间顺序清理旧文件，直到低于该大小
- `--video-id: str | None` 仅清理指定视频的缓存
- `--dry-run` 预演清理操作，仅输出将要删除的文件列表而不实际删除

### `job list`

查看任务状态。

```bash
ytb-audio-asr job list
```

### `job resume`

恢复失败或中断任务。

```bash
ytb-audio-asr job resume JOB_ID
```

### `job cleanup`

清理已完成或失败任务残留。

```bash
ytb-audio-asr job cleanup --status failed
```

参数建议：

- `--status: str` 按任务状态清理，例如 `completed`, `failed`，可指定多次
- `--older-than: str` 清理早于指定时间的任务，例如 `7d`, `24h`
- `--dry-run` 预演清理操作，仅输出将要删除的任务而不实际删除

### `doctor`

检查依赖环境。

```bash
ytb-audio-asr doctor
```

检查项至少包括：

- Python 版本
- `ffmpeg` 是否可用
- `yt-dlp` 是否可用
- `provider.base_url` 是否存在
- `provider.api_key` 是否存在
- `provider.model` 是否存在
- 缓存目录可写性

---

## 5.2 核心数据结构

以下结构不要求字段名百分百固定，但语义必须保持一致。

### `VideoRef`

```json
{
  "video_id": "abc123xyz",
  "source_url": "https://www.youtube.com/watch?v=abc123xyz",
  "title": "Example Title",
  "channel": "Example Channel",
  "duration_seconds": 1532
}
```

### `JobState`

```json
{
  "job_id": "job_20260416_001",
  "video_id": "abc123xyz",
  "status": "running",
  "stage": "transcribing",
  "created_at": "2026-04-16T10:00:00Z",
  "updated_at": "2026-04-16T10:12:30Z",
  "output_markdown_path": "data/output/abc123xyz.md",
  "audio_path": "data/cache/audio/abc123xyz.m4a",
  "segments_total": 12,
  "segments_completed": 7,
  "last_error": null
}
```

### `TranscriptSegment`

```json
{
  "segment_id": "seg_0007",
  "start_ms": 420000,
  "end_ms": 480000,
  "text": "这里是该片段的转写文本。",
  "status": "completed",
  "model": "gpt-4o-transcribe"
}
```

### `TranscribeResult`

```json
{
  "job_id": "job_20260416_001",
  "video_id": "abc123xyz",
  "status": "completed",
  "markdown_path": "data/output/abc123xyz.md",
  "cache_hit": true,
  "duration_seconds": 1532,
  "segments_total": 12,
  "provider": "openai-compatible",
  "model": "gpt-4o-transcribe"
}
```

### `ProviderConfig`

```json
{
  "provider": "openai",
  "base_url": "https://api.openai.com/v1",
  "api_key": "env_or_cli_secret",
  "model": "gpt-4o-transcribe",
  "audio_transcriptions_path": "/audio/transcriptions",
  "audio_response_format": null
}
```

### YAML 配置示例

```yaml
provider:
  name: openai
  base_url: https://api.openai.com/v1
  api_key: ${OPENAI_API_KEY}
  model: gpt-4o-transcribe
  audio_transcriptions_path: /audio/transcriptions
  audio_response_format: ${OPENAI_AUDIO_RESPONSE_FORMAT}

download:
  proxy: ${YTDLP_PROXY}
  force_ipv4: false
  insecure: false

runtime:
  output_dir: ./data/output
  keep_audio: false
  log_format: text

transcribe:
  language: zh
  summary: true
  resume: true
```

---

## 5.3 Markdown 输出约定

默认输出文件命名建议：

```text
{video_id}.md
```

Markdown 模板建议如下：

```md
# {title}

## Metadata

- Source: {source_url}
- Video ID: {video_id}
- Channel: {channel}
- Duration: {duration_seconds}s
- Generated At: {generated_at}
- Model: {model}

## Summary

{summary_text}

## Transcript

### Segment 01 [{start} - {end}]

{segment_text}
```

约束：

- Markdown 必须是纯文本可读格式
- 即使不开启摘要，也要保留 `Transcript` 主体
- 流式写入时需避免写出损坏的半截 UTF-8 内容
- 若任务失败，已完成片段仍应保留在中间结果中

---

## 5.4 状态持久化约定

每个任务建议生成一个状态文件：

```text
data/jobs/{job_id}.json
```

至少记录：

- 当前阶段
- 已完成片段
- 中间文件路径
- 最近错误
- 可否恢复

状态阶段建议枚举：

- `queued`
- `downloading`
- `processing_audio`
- `transcribing`
- `assembling_markdown`
- `completed`
- `failed`
- `cancelled`

---

## 5.5 缓存键规则

缓存键建议优先由以下元素组成：

- `video_id`
- 音频格式
- 模型名
- 分片策略版本
- Markdown 模板版本

示例：

```text
abc123xyz__m4a__gpt-4o-transcribe__chunkv1__mdv1
```

目的：

- 当模型变更时，不复用旧转写
- 当模板变更时，可决定是否重建 Markdown
- 当仅清理临时文件时，不误删最终结果

---

## 5.6 错误处理与退出码

建议退出码：

- `0`: 成功
- `1`: 未分类错误
- `2`: 参数错误
- `3`: 下载失败
- `4`: 音频处理失败
- `5`: 模型调用失败
- `6`: 状态恢复失败
- `7`: 依赖缺失
- `8`: 配置缺失或配置校验失败

错误输出建议包含：

- `error_code`
- `error_type`
- `stage`
- `message`
- `retryable`
- `suggestion`

JSON 错误示例：

```json
{
  "error_code": 8,
  "error_type": "ProviderConfigMissing",
  "stage": "startup_validation",
  "message": "missing required config: provider.api_key",
  "retryable": false,
  "suggestion": "set --api-key, YAML provider.api_key, or OPENAI_API_KEY"
}
```

启动前必须完成的校验：

- `--provider` 若传入，则目前只能是 `openai`
- `base_url` 不能为空
- `api_key` 不能为空
- `model` 不能为空
- `url` 必须是合法 YouTube 视频地址
- 输出目录必须可创建或可写

若任一项失败：

- 禁止进入下载阶段
- 禁止延迟到模型调用阶段再报错
- 直接返回明确错误消息和退出码

---

## 5.7 阶段进度与可观察性（新增强约束）

目标：当命令执行耗时较长（下载/切片/转写），操作者与 agent 都能持续获知当前阶段与进度，避免“卡住无输出”。

约束：

- **进度信息必须输出到 stderr**（日志通道），避免污染 stdout 的机器可读输出。
- 当开启 `--json` 时：stdout 只能输出最终 JSON 结果或最终错误 JSON；过程中进度只能写入 stderr。
- 进度输出必须稳定：阶段名称使用固定枚举（见 5.4），同一阶段的事件字段尽量保持一致。

建议事件（文本或 JSON 日志均可）：

- `job.stage`：阶段切换事件
  - 字段：`job_id`、`video_id`、`stage`、`updated_at`
- `downloading.info.start|done`：拉取视频元信息开始/结束
- `downloading.audio.start|done`：下载音频开始/结束
- `audio.convert.start|done`：音频转码开始/结束
- `audio.segment.start|done`：切片开始/结束（字段包含 `chunk_seconds`、`segments_total`）
- `transcribe.segments.start`：转写开始（字段包含 `segments_total`）
- `transcribe.segment.start|done`：单片段开始/结束
  - 字段：`index`、`total`、`segment_id`、`segments_completed`
- `transcribe.done`：任务成功结束

错误可观察性增强：

- 当下载失败且 stderr 中包含 SSL/TLS 关键词（如 `UNEXPECTED_EOF_WHILE_READING`、`CERTIFICATE_VERIFY_FAILED`），错误 `suggestion` 中必须给出可操作提示：
  - 更新 `yt-dlp`
  - 配置 `HTTP_PROXY/HTTPS_PROXY`
  - 尝试开启 `download.force_ipv4`（或 CLI `--download-force-ipv4`）
  - 在可接受风险时开启 `download.insecure`（或 CLI `--download-insecure`，跳过证书校验）

---

## 5.8 可选沙箱运行（规划）

目标：为 CLI 提供一个“更干净、更可复现”的运行时底座。

- 默认不启用沙箱：直接在当前本地环境执行（保持当前体验与兼容性）。
- 可选启用沙箱：在隔离环境中执行同一条 CLI 命令，减少本机环境污染、依赖差异与 PATH/库冲突。

参考实现：DeerFlow 提供了本地 filesystem 的 `LocalSandboxProvider` 与 Docker 隔离的 `AioSandboxProvider`，并采用虚拟路径映射（例如 `/mnt/user-data/{workspace,uploads,outputs}`）来保持运行时路径稳定（可参考其后端文档与说明）。

参考：
- https://github.com/bytedance/deer-flow/blob/main/backend/README.md
- https://github.com/bytedance/deer-flow/blob/main/backend/CLAUDE.md
- https://github.com/bytedance/deer-flow/blob/main/README.md

### 5.8.1 设计原则

- **可选**：不开启时不引入任何新依赖、不改变现有运行逻辑。
- **一致的配置优先级**：沙箱相关配置同样遵循 `CLI > YAML > .env`。
- **可观测**：沙箱启动、镜像拉取、容器创建、命令执行与退出码必须可观察（stderr 日志）。
- **可审计**：沙箱内执行的命令、映射的目录、注入的环境变量必须可以在日志中以“非敏感信息”的方式被追踪。
- **最小权限**：默认只挂载必须目录（建议仅挂载 `data/` 与可选的 `config.yaml`），避免把整个仓库或用户目录暴露给容器。

### 5.8.2 配置模型（建议）

新增配置段：

```yaml
sandbox:
  enabled: false
  provider: local  # local | docker
  docker:
    image: ghcr.io/your-org/ytb-audio-asr-sandbox:latest
    network: bridge  # bridge | host
    pull: if_missing # always | if_missing | never
  mounts:
    data_dir: ./data
  env:
    passthrough_prefixes:
      - OPENAI_
      - YTDLP_
```

说明：
- `provider=local`：等价于当前行为（不隔离），用于统一接口。
- `provider=docker`：使用 Docker 容器作为隔离运行时。
- `mounts.data_dir`：把宿主机的 `data/` 映射进容器，确保缓存/状态/输出可持久化。
- `env.passthrough_prefixes`：仅允许指定前缀的环境变量注入沙箱，避免把宿主机所有环境变量透传。

### 5.8.3 CLI 交互（建议）

以“全局开关 + 覆盖参数”为主：

- `--sandbox / --no-sandbox`
- `--sandbox-provider [local|docker]`
- `--sandbox-image IMAGE`
- `--sandbox-network [bridge|host]`
- `--sandbox-pull [always|if-missing|never]`

行为约束：
- 当 `--sandbox` 开启时，外层 CLI 不直接执行业务逻辑，而是“重入”自身：在沙箱中再次执行同一命令，并强制追加 `--no-sandbox` 防止递归。
- 当 `--sandbox` 关闭时，保持当前执行路径不变。

### 5.8.4 运行时路径映射（建议）

采用稳定的容器内工作目录：

- 容器工作目录：`/work`
- 宿主机 `./data` → 容器 `/work/data`

这样可以保证现有默认相对路径（`data/cache`、`data/jobs`、`data/output`）无需修改即可在沙箱中工作。

### 5.8.5 Docker 沙箱镜像要求（建议）

镜像必须内置：
- `python 3.12`
- `ffmpeg`/`ffprobe`
- `yt-dlp`
- 本项目 `ytb-audio-asr`（通过 wheel 安装或直接复制源码安装）

镜像入口建议直接可运行 `ytb-audio-asr`。

### 5.8.6 错误处理与退出码（建议）

- Docker 不存在 / 无法连接 daemon：归类为依赖缺失（退出码 `7`）
- 镜像拉取失败、容器启动失败：归类为未分类错误或新增沙箱错误类型（建议仍映射到 `7` 或 `1`，并提供明确 `suggestion`）
- 沙箱内命令退出：外层 CLI 必须透传相同退出码，并在 stderr 中给出沙箱上下文信息（provider、image、mounts、workdir）。

### 5.8.7 测试策略（建议）

- 单测：对“命令重入参数构造、环境变量白名单过滤、挂载参数生成”做纯函数测试。
- 集成测试（可选）：在 CI 环境具备 Docker 的情况下跑一次最小 `doctor` 沙箱执行冒烟。

### 5.8.8 落地实现方案（待确认）

目标：以最小改动为代价，把“ffmpeg/yt-dlp/运行时依赖差异”整体搬进隔离环境；并且保证 stdout/stderr 语义不变（stdout 仍只输出最终 JSON）。

确认约束：

- **本地沙箱优先**：先实现本地自建沙箱（Local Provider）；Docker 仅作为后续扩展形态，暂不实现。
- **全命令覆盖**：沙箱开关一旦开启，必须覆盖所有子命令（`transcribe/doctor/cache/job` 全部走同一套沙箱执行路径）。
- **配置优先级不变**：保持现有优先级与行为（不引入仅沙箱特例的优先级规则）。

#### A. 代码结构（新增模块）

新增目录（不引入额外第三方依赖）：

- `src/ytb_audio_asr/sandbox/`
  - `__init__.py`
  - `argv.py`：对 `sys.argv` 做“去沙箱化”重写（移除 sandbox 相关参数并追加 `--no-sandbox`）
  - `local.py`：本地 venv 沙箱（创建/复用 venv，安装项目，环境清洗，重入执行）
  - `provider.py`：`SandboxProvider` 协议与 `LocalSandboxProvider`（预留 `DockerSandboxProvider`，不实现）
  - `config.py`：沙箱配置加载（env/yaml/cli 合并）
  - `runner.py`：重入沙箱的入口（统一在命令开头做 maybe_reexec）

#### B. 配置模型（AppConfig 扩展）

在 `AppConfig` 增加 `sandbox` 段（默认关闭）：

```yaml
sandbox:
  enabled: false
  provider: local  # local | docker
  docker:
    image: ghcr.io/your-org/ytb-audio-asr-sandbox:latest
    network: bridge  # bridge | host
    pull: if_missing # always | if_missing | never
  mounts:
    data_dir: ./data
  env:
    passthrough_prefixes:
      - OPENAI_
      - YTDLP_
```

说明与约束：

- `enabled=false` 时，不改变任何现有运行路径。
- `provider=local` 时，不启用隔离（等价当前行为），但保留统一的“开关语义”。
- `mounts.data_dir` 必须是实际目录（禁止 symlink）；容器内固定映射到 `/work/data`。
- `env.passthrough_prefixes` 只决定“透传哪些环境变量键”，不允许透传完整环境。

#### C. CLI 交互与重入策略

实现约束：

- 沙箱开关必须对所有子命令生效，不允许只覆盖 `doctor/transcribe`。

CLI 参数（全局一致，且可由 YAML 提供默认）：

- `--sandbox / --no-sandbox`
- `--sandbox-provider [local|docker]`
- `--sandbox-venv-dir PATH`
- `--sandbox-env-prefix PREFIX`（可重复指定，多次叠加到 `passthrough_prefixes`）

重入规则：

- 外层 CLI 在完成配置合并与启动期校验后、进入任何业务逻辑前：
  - 若 `sandbox.enabled` 且 provider=local：构造“去沙箱化”的 inner argv，并在本地 venv 沙箱内执行 `ytb-audio-asr <inner-argv>`。
  - inner 执行通过环境变量哨兵避免递归（例如 `YTB_AUDIO_ASR_IN_SANDBOX=1`）。
- 外层 CLI 必须：
  - 不向 stdout 写任何内容（由 inner 命令负责输出最终 JSON）。
  - 透传 inner 进程退出码作为自身退出码。

#### D. 本地 venv 沙箱执行细节（核心行为）

venv 与执行入口：

- 默认 venv 路径：`data/sandbox/venv`（可通过 `--sandbox-venv-dir` 覆盖）
- venv 创建必须禁用 symlink（符合项目“禁止 symlink”约束）
- inner 执行建议使用：`<venv_python> -m ytb_audio_asr <inner-argv>`

venv 初始化策略：

- 若 venv 不存在：创建 venv，并在 venv 内安装本项目（优先可用 `pip install -e .`）
- 若 venv 已存在：直接复用（不做隐式升级/重装）

环境变量白名单：

- 根据 `passthrough_prefixes` 过滤当前进程环境变量 key，将命中的 key 以 `-e KEY` 方式注入容器。
- 审计日志只允许打印 key 列表，不允许打印值。

#### E. 错误处理与退出码映射

- venv 创建失败 / 安装失败：退出码 `7`（归类为依赖缺失或运行环境缺失）
- 本地沙箱 reexec 失败：退出码 `1`（stderr 中输出 provider/venv_dir 与建议）
- inner 命令退出：外层透传同样退出码

#### F. 可观测性与审计（stderr）

外层 CLI 在 stderr 输出结构化事件（不含敏感信息）：

- `sandbox.start`：provider/venv_dir/env_keys_count
- `sandbox.venv.create.start|done`
- `sandbox.venv.install.start|done`
- `sandbox.run.start|done`：包含退出码

#### G. 配置优先级（待确认）

现状（代码实现）：env 作为默认值来源，YAML 覆盖，CLI 覆盖（等价 `CLI > YAML > env`）。

沙箱实现建议：

- 第一版沙箱遵循现有整体行为（避免仅沙箱特例导致困惑）。
- 若要全局调整为 `Env > YAML > CLI`，建议作为单独变更项统一修正 `load_config()` 与对应测试/文档。

## 5.9 通用 Tool Runner（已实现）

目标：提供一个对任意 agent 都友好的“稳定 JSON 契约”入口，仅暴露 `transcribe` 能力。

- 可执行命令：`ytb-audio-asr-tool-transcribe`
- 输入：stdin JSON（字段白名单，`additionalProperties=false`）
- 输出：stdout 始终为单个 JSON 对象（成功包含 `result`，失败包含 `error` 与 `exit_code`）
- 安全约束：敏感配置（如 `api_key/base_url/model`）禁止出现在输入 JSON，只允许来自 `.env`/环境变量或 YAML
- 辅助选项：`--schema` 输出 schema；`--verbose` 把底层 stderr 原样转发到 runner 的 stderr（stdout 不污染）
- SSOT：`skills/manifest.yaml` 作为唯一入口元信息（渐进式披露：先读 manifest，再按需读取 schema/长文档）
- CI 门槛：必须通过 `scripts/validate_manifest.py`（manifest 自检 + schema drift 检测）

---

## 6. 边界限制

- 当前仅支持 YouTube 来源，不扩展到通用网页视频下载
- 默认按单视频处理，播放列表批量处理可作为后续增强
- 单次命令建议只处理一个 URL，降低状态管理复杂度
- 超大音频必须切片，不允许整文件无保护上传
- 当前供应商范围仅限定为 `openai` / `OpenAI-compatible`
- 没有可用 `base_url`、`api_key` 或 `model` 时，`doctor` 和 `transcribe` 必须立即报错
- 对于已经完成的任务，默认优先读取缓存，除非传入 `--force`
- 所有运行时文件必须写入 `data/` 下，不得污染源码目录

---

## 7. 非功能性要求

- 默认日志简洁，但必须可切换为 JSON 结构化日志
- 任务执行过程要可观察，至少输出当前阶段
- 文档和命令命名保持一致，不使用多个别名混淆 agent
- 代码优先模块化，避免在 `cli.py` 中堆积业务逻辑
- 单元测试优先覆盖缓存规则、恢复逻辑、CLI 参数校验

---

## 8. 后续实现优先级

### Phase 1

- 初始化 Python 3.12 + uv 项目结构
- 搭建 Typer CLI
- 实现 `transcribe`
- 接入 `yt-dlp` 下载音频
- 接入 `ffmpeg` 做格式转换
- 生成基础 Markdown

### Phase 2 (Completed)

- 增加任务状态文件
- 支持 `--resume`
- 增加缓存管理命令
- 增加清理命令
- 增加 JSON 输出模式

### Phase 3

- 增加 skill 文档封装
- 增加更丰富的摘要与章节整理
- 增加批处理能力
- 增加更细粒度的恢复与监控

---

## 9. 给 Claude Code / Agent 的实现约束

- 优先遵循本文件定义的目录结构
- 不要把新模块直接写到仓库根目录
- 新增功能时优先补充 `services/`、`models/`、`storage/`
- 命令接口一旦确定，非必要不要频繁改名
- 先做 CLI 可用版本，再做 skill 包装
- 所有恢复能力必须依赖显式状态文件，而不是仅靠内存状态

该规格文档用于指导后续实现，若实现中需要偏离本规范，应先更新本文件，再调整代码。
