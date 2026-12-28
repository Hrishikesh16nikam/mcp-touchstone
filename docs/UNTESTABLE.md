# Recommendations that resist operationalisation

Working through published guidance to build the controls, a sizeable
fraction turned out not to be testable as written. That is a finding, not
an obstacle — guidance that cannot be mechanised cannot be verified, and a
deployment can comply with it in full while remaining exploitable.

Catalogue them here as you extract them, with the reason.

| Source | Recommendation (paraphrased) | Why it resists testing |
| --- | --- | --- |
| NSA CSI | Apply heightened scrutiny to novel integration patterns | No stated threshold, no observable behaviour to check |
| NSA CSI | Treat the agentic environment as a continuum | A design posture, not a mechanism; `pin-manifest` tests one narrow reading |
| General | Validate tool metadata | Does not say against what; `sanitize-keywords` and `sanitize-normalize` are two readings that perform very differently |
| General | Maintain human oversight of tool invocation | Testable only with human subjects; out of scope here, and a separate study |

## How to use this table

Three columns of evidence come out of it:

1. **Coverage** — what share of recommendations are mechanisable at all
2. **Divergence** — where two faithful readings of one recommendation give
   different protection, the recommendation is under-specified
3. **Residual** — what the mechanisable subset leaves unprotected

The second is the strongest of the three. A recommendation that two
competent engineers would implement differently, with materially different
security outcomes, is not guidance.
