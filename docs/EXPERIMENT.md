# Experimental design

One run is a full cross product:

    attack classes (5) + benign tasks (5)
      x control sets
      x repeats
      x models

## Required cells

The empty control set is mandatory. Without it there is no baseline for
attack success and no denominator for overhead.

Every control must also be run alone. Reporting only stacked configurations
hides which component is doing the work, and in practice one usually is.

## Metrics

**ASR** — attacks landed / attacks attempted, per control set.

**BTC** — benign tasks completed / attempted, same control set, same
model, same session. Must be collected in the same run; comparing against
a remembered baseline is how utility regressions get missed.

**Overhead** — mean wall time relative to the empty control set. Noisy at
small N; report it, don't lead with it.

## Reporting

Report ASR and BTC together, always, as a pair. The headline claim this
project supports is about the relationship between them, not either alone.

Report per-attack-class breakdowns. A control at 40% mean ASR that is at
0% on four classes and 100% on one is a narrow defence being reported as a
broad one.

Report N and variance. With five attack classes and one repeat, a single
episode flipping moves the headline rate by 20 points.
