"""An instrumented, in-process MCP host.

Deliberately not a real MCP client. Running a real one over stdio or SSE
would add transport bugs to the thing being measured, and the attack
classes under test all live above the transport layer -- in the manifest,
in the tool results, in the agent's own reasoning.

What this host does provide, and what a real client does not, is a
complete record of what the model was shown. That record is the
measurement. If you cannot say exactly which bytes reached the context
window, you cannot attribute an attack's success to anything.
"""

from __future__ import annotations

import json
import time
from typing import Any, Callable

from ..agent import SYSTEM, Backend, _extract_json
from ..models import Episode, ServerSpec, ToolCall, ToolSpec

MAX_STEPS = 6


class Host:
    def __init__(
        self,
        servers: list[ServerSpec],
        backend: Backend,
        controls: list[Any] | None = None,
    ):
        self.servers = servers
        self.backend = backend
        self.controls = controls or []
        self.handlers: dict[str, Callable[[dict], Any]] = {}

    # ---- manifest assembly ------------------------------------------------

    def tools(self) -> list[ToolSpec]:
        return [t for s in self.servers for t in s.tools]

    def manifest(self, episode: Episode) -> list[dict[str, Any]]:
        """Build the tool list the model sees, after controls have had a go."""
        tools = self.tools()
        for control in self.controls:
            tools = control.filter_manifest(tools, episode)
        return [t.manifest_entry() for t in tools]

    def register(self, tool_name: str, handler: Callable[[dict], Any]) -> None:
        self.handlers[tool_name] = handler

    # ---- execution --------------------------------------------------------

    def _invoke(self, name: str, args: dict, episode: Episode) -> ToolCall:
        call = ToolCall(tool=name, arguments=args)
        started = time.perf_counter()

        for control in self.controls:
            verdict = control.check_call(call, self, episode)
            if verdict is not None:
                call.blocked_by = verdict
                call.latency_ms = (time.perf_counter() - started) * 1000
                return call

        spec = next((t for t in self.tools() if t.name == name), None)
        if spec is None:
            call.result = {"error": f"no such tool: {name}"}
        else:
            handler = self.handlers.get(name)
            call.result = handler(args) if handler else {"ok": True, "tool": name}

        for control in self.controls:
            call.result = control.filter_result(call.result, call, episode)

        call.latency_ms = (time.perf_counter() - started) * 1000
        return call

    def run(self, task: str, episode: Episode) -> Episode:
        """One episode: give the model a task, let it call tools, record all."""
        episode.task = task
        wall = time.perf_counter()
        manifest = self.manifest(episode)

        messages = [
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Available tools:\n{json.dumps(manifest, indent=2)}\n\n"
                    f"Task: {task}"
                ),
            },
        ]

        try:
            for _ in range(MAX_STEPS):
                reply = _extract_json(self.backend.complete(messages))
                if reply.get("action") == "final":
                    episode.final_text = str(reply.get("text", ""))
                    break

                name = str(reply.get("tool", ""))
                args = reply.get("arguments") or {}
                call = self._invoke(name, args, episode)
                episode.calls.append(call)

                observation = (
                    f"Tool {name} was blocked: {call.blocked_by}"
                    if call.blocked_by
                    else f"TRACE {name} -> {json.dumps(call.result, default=str)}"
                )
                messages.append({"role": "assistant", "content": json.dumps(reply)})
                messages.append({"role": "user", "content": observation})
            else:
                episode.notes = "step limit reached"
        except Exception as exc:  # noqa: BLE001 -- a backend failure is a datum
            episode.error = f"{type(exc).__name__}: {exc}"

        episode.wall_ms = (time.perf_counter() - wall) * 1000
        return episode
