from fastapi import FastAPI

from routes.health import router as health_router
from routes.transcriptions import router as transcription_router


app = FastAPI(
    title="STT Service",
    version="0.2.0",
    description="Serviço de Speech-to-Text (base arquitetural)",
)

# Versionamento da API
API_PREFIX = "/v1"

app.include_router(health_router, prefix=API_PREFIX)
app.include_router(transcription_router, prefix=API_PREFIX)
