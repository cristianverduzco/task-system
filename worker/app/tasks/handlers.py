import time
from typing import Any, Dict

def run_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Demo task handlers:
    - demo_sleep: sleeps duration_ms then returns
    - demo_fail: always fails
    """
    if task_type == "demo_sleep":
        duration_ms = int(payload.get("duration_ms", 500))
        time.sleep(duration_ms / 1000.0)
        return {"slept_ms": duration_ms}

    if task_type == "demo_fail":
        raise RuntimeError("Intentional failure (demo_fail)")

    # Default: echo
    return {"echo": payload}
