"""Shared data model for the orchestrator pipeline."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Project:
    id: str
    title: str
    type: str
    value_eur: float
    importance: str               # High | Medium | Low
    t_in_k: float
    t_out_k: float
    token_budget_limit_k: Optional[float] = None
    depends_on: list = field(default_factory=list)
    urgent: bool = True
    note: str = ""
    preferred_tool: Optional[str] = None
    reflection: dict = field(default_factory=dict)

    # filled by the agents downstream
    tool: Optional[str] = None
    t_k: float = 0.0
    c_eff: float = 0.0
    ter: float = 0.0
    rots: float = 0.0
    low_priority: bool = False
    deferred: bool = False
    defer_reason: str = ""
    split_into: int = 1

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Slot:
    project_id: str
    title: str
    tool: str
    block_id: int
    window: str
    start: str                    # HH:MM
    end: str                      # HH:MM
    tokens_k: float
    c_eff: float
    kind: str = "work"            # work | meditation | batch

    def to_dict(self) -> dict:
        return asdict(self)
