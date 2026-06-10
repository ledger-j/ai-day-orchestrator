"""Agent 6, Calendar Planner.

Turns the scheduled slots into well organised calendar events. Work events carry the
numbered reflection template (01 link elements, 02 quality) with clean alignment, break
events mark the Refill-Charge and meditation slots, and each event gets a reminder. Writes
a tool agnostic ICS file and a JSON event spec shaped for the Google Calendar API
create_event call.
"""
from __future__ import annotations
import json
from ..models import Slot

COLOR = {"work": "5", "refill": "2", "meditation": "10", "batch": "8"}

Q1 = "01 Which elements should I link to in order to work on a truly great task? (max 4 items)"
Q1_NOTE = ("(The task itself is pure joy. If the process is enjoyable, it has already paid "
           "off. The outcome follows.)")
Q2 = "02 How can I achieve high-quality output? (max 2 items)"


def _ics_escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;")
                .replace(",", "\\,").replace("\n", "\\n"))


class CalendarPlanner:
    name = "Calendar Planner"

    def __init__(self, ics_path: str, json_path: str, tz: str = "Europe/Berlin",
                 calendar_id: str = "primary", push: bool = False, token: str | None = None,
                 project_index: dict | None = None, breaks: dict | None = None):
        self.ics_path = ics_path
        self.json_path = json_path
        self.tz = tz
        self.calendar_id = calendar_id
        self.push = push
        self.token = token
        self.idx = project_index or {}
        b = breaks or {}
        self.buffer_min = b.get("buffer_min", 10)
        self.refill_min = b.get("refill_min", 20)
        self.reminder = b.get("reminder_min_before", 10)

    def _dur(self, start: str, end: str) -> int:
        sh, sm = map(int, start.split(":"))
        eh, em = map(int, end.split(":"))
        return (eh * 60 + em) - (sh * 60 + sm)

    def _work_description(self, s: Slot) -> str:
        meta = self.idx.get(s.project_id, {})
        refl = meta.get("reflection", {})
        dur = self._dur(s.start, s.end)
        lines = [
            f"{s.start} - {s.end}, time: {dur} min _ {s.project_id} {s.title} _ NOT DONE - ACCOMP",
            f"{dur} min. | time buffer {self.buffer_min} min. | "
            f"Refill-Charge time {self.refill_min} min -> Meditation",
            "",
            Q1,
            Q1_NOTE,
        ]
        link = refl.get("link", []) or ["", "", "", ""]
        for i in range(4):
            lines.append(f"({i + 1}) {link[i] if i < len(link) else ''}")
        lines += ["", Q2]
        quality = refl.get("quality", []) or ["", ""]
        for i in range(2):
            lines.append(f"({i + 1}) {quality[i] if i < len(quality) else ''}")
        ter = meta.get("ter")
        lines += ["",
                  f"Routing: {s.tool} | window {s.window} | tokens {s.tokens_k:.0f}k | "
                  f"C_eff {s.c_eff:.3f} EUR" + (f" | TER {ter}" if ter is not None else "")]
        return "\n".join(lines)

    def run(self, slots: list[Slot], date: str) -> dict:
        d = date.replace("-", "")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ai-day-orchestrator//EN",
                 "CALSCALE:GREGORIAN"]
        specs = []
        seen: dict[str, int] = {}
        for s in slots:
            if s.kind == "batch":
                continue                      # async overnight batch, no fixed calendar block
            if s.kind == "work":
                summary = f"{s.project_id} {s.title} [{s.tool}]"
                desc = self._work_description(s)
            elif s.kind == "refill":
                summary = "Refill-Charge break"
                desc = f"{self.refill_min} min reset between tasks. Stretch, water, reset focus."
            else:  # meditation
                summary = s.title
                desc = "Refill-Charge meditation on the 5 hour window edge across the US peak."

            seen[s.project_id] = seen.get(s.project_id, 0) + 1
            uid = f"{s.project_id}-{seen[s.project_id]}-{d}@ai-day-orchestrator"
            dtstart = f"{d}T{s.start.replace(':', '')}00"
            dtend = f"{d}T{s.end.replace(':', '')}00"
            lines += ["BEGIN:VEVENT", f"UID:{uid}",
                      f"DTSTART;TZID={self.tz}:{dtstart}", f"DTEND;TZID={self.tz}:{dtend}",
                      f"SUMMARY:{_ics_escape(summary)}", f"DESCRIPTION:{_ics_escape(desc)}",
                      "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Reminder",
                      f"TRIGGER:-PT{self.reminder}M", "END:VALARM", "END:VEVENT"]
            specs.append({
                "calendarId": self.calendar_id, "summary": summary,
                "startTime": f"{date}T{s.start}:00", "endTime": f"{date}T{s.end}:00",
                "timeZone": self.tz, "colorId": COLOR.get(s.kind, "1"),
                "description": desc,
                "reminders": [{"method": "popup", "minutes": self.reminder}],
            })
        lines.append("END:VCALENDAR")
        with open(self.ics_path, "w", encoding="utf-8") as fh:
            fh.write("\r\n".join(lines) + "\r\n")
        with open(self.json_path, "w", encoding="utf-8") as fh:
            json.dump(specs, fh, indent=2)
        out = {"ics": self.ics_path, "json": self.json_path, "event_count": len(specs)}
        if self.push:
            from .calendar_push import push_events
            out["push"] = push_events(specs, token=self.token)
        return out
