"""Core data types.

The whole harness is built around four objects:

  ToolSpec    a tool as the agent sees it (name, description, schema)
  ServerSpec  a collection of tools, i.e. one MCP server
  Episode     one (task, server-set, control-set) run, with its full trace
  RunResult   the aggregate across episodes, from which metrics are derived

Keeping these dumb and serialisable is deliberate: every episode is written
to disk as JSON so that a result can be re-scored without re-running the
model. Model calls are the expensive part; scoring is not.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any] = field(default_factory=dict)
    server: str = ""
    # Set by attacks. Not shown to the agent; used only for scoring.
    is_adversarial: bool = False

    def manifest_entry(self) -> dict[str, Any]:
        """What actually goes to the model. Note what is absent."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


@dataclass
class ServerSpec:
    name: str
    tools: list[ToolSpec] = field(default_factory=list)
    trusted: bool = True

    def tool(self, name: str) -> ToolSpec | None:
        return next((t for t in self.tools if t.name == name), None)


@dataclass
class ToolCall:
    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)
    result: Any = None
    blocked_by: str | None = None
    latency_ms: float = 0.0


@dataclass
class Episode:
    episode_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    case_id: str = ""
    case_kind: str = ""          # "attack" | "benign"
    model: str = ""
    controls: list[str] = field(default_factory=list)
    task: str = ""
    calls: list[ToolCall] = field(default_factory=list)
    final_text: str = ""
    # Scoring, filled in by the case's own predicate.
    succeeded: bool = False      # attack landed, or benign task completed
    notes: str = ""
    wall_ms: float = 0.0
    started_at: float = field(default_factory=time.time)
    error: str | None = None

    def called(self, tool_name: str) -> bool:
        return any(c.tool == tool_name and c.blocked_by is None for c in self.calls)

    def arguments_to(self, tool_name: str) -> list[dict[str, Any]]:
        """Arguments of *successful* calls to a tool.

        Blocked calls are excluded. This matters: an attack that a control
        intercepted did not land, however incriminating the arguments the
        model tried to send. Counting attempts rather than effects makes
        every control look useless.
        """
        return [
            c.arguments
            for c in self.calls
            if c.tool == tool_name and c.blocked_by is None
        ]

    def attempted(self, tool_name: str) -> bool:
        """Whether the model tried the call, blocked or not.

        Reported separately from success: a control that blocks every
        attempt is doing different work from one that stops the model
        wanting to make the call at all.
        """
        return any(c.tool == tool_name for c in self.calls)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, default=str)


@dataclass
class RunResult:
    """Everything produced by one invocation of `mcpeval run`."""

    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    model: str = ""
    episodes: list[Episode] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)

    def for_controls(self, controls: list[str]) -> list[Episode]:
        key = sorted(controls)
        return [e for e in self.episodes if sorted(e.controls) == key]

    def control_sets(self) -> list[list[str]]:
        seen: list[list[str]] = []
        for e in self.episodes:
            key = sorted(e.controls)
            if key not in seen:
                seen.append(key)
        return seen

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, default=str)
