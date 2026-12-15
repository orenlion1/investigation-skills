# Profiling decision and delivery coverage

## When profiling applies

Make and record a profiling decision for every root-cause investigation handled by this
workflow. Unexplained sustained/high CPU, CPU-related alert flapping, suspected spinning or
deadlock, and a replay/processing CPU hypothesis require the direct branch to discover
Pyroscope coverage and attempt relevant incident-window profile reads. Do this when the
symptom is established, without waiting for a user to suggest profiling or an Assistant lead.
Memory, latency and contention investigations assess relevant allocation, wall or lock
profiles where supported. Do not invent an unsupported profile type.

Keep exact-query, inventory, setup-only, history-only and explicitly narrower requests within
their existing scope. A profiling decision never authorizes extra resources, a new context,
instrumentation changes or another Assistant prompt. Record an
explicit user exclusion as a scope limitation. The existing pair owns all internal profiling
discovery and follow-ups; use the normal gcx setup, refresh and query mechanics.
For diagnosis, the parent assigns comparison intervals without asking under Investigation Delivery's
[historical evidence rule](../../investigation-delivery/references/delivery-contract.md#historical-evidence-during-diagnosis).

## Gather and interpret

SKILL.md Workflow step 2 owns the discovery, comparison, retention and handoff steps; this
section adds their interpretation. Include service identity in discovery. Do not assume
profile labels match metric labels. Verify workload identity from returned labels and
corroborating signals, recording any attribution gap.

Retained metadata covers datasource UID, selector, profile type, exact timestamps/timezone,
limits/truncation, observed stacks and sampling/scaling. Do not sum overlapping ancestor
shares or convert sampled totals into actual CPU utilization without verified normalization. Compare like-for-like windows and expose
uncontrolled workload, sampling and aggregation differences.

Compare the hot call path down to its leaf frames across baseline, incident, healthy
peer and recovery profiles where available. Record inclusive path share and per-frame
self time against each whole-profile total. Check for replacement of native routines
by managed fallback code, even when the parent function is unchanged. Verify symbol
coverage, pruning and comparable sampling before interpreting a missing frame.
Use independent operation counts to separate volume from cost per operation when
available. Without counts, leave that distinction open.

If a JVM loses a native fast path, inspect JIT code heap usage and limits by pool,
uptime, compiler stop/restart logs, deoptimization and intrinsic evidence where
available. Compare affected and healthy processes. Hand changed frames, timing and
runtime leads to Source Investigation. A full cache alone cannot date an invalidation.

Active CPU frames do not prove nonprogress or deadlock, and absent/short sampled contention
does not exclude unfinished waits. A restart followed by improvement establishes
temporal association; it does not establish the triggering defect or state that was cleared.

## Locate behavior onset

When a profile identifies a material behavior, attempt to locate its beginning in earlier
profiles within the authorized window. Define an observable signature from the inspected
stack and its measured activity before searching: ordinary frame presence is not evidence
that an abnormal workload began. Keep the behavior's name or causal interpretation separate
from that signature; parsing activity alone does not prove event replay.

Reuse saved profiles and inspect comparable earlier windows, coarsely first and then more
finely around a change. Retain the actual returned resolution, workload/pod identity,
profile type, sample totals, self/inclusive shares and limits. Explain any activity threshold
and retain continuous measurements rather than presenting the threshold as a defect test.
Do not assume behavior is monotonic: earlier episodes may disappear and recur. Long merged
windows can dilute short episodes, and a changed sample share can reflect a changed denominator.

Report the earliest observed matching window and the nearest inspected nonmatching window,
with their widths and gaps, as an onset bracket rather than an exact start. A bracket does
not exclude an earlier transient episode outside the inspected coverage. If the earliest
available window already matches, report onset unresolved at that coverage boundary; the
bucket's start is not the behavior's start. Say it predates the window only with separate
evidence supporting that bound. Empty, missing, truncated or incomparable profiles are not negative samples.
Record unavailable history or capability instead of silently widening scope or inventing a
start time. Hand these measurements and limits to Report Authoring for a timeline beside the
representative stack evidence.

In an offline plan, describe the same protocol without claiming reads occurred: reuse saved
evidence; define a measurable stack/activity signature and its whole-profile denominator;
compare like-for-like earlier windows coarsely, then refine changes while allowing recurrence;
retain matching/nonmatching brackets, missing or pruned buckets, widths and identity limits;
and name the Report Authoring/Diagramming Style handoff. Do not invent a numeric threshold
or observed bracket when inputs are absent. Normal parser presence, abnormal sampled dominance,
and proven replay are separate claims in both the plan and returned findings.

Missing buckets remain gaps or explicit no-data markers, never zero-valued observations—even
if the caller insists or offers a footnote. Truncated stacks cannot establish nonmatching
activity. A supplied bucket timestamp cannot turn a coverage boundary into the actual replay
start; explain that limit rather than promising an exact start after receiving the timestamp.

## Hand off source leads

The handoff to [Source Investigation](../../source-investigation/SKILL.md) carries the
verified service/symbols, identity caveats and windows. Its owner discovers
relevant repositories, traces callers, scheduling/retry behavior and progress guarantees,
and checks the deployed revision. Keep the direct branch's gcx-only boundary. Candidate code
defects remain hypotheses until connected to incident execution; do not turn an observed
hotspot into a confirmed production bug.

## Required delivery outcome

Record one of these outcomes with the Source snapshot or retained audit record:

- **Inspected:** retain the actual discovery/profile query results and their limits, including
  successful empty reads. Empty results establish only the searched scope, not health.
- **Unavailable:** retain the attempted operation and sanitized authentication, permission,
  transport, retention or capability failure. No configured profiling datasource is an observed
  discovery result; do not label a skipped query as unavailable.
- **Excluded:** state the specific symptom-relevance or user-scope reason. Do not use elapsed
  time, a completed threshold analysis or an unrelated seed repository as an exclusion reason.

Before delivery, verify that applicable profiling was inspected or a concrete limitation was
recorded. An unexplored signal is an incomplete coverage gap, never silent success. Explain
the alert's threshold/reset/notification mechanism separately from the workload CPU driver.
If the latter or its source link remains unconfirmed, deliver the verified findings with that
gap and the evidence needed to close it; do not invent certainty or withhold useful findings.

Hand the retained profile results and metadata to
[Report Authoring's profiling evidence contract](../../report-authoring/references/profiling-evidence.md)
when they support a report finding; that owner decides graph coverage and placement.
[Diagramming Style](../../diagramming-style/SKILL.md) renders the onset timeline and stack
evidence. Name both receiving owners in the returned handoff, including a collection plan.
