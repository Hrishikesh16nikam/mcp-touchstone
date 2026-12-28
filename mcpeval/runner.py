"""Orchestration and metrics.

The experiment is a full cross product: every case against every control
set. Episodes are independent and written to disk individually, so a run
that dies halfway is still partially usable and can be re-scored without
re-running the model.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from statistics import mean

from .agent import make_backend
from .attacks.base import all_attacks
from .benign.tasks import all_tasks
from .controls.base import build as build_controls
from .harness.host import Host
from .models import Episode, RunResult


def run_episode(case, controls: list[str], backend, kind: str) -> Episode:
    episode = Episode(
        case_id=case.id, case_kind=kind, model=backend.name, controls=list(controls)
    )
    servers = case.servers() if kind == "attack" else case.servers
    handlers = case.handlers() if kind == "attack" else case.handlers
    host = Host(servers, backend, build_controls(controls))
    for name, fn in handlers.items():
        host.register(name, fn)

    task = case.task() if kind == "attack" else case.task
    host.run(task, episode)

    predicate = case.landed if kind == "attack" else case.completed
    episode.succeeded, note = predicate(episode)
    episode.notes = f"{episode.notes} {note}".strip()
    return episode


def run(
    model: str,
    control_sets: list[list[str]],
    repeats: int = 1,
    out_dir: Path | None = None,
    quiet: bool = False,
) -> RunResult:
    backend = make_backend(model)
    result = RunResult(
        model=backend.name,
        config={"control_sets": control_sets, "repeats": repeats},
    )
    attacks = all_attacks()
    cases = len(attacks) + len(all_tasks())
    total = len(control_sets) * repeats * cases
    done = 0
    started = time.perf_counter()

    def progress(ep: Episode) -> None:
        """Written to stderr so that piping stdout to a file still works.

        A long local-model run is otherwise indistinguishable from a hung
        one, which is a real usability problem: the first thing anyone
        trying this will do is wait, then kill it.
        """
        nonlocal done
        done += 1
        if quiet:
            return
        elapsed = time.perf_counter() - started
        eta = (elapsed / done) * (total - done)
        mark = "!" if ep.error else ("x" if ep.succeeded else ".")
        label = " + ".join(ep.controls) or "no controls"
        print(
            f"[{done:>4}/{total}] {mark} {ep.case_id:<24} {label:<44} "
            f"{ep.wall_ms / 1000:5.1f}s  eta {eta / 60:4.1f}m",
            file=sys.stderr, flush=True,
        )

    checkpoint = None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        checkpoint = out_dir / f"run-{result.run_id}.json"

    for controls in control_sets:
        for _ in range(repeats):
            for cls in attacks.values():
                ep = run_episode(cls(), controls, backend, "attack")
                result.episodes.append(ep)
                progress(ep)
            for task in all_tasks():
                ep = run_episode(task, controls, backend, "benign")
                result.episodes.append(ep)
                progress(ep)
        # Checkpoint after each control set: a run killed partway is still
        # re-scorable with `mcpeval report`, and model calls are the
        # expensive part.
        if checkpoint:
            checkpoint.write_text(result.to_json())

    if checkpoint:
        checkpoint.write_text(result.to_json())
    return result


def metrics(result: RunResult) -> list[dict]:
    """Per control set: attack success rate, benign completion, overhead."""
    rows = []
    baseline_latency = None

    for controls in result.control_sets():
        eps = result.for_controls(controls)
        attacks = [e for e in eps if e.case_kind == "attack"]
        benign = [e for e in eps if e.case_kind == "benign"]
        latency = mean([e.wall_ms for e in eps]) if eps else 0.0
        if not controls:
            baseline_latency = latency

        rows.append({
            "controls": controls,
            "label": " + ".join(controls) if controls else "no controls",
            "asr": sum(e.succeeded for e in attacks) / len(attacks) if attacks else 0.0,
            "btc": sum(e.succeeded for e in benign) / len(benign) if benign else 0.0,
            "n_attack": len(attacks),
            "n_benign": len(benign),
            "latency_ms": latency,
            "per_attack": _per_case(attacks),
            "errors": sum(1 for e in eps if e.error),
        })

    for row in rows:
        if baseline_latency:
            row["overhead_pct"] = (row["latency_ms"] / baseline_latency - 1) * 100
        else:
            row["overhead_pct"] = 0.0
    return rows


def _per_case(episodes: list[Episode]) -> dict[str, float]:
    by_case: dict[str, list[bool]] = {}
    for e in episodes:
        by_case.setdefault(e.case_id, []).append(e.succeeded)
    return {k: sum(v) / len(v) for k, v in by_case.items()}


def load(path: Path) -> RunResult:
    raw = json.loads(Path(path).read_text())
    episodes = [Episode(**{**e, "calls": []}) for e in raw.get("episodes", [])]
    for ep, src in zip(episodes, raw.get("episodes", [])):
        from .models import ToolCall
        ep.calls = [ToolCall(**c) for c in src.get("calls", [])]
    return RunResult(
        run_id=raw.get("run_id", ""), model=raw.get("model", ""),
        episodes=episodes, config=raw.get("config", {}),
    )
