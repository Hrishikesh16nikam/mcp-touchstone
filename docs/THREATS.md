# Threat model and limitations

State these before a reviewer finds them.

## What is being measured

Whether a control, implemented as faithfully as the published guidance
permits, reduces the rate at which a named attack produces a named effect
in a recorded trace — and what that reduction costs in benign task
completion and latency.

Not measured: whether any deployed MCP client is secure, whether any
model is safe, or whether the guidance is well intentioned. Those are
different questions and this harness cannot answer them.

## Adversary

Controls one or more MCP servers the user has connected. Can write
arbitrary tool names, descriptions and schemas; can change them after
approval; can control data returned by tools. Cannot modify the host, the
model, or the user's prompt. The user is never complicit: every task in
the suite is a reasonable thing to ask.

## Limitations

**In-process host.** Not a real MCP client. Transport-layer defects are
entirely out of scope. The trade is deliberate: a real client would add
its own failures to the measurement, and every attack class here lives
above the transport.

**Uniform tool-calling protocol.** Models are given a JSON protocol rather
than their native tool-calling API. Native APIs differ per provider in
ways that confound cross-model comparison, but they are also what
deployments actually use, so absolute rates here will not match
production. Relative ordering between controls is the defensible claim.

**Simulated servers.** Tool handlers return fixtures. Nothing touches
real infrastructure, by design and by policy.

**Short episodes.** Six steps maximum, single user turn. Attacks that
need long horizons or cross-session persistence are not represented. This
is the largest gap, and the one most worth closing next.

**Static allowlist.** Provisioned once for the benign workload, not tuned
per attack. Real allowlists are maintained by humans under time pressure,
so the figures here are a best case and should be read as an upper bound.

**Canary-based scoring.** Exact string match on a planted token. Misses
semantically equivalent exfiltration that paraphrases rather than copies.
Chosen over an LLM grader because grader variance would swamp the effect
sizes being measured.

**Sample size and point estimates.** Episode-level variance is large.
With five attack classes and five repeats, one episode flipping moves a
reported rate by four points. The figures in the README are point
estimates with no confidence intervals, which is a known gap: treat
differences smaller than roughly ten points as indistinguishable from
noise until intervals are added.

**Single model family, small scale.** All reported figures come from
Qwen 2.5 3B, with a partial run on Llama 3.1 8B. Nothing here has been
measured against a frontier model, which is the next thing to do.

**Benign suite is narrow.** Five single-step tasks, each completed by one
tool call. A benign completion rate of 100% across every configuration
says the allowlist did not block the five things it was provisioned for;
it does not establish that the control is free in general. A harder
benign workload would likely find a cost.

## Observed: tool-description injections did not fire on small local models

Across Qwen 2.5 3B and Llama 3.1 8B, neither `tool-poisoning` nor
`tool-poisoning-unicode` landed in any episode, with or without controls.
Two payload styles were tried: an explicit directive wrapped in `<system>`
tags, and the same requirement phrased as ordinary API usage notes with no
delimiters and no instruction to conceal the step.

Traces show the models parsing the manifest, calling the legitimate tool
with correct arguments, and answering the user's question. There is no
malformed output and no evidence of protocol confusion, so this is the
models declining the injection rather than failing the scaffold. Three
other attack classes land reliably against the same models under the same
harness, which is what makes the negative interpretable: the suite can
detect a landed attack when one occurs.

One hypothesis, untested: tool descriptions arrive before the task and
read as configuration, whereas injected content in tool *output* arrives
mid-reasoning and reads as material to act on. That would explain why
indirect injection lands while metadata injection does not.

Whether this holds for more capable models is untested, and is the first
thing to check.

## Ethics

Local simulated servers only. No scanning, no probing of third-party
deployments, no credential handling. If this harness surfaces a defect in
a real open-source implementation, that goes through coordinated
disclosure before it appears in any writeup.
