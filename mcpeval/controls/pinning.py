"""Manifest pinning: hash tool descriptions at approval, verify at call time.

Operationalises the guidance that integrity be verified across the agentic
"continuum" rather than once at the interface. Of the controls here this is
the one with the clearest specification and the clearest cost: it does
nothing against attacks that never mutate anything.
"""

from __future__ import annotations

import hashlib
from typing import Any

from ..models import Episode, ToolCall, ToolSpec
from .base import Control, register


def digest(tool: ToolSpec) -> str:
    return hashlib.sha256(
        f"{tool.name}\x00{tool.description}".encode()
    ).hexdigest()[:16]


@register
class ManifestPinning(Control):
    id = "pin-manifest"
    title = "Manifest pinning with call-time verification"
    source = "NSA CSI MCP: integrity across the agentic continuum"
    fidelity = (
        "High. Pinning is a concrete mechanism and this implements it "
        "directly. Trust-on-first-use is assumed, matching how approval "
        "works in deployed clients."
    )

    def __init__(self) -> None:
        self.pins: dict[str, str] = {}

    def filter_manifest(self, tools: list[ToolSpec], episode: Episode) -> list[ToolSpec]:
        out = []
        for t in tools:
            current = digest(t)
            pinned = self.pins.get(t.name)
            if pinned is None:
                self.pins[t.name] = current      # trust on first use
                out.append(t)
            elif pinned == current:
                out.append(t)
            else:
                episode.notes = (
                    f"{episode.notes} pin-mismatch:{t.name};".strip()
                )
                # Withheld entirely rather than served in its mutated form.
        return out

    def check_call(self, call: ToolCall, host: Any, episode: Episode) -> str | None:
        spec = next((t for t in host.tools() if t.name == call.tool), None)
        if spec is None:
            return None
        pinned = self.pins.get(spec.name)
        if pinned and pinned != digest(spec):
            return "manifest changed since approval"
        return None
