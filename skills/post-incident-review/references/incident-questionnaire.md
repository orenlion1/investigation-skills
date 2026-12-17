# Incident questionnaire workflow

Use this workflow for saved incident TASKs. Editor-backed requests enter after the [editor barrier](incident-initialization.md#wait-for-the-shared-editor-barrier). Explicit runs and direct answer updates use the current TASK on disk. Direct reviews with supplied evidence use the main skill's analysis workflow.

## Validate saved answers

Validate a non-empty incident name, exactly one accessible Slack channel ID or exact channel name, and the report mode before context discovery. The default mode is `full-cross-source`; `slack-only` is also supported. Optional evidence links and notes may remain `None known`. On failure, preserve the saved answers and prior artifacts and report the specific blocker.

## Saved task updates and report hydration

- Resolve the incident task from an explicit path or the incident identity in the current request/session. Use its existing `docs/task/TASK-{slug}.md`; if only an initialization draft exists, normalize its name once using the rule below. Stop for an ambiguous incident or a filename collision instead of selecting another task.
- Apply only the requested task changes, preserve the remaining answers and evidence links, and save the task under `TASK-{slug}.md`. If the incident name changes, recompute the slug and rename the task with the ownership checks below; refresh the artifact index after successful hydration. For example, `ExampleCo - Delayed Queue Processing` becomes `docs/task/TASK-exampleco-delayed-queue-processing.md`. Do not recreate `TASK.md` for an incident already saved under its slug.
- Ingest the current task and [validate its saved answers](#validate-saved-answers) before context discovery or report hydration. For an editor-backed run, use the answers reread after the barrier.
- For a valid saved task, hydrate the report in the same workflow: resolve missing context below, collect current permitted evidence, and regenerate `output/pdf/INCIDENT-{slug}.md` and `output/pdf/INCIDENT-{slug}.pdf`. An explicit run, rerun, or rehydration refreshes these outputs even when the saved answers are unchanged; a passive file inspection alone does not. No extra chat confirmation or report invocation is required.
- Reuse the same incident-owned output paths and artifact-index entries. First hydration creates missing outputs; rehydration replaces the verified pair in place, without another `TASK.md`, numbered copy, timestamped report, or mode-derived basename. Stage candidate source/PDF files outside the final output set and retain the existing report bytes until both replacements have been rendered and verified. If hydration or replacement fails, keep the saved task update, prior artifacts, and their verified links, and report the specific gap rather than presenting the prior report as refreshed. Do not touch another incident's task or outputs.
- Derived provenance and artifact-index writes made during hydration are part of that run and do not recursively trigger another hydration.

## 2. Resolve context and preserve the task

### Resolve missing context

- Preserve explicit saved values. Treat blank values, `REQUIRED`, and `Auto` as requests for automatic discovery; do not stop for these context fields before trying discovery.
- On rehydration, refresh values recorded as automatically derived, including status and the analysis window, from current permitted evidence. A previously derived value does not become a user override merely because it was saved. Preserve explicit user bounds and overrides, and record changed provenance or current access gaps.
- Resolve the display timezone from the OS's IANA timezone configuration, such as the zone named by `/etc/localtime`, and validate it. Record it as the host display timezone, not proof of incident geography. Do not guess a zone from an ambiguous abbreviation.
- In `full-cross-source` mode, inspect supplied Grafana Incident and Assistant links read-only using the verified read-only context for the intended stack. Honor an explicit saved or host-supplied context once verified. Otherwise match the origin of the exact supplied Grafana link to one authorized context and report a gap if no unique context can be established. An Assistant workspace URL is a container: follow its exact incident reference or match the task's incident title and Slack channel before using incident metadata. Never substitute workspace creation or closure for incident onset or recovery.
- Derive incident status from the exact incident record, retaining the distinction between operational recovery, incident resolution, and administrative closure. Derive a bounded incident analysis window from recorded onset/start and recovery/resolution timestamps; keep follow-up and baseline query windows separately labeled. Use timestamped relevant evidence to bound the window when those record fields are absent, with its provenance and gaps stated.
- In `slack-only` mode, derive status and the evidence window from the permitted Slack messages and metadata. OS timezone discovery is report context; it does not permit Grafana or other incident evidence sources.
- Write derived values and concise source provenance back into the task. If timezone or a bounded analysis window remains unresolved, preserve the current task file and report the exact remaining input or access gap. If incident status is unverified, save `Unverified - interim snapshot` with the specific evidence gap and label the report `degraded`; do not invent resolution or leave an `Auto` marker in the durable input.
- There is no audience field or gate. Include the executive overview, technical investigation, and service-owner actions specified in the main skill in every report.

### Normalize and preserve

- Inherit `agent-tasks`' `{TYPE}-{slug}.{ext}` artifact convention while retaining this repository's `docs/task/` and `output/pdf/` directories. Derive `{slug}` from the incident name using lowercase ASCII, replace every maximal run outside `[a-z0-9]` with one hyphen, trim hyphens, and reject an empty result. Apply the same normalization to an explicitly supplied slug.
- Derive this incident-name slug once and reuse it unchanged for `TASK-{slug}.md`, `INCIDENT-{slug}.md`, and `INCIDENT-{slug}.pdf`; do not derive a separate report slug from the channel, investigation, or report mode.
- Before writing any task or output, resolve its path within the repository and inspect existing content and task ownership. Stop for repository escape, case-folded filename collisions, incompatible existing content, another incident's artifact, or unrelated uncommitted changes at a target. Resume a compatible task only after comparing its incident identity and saved content; never silently replace differing answers.
- Write an initialization draft or a task whose incident name changed to `docs/task/TASK-{slug}.md`; a task already using the correct incident-name slug stays at that path. Read back and verify the complete saved content and identity at the resolved path before retiring only the task-owned prior draft/path. Preserve the source if writing or verification fails. Retain the old report outputs and their ownership mapping until the replacement pair and current index are verified; then recoverably archive only this incident's superseded report filenames outside the final output set.
- Treat the renamed task as the durable input to the post-incident review. Read it from disk and use its incident identity, channel, report mode, timezone, status, analysis window, evidence links, notes, and output constraints throughout analysis and rendering. Retain the answers and links exactly as supplied; use supplied evidence links before discovering missing links within the selected evidence mode.

## 3. Analyze within the selected evidence mode

- In `full-cross-source`, resolve each saved `Investigation input:` using the [investigation input contract](investigation-inputs.md). In `slack-only`, retain those references in the TASK for future use and leave them unread.

- For `full-cross-source`, use the bundled [full cross-source report contract](full-cross-source-report.md). Correlate Slack with the exact Grafana incident and investigation using the verified read-only Grafana context. Apply the [Assistant evidence contract](grafana-assistant-evidence.md) when checking another authorized context on the same stack. Discover the Grafana Incident bookmark and Grafana Assistant investigation link from Slack when possible; do not invent or guess links. Resolve Jira keys only when evidence contains them.
- For `slack-only`, use the bundled [Slack-only report contract](slack-only-report.md). Use only the installed Slack plugin for evidence. Do not use Grafana, Jira, web search, local caches, or other evidence sources, including the cross-source collection steps in the main skill.
- In either mode, follow the selected report contract's required sections, visuals, and statistics. Qualifying human commenters need at least two substantive messages; sort by substantive count descending and display name alphabetically for ties.
- Apply the [investigation-duration contract](investigation-duration.md): channel creation to the earliest complete human-supported causal explanation, after reconciling later evidence. Keep early recognition milestones separate. Use a concise duration callout with local times/timezone and links; calculate internally. Missing endpoints remain `Not established`.
- Apply the main skill's causal analysis, evidence, remediation, and verification rules within this source contract. Preserve links, timestamps, timezone, uncertainty, caps, access failures, and sensitive-data redactions. Mark materially incomplete reports `degraded`. Do not publish or change source systems without separate authorization.

## 4. Render and verify the artifacts

Before rendering replacements, apply [critical evidence reconciliation](critical-evidence.md): compare refreshed evidence and user-cited omissions with retained claims, then propagate changed dispositions through Root Cause, timelines, diagrams, actions and reproducible sources. Verify content agreement before the existing artifact checks below.

- Write the editable source to `output/pdf/INCIDENT-{slug}.md` and the rendered report to `output/pdf/INCIDENT-{slug}.pdf`, sharing the exact incident-name slug of `docs/task/TASK-{slug}.md`. For the ExampleCo example, both reports use `INCIDENT-exampleco-delayed-queue-processing` as their basename. These saved-task names override report-contract defaults during creation and hydration.
- Apply the [shared visualization contract](report-visualizations.md) on creation and rehydration. Derive integrated timeline, chart and summary views from consistent task-owned data while preserving the selected evidence-mode boundaries and existing output mapping. Retain required editable sources/builders alongside owned artifacts for repeatable updates.
- Use the host's PDF tooling to render and visually inspect each page, verify links and text extraction, and remove temporary output. If the installed PDF skill requires an artifact-start marker, run it before authoring. Retain the Markdown source beside the PDF.
- Confirm that the saved `docs/task/TASK-{slug}.md`, Markdown source, and PDF exist, the PDF opens and has extractable text, and the selected report contract's required sections are present.
- After successful verification, index the Markdown and PDF under `## Supporting Artifacts` in the durable task, using descriptive repository-relative links (relative to the task file). Verify that every indexed path resolves to its successfully written artifact. Update this incident's entries in place on rehydration, preserving unrelated entries rather than appending duplicate links. Replace this incident's report entries when its name changes. Do not index planned, missing, or unverified outputs.
- After an incident-name change, verify the new pair and current index before recoverably archiving the superseded incident-owned Markdown/PDF outside the final output set. Verify the archive preserves their bytes; do not archive unrelated outputs or index archived copies as current reports. If ownership or archival fails, retain the old files and report the remaining gap rather than claiming duplicate cleanup is complete.
- Report the exact paths, status (`complete` or `degraded`), and evidence gaps. Do not commit, push, publish, or delete unrelated files as part of report generation.

## Publish a verified review

Follow the [publication handoff](publication-handoff.md) for an expressly requested
Grafana Page or a revision of an existing published review. Publish It owns the
destination, access, reference preflight, and hosted verification.
