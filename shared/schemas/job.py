from pydantic import BaseModel
from typing import Optional


class Job(BaseModel):
    jobId: str
    status: str
    text: Optional[str] = None
    error: Optional[str] = None
