import json
from pathlib import Path
from typing import Optional

from shared.schemas.job import Job
from shared.constants.job_status import JobStatus
from shared.config.settings import JOBS_DIR


def _job_file(job_id: str) -> Path:
    return JOBS_DIR / f"{job_id}.json"


def create_job(job_id: str, input_path: str) -> Job:
    job = Job(
        jobId=job_id,
        status=JobStatus.QUEUED,
        inputPath=input_path,
        outputPath=None,
        text=None,
        error=None,
    )
    save_job(job)
    return job


def save_job(job: Job) -> None:
    path = _job_file(job.jobId)
    path.write_text(job.model_dump_json(indent=2), encoding="utf-8")


def get_job(job_id: str) -> Optional[Job]:
    path = _job_file(job_id)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return Job(**data)
