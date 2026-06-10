"""Agent 2, Financial Engineer.

Computes the token finance for every project: effective cost C_eff, Token Efficiency
Ratio TER, Return on Token Spend RoTS, the blended Token WACC, the funding hurdle and
the low priority flags. The scarce resource is the golden Claude budget, so TER is the
primary ranking metric, not euros.
"""
from __future__ import annotations
from ..models import Project
from ..routing import PRICES, is_claude


class FinancialEngineer:
    name = "Financial Engineer"

    def __init__(self, hurdle_k: float = 1.0):
        self.hurdle_k = hurdle_k

    def cost(self, proj: Project, peak: bool = False) -> float:
        p_in, p_out, mult = PRICES[proj.tool]
        m = mult if (peak and is_claude(proj.tool)) else 1.0
        return (proj.t_in_k * p_in + proj.t_out_k * p_out) * m

    def run(self, projects: list[Project]) -> dict:
        for proj in projects:
            proj.t_k = proj.t_in_k + proj.t_out_k
            proj.c_eff = round(self.cost(proj), 4)
            proj.ter = round(proj.value_eur / proj.t_k, 2) if proj.t_k else 0.0
            proj.rots = round((proj.value_eur - proj.c_eff) / proj.c_eff, 1) if proj.c_eff else float("inf")

        # drop value destroying tasks
        survivors = [p for p in projects if proj_keep(p)]
        summary = self.summarise(survivors)
        for proj in survivors:
            proj.low_priority = proj.ter < summary["hurdle"]
        return {"projects": projects, "summary": summary, "survivors": survivors}

    def summarise(self, projects: list[Project]) -> dict:
        """Blended day metrics over the given set, used after deferral to report only
        the funded day."""
        total_t = sum(p.t_k for p in projects) or 1.0
        total_c = sum(p.c_eff for p in projects)
        total_v = sum(p.value_eur for p in projects)
        token_wacc = round(total_c / total_t, 4)
        return {
            "day_tokens_k": round(total_t, 1),
            "day_c_eff_eur": round(total_c, 2),
            "token_wacc": token_wacc,
            "hurdle": round(self.hurdle_k * token_wacc, 4),
            "day_value_eur": round(total_v, 2),
            "day_ter": round(total_v / total_t, 1),
            "day_rots": round((total_v - total_c) / total_c, 1) if total_c else None,
        }


def proj_keep(p: Project) -> bool:
    # negative RoTS destroys value; infinite RoTS means near zero cost, keep it
    return p.rots == float("inf") or p.rots >= 0
