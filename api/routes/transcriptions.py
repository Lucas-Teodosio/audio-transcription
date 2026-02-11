import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from services.job_store import create_job, get_job
from shared.schemas.job import Job
from shared.schemas.transcription_message import TranscriptionMessage
from shared.config.settings import UPLOADS_DIR
from rabbitmq.publisher import publish_transcription_job

router = APIRouter(tags=["transcriptions"])

ALLOWED_EXTENSIONS = {"ogg", "opus", "mp3", "wav", "m4a"}


def _safe_ext(filename: str | None) -> str:
    if not filename or "." not in filename:
        return "bin"
    return filename.rsplit(".", 1)[-1].lower()


@router.post("/transcriptions", response_model=Job)
async def create_transcription(file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())

    ext = _safe_ext(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension: {ext}. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    job_dir: Path = UPLOADS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    input_path = job_dir / f"original.{ext}"

    with input_path.open("wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)

    job = create_job(job_id, input_path=str(input_path))

    message = TranscriptionMessage(
        jobId=job.jobId,
        inputPath=job.inputPath,
        provider="mock",
    )

    publish_transcription_job(message.model_dump())

    return job


@router.get("/transcriptions/{job_id}", response_model=Job)
def get_transcription(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
