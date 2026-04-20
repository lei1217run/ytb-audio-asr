NAME: ytb-audio-asr-tool-transcribe
PURPOSE: Transcribe a YouTube video to Markdown via CLI.
INPUT: stdin JSON (url required). Sensitive config only via env/YAML.
OUTPUT: stdout JSON (ok/result/error/exit_code).
RUN: uv run ytb-audio-asr-tool-transcribe
CONSTRAINTS: Only transcribe exposed; no API keys in input JSON.
