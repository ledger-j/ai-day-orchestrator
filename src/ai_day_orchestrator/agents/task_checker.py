"""Agent 8, Task Checker.

Protocols task achievement and tracks progress across runs. Maintains a progress.json
keyed by project id with a status of NOT_DONE, IN_PROGRESS or DONE, preserves any status
already recorded from a previous run, and reports the completion percentage.
"""
from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from ..models import Slot

VALID = {"NOT_DONE", "IN_PROGRESS", "DONE"}


class TaskChecker:
    name = "Task Checker"

    def __init__(self, state_path: str):
        self.state_path = state_path

    def _load(self) -> dict:
        if os.path.exists(self.state_path):
            with open(self.state_path, encoding="utf-8") as fh:
                return json.load(fh)
        return {"tasks": {}, "history": []}

    def run(self, slots: list[Slot], deferred_ids: list[str]) -> dict:
        state = self._load()
        tasks = state.get("tasks", {})
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")

        planned = {s.project_id for s in slots if s.kind == "work"}
        for pid in planned:
            entry = tasks.get(pid, {})
            entry.setdefault("status", "NOT_DONE")
            entry["planned_at"] = now
            tasks[pid] = entry
        for pid in deferred_ids:
            tasks.setdefault(pid, {})["status"] = "DEFERRED"
            tasks[pid]["planned_at"] = now

        active = [t for t in tasks.values() if t.get("status") in VALID]
        done = sum(1 for t in active if t["status"] == "DONE")
        pct = round(100 * done / len(active), 1) if active else 0.0

        state["tasks"] = tasks
        state.setdefault("history", []).append(
            {"at": now, "planned": sorted(planned), "deferred": sorted(deferred_ids),
             "completion_pct": pct})
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)

        return {"state_path": self.state_path, "completion_pct": pct,
                "planned": sorted(planned), "deferred": sorted(deferred_ids)}

    def mark(self, project_id: str, status: str) -> dict:
        """Helper to update a single task status, for use by a CLI or UI."""
        status = status.upper()
        if status not in VALID:
            raise ValueError(f"status must be one of {VALID}")
        state = self._load()
        state.setdefault("tasks", {}).setdefault(project_id, {})["status"] = status
        state["tasks"][project_id]["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)
        return {project_id: status}
