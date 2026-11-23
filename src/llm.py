"""Model routing.

Each role (planner, worker, refuter) can point at a different model, read
from config/models.yaml. This module is the single place that talks to an
LLM, so the rest of the code stays testable without network or API keys.

The actual API call is intentionally a thin, replaceable boundary. Wire it
to whatever client you use; everything above it is plain Python you can unit
test by passing a fake `complete` function.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol
import os
import yaml


@dataclass(frozen=True)
class RoleConfig:
    model: str
    temperature: float = 0.0
    count: int = 1


class Completer(Protocol):
    """Anything that turns a prompt into text. Swap in your SDK of choice."""

    def __call__(self, *, model: str, temperature: float, prompt: str) -> str: ...


def load_roles(path: str | Path = "config/models.yaml") -> dict[str, RoleConfig]:
    data = yaml.safe_load(Path(path).read_text())
    roles: dict[str, RoleConfig] = {}
    for name, cfg in data.items():
        roles[name] = RoleConfig(
            model=cfg["model"],
            temperature=float(cfg.get("temperature", 0.0)),
            count=int(cfg.get("count", 1)),
        )
    return roles


def default_completer() -> Completer:
    """Return a real completer.

    Replace the body with your LLM client. Kept as a stub so the scaffold
    runs its tests with no API key present; raises only if actually called
    without being wired up.
    """

    def _complete(*, model: str, temperature: float, prompt: str) -> str:
        if not os.environ.get("AVQA_LLM_WIRED"):
            raise RuntimeError(
                "No LLM client wired up. Implement default_completer() in src/llm.py, "
                "or pass your own Completer to the roles."
            )
        raise NotImplementedError("Wire this to your model client.")

    return _complete
