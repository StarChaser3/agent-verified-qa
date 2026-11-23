"""Refuter role.

A refuter's job is adversarial: given a candidate finding, try to make it go
away. It re-runs the check, varies inputs, and compares against a known-good
path. It reports `disproved=True` only when it can show the finding was a
false alarm.

The decision logic for combining several refuters' verdicts lives here and is
pure (no I/O), so it is unit-tested in tests/test_refuter.py. That is what
keeps CI honest: the part that decides whether a finding is reported is tested
independently of any model.
"""
from __future__ import annotations

from .types import Finding, RefutationAttempt, VerifiedFinding
from .llm import Completer, RoleConfig


REFUTER_PROMPT = """\
You are a skeptical QA reviewer. Someone reported this finding:

  Title: {title}
  Detail: {detail}
  Evidence: {evidence}

Your ONLY job is to try to DISPROVE it. Consider:
- Could this be a flaky timeout, a transient error, or environmental noise?
- Does the same result happen on a known-good input (i.e. it is expected behavior)?
- Is the evidence actually consistent with the claimed problem?

Respond with a verdict line `DISPROVED: yes` or `DISPROVED: no`, then one
paragraph explaining exactly what you checked and why.
"""


def _parse_verdict(text: str) -> bool:
    """True if the refuter disproved the finding. Defaults to NOT disproved.

    A malformed or ambiguous refuter answer must not silently drop a finding,
    so anything that is not a clear 'yes' is treated as 'could not disprove'.
    """
    for line in text.splitlines():
        line = line.strip().lower()
        if line.startswith("disproved:"):
            return line.split(":", 1)[1].strip().startswith("yes")
    return False


def refute(
    finding: Finding,
    *,
    cfg: RoleConfig,
    complete: Completer,
) -> VerifiedFinding:
    """Run `cfg.count` independent refuters against one finding."""
    attempts: list[RefutationAttempt] = []
    prompt = REFUTER_PROMPT.format(
        title=finding.title,
        detail=finding.detail,
        evidence=finding.evidence.to_dict(),
    )
    for i in range(cfg.count):
        answer = complete(
            model=cfg.model, temperature=cfg.temperature, prompt=prompt
        )
        attempts.append(
            RefutationAttempt(
                refuter_id=f"refuter-{i + 1}",
                disproved=_parse_verdict(answer),
                rationale=answer.strip(),
            )
        )
    return VerifiedFinding(finding=finding, attempts=attempts)
