from typing import Dict, Optional

from shared.schemas.job import Job
from shared.constants.job_status import JobStatus


# storage simples em memória
# depois vira DB
_JOBS: Dict[str, Job] = {}


def create_job(job_id: str) -> Job:
    job = Job(
        jobId=job_id,
        status=JobStatus.QUEUED,
    )
    _JOBS[job_id] = job
    return job


def get_job(job_id: str) -> Optional[Job]:
    return _JOBS.get(job_id)
