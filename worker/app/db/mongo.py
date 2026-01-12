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
    return db["tasks"]
