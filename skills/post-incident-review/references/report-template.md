# Post-Incident Review Template

Keep the executive overview, technical investigation, and service-owner actions in every review, stating gaps when evidence is unavailable. Include optional evidence subsections only when supported. Replace bracketed prompts; do not leave scaffold text in a delivered report.

# [Incident title]

[Incident date] | [Severity] | [Incident status] | Investigation: [elapsed duration] | Investigation participants: [qualifying human count]
[Human-readable incident-system title](https://example.invalid/source) | [Slack channel](https://example.invalid/source)

Use the callout’s investigation duration and the contributor statistics’ qualifying
human total in the header of channel-backed reviews. Use `Not established` for
an unavailable metric. For other reviews include only applicable metrics. State
environment under Impact, and report completeness and its reasons under Evidence
quality and in the handoff.

> [!IMPORTANT]
> **ROOT CAUSE**
>
> [One-sentence confirmed root-cause summary, or explicitly state that the cause remains likely/unconfirmed.]
>
> **Evidence**
> - [Timestamped, hyperlinked evidence supporting the causal chain]
> - [Human confirmation or deterministic telemetry that corroborates automated analysis]
>
> **Material competing evidence**
> - [When present: release/provenance or other causal claim; disposition and reason; original and correcting/supporting links. Do not imply a retracted allegation is confirmed.]
>
> **Remediation**
> - [Immediate recovery action and outcome]
> - [Permanent corrective action, owner, and ticket]

> [!NOTE]
> **Investigation duration**
>
> [Concise elapsed duration] | [local start - end, timezone] | [descriptive evidence link]. Apply the [duration contract](investigation-duration.md): endpoint establishes the complete supported causal explanation, not first symptom recognition. Keep arithmetic internal and material ambiguity in methods.

## Executive summary

[What happened, who or what was affected, how service recovered, and current risk in three to five sentences. Include any decision needed, supported by evidence.]

Include this executive overview alongside the technical investigation and service-owner action sections in every review; no audience selection is required.

## Impact

- Environment: [verified incident environment]
- Confirmed scope: [users, customers, requests, transactions, services, or regions]
- Suspected exposure: [clearly distinguished from confirmed impact]
- Customer-impact window: [start - recovery, timezone, duration, evidence]
- Business or operational effect: [evidence-backed consequence]

## Detection and response

- Detection: [signal, reporter, and timestamp]
- Incident declaration: [timestamp and link]
- Mitigation: [action, timestamp, and verified result]
- Recovery confirmation: [who or what confirmed recovery, timestamp, and link]
- Investigation participants: [qualifying human count and qualification rule]

## Timeline

Apply the [shared visualization contract](report-visualizations.md). Render an integrated vertical action timeline from a canonical ledger within the selected evidence mode; use the table below as a detailed companion when useful. Keep actor, scope, action state and observed outcome explicit, distinguish action time from report time, and retain linked corrections and failed interventions.

When the HTML or PDF renderer accepts a two-column event table, project the same
ledger into `Time (zone)` and `Event`. Begin each entry with the explicit source
label in bold, then actor, scope, action state, result and evidence link. Keep the
full ledger below the visual when needed. Do not substitute the ledger for the visual.

| Time ([timezone]) / provenance | Actor / scope | Action / state | Observed result | Evidence |
| --- | --- | --- | --- | --- |
| [event time or reported-at] | [actor and environment] | [action; proposed, executed, verified, or unknown] | [outcome or unverified] | [source](https://example.invalid/source) |

## Causal analysis

```text
[latent condition] -> [trigger] -> [failure mode] -> [customer impact]
                         |-> [contributing factor]
```

- Trigger: [event that activated the condition]
- Root condition: [preventable system or process condition]
- Contributing factors: [blast-radius or response factors]
- Detection and response gaps: [missing safeguards, signals, ownership, or runbooks]
- Rejected hypotheses: [what was tested, evidence, and conclusion]

## Evidence

### Grafana and telemetry

[Incident title](https://example.invalid/source)

- [Graph or signal]: [time range, timezone, query/signal name, units, and interpretation]
- [Log or trace evidence]: [bounded result and source]
- [Relevant Assistant panel]: [verified datasource, query, range, aggregation, result and gaps]. Use the [Assistant evidence contract](grafana-assistant-evidence.md) to reconcile findings and verify charts.

### Grafana bot notes

- `@Service Account: extsvc-grafana-assistant-app noted:` [investigation](https://example.invalid/source) - [concise hypothesis and whether it was corroborated, rejected, or remains open]

### Slack and operator evidence

- [Timestamp, contributor, paraphrased evidence, and link]
- [Material screenshot, linked posting time, signal, visible units and scope, and limitations]. See the [screenshot evidence contract](slack-screenshot-evidence.md).

### Change and deployment evidence

- [Revision, change, timestamp, relation to trigger or recovery, and link]

## Slack activity and operational comparisons

[Channel-backed reviews: plot substantive human versus bot/app discussion activity with the explicit bin interval, timezone, classification and coverage. Keep missing intervals as gaps. Add a relevant operational comparison only when permitted deterministic samples exist; otherwise state the exact telemetry gap. Include source data summaries and interpretations, never infer service health from message counts.]

## Corrective and preventive actions

| Priority | Action | Causal gap | Owner | Status / due | Acceptance criteria | Evidence or ticket |
| --- | --- | --- | --- | --- | --- | --- |
| [P0-P3] | [verifiable action] | [root, contributor, detection, or response gap] | [team or unassigned] | [status / date] | [testable completion evidence] | [Ticket title [<Jira ID>]](https://example.invalid/source) |

## What went well

- [Evidence-backed strength in detection, coordination, mitigation, or recovery]

## What did not go well

- [System or process weakness without individual blame]

## Evidence quality and open questions

- [Missing source, inaccessible link, failed query, cap, sampling, contradiction, or unresolved question]

## Source index

- [Slack channel](https://example.invalid/source)
- [Incident title](https://example.invalid/source)
- [Investigation](https://example.invalid/source)
- [Ticket title [<Jira ID>]](https://example.invalid/source)

## Output Expectations

Lead with the outcome. Keep the executive summary understandable without telemetry expertise, then supply enough evidence for operators to reproduce the reasoning. Use direct quotations sparingly and within source limits; prefer accurate paraphrase with links.

When generating a PDF or other rendered artifact, verify page breaks, links, graph legibility, text wrapping, and the absence of wide decorative bars. Preserve the editable source alongside the rendered report when the workflow supports it.
