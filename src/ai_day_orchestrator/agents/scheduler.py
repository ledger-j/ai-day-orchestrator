"""Agent 5, Scheduler / Router.

Places projects into 5 hour blocks. Claude work goes into the golden window first,
cheap model work fills the US peak, dependencies and Low priority not urgent projects
are deferred, and when the day runs over the token budget the lowest TER project is
shaved. Emits an ordered list of Slot objects with start and end times.
"""
from __future__ import annotations
from ..models import Project, Slot
from ..routing import is_claude

IMP_RANK = {"High": 0, "Medium": 1, "Low": 2}


def _hm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _block_start_min(hours: str) -> int:
    h, m = hours.split("-")[0].split(":")
    return int(h) * 60 + int(m)


def _block_end_min(hours: str) -> int:
    h, m = hours.split("-")[1].split(":")
    return int(h) * 60 + int(m)


class SchedulerRouter:
    name = "Scheduler / Router"

    def __init__(self, blocks: list[dict], daily_budget_k: float, breaks: dict | None = None):
        self.blocks = blocks
        self.daily_budget_k = daily_budget_k
        b = breaks or {}
        self.focus_factor = b.get("focus_factor_min_per_k", 0.8)
        self.focus_cap = b.get("focus_session_cap_min", 100)
        self.buffer_min = b.get("buffer_min", 10)
        self.refill_min = b.get("refill_min", 20)
        self.min_chunk_k = b.get("min_chunk_k", 40)

    def run(self, projects: list[Project]) -> dict:
        funded = [p for p in projects if not p.deferred]

        # defer Low priority not urgent, and anything with an unmet dependency
        done_ids: set[str] = set()
        order = sorted(funded, key=lambda p: (IMP_RANK.get(p.importance, 3), -p.ter))
        scheduled: list[Project] = []
        for p in order:
            if p.importance == "Low" and not p.urgent:
                p.deferred = True
                p.defer_reason = "Low priority and not currently urgent"
                continue
            unmet = [d for d in p.depends_on if d not in {q.id for q in order if not q.deferred}]
            if any(d for d in p.depends_on if d not in [q.id for q in scheduled]) and p.depends_on:
                # dependency must be scheduled earlier; if it is deferred, defer this too
                dep_deferred = any(d for d in p.depends_on
                                   if any(q.id == d and q.deferred for q in projects))
                if dep_deferred:
                    p.deferred = True
                    p.defer_reason = f"depends on deferred {p.depends_on}"
                    continue
            scheduled.append(p)

        # peak shaving over the daily budget, drop lowest TER first into batch
        total = sum(p.t_k for p in scheduled)
        shaved: list[Project] = []
        for p in sorted(scheduled, key=lambda x: x.ter):
            if total <= self.daily_budget_k:
                break
            if is_claude(p.tool):
                continue  # never shave the scarce golden work first
            shaved.append(p)
            total -= p.t_k
        for p in shaved:
            p.defer_reason = (f"day over {self.daily_budget_k:.0f}k, lowest TER "
                              f"{p.ter:.1f}, batched to late block")

        # assign blocks: claude into golden (window A then B), cheap into peak, shaved into D
        claude_blocks = [b for b in self.blocks if b["window"] in ("A", "B")]
        peak_blocks = [b for b in self.blocks if b["window"] == "C"]
        late_block = next((b for b in self.blocks if b["window"] == "D"), self.blocks[-1])

        # Pass 1, assign token chunks to blocks respecting each block budget.
        used_k = {b["id"]: 0.0 for b in self.blocks}
        assignments: list[dict] = []   # {p, block, tokens, kind}

        def assign(p: Project, block: dict, tokens_k: float, kind: str):
            used_k[block["id"]] += tokens_k
            assignments.append({"p": p, "block": block, "tokens": tokens_k, "kind": kind})

        def place_split(p: Project, eligible: list[dict]):
            """Pack a project across eligible blocks, respecting each block budget.
            Tokens that do not fit go to the late batch block."""
            remaining = p.t_k
            for block in eligible:
                if remaining <= 0:
                    break
                room = block["budget_k"] - used_k[block["id"]]
                if room <= 0:
                    continue
                take = min(remaining, room)
                # do not carve a tiny fragment into a block, it overflows the hours and
                # fragments the work; skip unless this block can finish the project
                if take < self.min_chunk_k and remaining > room:
                    continue
                assign(p, block, take, "work")
                remaining -= take
            if remaining > 0.5:
                assign(p, late_block, remaining, "batch")
                note = f"{remaining:.0f}k over golden capacity, batched off peak"
                p.defer_reason = (p.defer_reason + "; " + note) if p.defer_reason else note

        for p in scheduled:
            if p in shaved:
                assign(p, late_block, p.t_k, "batch")
            elif is_claude(p.tool):
                place_split(p, claude_blocks)               # claude only in the golden window
            else:
                place_split(p, peak_blocks + claude_blocks)  # cheap work, peak first then golden

        # Pass 2, lay out realistic clock times. Each project becomes one or more focus
        # sessions capped at focus_cap minutes, with a short buffer between sessions of the
        # same project and a longer Refill-Charge break between different projects. The US
        # peak block reserves its first 30 minutes for the opening meditation.
        import math
        slots: list[Slot] = []

        def add(pid, title, tool, block, win, start, end, tok, ceff, kind):
            slots.append(Slot(project_id=pid, title=title, tool=tool, block_id=block,
                              window=win, start=_hm(start), end=_hm(end),
                              tokens_k=round(tok, 1), c_eff=round(ceff, 4), kind=kind))

        for block in self.blocks:
            items = [a for a in assignments if a["block"]["id"] == block["id"]]
            if not items:
                continue
            bid, win = block["id"], block["window"]
            bstart = _block_start_min(block["hours"])
            is_batch = win == "D"
            cur = bstart + (30 if win == "C" else 0)
            prev_pid = None
            for a in items:
                p, tok = a["p"], a["tokens"]
                if is_batch:
                    add(p.id, p.title, p.tool, bid, win, cur, cur + max(20, min(150, int(tok))),
                        tok, p.c_eff * (tok / p.t_k if p.t_k else 1), a["kind"])
                    cur += max(20, min(150, int(tok)))
                    prev_pid = p.id
                    continue
                if prev_pid is not None:
                    if p.id != prev_pid:
                        add("REFILL", "Refill-Charge break", "-", bid, win, cur,
                            cur + self.refill_min, 0, 0, "refill")
                        cur += self.refill_min
                    else:
                        cur += self.buffer_min   # buffer left as a gap, noted in the task body
                raw = max(30, round(tok * self.focus_factor))
                nsess = max(1, math.ceil(raw / self.focus_cap))
                each = max(20, round(raw / nsess))
                for s in range(nsess):
                    if s > 0:
                        cur += self.buffer_min
                    label = p.title if nsess == 1 else f"{p.title} ({s + 1}/{nsess})"
                    add(p.id, label, p.tool, bid, win, cur, cur + each,
                        tok / nsess, p.c_eff * (tok / p.t_k if p.t_k else 1) / nsess, a["kind"])
                    cur += each
                prev_pid = p.id

        # meditation breaks on the US peak edges
        add("MED1", "Meditation, peak start edge", "-", 3, "C", 15 * 60, 15 * 60 + 30, 0, 0, "meditation")
        add("MED2", "Meditation, peak tail edge", "-", 3, "C", 20 * 60, 20 * 60 + 30, 0, 0, "meditation")
        slots.sort(key=lambda s: (s.start, s.block_id))

        deferred = [p for p in projects if p.deferred]
        return {"projects": projects, "slots": slots, "scheduled": scheduled,
                "deferred": deferred, "shaved": shaved}
