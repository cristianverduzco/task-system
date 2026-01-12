import os
from pymongo import MongoClient
from pymongo.collection import Collection

_client = None

def get_tasks_collection() -> Collection:
    global _client
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")

    if _client is None:
        _client = MongoClient(mongo_uri)

    db = _client["task_system"]
    tasks = db["tasks"]

    # Helpful indexes (safe to call repeatedly)
    try:
        tasks.create_index("status")
        tasks.create_index("created_at")
        tasks.create_index("idempotency_key", unique=True, sparse=True)
    except Exception:
        # Index creation may race on cold start; ok for MVP
        pass

    return tasks
