"""Agent 6, Calendar Planner.

Turns the scheduled slots into calendar events. Writes a tool agnostic ICS file you can
import into any calendar, and a JSON event spec shaped for the Google Calendar API
create_event call, so a later version can post straight to the API or an MCP server.
"""
from __future__ import annotations
import json
from ..models import Slot
from .calendar_push import push_events

COLOR = {"work": "5", "meditation": "2", "batch": "8"}


class CalendarPlanner:
    name = "Calendar Planner"

    def __init__(self, ics_path: str, json_path: str, tz: str = "Europe/Berlin",
                 calendar_id: str = "primary", push: bool = False,
                 token: str | None = None):
        self.ics_path = ics_path
        self.json_path = json_path
        self.tz = tz
        self.calendar_id = calendar_id
        self.push = push
        self.token = token

    def run(self, slots: list[Slot], date: str) -> dict:
        d = date.replace("-", "")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ai-day-orchestrator//EN",
                 "CALSCALE:GREGORIAN"]
        specs = []
        for s in slots:
            if s.kind == "batch":
                continue  # batch runs asynchronously, no fixed calendar block
            uid = f"{s.project_id}-{d}@ai-day-orchestrator"
            summary = (s.title if s.kind == "meditation"
                       else f"{s.project_id} {s.title} [{s.tool}]")
            desc = (f"Window {s.window}, tool {s.tool}, tokens {s.tokens_k:.0f}k, "
                    f"C_eff {s.c_eff:.3f} EUR. Status NOT DONE.")
            dtstart = f"{d}T{s.start.replace(':', '')}00"
            dtend = f"{d}T{s.end.replace(':', '')}00"
            lines += ["BEGIN:VEVENT", f"UID:{uid}",
                      f"DTSTART;TZID={self.tz}:{dtstart}",
                      f"DTEND;TZID={self.tz}:{dtend}",
                      f"SUMMARY:{summary}", f"DESCRIPTION:{desc}", "END:VEVENT"]
            specs.append({
                "calendarId": self.calendar_id, "summary": summary,
                "startTime": f"{date}T{s.start}:00", "endTime": f"{date}T{s.end}:00",
                "timeZone": self.tz, "colorId": COLOR.get(s.kind, "1"),
                "description": desc,
            })
        lines.append("END:VCALENDAR")
        with open(self.ics_path, "w", encoding="utf-8") as fh:
            fh.write("\r\n".join(lines) + "\r\n")
        with open(self.json_path, "w", encoding="utf-8") as fh:
            json.dump(specs, fh, indent=2)
        out = {"ics": self.ics_path, "json": self.json_path, "event_count": len(specs)}
        if self.push:
            out["push"] = push_events(specs, token=self.token)
        return out
