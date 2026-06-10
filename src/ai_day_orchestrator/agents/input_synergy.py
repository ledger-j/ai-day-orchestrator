"""Agent 1, Input & Synergy Expert.

Validates the project pool, routes each project to a tool by type, flags any project
that exceeds the per task token cap so it can be split, and surfaces cross project
synergies so shared context is researched once and reused.
"""
from __future__ import annotations
from ..models import Project
from ..routing import route

# light keyword map to spot shared context between projects
SYNERGY_KEYS = {
    "tail risk": "Spitznagel Safe Haven tail risk frame",
    "safe haven": "Spitznagel Safe Haven tail risk frame",
    "segment": "target segment definition template",
    "fastapi": "Python and Linux server stack",
    "sqlite": "Python and Linux server stack",
    "portfolio": "portfolio construction maths",
}


class InputSynergyExpert:
    name = "Input & Synergy Expert"

    def __init__(self, per_task_cap_k: float = 120.0):
        self.per_task_cap_k = per_task_cap_k

    def run(self, raw_projects: list[dict]) -> dict:
        projects: list[Project] = []
        warnings: list[str] = []
        for p in raw_projects:
            proj = Project(
                id=p["id"], title=p["title"], type=p["type"],
                value_eur=float(p["value_eur"]), importance=p["importance"],
                t_in_k=float(p["t_in_k"]), t_out_k=float(p["t_out_k"]),
                token_budget_limit_k=p.get("token_budget_limit_k"),
                depends_on=p.get("depends_on", []), urgent=p.get("urgent", True),
                note=p.get("note", ""), preferred_tool=p.get("preferred_tool"),
                reflection=p.get("reflection", {}),
            )
            proj.tool = route(proj.type, proj.preferred_tool)
            proj.t_k = proj.t_in_k + proj.t_out_k
            # split flag, keep each file under the per task cap
            if proj.t_k > self.per_task_cap_k:
                proj.split_into = max(2, -(-int(proj.t_k) // int(self.per_task_cap_k)))
                warnings.append(
                    f"{proj.id} is {proj.t_k:.0f}k, over the {self.per_task_cap_k:.0f}k cap, "
                    f"split into {proj.split_into} files")
            if proj.token_budget_limit_k and proj.t_k > proj.token_budget_limit_k:
                warnings.append(
                    f"{proj.id} demand {proj.t_k:.0f}k exceeds its limit "
                    f"{proj.token_budget_limit_k:.0f}k")
            projects.append(proj)

        synergies = self._find_synergies(projects)
        return {"projects": projects, "warnings": warnings, "synergies": synergies}

    def _find_synergies(self, projects: list[Project]) -> list[dict]:
        buckets: dict[str, list[str]] = {}
        for proj in projects:
            text = (proj.title + " " + proj.note).lower()
            for key, label in SYNERGY_KEYS.items():
                if key in text:
                    buckets.setdefault(label, [])
                    if proj.id not in buckets[label]:
                        buckets[label].append(proj.id)
        out = []
        for label, ids in buckets.items():
            if len(ids) >= 2:
                out.append({"theme": label, "projects": ids,
                            "action": "research once, cache the shared context, reuse"})
        # dependency synergies
        for proj in projects:
            for dep in proj.depends_on:
                out.append({"theme": f"{proj.id} depends on {dep}",
                            "projects": [dep, proj.id],
                            "action": f"finish {dep} before {proj.id}, it gates the build"})
        return out
