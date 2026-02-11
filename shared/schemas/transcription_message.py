from pydantic import BaseModel
from typing import Optional


class TranscriptionMessage(BaseModel):
    jobId: str
    inputPath: str
    language: Optional[str] = None
    provider: str = "mock"
