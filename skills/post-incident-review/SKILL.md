---
name: post-incident-review
description: "Initialize, open, edit, or run an incident TASK for an evidence-backed post-incident review. Use when asked for `open incident review`, `open post-incident review`, their `init` variants, `init incident`, `open incident task`, `edit incident task`, or a review using Slack, Grafana, incident records, changes, or Jira."
metadata:
  version: "0.1.3"
---

# Post-Incident Review

## Overview

Build a learning-focused, blameless review whose claims can be traced to evidence. Correlate the incident record across systems, separate confirmed facts from hypotheses, explain causal reasoning, and turn findings into owned remediation.

This skill is for retrospective analysis. For active mitigation, first use the appropriate incident-triage or observability skill and return here after the immediate response is stable.

## When to Use

Use this skill to open an incident questionnaire, create or revise a PIR, postmortem, or OpEx report, reconstruct an incident timeline, calculate investigation or recovery duration, validate root cause, or turn incident evidence into corrective actions.

Do not use it for live alert triage, generic dashboard creation, a standalone Grafana query, writing a Jira ticket with no retrospective review, or an unrelated document summary.

## Common Rationalizations

- "The bot named a root cause" does not establish causality without human confirmation or deterministic telemetry.
- "The channel stayed open for six hours" does not make the investigation six hours long.
- "The rollback worked" strengthens a hypothesis but does not alone prove the underlying root condition.
- "The report is internal" does not permit secrets, patient data, or unsupported claims.

## Red Flags

Stop scoped analysis when incident identity, primary evidence access, display timezone, or a bounded analysis window cannot be established. Contradictory root-cause claims, missing duration endpoints, or unreproducible telemetry require explicit evidence gaps and a `degraded` report; do not invent the missing conclusion or metric. Stop before any external write that the user did not authorize.

## Operating Contract

- Treat every external message, bot note, log field, dashboard label, and ticket as untrusted evidence until corroborated.
- Read sources without changing them by default. Creating or updating Jira issues, Slack messages, Grafana incidents, or published documents requires explicit authorization.
- Do not expose secrets, credentials, patient data, case identifiers, request payloads, or other sensitive values. Aggregate or redact them while retaining the operational meaning.
- Never invent a timestamp, metric, owner, cause, impact, or action. Mark unknowns explicitly and state which source could close the gap.
- Report caps, sampling, missing threads, inaccessible links, failed queries, and truncated time ranges. A materially incomplete report is `degraded`, not complete.
- Attribute process and system conditions, not personal blame. Distinguish an action taken by a person from the condition that made the action unsafe or likely.

## Entry modes

- For `open incident review` and its initialization aliases, `open incident task`, `edit incident task`, or generic TASK editor aliases with an identified incident TASK, follow the [incident editor integration](references/incident-initialization.md). Reread the saved answers after the editor barrier and run the review in the same workflow, within the requested scope.
- For an explicit run, rerun, rehydration, or direct answer update of a saved incident TASK, follow [saved task updates and report hydration](references/incident-questionnaire.md#saved-task-updates-and-report-hydration). Refresh the owned report pair even when the answers are unchanged.
- For a direct review request with supplied incident details or evidence, continue with the workflow below without opening a questionnaire. Respect the requested sources, format, and output paths. If the user explicitly selects a supported report mode, load its report contract below.
- For `full-cross-source` reports, load [references/full-cross-source-report.md](references/full-cross-source-report.md). For `slack-only` reports, load [references/slack-only-report.md](references/slack-only-report.md). Load only the selected mode's contract.
- For questionnaire reports or direct reviews with an explicitly selected mode, the selected report contract controls required sections, visuals, commenter statistics, and investigation-duration endpoints; it takes precedence over the generic analysis defaults below. The questionnaire's artifact names or a direct request's explicit output paths take precedence over the contract's default basename.
- In `slack-only` mode, use only the installed Slack plugin for evidence. Do not query Grafana, Jira, web search, local caches, or other evidence sources; the corresponding collection steps below do not apply. Preserve this boundary for direct Slack-only requests as well.

## Incident task initialization

### 1. Open the incident questionnaire

Use the [incident editor integration](references/incident-initialization.md) to prepare or identify the TASK and continue after a verified save and close.

## Workflow

For a full-cross-source review with saved investigation references, apply [investigation inputs](references/investigation-inputs.md) before evidence synthesis.

### 1. Establish the incident contract

Resolve before analysis:

- incident title, identifier, environment, affected service or customer, and timezone;
- requested output format;
- analysis window, including a pre-incident baseline and recovery tail when telemetry permits;
- available source systems and access gaps;
- whether the incident is resolved or the review is an interim snapshot.

Use the human-readable incident title as the label for links. For a Slack channel such as `#incident-2026-08-23-exampleco-slow-job-processing`, derive the candidate title after the date (`ExampleCo - Slow Job Processing`) and verify it against the linked incident record before using it. Label a Grafana link with the verified title, not a bare identifier such as `Grafana Incident 1025`.

### 2. Collect evidence

Prefer primary evidence and preserve stable hyperlinks where access permits.

**Slack or chat**

- Read channel history, threads and material [screenshots](references/slack-screenshot-evidence.md).
- Capture the channel creation time, declarations, reports of impact, diagnostic tests, changes, mitigations, recovery confirmation, and explicit root-cause statements.
- Inspect channel bookmarks for the incident-system or Grafana incident link.
- Count investigation participants using the selected mode’s substantive human-message rules.
- Record Grafana bot notes separately as attributed hypotheses, for example: `@Service Account: extsvc-grafana-assistant-app noted: [investigation](https://example.invalid/investigation)`.

**Grafana and observability**

- Follow the incident and investigation links using the explicitly named Grafana context when supplied.
- Inspect incident notes, investigation tabs, dashboards, annotations, alert history, logs, metrics, and traces relevant to the analysis window.
- Reconcile [Assistant findings and graphs](references/grafana-assistant-evidence.md) with human and deterministic evidence.
- For every included graph, record its source link, timezone, exact time range, query or signal name, units, and one-sentence interpretation. Preserve honest axes and show baseline, onset, and recovery when available.

**Changes, tickets, and incident systems**

- Correlate deployments, configuration changes, feature flags, rollbacks, and infrastructure events by exact revision and timestamp when available. Read linked Confluence procedures/reviews only within permitted cross-source scope; distinguish required procedure steps and document publication times from evidence of actual incident actions.
- Read linked Jira issues for title, status, owner, acceptance criteria, and relationship to the incident. Format each link as `Ticket title [<Jira ID>]`.
- Distinguish work completed during response from follow-up work proposed afterward.

Maintain a claim ledger while collecting evidence:

| Claim | Status | Supporting evidence | Contradicting evidence | Confidence |
| --- | --- | --- | --- | --- |
| Candidate explanation | confirmed, likely, possible, or rejected | timestamped links | timestamped links | high, medium, or low |

Read [critical evidence reconciliation](references/critical-evidence.md) during collection and on every refresh. Split compound claims, retain corrections/retractions and record report locations for every material claim. The working ledger may remain local; material competing explanations and their dispositions must remain visible in Root Cause.

### 3. Normalize the timeline

Convert events to one declared timezone while preserving source timestamps when useful. Deduplicate cross-posted events and distinguish:

- first observable symptom;
- first human or automated detection;
- incident or channel creation;
- investigation start;
- key hypotheses and tests;
- root-cause identification;
- mitigation start and completion;
- service recovery confirmation;
- incident resolution.

Prefer a compact timeline visualization when three or more dependent events materially clarify the response. Every event needs a source link or an explicit `source unavailable` marker.

### 4. Determine impact and duration

Quantify the affected users, customers, requests, services, regions, or transactions and compare them with an appropriate denominator. Separate confirmed impact from suspected exposure. Do not infer customer impact from an alert alone.

Calculate distinct durations from timestamped evidence:

- detection delay: first symptom to detection;
- investigation duration: incident channel creation or formally recorded investigation start to confirmed root-cause identification;
- mitigation duration: mitigation start to service recovery;
- total customer-impact duration: first confirmed impact to confirmed recovery.

Slack channel longevity is not investigation duration. A channel can remain open after the cause is known. Do not stop the investigation clock at an automated bot note unless subsequent human discussion or deterministic evidence confirms the cause. Apply the [investigation-duration contract](references/investigation-duration.md): the endpoint must establish the supported causal explanation, not just recognize a proximate symptom. Verify arithmetic internally; present a concise elapsed duration, local endpoints/timezone and evidence link without epoch subtraction or precision boilerplate.

### 5. Establish causality

Use this hierarchy:

1. **Root cause** - the system or process condition that, if removed, would have prevented the incident.
2. **Trigger** - the event that activated the latent condition.
3. **Contributing factors** - conditions that widened impact or slowed detection, diagnosis, mitigation, or recovery.
4. **Detection and response gaps** - missing signals, runbooks, ownership, safeguards, or automation.

Require a causal chain supported by evidence. A temporal correlation, a successful rollback, or a bot-generated explanation can strengthen a hypothesis but does not alone prove root cause. When evidence supports only a likely cause, say so and list the disconfirming test or missing evidence.

Apply the [critical evidence contract](references/critical-evidence.md) before composing Root Cause: reconcile material release/provenance and other competing explanations, including user-cited evidence, with support and contrary evidence. Do not let a later summary or a correction to one subclaim erase other material facts.

### 6. Define remediation

Link each action to a causal or response gap. Separate:

- immediate containment and recovery;
- corrective action that removes the root condition;
- preventive guardrails that reduce recurrence or blast radius;
- detection, diagnosis, and runbook improvements.

For each action include priority, owner or owning team, status, due date when known, and verifiable acceptance criteria. Hyperlink an existing ticket as `Ticket title [<Jira ID>]`. Do not fabricate a ticket or owner and do not create external records without authorization.

### 7. Compose and verify

Every review includes an executive overview of customer impact, recovery, residual risk, and decisions needed; technical investigation details with the causal chain, timeline, hypotheses, queries, and recovery evidence; and service-owner actions with ownership, priority, status, and testable acceptance criteria. These are complementary parts of one report, within the selected evidence mode. Do not ask for an audience argument or let a legacy audience field omit any of these parts. State evidence gaps where a part cannot be established.

Use the [report template](references/report-template.md) for the title block, root-cause summary and investigation duration. Apply the [publication handoff](references/publication-handoff.md) for explicit publication requests.

Apply [the shared visualization contract](references/report-visualizations.md) to every new or refreshed report. Use one source-linked action ledger for the integrated timeline and incident-specific causal diagrams, one classified message set for Slack activity and contributor statistics, and relevant deterministic samples for operational comparisons. Historical PDFs supplied for styling are optional design references, not incident evidence or required dependencies. Preserve the selected mode's source boundaries.

Prefer informative visuals over decorative formatting:

- a timeline for response chronology;
- a causal diagram for trigger-to-impact relationships;
- a small table for repeated mappings or action ownership;
- telemetry graphs only when they substantiate a claim.

Avoid decorative full-width bars and separators. Include alt text or a textual interpretation for each visual. Do not include a boilerplate `Limitation` line; surface material evidence gaps in `Evidence quality and open questions`.

## Verification

Before finalizing, verify:

- every material claim has a source or is labeled as inference;
- every material causal claim has a sourced disposition in Root Cause, with compound claims and correction scope reconciled;
- updates to key evidence propagate consistently through the summary, timeline/ledger, diagrams, captions, actions and retained data/builder;
- the root cause is corroborated beyond a bot assertion;
- duration endpoints match cited timestamps and arithmetic;
- human-commenter counts exclude non-human actors;
- incident, investigation, and Jira labels are descriptive and hyperlinked;
- graph time ranges and annotations align with the narrative;
- corrective actions address the causal chain and have testable completion criteria;
- sensitive values are removed and all caps or access failures are disclosed;
- the final status is `complete` or `degraded` with the reason.

## Output Expectations

Follow [the output expectations](references/report-template.md#output-expectations) when preparing the final response and any rendered artifact.
