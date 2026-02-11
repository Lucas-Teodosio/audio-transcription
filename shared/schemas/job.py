from pydantic import BaseModel
from typing import Optional


class Job(BaseModel):
    jobId: str
    status: str

    inputPath: Optional[str] = None
    outputPath: Optional[str] = None

    text: Optional[str] = None
    error: Optional[str] = None
