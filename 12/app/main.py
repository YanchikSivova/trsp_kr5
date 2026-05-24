import os

from fastapi import FastAPI

from app.routers.tasks import router as tasks_router
from app.schemas import HealthResponse

app = FastAPI(title="Tasks API")
app.include_router(tasks_router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health():
    return {"status": "ok", "env": os.getenv("APP_ENV", "local")}

