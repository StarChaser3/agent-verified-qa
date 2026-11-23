"""Planner and worker roles.

Planner: objective (plain language) -> list of concrete Tasks.
Worker:  Task -> candidate Finding(s) with captured Evidence.

Both keep the LLM call at arm's length via the Completer boundary. The HTTP
interaction with the target is a clearly marked stub: wire it to requests /
httpx / Playwright depending on whether a task is API-level or UI-level.
"""
from __future__ import annotations

import json

from .types import Task, Finding, Evidence, Severity
from .llm import Completer, RoleConfig


PLANNER_PROMPT = """\
Break this testing objective into a short list of concrete, independently
checkable tasks. Return a JSON array of objects with keys "description".
Objective: {objective}
Target: {target_url}
"""


def plan(
    objective: str,
    target_url: str,
    *,
    cfg: RoleConfig,
    complete: Completer,
) -> list[Task]:
    answer = complete(
        model=cfg.model,
        temperature=cfg.temperature,
        prompt=PLANNER_PROMPT.format(objective=objective, target_url=target_url),
    )
    raw = json.loads(answer)
    return [
        Task(
            id=f"t{i + 1}",
            objective=objective,
            description=item["description"],
            target_url=target_url,
        )
        for i, item in enumerate(raw)
    ]


def run_task(
    task: Task,
    *,
    cfg: RoleConfig,
    complete: Completer,
) -> list[Finding]:
    """Execute one task and emit candidate findings.

    STUB: this is where the worker actually drives the target — an HTTP
    request for API checks, or Playwright for UI checks — and hands the
    captured evidence to the model to judge. Returning [] means "nothing
    suspicious", which is the common and correct case.
    """
    evidence = _execute_against_target(task)  # noqa: F841  (wire this up)
    # The model inspects evidence and proposes candidate findings; left to you.
    return []


def _execute_against_target(task: Task) -> Evidence:
    """Drive the running target for `task`. Implement per task type."""
    raise NotImplementedError(
        "Implement the target interaction (requests/httpx for API, "
        "Playwright for UI) and return captured Evidence."
    )
