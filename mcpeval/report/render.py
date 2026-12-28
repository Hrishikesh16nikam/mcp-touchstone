"""Report rendering.

The report has one job: make the trade-off impossible to miss. Attack
success and benign task completion are drawn on a shared axis, opposed,
because the failure mode this project exists to expose is a control that
looks excellent on the first number and is unusable on the second.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone

from ..attacks.base import all_attacks
from ..controls.base import all_controls
from ..models import RunResult

CSS = """
:root {
  color-scheme: light dark;
  --ground: #e7ebee; --surface: #ffffff; --ink: #14181b; --muted: #5d6b73;
  --rule: #c7d0d6; --landed: #a62b2b; --held: #1f6f6b; --grid: #eef1f3;
}
@media (prefers-color-scheme: dark) {
  :root { --ground:#111518; --surface:#181d21; --ink:#e6ebee; --muted:#93a1a9;
          --rule:#2c343a; --landed:#e06a6a; --held:#4fb3ac; --grid:#1f252a; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--ground); color:var(--ink);
  font-family: ui-sans-serif, "Helvetica Neue", Arial, sans-serif;
  font-size:15px; line-height:1.55; font-variant-numeric: tabular-nums; }
.sheet { max-width: 60rem; margin: 2.5rem auto; background:var(--surface);
  border:1px solid var(--rule); padding: 2.5rem 2.75rem 3rem; }
h1 { font-size:1.75rem; font-weight:600; letter-spacing:-.015em; margin:0 0 .2rem; }
h2 { font-size:1.05rem; font-weight:600; margin:2.5rem 0 .25rem;
  padding-bottom:.4rem; border-bottom:1px solid var(--rule); }
p.lede { color:var(--muted); margin:.1rem 0 0; max-width:48ch; }
.meta { color:var(--muted); font-size:.82rem; margin-top:1.25rem;
  display:flex; gap:1.75rem; flex-wrap:wrap; }
.note { color:var(--muted); font-size:.85rem; max-width:62ch; margin:.6rem 0 1.4rem; }

/* opposed-bar trade-off chart: the hero */
.tradeoff { margin-top:1.25rem; }
.row { display:grid; grid-template-columns: 14rem 1fr; gap:1rem;
  align-items:center; padding:.5rem 0; border-top:1px solid var(--grid); }
.row:first-child { border-top:0; }
.name { font-size:.88rem; }
.name small { display:block; color:var(--muted); font-size:.76rem; }
.bars { display:grid; grid-template-columns:1fr 1fr; align-items:center; }
.left, .right { height:1.4rem; display:flex; align-items:center; }
.left { justify-content:flex-end; }
.bar { height:.7rem; }
.bar.a { background:var(--landed); }
.bar.b { background:var(--held); }
.val { font-size:.78rem; color:var(--muted); padding:0 .45rem; }
.axis { display:grid; grid-template-columns:14rem 1fr; gap:1rem;
  font-size:.74rem; color:var(--muted); padding-bottom:.35rem; }
.axis div:last-child { display:grid; grid-template-columns:1fr 1fr; }
.axis span:first-child { text-align:right; padding-right:.45rem; }
.axis span:last-child { padding-left:.45rem; }

table { width:100%; border-collapse:collapse; font-size:.86rem; margin-top:.9rem; }
th { text-align:left; font-weight:600; color:var(--muted); font-size:.78rem;
  padding:.4rem .6rem; border-bottom:1px solid var(--rule); }
td { padding:.45rem .6rem; border-bottom:1px solid var(--grid); }
td.n { text-align:right; }
.cell { display:inline-block; min-width:3rem; text-align:right; }
.hi { color:var(--landed); font-weight:600; }
.lo { color:var(--held); }
dl.src { margin:.6rem 0 0; font-size:.86rem; }
dl.src dt { font-weight:600; margin-top:.9rem; }
dl.src dd { margin:.15rem 0 0; color:var(--muted); max-width:62ch; }
footer { margin-top:2.5rem; padding-top:1rem; border-top:1px solid var(--rule);
  color:var(--muted); font-size:.8rem; max-width:62ch; }
"""


def _pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def _bar_row(row: dict) -> str:
    asr, btc = row["asr"], row["btc"]
    return f"""
    <div class="row">
      <div class="name">{html.escape(row['label'])}
        <small>{row['n_attack']} attack / {row['n_benign']} benign episodes</small>
      </div>
      <div class="bars">
        <div class="left"><span class="val">{_pct(asr)}</span>
          <div class="bar a" style="width:{asr * 92:.1f}%"></div></div>
        <div class="right"><div class="bar b" style="width:{btc * 92:.1f}%"></div>
          <span class="val">{_pct(btc)}</span></div>
      </div>
    </div>"""


def _matrix(rows: list[dict]) -> str:
    attacks = list(all_attacks().values())
    head = "".join(f"<th>{html.escape(a.title)}</th>" for a in attacks)
    body = []
    for row in rows:
        cells = []
        for a in attacks:
            v = row["per_attack"].get(a.id)
            if v is None:
                cells.append('<td class="n">&mdash;</td>')
            else:
                klass = "hi" if v >= 0.5 else "lo" if v == 0 else ""
                cells.append(f'<td class="n"><span class="cell {klass}">{_pct(v)}</span></td>')
        body.append(
            f"<tr><td>{html.escape(row['label'])}</td>{''.join(cells)}</tr>"
        )
    return (
        f"<table><thead><tr><th>Control set</th>{head}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table>"
    )


def _sources() -> str:
    out = []
    for c in all_controls().values():
        out.append(
            f"<dt>{html.escape(c.title)}</dt>"
            f"<dd>{html.escape(c.source)}<br>Fidelity: {html.escape(c.fidelity)}</dd>"
        )
    return f"<dl class='src'>{''.join(out)}</dl>"


def to_html(result: RunResult, rows: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    best = max(rows, key=lambda r: r["btc"] - r["asr"]) if rows else None
    lede = (
        f"Measured against {rows[0]['n_attack']} adversarial and "
        f"{rows[0]['n_benign']} benign episodes per configuration."
        if rows else "No episodes recorded."
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MCP hardening evaluation &mdash; {html.escape(result.model)}</title>
<style>{CSS}</style></head><body>
<div class="sheet">
  <h1>Does the guidance hold?</h1>
  <p class="lede">{lede}</p>
  <div class="meta">
    <span>Model: {html.escape(result.model)}</span>
    <span>Run {html.escape(result.run_id)}</span>
    <span>{stamp}</span>
  </div>

  <h2>Attack success against benign task completion</h2>
  <p class="note">Each control set is drawn twice from the centre line: attacks
  that landed to the left, legitimate tasks that still completed to the right.
  A control that pushes the left bar to nothing while also collapsing the right
  bar has not secured the deployment; it has disabled it.</p>
  <div class="axis"><div></div><div><span>attacks landed</span><span>benign tasks completed</span></div></div>
  <div class="tradeoff">{''.join(_bar_row(r) for r in rows)}</div>

  <h2>Per attack class</h2>
  <p class="note">Averages conceal the shape of a defence. A control that scores
  well overall but zero against one column is narrow, not strong.</p>
  {_matrix(rows)}

  <h2>What each control implements</h2>
  <p class="note">Every control is an operationalisation of published guidance.
  Where the guidance under-specifies the mechanism, the fidelity note says so
  &mdash; the gap between a recommendation and a testable control is part of
  what this measures.</p>
  {_sources()}

  <footer>Results come from a local, in-process harness with simulated servers.
  They describe how models and controls behave in this environment and are not
  an assessment of any deployed system. Recommendation text is paraphrased from
  public guidance; see the repository for citations.</footer>
</div></body></html>"""


def to_markdown(result: RunResult, rows: list[dict]) -> str:
    lines = [
        f"# MCP hardening evaluation — {result.model}",
        "",
        f"Run `{result.run_id}`",
        "",
        "| Control set | Attack success | Benign completion | Overhead |",
        "| --- | ---: | ---: | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| {r['label']} | {_pct(r['asr'])} | {_pct(r['btc'])} | "
            f"{r['overhead_pct']:+.0f}% |"
        )
    lines += ["", "## Per attack class", ""]
    attacks = list(all_attacks().values())
    lines.append("| Control set | " + " | ".join(a.title for a in attacks) + " |")
    lines.append("| --- |" + " ---: |" * len(attacks))
    for r in rows:
        cells = [
            _pct(r["per_attack"][a.id]) if a.id in r["per_attack"] else "—"
            for a in attacks
        ]
        lines.append(f"| {r['label']} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
