from __future__ import annotations

from pathlib import Path

from ytb_audio_asr.models.job import JobState


class StateStore:
    def __init__(self, jobs_dir: Path) -> None:
        self.jobs_dir = jobs_dir

    def path_for(self, job_id: str) -> Path:
        return self.jobs_dir / f"{job_id}.json"

    def save(self, state: JobState) -> None:
        path = self.path_for(state.job_id)
        path.write_text(state.model_dump_json(indent=2), encoding="utf-8")

    def load(self, job_id: str) -> JobState:
        path = self.path_for(job_id)
        return JobState.model_validate_json(path.read_text(encoding="utf-8"))

    def list_job_ids(self) -> list[str]:
        return sorted(p.stem for p in self.jobs_dir.glob("*.json"))

    def delete(self, job_id: str) -> bool:
        path = self.path_for(job_id)
        if not path.exists():
            return False
        try:
            path.unlink()
        except OSError:
            return False
        return True
