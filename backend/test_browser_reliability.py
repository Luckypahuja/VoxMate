"""Deterministic reliability checks that do not require internet or Chromium."""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from services.browser_service import BrowserService


async def run():
    service = BrowserService()
    started = json.loads(await service.begin_task("session-a", "task-a"))
    assert started["status"] == "success" and started["task_id"] == "task-a"

    # A replacement task advances generation; an old worker completion is stale.
    old_task, old_generation = service._task_id, service._generation
    replacement = json.loads(await service.begin_task("session-a", "task-b"))
    assert replacement["task_id"] == "task-b"
    assert not service._current(old_task, old_generation)

    # The deadline is shared and terminal, not a per-operation sleep.
    service._deadline = time.monotonic() - 0.001
    timeout = json.loads(service._expired("browser_search"))
    assert timeout["status"] == "failed" and timeout["task_id"] == "task-b"

    # Result contracts always include definitive closure and task ownership.
    result = json.loads(service._out("recoverable_failure", "browser_click", "closed"))
    assert set(("status", "action", "message", "task_id")).issubset(result)
    await service.close_browser()
    print("reliability checks: PASS (ownership, shared deadline, structured results, cleanup)")


if __name__ == "__main__":
    asyncio.run(run())
