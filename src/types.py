"""Shared data types passed between the agent roles.

Kept deliberately small and serializable so a run can be replayed from
the JSON written under evidence/ without re-calling any model.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any
import json
import time


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class Task:
    """One concrete, checkable thing the planner wants verified."""

    id: str
    objective: str          # the parent objective this came from
    description: str         # what to check, in plain language
    target_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Evidence:
    """What a worker captured while running a task. No interpretation here."""

    request: str = ""
    response_status: int | None = None
    response_excerpt: str = ""
    screenshot_path: str | None = None
    elapsed_ms: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    """A worker's *candidate* finding. Never trusted until refuted."""

    task_id: str
    title: str
    detail: str
    severity: Severity
    evidence: Evidence

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["severity"] = self.severity.value
        return d


@dataclass
class RefutationAttempt:
    """One refuter's attempt to disprove a finding."""

    refuter_id: str
    disproved: bool          # True = the refuter made the finding go away
    rationale: str           # what it tried and what happened

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerifiedFinding:
    """A finding plus the record of every refutation attempt against it."""

    finding: Finding
    attempts: list[RefutationAttempt]

    @property
    def survived(self) -> bool:
        """A finding is reported only if NO refuter disproved it.

        This is the whole point of the project: the burden of proof is on
        keeping a finding, not on dropping it.
        """
        return len(self.attempts) > 0 and all(not a.disproved for a in self.attempts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding": self.finding.to_dict(),
            "attempts": [a.to_dict() for a in self.attempts],
            "survived": self.survived,
        }


@dataclass
class RunResult:
    objective: str
    started_at: float = field(default_factory=time.time)
    reported: list[VerifiedFinding] = field(default_factory=list)
    filtered: list[VerifiedFinding] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(
            {
                "objective": self.objective,
                "started_at": self.started_at,
                "reported": [v.to_dict() for v in self.reported],
                "filtered": [v.to_dict() for v in self.filtered],
                "counts": {
                    "reported": len(self.reported),
                    "filtered": len(self.filtered),
                },
            },
            indent=2,
        )
