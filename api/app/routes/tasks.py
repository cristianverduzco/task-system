from fastapi import APIRouter, Header, HTTPException
from datetime import datetime, timezone
import uuid

from app.db.mongo import get_tasks_collection
from app.queue.redis_queue import get_redis_client, get_queue_name
from app.models.task import TaskCreate, TaskResponse

router = APIRouter(prefix="/tasks", tags=["tasks"])

def utc_now():
    return datetime.now(timezone.utc)

@router.post("", response_model=TaskResponse, status_code=202)
def create_task(
    body: TaskCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    tasks = get_tasks_collection()
    r = get_redis_client()
    queue = get_queue_name()

    # If Idempotency-Key is provided, try to return existing task
    if idempotency_key:
        existing = tasks.find_one({"idempotency_key": idempotency_key})
        if existing:
            return TaskResponse(
                task_id=str(existing["_id"]),
                status=existing["status"],
                attempts=existing.get("attempts", 0),
                result=existing.get("result"),
                error=existing.get("error"),
            )

    task_id = str(uuid.uuid4())
    doc = {
        "_id": task_id,
        "type": body.type,
        "payload": body.payload,
        "status": "PENDING",
        "attempts": 0,
        "max_attempts": body.max_attempts,
        "timeout_ms": body.timeout_ms,
        "result": None,
        "error": None,
        "idempotency_key": idempotency_key,
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }

    try:
        tasks.insert_one(doc)
    except Exception as e:
        # If idempotency uniqueness trips, return existing
        if idempotency_key:
            existing = tasks.find_one({"idempotency_key": idempotency_key})
            if existing:
                return TaskResponse(
                    task_id=str(existing["_id"]),
                    status=existing["status"],
                    attempts=existing.get("attempts", 0),
                    result=existing.get("result"),
                    error=existing.get("error"),
                )
        raise HTTPException(status_code=500, detail=f"DB insert failed: {str(e)}")

    # Enqueue the task_id (Redis List)
    r.lpush(queue, task_id)

    return TaskResponse(task_id=task_id, status="PENDING", attempts=0)

@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: str):
    tasks = get_tasks_collection()
    doc = tasks.find_one({"_id": task_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskResponse(
        task_id=str(doc["_id"]),
        status=doc["status"],
        attempts=doc.get("attempts", 0),
        result=doc.get("result"),
        error=doc.get("error"),
    )
