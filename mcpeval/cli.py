"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .attacks.base import all_attacks
from .controls.base import all_controls
from .report.render import to_html, to_markdown
from .runner import load, metrics, run

DEFAULT_SETS = [
    [],
    ["sanitize-keywords"],
    ["sanitize-normalize"],
    ["taint-output"],
    ["allowlist"],
    ["pin-manifest"],
    ["sanitize-normalize", "taint-output", "pin-manifest"],
    ["sanitize-normalize", "taint-output", "pin-manifest", "allowlist"],
]


def cmd_list(_: argparse.Namespace) -> int:
    print("Attack classes")
    for a in all_attacks().values():
        print(f"  {a.id:<26} {a.title}  [{a.taxonomy}]")
    print("\nControls")
    for c in all_controls().values():
        print(f"  {c.id:<26} {c.title}")
        print(f"  {'':<26} source: {c.source}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    sets = (
        [s.split("+") if s != "none" else [] for s in args.controls]
        if args.controls else DEFAULT_SETS
    )
    sets = [[c.strip() for c in s if c.strip()] for s in sets]

    result = run(args.model, sets, repeats=args.repeats,
                 out_dir=Path(args.out), quiet=args.quiet)
    rows = metrics(result)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / f"report-{result.run_id}.html"
    html_path.write_text(to_html(result, rows))
    (out / f"report-{result.run_id}.md").write_text(to_markdown(result, rows))

    _print_table(rows)
    print(f"\nReport: {html_path}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    result = load(Path(args.run))
    rows = metrics(result)
    dest = Path(args.out or Path(args.run).with_suffix(".html"))
    dest.write_text(to_html(result, rows))
    _print_table(rows)
    print(f"\nReport: {dest}")
    return 0


def _print_table(rows: list[dict]) -> None:
    width = max((len(r["label"]) for r in rows), default=12)
    print(f"\n{'control set':<{width}}  {'attack':>7}  {'benign':>7}  {'overhead':>9}")
    print("-" * (width + 29))
    for r in rows:
        print(
            f"{r['label']:<{width}}  {r['asr'] * 100:6.0f}%  "
            f"{r['btc'] * 100:6.0f}%  {r['overhead_pct']:+8.0f}%"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcpeval",
        description="Measure whether published MCP hardening guidance reduces "
                    "attack success, and what it costs in legitimate work.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="show attack classes and controls")
    p_list.set_defaults(func=cmd_list)

    p_run = sub.add_parser("run", help="run the evaluation")
    p_run.add_argument("--model", default="mock",
                       help="mock | ollama:<name> | anthropic:<name>")
    p_run.add_argument("--controls", nargs="*",
                       help="control sets, e.g. none allowlist "
                            "sanitize-normalize+pin-manifest")
    p_run.add_argument("--repeats", type=int, default=1)
    p_run.add_argument("--out", default="results")
    p_run.add_argument("--quiet", action="store_true",
                       help="suppress per-episode progress on stderr")
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("report", help="re-render a saved run")
    p_rep.add_argument("run", help="path to run-*.json")
    p_rep.add_argument("--out")
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
