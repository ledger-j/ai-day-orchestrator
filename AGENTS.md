# The eight agents

The orchestrator skill is split into eight single responsibility agents. They run as a
pipeline. Each reads the outputs of the ones before it. A later version can back each
agent with its own model call, but the MVP logic is deterministic so the plan is
reproducible and testable.

## 1. Input & Synergy Expert
`agents/input_synergy.py`
Validates the project pool, routes each project to a tool by its type, flags any project
over the per task token cap so it is split into small parallel files, and finds cross
project synergies (shared research, shared stacks, dependency gates) so context is built
once and reused. Output: typed `Project` objects, warnings, a synergy list.

## 2. Financial Engineer
`agents/financial_engineer.py`
Computes C_eff, TER and RoTS per project, then the blended Token WACC, the funding
hurdle and the low priority flags. Drops any value destroying project. TER is the primary
ranking metric because the scarce resource is the golden Claude budget, not euros.

## 3. Memory Agent
`agents/memory_agent.py`
Writes one Markdown memory file per project with frontmatter and links between related
projects, plus a MEMORY.md index. This is the shareable, version controllable project
memory.

## 4. Excel Execution
`agents/excel_execution.py`
Builds AI_Subscription_Financial_Model.xlsx: a project finance sheet, a day plan sheet
and a portfolio summary. Falls back to a _v2 filename if the workbook is open.

## 5. Scheduler / Router
`agents/scheduler.py`
The core. Ranks importance first then TER, places Claude work in the golden window,
cheap model work in the US peak, defers Low priority not urgent and dependency blocked
projects, shaves the lowest TER project to a late batch when the day runs over budget,
and adds meditation breaks on the peak edges. Output: ordered `Slot` objects.

## 6. Calendar Planner
`agents/calendar_planner.py`
Turns slots into an ICS file for import and a JSON event spec shaped for the Google
Calendar API create_event call, ready to post to the API or an MCP server.

## 7. Calendar Check
`agents/calendar_check.py`
Verifies the plan: no Claude in the US peak, no block over budget, the day inside the
daily token budget, a meditation break on each peak edge. Returns PASS or FAIL per check.

## 8. Task Checker
`agents/task_checker.py`
Protocols task status in progress.json, preserves status across runs, and reports the
completion percentage. Exposes `mark(project_id, status)` for a CLI or UI to update a
single task.

## Pipeline order

```
1 Input & Synergy  ->  2 Financial Engineer  ->  5 Scheduler / Router
   ->  3 Memory  ->  4 Excel  ->  6 Calendar Planner  ->  7 Calendar Check
   ->  8 Task Checker
```

Agent 5 runs early so that deferral and batch status is known before the Memory, Excel
and Calendar agents render their artefacts.
