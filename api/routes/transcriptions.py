import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException

from services.job_store import create_job, get_job
from shared.schemas.job import Job

router = APIRouter(tags=["transcriptions"])


@router.post("/transcriptions", response_model=Job)
def create_transcription(file: UploadFile = File(...)):
    """
    Cria um job de transcrição.
    Por enquanto NÃO processa nada.
    """
    job_id = str(uuid.uuid4())
    job = create_job(job_id)
    return job


@router.get("/transcriptions/{job_id}", response_model=Job)
def get_transcription(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
