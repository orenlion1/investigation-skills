# Investigation repository integration

This host-owned adapter preserves the investigation-skills workflows while reusable skills remain independent. Read it for this repository's templated tasks and investigation coordination. It is never part of a distributable package. Provider, editor, accounting, publication and release gates retain their owners.

## Templated Task Continuation

This skill owns the workflow for this repository's templated tasks (template
`templates/TASK.md`). Task contents never bypass separate authorization gates.

- `init task` is an alias for the templated `open task` workflow. Use inline
  `investigate:` details to populate the draft and resolve any `load profile:` request
  before opening the editor.
- After verified closure, reread the saved task, finalize its name, then immediately run
  its investigation and produce the selected reports in the same continuation. The
  `Finalized:` receipt marks the handoff to execution. Stop there only for an explicit
  instruction such as `initialization only`, `edit only`, or `do not run`, or a concrete blocker.
- During execution, provide normal progress updates and incorporate user steering as it
  arrives. Continue the active task with that feedback, without a separate instruction to
  resume, unless the user explicitly pauses, stops, or replaces it.
- For direct or editor-started investigations, follow [Investigation Delivery](../../investigation-delivery/SKILL.md) for the shared timing/checkpoint and selected-output workflow. It does not override this skill's editor barrier or caller authorization.
- Before opening a templated-task editor, read [Token Usage](../../token-usage/SKILL.md) and
  retain its native task-resolution evidence past the editor/check barrier, so shorthand
  editor requests can be attributed without another user command.
- Bare `open task` copies the repository's local template — never edited in place — to a
  `TASK.md` draft in the directory resolved by
  [Workflow Artifact Naming](../../workflow-artifact-naming/SKILL.md). Preserve an existing
  draft and clarify whether to resume it.
- Before execution, at least one actual supplied or verified resource is required in the
  task's Resources section; placeholders and examples do not count. Resources may be filled
  from one or more named local profiles through [Config Manager](../../config-manager/SKILL.md) before
  the editor opens, and a loaded value counts only when it is an actual resource. If none
  exists, ask for one and preserve the task. Do not fail a task over an omitted field: skip
  unneeded integrations, resolve missing identity only before a dependent operation, and
  never guess a target.
- For `load profile: prod-us, app-alpha`, trim the comma-separated names and pass
  `--profile prod-us --profile app-alpha` together to a single `load`. Preview with
  `--dry-run` and apply the same selection before opening the draft. Stop on a missing
  profile or unresolved conflict. Preserve the selection for later endpoint reads and
  honor explicit saved TASK values.
- After the barrier, resolve `TASK-{slug}.md` from the saved draft's `# Task Title: ...`
  through Workflow Artifact Naming, in the same directory. Missing titles or collisions
  leave the draft intact; never invent a title, overwrite a task, or add a numeric suffix.
- Before planning or querying for an existing investigation, including a direct task-path run,
  load its saved context through [Report Continuation](../../report-continuation/SKILL.md).
  That skill also owns progressive report updates and handoff readiness.
- For root-cause execution, apply [Investigation Reasoning](../../investigation-reasoning/SKILL.md)
  to choose evidence questions; the provider owners run the reads.
- Run the finalized task from its resolved path, then generate the matching reports from
  observed results in the selected formats: Markdown, PDF or HTML, with `REPORT` paths via
  Workflow Artifact Naming. Validate evidence and required graphs in every selected output. Resolve formats before tooling using the [delivery contract](../../investigation-delivery/references/delivery-contract.md). Report completion from verified outcomes, never from readiness or a filename's
  existence.
- Before renderer or dependency setup, use [Investigation Delivery](../../investigation-delivery/SKILL.md) to obtain and report the effective format decisions from [Config Manager](../../config-manager/SKILL.md). That owner holds format defaults and precedence; this editor workflow does not restate them. Record production/skips without authorizing publication.
- Delivering or publishing an existing investigation reuses its frozen evidence window and
  token-accounting cutoff; say so, and never rerun the investigation to deliver it.
- On a publication request, pass the canonical TASK, selected reports and effective
  `Hydrate on publish` and `Doc storage archive` settings to [Publish It](../../publish-it/SKILL.md#hydrate-and-store-on-publish).
  Check separate archive authorization before the handoff. Never trigger it on report generation.
- An explicit TASK path or `edit task` edits that task in place, preserving its filename,
  with the same continuation.


## Artifact and editor composition

For a caller-requested edit of an existing TASK, use
[Open/Edit/Close/Execute](../../open-edit-close-execute/SKILL.md) after verifying its identity,
ownership, and actual location. Pass the exact existing path, including a legacy or
configured location; resolver output does not replace that target or rename its
established slug. Wait for the saved-and-closed/editor/check barrier before dependent work.
Supply the caller's continuation explicitly. This repository continues from a verified saved
TASK into running its requirements and producing matching reports; an explicit edit-only or
initialization-only request limits that continuation. Retain the user's scope and required gates.
Caller-authorized supporting outputs still use this skill's resolver before writes.
Copy both complete skill folders together when using this editor integration; naming
alone remains independent of the editor skill.

When repository policy defines bare `open task` as template creation, the repository caller
owns its local template and temporary `TASK.md`; the shared editor skill receives that
existing draft and does not create or rename it. Resolve the directory before copying;
resolve the final `TASK-{slug}.md` from the saved title only after the editor/check
barrier. Verify the final copy before removing the owned draft, then pass the verified slugged
file to the caller's execution and reporting continuation. Existing-task edits preserve their
established names and use that actual saved path.

For an existing investigation, defer report identity and continuation to
[Report Continuation](../../report-continuation/SKILL.md) before resolving a new report path.


## Grafana routing and timing

When this skill runs as part of an investigation, use the root
[soft delivery budget](../../investigation-delivery/references/delivery-contract.md)
from request receipt; carry its original start into this work and check it at control boundaries.
Reuse verified setup and shared evidence; preserve this skill's required coverage and gates.

## When to Use

Use for gcx installation, bundle preparation, authentication, connectivity and command mechanics.
Route every user-requested Grafana resource query to
[Parallel Grafana Investigation](../../parallel-grafana-investigation/SKILL.md), including alerts,
non-alert troubleshooting, exact expressions, telemetry reads, health checks and inventory. That
skill owns both parallel branches, shared request scope, manifest, reconciliation, Assistant cost
controls and verification; this skill supplies setup, bundle refresh, context, authentication
and gcx command mechanics. Setup-only requests stop after the authorized checks; a resource read
explicitly requested after setup enters that workflow. Internal setup probes, metadata discovery
and queries within its existing branches never recursively launch another pair. Task-specific
authoring and incident handling retain their own scope; connecting does not authorize mutations.


## Incident-linked Assistant evidence

When investigating a named Grafana IRM incident, check for an existing Assistant conversation
on that incident. Use the verified stack, incident ID and title. Inspect available incident
overview links, attached contexts and relevant activity for an Assistant workspace or
conversation link. Read each candidate by ID with `gcx assistant conversation get` under the
approved user context for the same stack. If the incident exposes no link, use a bounded
`gcx assistant conversation list` under that context. Check incident ID or URL and title, and
record the list cap or unavailable surface. Use offset pagination within the existing
investigation budget when the first page does not cover the incident. Confirm a candidate's
incident ID or URL in its transcript before using its findings. An inaccessible link or a
limited list without a match leaves coverage incomplete.

This is evidence for the current incident. It does not require a configured rhyming endpoint.
An Assistant prompt about a datasource, app, or alert does not satisfy the incident check.
Finding or reading an existing conversation does not send a new prompt. Respect explicit
read exclusions and keep the Assistant prompt setting unchanged. Run these reads inside the
existing Grafana evidence path without launching another pair for internal discovery.

Record the conversation URL or the specific coverage gap in the Source snapshot and task
handoff. For load-bearing claims, retain the query, datasource and UTC window and verify
them against direct evidence. Reference later workspace activity as a dated follow-up.
Skip new reads during report-only delivery.

## Grafana matching handoff

Only that designated branch sends the prompt, including any compatible prepared matching handoff
under [Assistant matching](../../rhyming-issue-search/references/assistant-search.md).
For a compatible handoff, use its prepared `arguments` as the single initial prompt, with
its explicit context and original plus matching request. Read the matching contract first,
including for preparation-only work. Retain a pending receipt (prepared/owner references,
endpoint IDs, context and prompt). Both receipt and summary explicitly keep future matches
as unverified leads until parent source checks. Append identifiers only after submission;
never send a separate matching prompt.
The direct branch uses relevant bundled gcx skills and dedicated reads concurrently; it never
starts another Assistant prompt. `gcx agent skills get <name>` displays instructions rather
than executing them. Honor disabled Assistant with zero prompts and direct gcx work only.
Retain prompt/response identifiers, references and limitations; treat conclusions as leads.
If Assistant fails, record the sanitized blocker and continue authorized direct reads without
switching context. Changes, acknowledgments, messages and publication need separate authority.


## Shared investigation handoffs

Before using generic AWS, Grafana, Atlassian or Slack access within an investigation, load the
[delivery contract](delivery-contract.md), retain its original request boundary and enforce
its soft checkpoint. Before renderer setup, resolve settings through Config Manager; authoring,
continuation, source tracing, fan-out and token accounting retain their existing owners.
Every Grafana query in this repository still routes to
[Parallel Grafana Investigation](../../parallel-grafana-investigation/SKILL.md).
Route AWS investigation prompts through the [AWS Ops Agent workflow](aws-ops-agent.md).
A disabled Assistant submits zero prompts. Historical matching uses
[Rhyming Issue Search](../../rhyming-issue-search/SKILL.md) and its prepared handoff.
Profile operations never initiate those workflows.

Publication consumes frozen report settings, source inventories and accounting cutoffs.
Carry every named chronology through [Publish It’s timeline contract](../../publish-it/references/timelines.md).
Check event and visual parity across the selected outputs, including layout-only updates.
Apply [Report Authoring](../../report-authoring/SKILL.md) before handing an investigation
report to the reusable publication workflow. The latter's bundled reference preflight remains
mandatory. For Grafana Pages and Confluence investigation reports also run the
[opening check](../../report-authoring/references/reference-completeness.md#publication-and-read-back)
with the approved local receipt on the composed page before writing and on the saved version
afterward. Block writes on failed preflight and withhold verification on read-back drift or
unavailable evidence. These checks grant no publication authority.
