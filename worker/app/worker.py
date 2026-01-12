import os
import time
from datetime import datetime, timezone

from app.db.mongo import get_tasks_collection
from app.queue.redis_queue import get_redis_client, get_queue_name
from app.tasks.handlers import run_task

def utc_now():
    return datetime.now(timezone.utc)

def backoff_seconds(attempt: int, base: float = 1.0, max_delay: float = 60.0) -> float:
    # attempt is 1-based after a failure
    delay = base * (2 ** (attempt - 1))
    return min(delay, max_delay)

def main():
    tasks = get_tasks_collection()
    r = get_redis_client()
    queue = get_queue_name()

    print(f"worker started; queue={queue}")

    while True:
        # BRPOP blocks until an item is available
        item = r.brpop(queue, timeout=5)
        if not item:
            continue

        _, task_id = item

        doc = tasks.find_one({"_id": task_id})
        if not doc:
            # Task missing; skip
            continue

        # If already completed, don't redo (basic safety)
        if doc["status"] in ("SUCCESS", "DEAD"):
            continue

        # Mark RUNNING
        tasks.update_one(
            {"_id": task_id},
            {"$set": {"status": "RUNNING", "updated_at": utc_now(), "last_started_at": utc_now()}}
        )

        attempts = int(doc.get("attempts", 0))
        max_attempts = int(doc.get("max_attempts", 5))
        timeout_ms = int(doc.get("timeout_ms", 30_000))

        try:
            # Simple timeout strategy for MVP: measure wall time
            start = time.time()
            result = run_task(doc["type"], doc.get("payload", {}))
            elapsed_ms = int((time.time() - start) * 1000)

            if elapsed_ms > timeout_ms:
                raise TimeoutError(f"Task exceeded timeout ({elapsed_ms}ms > {timeout_ms}ms)")

            tasks.update_one(
                {"_id": task_id},
                {"$set": {
                    "status": "SUCCESS",
                    "result": result,
                    "error": None,
                    "updated_at": utc_now(),
                    "finished_at": utc_now(),
                }}
            )

        except Exception as e:
            attempts += 1

            if attempts >= max_attempts:
                tasks.update_one(
                    {"_id": task_id},
                    {"$set": {
                        "status": "DEAD",
                        "error": {"message": str(e), "code": type(e).__name__},
                        "attempts": attempts,
                        "updated_at": utc_now(),
                        "finished_at": utc_now(),
                    }}
                )
                continue

            # Mark FAILED and schedule retry
            tasks.update_one(
                {"_id": task_id},
                {"$set": {
                    "status": "FAILED",
                    "error": {"message": str(e), "code": type(e).__name__},
                    "attempts": attempts,
                    "updated_at": utc_now(),
                }}
            )

            delay = backoff_seconds(attempts)
            print(f"task {task_id} failed ({e}); retrying in {delay}s (attempt {attempts}/{max_attempts})")
            time.sleep(delay)
            r.lpush(queue, task_id)

if __name__ == "__main__":
    main()
