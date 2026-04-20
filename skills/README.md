NAME: ytb-audio-asr-tool-transcribe
PURPOSE: Transcribe a YouTube video to Markdown via CLI.
INPUT: stdin JSON (url required). Sensitive config only via env/YAML.
OUTPUT: stdout JSON (ok/result/error/exit_code).
RUN: uv run ytb-audio-asr-tool-transcribe
CONSTRAINTS: Only transcribe exposed; no API keys in input JSON.

## ytb-audio-asr Tool Runner

本目录提供一个“通用工具风格”的 runner，用于给任意 agent 以稳定 JSON 契约调用转写能力。

### 入口

- 可执行命令：`ytb-audio-asr-tool-transcribe`

### 输入（stdin JSON）

仅支持 `transcribe` 的稳定接口，且禁止在输入 JSON 中传入任何敏感配置（例如 api_key/base_url/model）。
敏感配置只能来自 `.env` / 环境变量 或 YAML 配置文件。

最小输入：

```json
{"url":"https://www.youtube.com/watch?v=VIDEO_ID"}
```

常用输入：

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "output_dir": "./data/output",
  "language": "zh",
  "summary": true,
  "resume": true,
  "sandbox": false
}
```

### 输出（stdout JSON）

runner 无论成功或失败，stdout 都只输出一个 JSON 对象：

- `ok`: boolean
- `exit_code`: number（透传底层 CLI 退出码）
- `result`: object|null（成功时为底层 `ytb-audio-asr transcribe --json` 的输出）
- `error`: object|null（失败时为底层 stderr 中的结构化错误 JSON；若无法解析则为 fallback）
- `meta`: object（包含执行命令与沙箱信息；不含敏感值）

### 选项（runner 自身 CLI）

- `--schema`：输出输入 JSON schema（stdout）
- `--verbose`：把底层 CLI 的 stderr 原样转发到 runner 的 stderr（用于调试）

### 示例

输出 schema：

```bash
ytb-audio-asr-tool-transcribe --schema
```

调用转写：

```bash
echo '{"url":"https://www.youtube.com/watch?v=VIDEO_ID","summary":true}' | ytb-audio-asr-tool-transcribe
```
