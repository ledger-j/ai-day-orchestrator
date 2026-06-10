"""The conductor. Runs the eight agents as a pipeline and collects their outputs."""
from __future__ import annotations
import json
import os
from .agents import (InputSynergyExpert, FinancialEngineer, MemoryAgent, ExcelExecution,
                     SchedulerRouter, CalendarPlanner, CalendarCheck, TaskChecker)


def run_pipeline(config: dict, out_dir: str, date: str,
                 calendar_id: str = "primary", push: bool = False) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    block1_budget = config["blocks"][0]["budget_k"]
    per_task_cap = block1_budget * 0.40
    daily = config["daily_token_budget_k"]
    report: dict = {"date": date, "agents": []}

    # 1 Input & Synergy
    a1 = InputSynergyExpert(per_task_cap_k=per_task_cap)
    r1 = a1.run(config["projects"])
    projects = r1["projects"]
    report["agents"].append({"agent": a1.name, "warnings": r1["warnings"],
                             "synergies": r1["synergies"]})

    # 2 Financial Engineer
    a2 = FinancialEngineer(hurdle_k=config.get("hurdle_k", 1.0))
    r2 = a2.run(projects)
    report["agents"].append({"agent": a2.name, "pool_summary": r2["summary"]})

    # 5 Scheduler / Router (run before memory and excel so deferral status is known)
    a5 = SchedulerRouter(config["blocks"], daily, breaks=config.get("breaks"))
    r5 = a5.run(projects)
    slots = r5["slots"]
    deferred_ids = [p.id for p in r5["deferred"]]
    report["agents"].append({"agent": a5.name,
                             "slots": [s.to_dict() for s in slots],
                             "deferred": deferred_ids,
                             "shaved": [p.id for p in r5["shaved"]]})

    # final funded summary, excludes deferred projects
    funded = [p for p in projects if not p.deferred]
    summary = a2.summarise(funded)
    report["summary"] = summary

    # 3 Memory Agent
    a3 = MemoryAgent(memory_dir=os.path.join(out_dir, "memory"))
    r3 = a3.run(projects, r1["synergies"])
    report["agents"].append({"agent": a3.name, "written": r3["written"]})

    # 4 Excel Execution
    a4 = ExcelExecution(out_path=os.path.join(out_dir, "AI_Subscription_Financial_Model.xlsx"))
    r4 = a4.run(projects, slots, summary)
    report["agents"].append({"agent": a4.name, "path": r4.get("path")})

    # 6 Calendar Planner
    project_index = {p.id: {"reflection": p.reflection, "ter": p.ter, "note": p.note}
                     for p in projects}
    a6 = CalendarPlanner(ics_path=os.path.join(out_dir, "day_plan.ics"),
                         json_path=os.path.join(out_dir, "calendar_events.json"),
                         tz=config.get("timezone", "Europe/Berlin"),
                         calendar_id=calendar_id, push=push,
                         project_index=project_index, breaks=config.get("breaks"))
    r6 = a6.run(slots, date)
    report["agents"].append({"agent": a6.name, **r6})

    # 7 Calendar Check
    a7 = CalendarCheck(config["blocks"], daily)
    r7 = a7.run(slots)
    report["agents"].append({"agent": a7.name, "passed": r7["passed"],
                             "checks": r7["checks"]})

    # 8 Task Checker
    a8 = TaskChecker(state_path=os.path.join(out_dir, "progress.json"))
    r8 = a8.run(slots, deferred_ids)
    report["agents"].append({"agent": a8.name, **r8})

    with open(os.path.join(out_dir, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    return report
