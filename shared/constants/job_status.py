class JobStatus:
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"

    ALL = {QUEUED, PROCESSING, DONE, FAILED}