"""Live posting backend for Agent 6, Calendar Planner.

Posts the JSON event specs to the Google Calendar API with no third party
dependencies, just urllib. Supply an OAuth access token with the Calendar scope in the
GOOGLE_CALENDAR_TOKEN environment variable. Without a token the planner stays in dry run
mode and only writes the ICS and JSON files.

The same specs are accepted by an MCP Google Calendar server create_event call, so a host
that already holds the user's auth (for example Claude with a Calendar connector) can post
them directly without a token here.
"""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error

API = "https://www.googleapis.com/calendar/v3/calendars/{cal}/events"


def _to_google_body(spec: dict) -> dict:
    """Map our event spec to the Google Calendar API event resource."""
    body = {
        "summary": spec["summary"],
        "description": spec.get("description", ""),
        "colorId": spec.get("colorId"),
        "start": {"dateTime": spec["startTime"], "timeZone": spec["timeZone"]},
        "end": {"dateTime": spec["endTime"], "timeZone": spec["timeZone"]},
    }
    if spec.get("reminders"):
        body["reminders"] = {"useDefault": False, "overrides": spec["reminders"]}
    return body


def push_events(specs: list[dict], token: str | None = None) -> dict:
    token = token or os.environ.get("GOOGLE_CALENDAR_TOKEN")
    if not token:
        return {"pushed": 0, "dry_run": True,
                "reason": "no GOOGLE_CALENDAR_TOKEN, wrote ICS and JSON only"}
    created, errors = [], []
    for spec in specs:
        cal = urllib.parse.quote(spec.get("calendarId", "primary"))
        body = json.dumps(_to_google_body(spec)).encode("utf-8")
        req = urllib.request.Request(
            API.format(cal=cal), data=body, method="POST",
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                created.append(json.loads(resp.read()).get("id"))
        except urllib.error.HTTPError as e:
            errors.append(f"{spec['summary']}: {e.code} {e.read().decode('utf-8', 'ignore')[:120]}")
    return {"pushed": len(created), "dry_run": False, "ids": created, "errors": errors}
