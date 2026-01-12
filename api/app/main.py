from fastapi import FastAPI
from app.routes.tasks import router as tasks_router

app = FastAPI(title="Task System API")

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(tasks_router)
