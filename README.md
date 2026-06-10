# AI Day Orchestrator

Turn a pool of projects into a timed, tool routed, token budgeted day plan. The heavy
Claude work is pushed into the golden window 06:00 to 15:00 CEST when US usage is low,
research and standardised coding go to cheaper specialist models, every project carries
a token budget, and anything that does not clear the priority hurdle is flagged and
deferred instead of draining the shared budget.

This is an MVP. It runs end to end from one config file and writes four artefacts:

- per project memory MD files
- an Excel finance model, `AI_Subscription_Financial_Model.xlsx`
- an ICS calendar file you can import, plus a JSON event spec for the Google Calendar API
- a progress tracker, `progress.json`

British English, no em or en dashes.

## The 8 agents

The single orchestrator skill is split into eight agents, each with one job. They run as
a pipeline, each one reads the previous outputs.

| # | Agent | Job |
| --- | --- | --- |
| 1 | Input & Synergy Expert | validate the project pool, route by type, find cross project synergies and splits |
| 2 | Financial Engineer | compute C_eff, TER, RoTS, Token WACC, the hurdle and the low priority flags |
| 3 | Memory Agent | write one MD file per project with frontmatter, the shareable project memory |
| 4 | Excel Execution | build the multi sheet finance workbook |
| 5 | Scheduler / Router | place tasks in 5 hour blocks, Claude in the golden window, peak shave over budget |
| 6 | Calendar Planner | turn scheduled slots into ICS events plus a Google Calendar API spec |
| 7 | Calendar Check | verify no Claude in the US peak, no block over budget, day inside 800k |
| 8 | Task Checker | protocol task status, track completion percentage across runs |

## Quick start

```bash
pip install -r requirements.txt
python -m ai_day_orchestrator.cli --config config/projects.example.json --date 2026-06-11
```

Outputs land in `build/`.

## Live calendar push

Agent 6 can post straight to Google Calendar. Set an OAuth access token with the Calendar
scope and pass `--push`:

```bash
export GOOGLE_CALENDAR_TOKEN=ya29...
python -m ai_day_orchestrator.cli --config config/projects.example.json \
  --date 2026-06-11 --calendar-id you@gmail.com --push
```

Without a token the planner stays in dry run and writes only the ICS and JSON. A host that
already holds the user's auth, for example Claude with a Calendar connector, can post the
same `calendar_events.json` specs directly.

## Roadmap

- let the Financial Engineer pull `prices.md` from a remote source of truth
- add a web UI over the JSON plan
- per agent LLM backends so each agent can be a real model call, not just deterministic logic
- richer dependency graph scheduling across multiple days
