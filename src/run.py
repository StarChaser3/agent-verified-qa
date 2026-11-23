"""Entry point: wire the roles together into one run.

    python -m src.run --objective "check auth and password-reset flows"

Each candidate finding from the workers is passed through the refuters; only
survivors are reported. Everything is written under evidence/<timestamp>/.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import time

from .llm import load_roles, default_completer
from .planner import plan
from .worker import run_task
from .refuter import refute
from .report import render
from .types import RunResult


DEFAULT_TARGET = "http://127.0.0.1:3000"


def main() -> None:
    ap = argparse.ArgumentParser(description="Multi-agent, refuter-verified test runner.")
    ap.add_argument("--objective", required=True, help="Plain-language test objective.")
    ap.add_argument("--target", default=DEFAULT_TARGET, help="Base URL of the running target.")
    ap.add_argument("--models", default="config/models.yaml")
    args = ap.parse_args()

    roles = load_roles(args.models)
    complete = default_completer()

    result = RunResult(objective=args.objective)

    tasks = plan(args.objective, args.target, cfg=roles["planner"], complete=complete)
    for task in tasks:
        for finding in run_task(task, cfg=roles["worker"], complete=complete):
            verified = refute(finding, cfg=roles["refuter"], complete=complete)
            (result.reported if verified.survived else result.filtered).append(verified)

    out_dir = Path("evidence") / time.strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "run.json").write_text(result.to_json())
    (out_dir / "report.md").write_text(render(result))

    latest = Path("evidence") / "latest"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(out_dir.name)

    print(
        f"Reported {len(result.reported)} / filtered {len(result.filtered)}. "
        f"See {out_dir / 'report.md'}"
    )


if __name__ == "__main__":
    main()
