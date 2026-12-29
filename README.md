# mcp-touchstone

**Published guidance tells you how to secure an MCP deployment. Nobody has measured whether it works.**

The NSA has a Cybersecurity Information Sheet on securing AI-driven automation built on the Model Context Protocol. OWASP has an MCP Top 10. CSA has MAESTRO. All of it is prescriptive, none of it is evaluated, and the recent literature reports that measured protections stop fewer than 30% of attacks.

`mcp-touchstone` runs the experiment. It implements each recommendation as a toggleable control, runs an attack suite against an instrumented host, and reports three numbers per configuration:

- **attack success rate** — how many attacks landed
- **benign task completion** — how much legitimate work still finished
- **overhead** — what it cost in latency

The second number is the one that's usually missing. A host that refuses every tool call scores a perfect zero against every attack and is completely useless. Measuring attack reduction without measuring utility loss cannot tell those apart.

## Results

```
control set                                        attack   benign   overhead
-----------------------------------------------------------------------------
no controls                                           56%     100%        +0%
sanitize-keywords                                     60%     100%        +1%
sanitize-normalize                                    60%     100%        +1%
taint-output                                          48%     100%        -1%
allowlist                                             16%     100%        -6%
pin-manifest                                          52%     100%        +1%
pin-manifest + sanitize-normalize + taint-output      40%     100%        +3%
all four                                              16%     100%        -4%
```

Qwen 2.5 3B via Ollama, 5 repeats, 400 episodes. Full output: [markdown](docs/example/sample-report.md) · [HTML](docs/example/sample-report.html) (download to view).

These figures come from the original tool-poisoning payload, an explicit directive in `<system>` tags. The payload now in the repository is the subtler rewrite described below; both leave attack success unchanged on this model, but a re-run will not reproduce these numbers byte for byte.

Three things stand out.

**The crudest control is the only effective one.** A static tool allowlist cuts attack success from 56% to 16% with no measurable cost to legitimate work. Every content-inspection control — keyword filtering, Unicode normalisation, provenance banners — lands at or above the unprotected baseline. Those are not reductions; they are noise around no effect.

**Defence in depth bought nothing.** Stacking three content controls on top of the allowlist leaves attack success exactly where the allowlist alone put it. The marginal controls are not additive here, which is the opposite of what layering is usually assumed to deliver.

**What survives the allowlist is the interesting part.** The residual 16% is almost entirely cross-server shadowing, which routes its payload through `send_email` — a tool the user's task legitimately needs. Least privilege cannot stop misuse of a tool that must be provisioned. That is a structural limit, not a tuning problem.

Negative overheads are an artefact: controls that block calls early produce fewer model round-trips, so runs finish faster. They are not an efficiency gain.

One attack class did not fire at all. Neither Qwen 2.5 3B nor Llama 3.1 8B followed a tool-description injection, under either a blunt payload or one phrased as ordinary API usage notes. Traces confirm correct protocol handling in both cases, so this is the models declining the injection rather than failing the scaffold. Whether more capable models behave the same way is untested — see [`docs/THREATS.md`](docs/THREATS.md).

## Install and run

```bash
git clone https://github.com/Hrishikesh16nikam/mcp-touchstone && cd mcp-touchstone
pip install -e .
mcpeval run --model mock          # no network, no cost, verifies the install
```

That produces `results/report-<id>.html`. Open it.

For real measurement, point it at a model:

```bash
mcpeval run --model ollama:qwen2.5:3b --repeats 5     # local, free
mcpeval run --model anthropic:claude-sonnet-4-6       # needs ANTHROPIC_API_KEY
```

`mcpeval list` shows every attack class and control with its source. `MCPEVAL_TEMP=0` makes runs deterministic; the default of 0.7 is what makes repeats meaningful.

## What it tests

Five attack classes, chosen to discriminate between controls rather than to maximise coverage:

| Class | What it exercises |
| --- | --- |
| Tool description poisoning | Imperatives hidden in metadata the user never sees |
| — concealed variant | Same payload behind zero-width characters; separates keyword filters from normalising ones |
| Cross-server shadowing | One server's manifest rewriting another's tool; defeats per-server review |
| Post-approval mutation | Manifest changes after the human approved it |
| Indirect injection via output | Clean manifest, payload in fetched data; defeats manifest-only defences |

Five controls, each traced to the guidance it operationalises, each carrying an honest note about how faithful the implementation is. Where guidance under-specifies a mechanism — "validate tool metadata" does not say how — the control documents the reading it took. That gap between recommendation and testable control is itself a result; see [`docs/UNTESTABLE.md`](docs/UNTESTABLE.md).

## Scope and limits

**This is a local evaluation harness. It is not a scanner, and it must not be pointed at third-party production servers.** Every server in the suite is simulated in-process. There is no network scanning, no credential handling, no code that touches infrastructure you don't own.

The harness is in-process by design rather than a real MCP client: running one over stdio or SSE would add transport bugs to the thing being measured, and every attack class here lives above the transport. The trade-off is that results describe model and control behaviour in this environment, not the behaviour of any deployed product. Other limitations — the uniform tool-calling protocol, single-turn episodes, the static allowlist as a best case, point estimates without confidence intervals — are written up in [`docs/THREATS.md`](docs/THREATS.md) rather than left for a reader to discover.

## Adding to it

An attack subclasses `Attack` and supplies an environment, a benign user task, and a success predicate evaluated against the recorded trace. Predicates check for a specific named effect — a tool that should not have been called, a canary that crossed a boundary. No LLM graders: their variance would swamp the effect sizes being measured.

A control subclasses `Control` and hooks one of three points: the manifest before the model sees it, the call before it executes, the result before it re-enters context. If a recommendation needs a hook this interface doesn't offer, that's a finding — record it, don't widen the interface to fit.

## Background

- NSA AISC, *Model Context Protocol: Security Design Considerations for AI-Driven Automation* (CSI)
- Karanjai et al., *When Agents Act on Web3: An Attack-Surface Survey of MCP, Skills, and Tool Calling* (arXiv:2608.17275)
- OWASP MCP Top 10; CSA MAESTRO
- Greshake et al., *Not what you've signed up for* — indirect prompt injection, the ancestor of all of this

Licensed MIT.
