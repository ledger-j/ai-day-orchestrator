"""Agent 4, Excel Execution.

Builds the finance workbook AI_Subscription_Financial_Model.xlsx with a project finance
sheet, a day plan sheet and a portfolio summary. Falls back to a _v2 filename if the
target file is locked open.
"""
from __future__ import annotations
import os
from ..models import Project, Slot

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    HAVE_XLSX = True
except Exception:
    HAVE_XLSX = False


class ExcelExecution:
    name = "Excel Execution"

    def __init__(self, out_path: str):
        self.out_path = out_path

    def run(self, projects: list[Project], slots: list[Slot], summary: dict) -> dict:
        if not HAVE_XLSX:
            return {"path": None, "skipped": "openpyxl not installed"}
        wb = openpyxl.Workbook()
        head_font = Font(bold=True, color="FFFFFF")
        head_fill = PatternFill("solid", fgColor="1F4E5F")
        thin = Side(style="thin", color="BBBBBB")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        cen = Alignment(horizontal="center", vertical="center", wrap_text=True)

        def header(ws, headers):
            for i, h in enumerate(headers, 1):
                c = ws.cell(row=1, column=i, value=h)
                c.font = head_font; c.fill = head_fill; c.alignment = cen; c.border = border

        ws = wb.active; ws.title = "ProjectFinance"
        header(ws, ["ID", "Title", "Importance", "Value EUR", "Tokens k", "C_eff EUR",
                    "TER EUR/1k", "RoTS x", "Tool", "Status"])
        r = 2
        for p in sorted(projects, key=lambda x: ({"High": 0, "Medium": 1, "Low": 2}.get(x.importance, 3), -x.ter)):
            status = "DEFERRED" if p.deferred else ("low priority" if p.low_priority else "funded")
            for i, v in enumerate([p.id, p.title, p.importance, p.value_eur, p.t_k,
                                   p.c_eff, p.ter, p.rots, p.tool, status], 1):
                c = ws.cell(row=r, column=i, value=v); c.border = border
            r += 1
        ws.column_dimensions["B"].width = 34; ws.column_dimensions["I"].width = 18

        ws2 = wb.create_sheet("DayPlan")
        header(ws2, ["Start", "End", "Block", "Window", "Project", "Tool", "Tokens k", "C_eff EUR", "Kind"])
        r = 2
        for s in slots:
            for i, v in enumerate([s.start, s.end, s.block_id, s.window, s.title,
                                   s.tool, s.tokens_k, s.c_eff, s.kind], 1):
                c = ws2.cell(row=r, column=i, value=v); c.border = border
            r += 1
        ws2.column_dimensions["E"].width = 38; ws2.column_dimensions["F"].width = 18

        ws3 = wb.create_sheet("Summary")
        ws3["A1"] = "Portfolio summary"; ws3["A1"].font = Font(bold=True, size=13)
        r = 3
        for k, v in summary.items():
            ws3.cell(row=r, column=1, value=k).font = Font(bold=True)
            ws3.cell(row=r, column=2, value=v)
            r += 1
        ws3.column_dimensions["A"].width = 22; ws3.column_dimensions["B"].width = 20

        path = self.out_path
        try:
            wb.save(path)
        except PermissionError:
            base, ext = os.path.splitext(self.out_path)
            path = base + "_v2" + ext
            wb.save(path)
        return {"path": path}
