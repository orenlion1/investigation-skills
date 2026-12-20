---
name: report-authoring
description: "Structures and verifies an investigation report before delivery: a key-findings-first layout with a proposed-remediation table and headline graphs, the Evidence index and Source snapshot, E1/E2 citations, verified-versus-inferred labels, bounded negative findings, and evidence-backed data pattern graphs. Use when writing, restructuring, citing, or checking an investigation report."
---

# Report Authoring

## Overview

Verify report structure, citations, findings and graph coverage before delivery.
Name and apply [Diagramming Style](../diagramming-style/SKILL.md) for graph plans and
results. It owns styling, themes, captions and rendering. Check evidence fit and placement here.

## When to Use

- Write, reorder or verify findings, remediation and graphs.
- Assemble the Evidence index, `Source:` snapshot and inline `E1`/`E2` citations.
- Classify claims as verified, observed, inferred, assumed or proposed.

## Report Layout

Use [the report layout](references/report-layout.md) and its checklist for every report.
Use the [exposure report flow](references/report-layout.md#affected-resource-inventories)
to prioritize mitigation and locate affected resources. For incident
diagnosis, lead with the measured symptom and its Timeline when supported. Preserve citations
and qualifications from the supporting detail. Reassess the ranking on every revision.

**Rank findings before graphs on every revision**, even after a pass. Review the full
thread, corrections, workspace Report tab, conversation and panels separately. Use the
prior pass only as a baseline. Apply these steps even when explaining a review plan.

1. [Account for every material claim](references/reference-completeness.md#review-the-opening).
   Preserve prior source and claim IDs. For each assertion, including corrections and
   demotions, record the evidence checked, independent verdict, decision (headline,
   supporting detail or omit) and reason. Keep superseded claims in the review record.
2. **Attribute high-confidence assessments in the Key findings bottom line.** Name the
   source, its conclusion and its confidence, even when disputing the conclusion.
   Separate the observed symptom, proposed mechanism and competing triggers. For example,
   a request gap alone cannot show that retries stopped or identify the cause. State
   what a later counterexample changes and what remains unverified.
3. Rank findings by impact, ability to distinguish explanations and effect on the next
   action. [Score each graph against its claim](references/reference-completeness.md#review-the-opening),
   including supporting and live alternatives. Promote stronger graphs or explain why
   the lead holds.

**When explaining or verifying a revised opening, state both failure conditions explicitly.
Passing link checks cannot override either failure.**

- Reject a summary-only update that leaves stronger evidence buried. Block delivery and
  publication until the finding and all its headline graphs precede navigation and remediation.
- Check local outputs, the composed page and the saved page against the same approved order.
  Block a reordered draft before writing. Reject a reordered read-back and fail
  publication verification. Identify the first mismatch, correct it within scope and recheck the read-back.

Tie [supporting detail](references/report-layout.md#supporting-detail) to inspected
evidence. Show the causal flow, alternatives, gaps and any remediation timeline separately.

- Mark each remedy proposed, implemented or validated and name its verification gate.
- Keep every opening claim's evidence IDs consistent with the detail.
- When restructuring, move text verbatim, link detail to moved graphs, renumber figures in
  reading order, regenerate selected formats and log the change in the continuation record.
- Measure the opening as a share of total Markdown lines (`grep -n`, `wc -l`), rendered HTML
  height or PDF pages. Record and report the result and any first-fifth overage in the
  validation gate.
- Keep revision notes below the title. Log changes in the continuation record.
  [Publish It](../publish-it/SKILL.md) owns page composition and version messages.

## Evidence Index

Apply [collection provenance and event evidence](references/collection-provenance.md) to
each evidence entry and to relevant cross-source events in report graphs.

- Start the Evidence index with the canonical `Source:` snapshot: investigated repository or
  resource, requested scope, exact inspected commit or source version, observation time or
  data window, investigation mode, what was inspected or executed, and what remains untested.
  Verify revision identity and pin code links to the inspected commit. Keep findings first,
  with relevant limitations beside them.
- Place linked evidence identifiers (`E1`, `E2`) beside material claims, with a matching
  index entry: for code, the repository-relative path, line range, and commit-pinned URL; for
  other sources, the object identity, retrievable reference, and version, timestamp, or query
  scope. Cite only sources actually inspected; disclose unavailable provenance.

## Reference completeness

Follow [the reference-completeness contract](references/reference-completeness.md) before
report delivery and pass its helper gate for every delivered Markdown, PDF and HTML artifact.
Resolve selected report formats through the [delivery contract](../investigation-delivery/references/delivery-contract.md#report-formats) first. Disabled formats skip their tooling and checks; evidence and graphs pass in every selected output.
Inventory every material incident, investigation, backing chat, conversation and cross-report
evidence reference at its point of use: reconciliation prose, coverage tables and evidence-index
entries all count. A working link elsewhere, attachment hash or report-title link never satisfies
an unlinked occurrence. Return an occurrence table giving each unresolved location and
its exact source-derived URL or file/fragment target, or explicit unavailable provenance.
"The link exists" and a pointer elsewhere do not supply that destination; authored-link
matching is not navigation acceptance. Register source-derived identities and visible aliases, review the full
source for omitted references, and retain occurrence-level diagnostics and separate unique-target
counts. Unavailable provenance and unverified navigation remain explicit incomplete results.

## Evidence Discipline

- Distinguish verified source findings, observed runtime behavior, inferences, assumptions,
  and proposed designs. Code, schemas, migrations, or class names alone do not prove deployed
  configuration, active execution, customer behavior, or a production defect.
- Trace the relevant paths and consumers before drawing behavioral conclusions; do not
  generalize from one field, filename, screen, or legacy artifact.
- Bound negative findings by the scope examined, stated as the concrete scope actually
  searched rather than a template; an empty search is not proof of universal absence. Record unresolved questions and the evidence needed to answer them.
- Keep connectivity evidence separate from behavioral evidence: a successful sample proves
  access to that object only.
- Tie diagram captions to the same evidence identifiers; mark current versus proposed
  relationships and keep unverified relationships in adjacent text, not depicted as
  implemented flows.

## Data Pattern Graphs

Include evidence-backed diagrams of relevant flows, hierarchies and dependencies alongside
the measured patterns. Diagramming Style owns their visual construction and checks.

When Pyroscope profiles support a finding, apply the
[profiling evidence contract](references/profiling-evidence.md) before delivery:

- Render the inspected profile's saved stack as a flame graph beside that finding, with
  matching static light and dark variants under Diagramming Style. Preserve caller/callee
  nesting; state each share against the whole sampled profile and never sum a frame with its
  ancestors. A percentage table, self-time bar chart or dashboard link does not replace it.
- Keep its caption to the measured takeaway and causal limit, linked to the evidence
  identifier. Put the datasource, selector, profile type/units, window, limits and rendering
  provenance in that identifier's Evidence index entry, not the caption.
- If stack data or rendering is unavailable, state the gap beside the finding and mark the
  visualization incomplete; never invent frames or substitute a schematic.

- Every reported data pattern must be supported by an evidence-backed graph: trends,
  spikes, recurrence, flapping, state transitions, distributions, comparisons, and
  correlations. One graph may support several claims when each pattern is clearly visible.
  Tables, prose, links to dashboards, and architecture or code-flow diagrams do not replace
  data graphs.
- In each output put the graph beside its claim or link from there to its headline graph.
- Use time series for trends and spikes, timelines for recurrence and flapping, and
  distribution or comparison plots for variation across resources. Zoom in on brief
  events obscured by the full window.
- Cite the claim's inspected evidence. Identify gaps and distinguish missing data from
  observed zero. Mark unsupported patterns unverified. Never invent points or infer
  absence from unavailable data.
- For flapping or recurring alerts, always include the complementary graph pair defined by
  Diagramming Style's [flapping-alert graphs reference](../diagramming-style/references/flapping-alert-graphs.md);
  that reference owns the pair's visual specification, and this skill owns that the pair
  exists and matches the alert-state and metric evidence.
- Run the [graph coverage review](references/report-layout.md#graph-coverage-review)
  before delivery and after evidence changes.

## Common Rationalizations

- "The table shows it." Every pattern needs a visible graph.
- "It crossed the threshold." Only saved alert-state history establishes firing.
- "Nothing came back." Bound negative findings by the search scope.
- "The name says it all." Code and schema names alone cannot prove deployment,
  execution or a production defect.

## Red Flags

- Findings, remediation or the graphs that prove them buried below process history, or a
  preamble above the report title.
- An opening that states a candidate or a correlation more strongly than the detail does.
- A material claim without a linked evidence identifier, or an identifier whose index entry
  does not resolve to the cited revision.
- A `Source:` snapshot missing the inspected revision, data window, or untested remainder.
- A pattern section whose graph is missing, mismatched with its table, or replaced by prose.
- Connectivity evidence presented as behavioral evidence.
- Unverified relationships drawn as implemented flows in a diagram.

## Verification

- [ ] The opening follows [the report layout](references/report-layout.md) and passes its
      checklist in every delivered format.
- [ ] The Evidence index opens with a complete `Source:` snapshot and pinned revision.
- [ ] Each identifier resolves to its intended entry; paths and line ranges match the pinned
      revision; citations support their adjacent claims, consistently in every delivered
      format.
- [ ] Reference completeness passes for every delivered artifact and every material occurrence;
      source provenance, structural link matching and browser acceptance are distinguished.
- [ ] Verified, observed, inferred, assumed, and proposed statements are labeled as such.
- [ ] Negative findings state the scope examined; unresolved questions are recorded.
- [ ] Every pattern claim maps to a visible, evidence-matched graph, and flapping-alert
      reports carry the required graph pair.
