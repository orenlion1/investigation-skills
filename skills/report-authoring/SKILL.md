---
name: report-authoring
description: "Structures and verifies an investigation report before delivery: a key-findings-first layout with a proposed-remediation table and headline graphs, the Evidence index and Source snapshot, E1/E2 citations, verified-versus-inferred labels, bounded negative findings, and evidence-backed data pattern graphs. Use when writing, restructuring, citing, or checking an investigation report."
---

# Report Authoring

## Overview

Check every investigation report and its diagrams before delivery. This skill owns the
layout, Evidence index, `Source:` snapshot, citations, evidence labels, bounded negative
findings and graph coverage.

[Diagramming Style](../diagramming-style/SKILL.md) owns visual styling, theming, captions and
rendering checks. Name and apply that owner when returning a graph-change plan or result;
this skill owns that the graphs exist, match the evidence and sit where the layout puts them.

## When to Use

- Assembling the Evidence index and `Source:` snapshot for an investigation report.
- Placing or verifying `E1`/`E2` citation identifiers beside report claims.
- Checking a report's evidence discipline, citations, or graph coverage before delivery.
- Deciding whether a finding is verified, observed, inferred, assumed, or proposed.
- Writing a new investigation report, or restructuring one so its key findings, proposed
  remediation and graphs come first.

## Report Layout

Use [the report layout](references/report-layout.md) and its checklist for every report.
Use the [exposure report flow](references/report-layout.md#affected-resource-inventories)
to prioritize mitigation and locate affected resources. For incident
diagnosis, lead with the measured symptom and its Timeline when supported. Preserve citations
and qualifications from the supporting detail. Reassess the ranking on every revision.

**Reopen graph selection before checking layout.** On new evidence, a publication update
or a request to reconsider the lead, score the individual graphs against each claim, including
supporting, newly available and live views. Do this even with an unchanged heading, unchanged
data or a passing opening, link and query check. Record the [fresh comparison](references/reference-completeness.md#review-the-opening)
and promote stronger graphs. If the choice holds, explain why. A prior pass is a baseline
only. Never skip reconsideration or use the previous approval to veto a new ranking.

**When explaining or verifying a revised opening, state both failure conditions explicitly.
Passing link checks cannot override either failure.**

- Reject a summary-only update that leaves stronger evidence buried. Block delivery and
  publication until the finding and all its headline graphs precede navigation and remediation.
- Check local outputs, the composed page and the saved page against the same approved order.
  Block a reordered draft before writing. Reject a reordered read-back and fail
  publication verification. Identify the first mismatch, correct it within scope and recheck the read-back.

Use the [supporting detail](references/report-layout.md#supporting-detail) to show the
causal flow, alternatives checked, evidence gaps and a separate remediation timeline
where applicable. Keep each section tied to the inspected evidence.

- Each remediation row says whether it is proposed, implemented or validated, and names the
  gate that would confirm it.
- Every opening claim, however short, carries the same evidence identifiers as the detail it
  restates.
- When restructuring, move text verbatim, link detail to moved graphs, renumber figures in
  reading order, regenerate selected formats and log the change in the continuation record.
- Measure the opening as a share of total Markdown lines (`grep -n`, `wc -l`), rendered HTML
  height or PDF pages. Record and report the result and any first-fifth overage in the
  validation gate.
- A revision or publication note never goes above the title. Record what changed in the
  continuation record, and hand page composition and the version message to
  [Publish It](../publish-it/SKILL.md), which owns both.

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
- Place each graph beside the claims it supports, in every delivered format: in that
  claim's section, or as a headline graph in the opening with a linked cross-reference from
  that section, as the report layout sets out.
- Choose views that expose the claimed pattern: time series for trends and spikes, event
  or state timelines for recurrence and flapping, and suitable distribution or comparison
  plots for variation across resources. Add a focused view when a full-window graph hides
  short events.
- Link the same inspected evidence used by the claim; identify missing coverage and
  distinguish missing data from observed zero. If evidence cannot establish a pattern, label
  it unverified rather than inventing points or implying that an empty or unavailable result
  proves absence.
- For flapping or recurring alerts, always include the complementary graph pair defined by
  Diagramming Style's [flapping-alert graphs reference](../diagramming-style/references/flapping-alert-graphs.md);
  that reference owns the pair's visual specification, and this skill owns that the pair
  exists and matches the alert-state and metric evidence.
- Run the [graph coverage review](references/report-layout.md#graph-coverage-review)
  before delivery and after evidence changes.

## Common Rationalizations

- "The table already shows the numbers." Tables, prose, and dashboard links do not replace
  evidence-backed data graphs; every pattern claim needs a visible graph.
- "The peak is above the threshold, so the alert fired." Outcomes come from saved alert-state
  history, independently of the peak; a peak proves magnitude, not firing.
- "Nothing came back, so it doesn't exist." An empty search bounds a negative finding to the
  scope examined; it never proves universal absence.
- "The class name says it all." Code, schemas, and names alone do not prove deployed
  configuration, active execution, or a production defect.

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
