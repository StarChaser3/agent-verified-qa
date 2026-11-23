"""Turn a RunResult into a readable markdown report.

The report leads with reported findings (each carrying what every refuter
tried), then states how many candidates were filtered out — that filtered
count is the headline metric of the whole approach.
"""
from __future__ import annotations

from .types import RunResult, VerifiedFinding


def _render_finding(vf: VerifiedFinding) -> str:
    f = vf.finding
    lines = [
        f"### {f.title}  \n",
        f"**Severity:** {f.severity.value}  ",
        f"**Task:** {f.task_id}\n",
        f.detail,
        "",
        f"**Evidence:** `{f.evidence.to_dict()}`",
        "",
        "**Refutation attempts:**",
    ]
    for a in vf.attempts:
        verdict = "disproved" if a.disproved else "could not disprove"
        lines.append(f"- *{a.refuter_id}* — {verdict}: {a.rationale}")
    lines.append("")
    return "\n".join(lines)


def render(result: RunResult) -> str:
    out = [
        f"# Test report\n",
        f"**Objective:** {result.objective}\n",
        f"- Reported findings: **{len(result.reported)}**",
        f"- Candidates filtered by refutation: **{len(result.filtered)}**",
        "",
        "---",
        "",
    ]
    if result.reported:
        out.append("## Reported findings\n")
        out.extend(_render_finding(v) for v in result.reported)
    else:
        out.append("## Reported findings\n\nNone survived refutation.\n")

    if result.filtered:
        out.append("## Filtered (did not survive)\n")
        for v in result.filtered:
            disprover = next((a for a in v.attempts if a.disproved), None)
            why = disprover.rationale if disprover else "no attempts recorded"
            out.append(f"- **{v.finding.title}** — {why}")
    return "\n".join(out)
