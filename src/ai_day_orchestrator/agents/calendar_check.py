"""Agent 7, Calendar Check.

Verifies the plan against the hard constraints before anything is committed: no Claude
tool inside the US peak 15:00 to 21:00, no block over its token budget, the day inside
the daily token budget, and a meditation break present on each peak edge.
"""
from __future__ import annotations
from ..models import Slot
from ..routing import is_claude

PEAK_START, PEAK_END = 15 * 60, 21 * 60


def _min(hm: str) -> int:
    h, m = hm.split(":")
    return int(h) * 60 + int(m)


class CalendarCheck:
    name = "Calendar Check"

    def __init__(self, blocks: list[dict], daily_budget_k: float):
        self.blocks = {b["id"]: b for b in blocks}
        self.daily_budget_k = daily_budget_k

    def run(self, slots: list[Slot]) -> dict:
        checks = []

        # 1. no Claude in the US peak
        offenders = [s.project_id for s in slots
                     if s.kind == "work" and is_claude(s.tool)
                     and _min(s.start) >= PEAK_START and _min(s.start) < PEAK_END]
        checks.append(("No Claude in US peak", not offenders,
                       f"offenders {offenders}" if offenders else "clear"))

        # 2. block budgets
        used: dict[int, float] = {}
        for s in slots:
            if s.kind == "work":
                used[s.block_id] = used.get(s.block_id, 0) + s.tokens_k
        for bid, total in used.items():
            budget = self.blocks.get(bid, {}).get("budget_k", 1e9)
            checks.append((f"Block {bid} within budget", total <= budget,
                           f"{total:.0f}k of {budget:.0f}k"))

        # 3. daily budget, work slots only (batch excluded)
        day_total = sum(s.tokens_k for s in slots if s.kind == "work")
        checks.append(("Day within token budget", day_total <= self.daily_budget_k,
                       f"{day_total:.0f}k of {self.daily_budget_k:.0f}k"))

        # 4. meditation on both peak edges
        med = {s.start for s in slots if s.kind == "meditation"}
        checks.append(("Meditation on peak edges", {"15:00", "20:00"}.issubset(med),
                       f"breaks at {sorted(med)}"))

        passed = all(ok for _, ok, _ in checks)
        return {"passed": passed,
                "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks]}
