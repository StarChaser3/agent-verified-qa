"""Tests for the refutation decision logic.

These run with no network and no API key — they exercise the pure logic that
decides whether a finding is reported. That is the part the whole project
hinges on, so it is the part that must be tested.
"""
from __future__ import annotations

from src.types import (
    Finding,
    Evidence,
    Severity,
    RefutationAttempt,
    VerifiedFinding,
)
from src.refuter import _parse_verdict, refute
from src.llm import RoleConfig


def _finding() -> Finding:
    return Finding(
        task_id="t1",
        title="Password reset leaks whether an email exists",
        detail="Different responses for known vs unknown emails.",
        severity=Severity.MEDIUM,
        evidence=Evidence(response_status=200, response_excerpt="user not found"),
    )


# --- verdict parsing -------------------------------------------------------

def test_parse_clear_yes():
    assert _parse_verdict("DISPROVED: yes\nIt was a cached 200.") is True


def test_parse_clear_no():
    assert _parse_verdict("DISPROVED: no\nReproduced three times.") is False


def test_ambiguous_answer_defaults_to_not_disproved():
    # A finding must never be dropped on an unparseable answer.
    assert _parse_verdict("Hmm, maybe? Not sure.") is False


def test_parse_is_case_insensitive():
    assert _parse_verdict("disproved: YES") is True


# --- survival rule ---------------------------------------------------------

def test_survives_only_when_no_refuter_disproves():
    f = _finding()
    both_fail = VerifiedFinding(
        finding=f,
        attempts=[
            RefutationAttempt("refuter-1", disproved=False, rationale="reproduced"),
            RefutationAttempt("refuter-2", disproved=False, rationale="reproduced"),
        ],
    )
    assert both_fail.survived is True


def test_single_disproval_filters_the_finding():
    f = _finding()
    one_disproves = VerifiedFinding(
        finding=f,
        attempts=[
            RefutationAttempt("refuter-1", disproved=False, rationale="reproduced"),
            RefutationAttempt("refuter-2", disproved=True, rationale="flaky timeout"),
        ],
    )
    assert one_disproves.survived is False


def test_no_attempts_does_not_count_as_survival():
    # Zero refuters means the finding was never verified — don't report it.
    assert VerifiedFinding(finding=_finding(), attempts=[]).survived is False


# --- refute() wiring with a fake completer ---------------------------------

def test_refute_runs_count_independent_refuters():
    calls: list[str] = []

    def fake_complete(*, model: str, temperature: float, prompt: str) -> str:
        calls.append(model)
        return "DISPROVED: no\nReproduced on a clean run."

    cfg = RoleConfig(model="fake", temperature=0.0, count=2)
    verified = refute(_finding(), cfg=cfg, complete=fake_complete)

    assert len(verified.attempts) == 2
    assert len(calls) == 2
    assert verified.survived is True
