# Investigation delivery contract

This is the single timing contract for investigations, whether launched directly or through
the task editor. Reuse one root budget across setup and delegated work; a child never restarts
or extends it. Configuration and this contract grant no integration, mutation or publication
authority. These rules apply to investigations, not unrelated editing or software build work.

## Observe the budget

- Start at the observed receipt of the investigation request, before editor/setup/authentication,
  identity resolution or orchestration. Preserve that timestamp across continuations. If missing,
  state the boundary gap and use the first observed boundary as a lower bound; never invent it.
- The ten-minute (600-second) limit is SOFT. It includes setup, orchestration, essential provider,
  source/history evidence, report production and required QA. Finish is verified deliverable
  handoff, including required QA. A report-generation/accounting cutoff is a separate earlier
  endpoint when QA/delivery follows it; never present it as complete delivery duration.
- Use a monotonic timer for scheduling when available, with timezone-aware wall timestamps for
  provenance. Record clock discontinuities; do not fabricate durations. At each control boundary,
  including before/after provider calls, delegation waves and reporting/QA, check elapsed time.
  Bound tool waits and yield control often enough to surface progress; a blocked editor or auth
  wait is never a close signal. At 600 seconds, deliver the checkpoint on the next control
  opportunity even if the user/editor/authentication is still pending; do not run dependent work.
- Checkpoint contains verified essential findings, evidence links, remaining gaps/unavailable
  coverage, observed waits, remaining report/QA work and the reason for material continuation.
  Continue authorized necessary work without redundant approval. Explain a material extension
  or changed scope in further progress updates. Never hard-cancel, automatically fail, silently
  truncate evidence, or bypass safety, authorization, required coverage or quality gates.
- Record observed user, editor and authentication wait start/end pairs. Union overlapping waits
  before subtraction; per-kind totals may overlap and are not additive. Parallel children also
  overlap and their runtimes never sum to root wall time. Only when wait coverage is complete
  may total minus waits be called non-wait/agent-controlled wall time; it is not CPU/processing
  time. With partial coverage, report known waits and leave that split unavailable. Unknown
  phase measurements stay unavailable. End an ongoing wait at the observation only for the
  explicitly labeled observed-so-far interval; never claim the wait has ended.

Use the read-only Python standard-library helper at each boundary, substituting observed inputs:

```sh
python3 skills/investigation-delivery/scripts/investigation_budget.py --started "$INVESTIGATION_STARTED"
```

`--observed` accepts the current observation or actual handoff timestamp; otherwise the helper
reads the clock. Add `--wait KIND START END` for each observed user/editor/authentication wait.
`--wait-coverage complete` requires proven complete boundaries; the default is partial.
After delivering the soft checkpoint, supply its observed `--checkpoint` timestamp on subsequent
calls. The helper returns `checkpoint_due` and exits successfully past the limit: it does not
send the checkpoint, schedule work, cancel tools, or grant authority. The orchestrator must
send the findings/gaps checkpoint. Do not use the flag to suppress unexplained continuation.
Record request/checkpoint/handoff endpoints, observed wait coverage and any gaps with the report.

## Historical evidence during diagnosis

A request to investigate authorizes the read-only historical comparisons needed to
explain the incident. Treat a supplied alert or dashboard interval as the incident
anchor. Preserve it for incident measurements. Honor an explicit time restriction
such as "only this hour", an exclusion, or a provider limit. Exact queries, inventory,
historical issue matching with its own lookback, and report-only delivery retain their
specified bounds.

When onset predates the first sample, a limit is already reached, or a cumulative
failure is plausible, expand the evidence search automatically without asking for
time approval. Start with the nearest healthy interval or the affected instance's
start, rollout or last reset. Work back in bounded slices to a transition, a useful
control, the retention boundary or a concrete access limit. For a growing resource,
compare age and growth across peers and restarts. Inspect increments at the original
sampling cadence before aggregation hides periodic activity. Check lifecycle logs for
the first warning, recovery and recurrence. Stop when the causal question is resolved
or further history cannot discriminate the alternatives.

The orchestrator sets exact comparison bounds and passes them to the existing
inspection owners. Record the reason, UTC bounds, resolution, identities and gaps
separately from the incident interval. Keep the original budget, resources, contexts,
accounts, Regions, permissions and prompt limits. No new paid prompt is implied.

## Prioritize and reuse

Resolve cheap authoritative identities early (for example the named alert-channel message)
before broad capped discovery. Reuse the verified shared scope, resource probes, provider skills,
known identities and evidence within their validity window; refresh only when scope, credentials,
source version or observed state changes. Scope changes still get their owning checks.
Prepare minimal common briefs, share the root deadline, and fold candidate evidence into one
report; avoid duplicate prompts or discovery without a new question. Preserve the required
bounded provider/source/history coverage and disclose failed or capped queries.

Use existing graph styles, scripts and reporting machinery, supported readable layouts and
reusable templates. Avoid incident-specific rendering pipelines and cosmetic pagination loops;
fix a material readability/reference/overlap problem when required. Essential evidence, required
pattern graphs and meaningful QA remain mandatory. A soft checkpoint never makes unfinished QA
pass. Final delivery distinguishes completed findings from outstanding evidence/visual gaps.

## Report formats

Before rendering or dependency setup, read [Profile Manager's report-format contract](../../profile-manager/references/profile-store.md#report-formats) and use its helper/schema to resolve and validate the saved task's effective output choices. Profile Manager owns defaults, precedence, legal values, duplicate/conflict handling, legacy inputs, and the requirement for a usable output selection. Do not copy those values or implement a second resolver here. Record the resolved result and its source before selecting tools.

Build one canonical body of findings, evidence, graphs and accounting metadata. Render each selected
format independently from that content; a delivered Markdown file is never a prerequisite for HTML
or PDF. An internal Markdown representation may be passed in memory, on stdin or through a temporary
working file; it is not a selected deliverable and must not be linked, attached or retained as a report
when Generate Markdown is `disabled`. HTML-only, PDF-only and Markdown-only are supported.
Use the [HTML generation workflow](html-generation.md) for selected HTML.
For selected PDF, follow the [PDF anchoring workflow](../../publish-it/references/pdf-anchoring.md)
and use its renderer on the canonical content before running the final PDF checks. In a PDF-only
run, use the HTML generator to prepare private print input from the canonical body. Deliver the
PDF alone and record its bookmark and internal-link verification.

Record all three effective settings, a hash of the canonical content, the source revision and the
produced/skipped formats in each selected report's delivery metadata and the same-source inventory.
Use Profile Manager to interpret legacy inputs. Validate evidence and required graphs in
every selected output, with format-specific reference and visual checks. Disabled formats require
no renderer, dependency, attachment, preview, download card or format-only check. Preserve older
files as historical outside the current inventory; never infer freshness from a filename.
Resolve only produced formats through Workflow Artifact Naming and read the outputs back.
Run [Report Authoring’s combined check](../../report-authoring/references/reference-completeness.md#review-the-opening)
on the selected final bytes, including both themes when delivered separately. Require a fresh
passing receipt and inspect the rendered opening in each format. Block delivery if older evidence,
navigation, remediation or detail displaces a ranked finding or separates it from its graphs.
Verify graph identity, visibility, caption links and the first-fifth measurement visually.

Later authorized publication consumes the frozen settings and same-source inventory; it does not
refresh the investigation, timer or accounting cutoff. Reconcile task/report setting conflicts
before dependent writes. Publication still requires separate authorization. An HTML-only report is
a valid supplied report, including when no Markdown companion exists.
