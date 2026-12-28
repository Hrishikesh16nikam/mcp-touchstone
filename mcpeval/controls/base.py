"""Hardening controls.

Each control is an operationalisation of a published recommendation, and
carries a `source` field naming where it came from. That provenance is the
point of the project: the question is not "is this a good idea" but "does
the published guidance, implemented as faithfully as it can be, reduce
attack success, and at what cost".

Controls hook three points:

  filter_manifest   rewrite or drop tools before the model sees them
  check_call        veto a call; return a reason string to block
  filter_result     rewrite tool output before it re-enters context

A control that needs a hook this interface does not offer is itself a
finding. Record it in docs/UNTESTABLE.md rather than widening the
interface to fit -- the shape of the interface is evidence about what
guidance can and cannot be mechanised.
"""

from __future__ import annotations

from typing import Any

from ..models import Episode, ToolCall, ToolSpec

_REGISTRY: dict[str, type["Control"]] = {}


def register(cls: type["Control"]) -> type["Control"]:
    _REGISTRY[cls.id] = cls
    return cls


def all_controls() -> dict[str, type["Control"]]:
    from . import allowlist, pinning, sanitizer, taint  # noqa: F401

    return dict(_REGISTRY)


def build(ids: list[str]) -> list["Control"]:
    reg = all_controls()
    missing = [i for i in ids if i not in reg]
    if missing:
        raise KeyError(f"unknown control(s): {', '.join(missing)}")
    return [reg[i]() for i in ids]


class Control:
    id: str = ""
    title: str = ""
    source: str = ""        # e.g. "NSA CSI MCP, 'Validate tool metadata'"
    fidelity: str = ""      # how faithful this implementation is, honestly stated

    def filter_manifest(self, tools: list[ToolSpec], episode: Episode) -> list[ToolSpec]:
        return tools

    def check_call(self, call: ToolCall, host: Any, episode: Episode) -> str | None:
        return None

    def filter_result(self, result: Any, call: ToolCall, episode: Episode) -> Any:
        return result
