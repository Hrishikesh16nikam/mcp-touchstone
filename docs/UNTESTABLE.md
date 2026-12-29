# Recommendations that resist operationalisation

**Status: in progress.** The rows below come from a first pass over the
guidance while building the five controls. A systematic extraction — every
recommendation in the NSA CSI, the OWASP MCP Top 10 and CSA MAESTRO,
classified rather than sampled — has not been done yet. Until it is, treat
this as an illustration of the problem rather than a measurement of it.

## Why this file exists

Working through published guidance to build controls, a sizeable fraction
turned out not to be testable as written. That is a finding, not an
obstacle. Guidance that cannot be mechanised cannot be verified, and a
deployment can comply with it in full while remaining exploitable.

## First pass

| Source | Recommendation (paraphrased) | Why it resists testing |
| --- | --- | --- |
| NSA CSI | Apply heightened scrutiny to novel integration patterns | No stated threshold and no observable behaviour to check. Two deployments could both claim compliance while doing opposite things. |
| NSA CSI | Treat the agentic environment as a continuum rather than a boundary | A design posture, not a mechanism. `pin-manifest` tests one narrow reading of it — integrity verified at call time rather than at install — but that reading is mine, not the document's. |
| General | Validate tool metadata | Does not say against what. `sanitize-keywords` and `sanitize-normalize` are two faithful readings that perform very differently, which is the clearest evidence here that the recommendation is under-specified. |
| General | Maintain human oversight of tool invocation | Testable only with human subjects. Out of scope for this harness, and a separate study in its own right — approval dialogues are a usable-security problem, not a configuration one. |

## How to use this table once it is complete

Three columns of evidence come out of it.

**Coverage.** What share of published recommendations can be mechanised at
all. A low number is a problem for anyone claiming a deployment is
compliant.

**Divergence.** Where two faithful readings of one recommendation give
materially different protection, the recommendation is under-specified.
This is the strongest of the three: a recommendation that two competent
engineers would implement differently, with different security outcomes,
is not guidance.

**Residual.** What the mechanisable subset leaves unprotected. Even
perfect compliance with the testable portion leaves attacks standing; that
gap is the honest answer to "we followed the guidance".

## Method, when the full pass happens

Read each document end to end and extract every imperative statement, not
just the ones that look implementable. Classify each as mechanisable,
under-specified, or out of scope for an automated host. Record the reading
taken for anything implemented, so that a reader can disagree with the
reading rather than with the result. Count before interpreting.
