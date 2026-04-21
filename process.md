# process 跌倒日志

> 约定：每次完成一个可运行模块并且 `pytest` 通过后，在此记录。

## 2026-04-16

- 完成 `pyproject.toml` 依赖与构建配置（Python 3.12 + uv + hatchling），并修正 `.python-version` 为 `3.12`
- 创建 `src/ytb_audio_asr/` 基础骨架（config / exceptions / logging / storage / services / utils / models）
- 实现最小可用 CLI：`doctor`、`transcribe`、`cache list`、`job list`（含结构化错误输出与退出码）
- 增加 `pytest` 覆盖：YouTube URL 解析、配置优先级、JobState 落盘读回
- 验证：`uv sync` + `uv run pytest`（6 passed）
- 修复下载阶段 SSL/TLS 报错可用性：支持透传 `yt-dlp` 参数，新增 `--yt-dlp-force-ipv4`/`--yt-dlp-insecure`，并在 SSL 类错误时给出可操作建议
- 调整实现：移除 `yt-dlp` 参数透传，下载网络相关配置改为显式配置项与开关（`download.proxy`/`download.force_ipv4`/`download.insecure`），同时支持 env 与 CLI 覆盖
- 增强可观察性：CLI 在下载/转码/切片/转写等阶段输出结构化阶段事件与片段进度（stderr 日志通道）
- 更新规范：`pro_spec.md` 新增“阶段进度与可观察性”强约束
- 验证：`uv run pytest`（8 passed）
- 修复易用性：CLI 自动清洗带反引号/引号的 URL 输入；并对 `download.proxy` 的 `https://` 误配做启动期校验与明确建议（避免落到 yt-dlp 依赖报错）
- 验证：`uv run pytest`（12 passed）
- 增强供应商兼容性与可观测性：将转写端点路径与响应格式配置化（`provider.audio_transcriptions_path`/`provider.audio_response_format`），并在重试失败时解包 `RetryError` 输出真实 4xx/响应体与退出码（避免不透明错误）
- 验证：`uv run pytest`（13 passed）

## 2026-04-17

- 补齐缓存清理能力：实现 `ytb-audio-asr cache clean`（支持 `--older-than/--max-size/--video-id/--dry-run`），并新增解析与清理计划相关测试
- 验证：`uv run pytest`（37 passed）
- 补齐任务清理能力：实现 `ytb-audio-asr job cleanup`（支持 `--status/--older-than/--dry-run`）并为 `StateStore` 增加删除接口
- 验证：`uv run pytest`（40 passed）
- 更新文档规范：完善 `pro_spec.md` 清理参数并标记 Phase 2 完成，梳理 `README.md` 补充全量核心子命令与说明

## 2026-04-20

- 落地本地沙箱能力：新增 `sandbox` 模块（local venv provider），并为所有子命令补齐 `--sandbox` 等参数与重入执行路径（预留 docker provider 扩展）
- 验证：`uv run pytest`（43 passed）
- 修复 macOS venv 沙箱兼容性：自动补齐 `libpython*.dylib` 并改用 `uv pip install -p <venv_python>` 安装项目（避免 venv 内缺 pip 导致失败），且沙箱初始化输出不污染 stdout
- 交付通用 tool runner：新增 `ytb-audio-asr-tool-transcribe`（stdin JSON → stdout JSON），并提供 `skills/` 下 schema、runner 脚本与使用说明
- 验证：`uv run pytest`（48 passed）
- skills SSOT：新增 `skills/manifest.yaml` 作为唯一路径，并将 `skills/README.md`/`skills/skill.md` 调整为指向 SSOT（去除重复元信息）
- CI 门槛：新增 `scripts/validate_manifest.py` 与 GitHub Actions 校验（manifest 自检 + pytest）
