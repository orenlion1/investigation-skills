# Investigation report layout

Assume the reader stops after the first fifth of the report. The opening section must carry
the conclusion, what to do about it, and the graphs that show it; everything else is
supporting detail a reader can reach by link.

## Opening section

Use **Telemetry first** by default for incident diagnosis. For a CVE or other
affected-resource investigation, follow the [exposure report flow](#affected-resource-inventories).
Use exactly three top-level report groups after the title and metadata, in order:
**Key Findings**, **Next Steps**, **Evidence**. Omit the “In this report” menu.
Use tabs in interactive HTML and Grafana, initially showing Key Findings. In Markdown,
PDF and print, show all three as ordered headings. Nest remaining supporting sections
under Evidence, preserving IDs, references and the source order within each group.
Apply the same grouping to exposure reports, with Proposed mitigation in Next Steps
and resource inventories in Evidence. Follow [Publish It](../../publish-it/SKILL.md)
for hosted layouts. Refresh Last Updated for each revision without changing the
investigation date or cutoff. Omit unavailable token totals from the header and
retain the limitation in Evidence. Preserve verified totals including zero. Omit report
generation duration throughout, including legacy “Original report took” fields.

Give every subsection a unique, stable destination and a visible permalink, including
nested subsections. Preserve existing IDs and aliases on edits. Use deterministic suffixes
for repeated titles. In every interactive group, let readers open and close each subsection
independently. Keep findings and actions expanded initially and collapse only outer Evidence
subsections. Keep nested content open. Verify visible body content on first expansion
and reopening using the [visibility checks](../../publish-it/references/visible-content.md). Keep the link separate from the toggle. Opening a link selects the tab and
reveals the target and ancestors. Verify keyboard and pointer operation in each group.
For Markdown use linked headings and matching explicit anchors where supported. For
PDF preserve internal links and named destinations. Print every section expanded.
Verify the saved destination for each link, including repeated and nested headings.

Before drafting or revising, rank candidate findings across sources, including explanations
absent from the current report. Attribute source confidence separately from verified findings.
Split the observed symptom, failure mechanism and initiating trigger. A weak link to one
trigger must not bury strong evidence of a different mechanism. Rank by
how directly the evidence measures the reported impact, distinguishes explanations or
changes the next decision. Recency and the order in which sources arrived carry no weight
on their own. Record the decision in the [opening review](reference-completeness.md#review-the-opening).
Evaluate the evidence for each finding separately from the order of findings. Compare
the current lead graph with every material alternative, even if the text stays the same.
Use the strongest graph or complementary pair first. Choose live, linked or static rendering
after judging evidence value. Keep the saved comparison accessible.

When the lead changes, move its measured finding, comparison, graphs, captions, caveats and
citations together. Move displaced observations below the current findings with their
original windows and corrected links. Check for a stale lead in every rendered output.

1. **Title and metadata.** Use the incident title alone in the report title and first heading.
   Put the incident ID and its link in metadata or evidence. Add a current-status line only
   when it changes what the reader should do. Leave dated status updates in their timeline.
   Preserve existing heading IDs on editorial revisions. [Token Usage](../../token-usage/SKILL.md)
   owns the metadata line.
2. **`## Key Findings`, starting with a `**Bottom line.**` paragraph.** State what happened,
   what the evidence shows, what is still unproven, and the state of remediation, with
   evidence identifiers.
3. **Headline telemetry.** Lead with the measured symptom. Use a numbered `###` finding
   heading, at most one comparison line, then each figure immediately with its complete caption. When comparable data exists, summarize
   baseline, incident and recovery values in one short line with units, windows and
   citations. Label missing intervals. Keep paired graphs together.
4. Link the headline graph to the [Timeline](#timeline) in Evidence when chronology
   matters. Follow the graph with the remaining numbered headline findings.
5. **`## Next Steps`.** Keep one linkable section in the opening after the headline evidence.
   Put the ranked table first with the columns `Remediation`, `What it addresses` and `Status`.
   Give each proposal one row with its priority and owner. Preserve reviewed priority and
   within-priority order. Label stopgaps and record action status and the verification gate
   in the relevant row. Follow the table with the production change status and any distinct
   investigation follow-up checks in dependency order. Fold repeated actions into their ranked
   rows. Keep the
   heading when there are no proposals and state the status. Use `next-steps` for a new
   section ID. When consolidating existing sections, preserve the current Next Steps ID
   and keep the retired remediation ID on the ranked table where supported. Assign every row a
   stable action-based `remediation-<action>` ID. In Markdown put an empty anchor in the first cell,
   and use an ordinary link to that ID if readers receive the Markdown directly. Keep the ID when
   you edit the wording or reprioritize or reorder the row. Verify each selected output lands on
   the intended action.
6. **`## Evidence`**, starting with the **`### What the evidence shows` table** with the columns `Question`, `What the evidence
   shows` and `Status`. `Status` uses the evidence labels from the skill entrypoint (verified,
   observed, supported, candidate, unverified) and names the limit that applies.
7. **One closing paragraph** linking each supporting section. Include a direct link to
   [Timeline](#timeline) when present.

For a source-only investigation without telemetry, lead with the strongest supported finding
and its relevant flow or evidence. Omit unsupported figures and events. If expected data is
unavailable, state the gap and keep the remaining checks and proposals.

Keep the status line to the present state. Aim for two sentences in the bottom line and
one decision per table row. Move full queries, reproduction steps and collector history
to linked detail. Keep the result, scope, uncertainty, verification gate and citations visible.

## Affected resource inventories

Use these consecutive sections when the primary decision is which exposure to mitigate and
who owns the affected resources:

1. **Key findings.** Lead with the highest-priority exposure and its evidence. Put the
   compact environment matrix here, titled **CVEs by environment** for a CVE report.
   Match its priority groups and order to Proposed mitigation, and link each group to its
   action row. Count distinct flagged resources per finding and environment, and calculate
   the fleet total separately. Record counting
   rules and coverage in the evidence detail. Keep material qualifications beside the
   finding, including limits on verified deployment, version or reachability.
2. **Proposed mitigation.** Put the action table directly after Key findings. Give each row
   a priority, suggested owner, proposed action and verification gate. State action status
   when known. Link the action to its affected resources or the evidence that bounds its
   applicability.
3. **Affected resources by team and service.** Put ownership totals, the interactive
   **Team → Service line → Service** breakdown and service detail directly after
   Proposed mitigation. Base ownership on verified tags and document any name-based inference.
   Record explicit owner assignments alongside the observed tag status. Provide resource IDs
   and linked evidence at the detail level. Reconcile the matrix, ownership totals and detail
   rows to the same frozen inventory and cutoff.

Put expanded deployment, repository, artifact and advisory evidence after the ownership
breakdown. Measure the opening through Proposed mitigation. In a revised layout, order the
navigation to match the sections and preserve existing anchors and citations.

Use [the inventory visualization profile](../../diagramming-style/references/graph-profile.md#environment-and-ownership-inventories)
for the matrix, chart and drilldown. Retain the static breakdown in formats without
interactive controls.

## Timeline

When the evidence establishes a sequence of material incident events, include one `### Timeline`
in Evidence. Use a dated UTC event table as in the skeleton. Keep the date
beside the table for a single day and include dates in the time column across midnight.
Preserve precision and intervals. For an existing `## Incident timeline`, retain its anchor.

Apply the [post-incident timeline style](../../publish-it/references/timelines.md)
to every event history, including infrastructure and remediation. Use the table as
the source for a vertical visualization. Begin each event with an explicit bold label
such as `**Slack**` for a human Slack action, `**Incident status**` for a lifecycle
change, `**Automated investigation**` for a machine note or `**Record**` followed
by the specific source name for other evidence. Preserve the actor, action state,
result and source link. Mark unavailable evidence explicitly. Keep unclassified
records neutral. Do not apply this layout to metrics, durations or ranked actions.

- Select the turning points, typically five to eight. Put one observed event per row,
  ordered by time, with a short bold label, one consequence or measurement if known,
  and linked evidence. Show symptoms, alert transitions and measured recovery here.
  Link a material intervention to its [remediation timeline](#remediation-timeline)
  entry or section. Keep the action history there, with no duplicate narrative.
  Link dense sequences to a focused chart or appendix. Keep other environments, prior
  incidents and the investigator's activity in their own detail sections.
- State sampling gaps and ambiguous order beside the affected events. Keep explanations
  and competing hypotheses in mechanism and uncertainty. Stop a causal chain where
  evidence runs out. Never infer a trigger from the first log or recovery from closure.
- Match events to [Diagramming Style's event overlays](../../diagramming-style/references/event-overlays.md).
  Keep the corresponding graphs and link to them from the timeline. An event list shows
  order only. It cannot establish elapsed spacing, metric shape or causation.
- When several events have distinct chart evidence, add an optional third column named
  `Chart`. Link to the specific report figure or time-bounded source view with a label
  that describes the metric. Leave cells blank when no chart supports that event. Keep the
  observation and its citations in `Event` so the chronology remains readable on its own.
  Link to the figure's caption when several events share a plot or the figure has both
  light and dark variants. Keep the full chart in the finding it supports. A cell may
  contain a single small local Markdown image for an event-specific chart. Standalone
  HTML lets readers open it in place, while other formats can show it or link to it.

## Supporting detail

Lead with the full finding, then the following four sections where applicable. Link to
them from the relevant opening finding or proposal. Skip empty sections. Keep graphs and
source analysis beside the claims they support. Use the same sections in every selected
format and keep citations in the text even when a diagram includes evidence labels.

Follow with remaining pattern evidence, source analysis, next checks, remediation detail,
scope, timing and coverage. Retain the [Report Continuation](../../report-continuation/SKILL.md)
record, resume checkpoint and dependency inventory, then the Evidence index, appendices,
delivery and accounting, and token usage details.

### Causal flow

When a multi-step mechanism or branch explains a finding, show the supported path from
input through the failing operation to the observed consequence. Name the component and
operation at the failure point. Include downstream branches only where observed. For a
code-review finding, distinguish the inspected revision from the deployed path. If only
the source path is known, label its scope in the caption and keep runtime impact open.

Use [Diagramming Style](../../diagramming-style/SKILL.md) for notation, themes and visual
checks. Keep each arrow traceable to evidence in the caption or adjacent text. Stop at
the last established link. Put candidate triggers in Alternatives checked, never draw
causal arrows from timing alone. Where only a symptom is known, describe the missing
link under Evidence gaps. Retain measured graphs independently.
Use a finding-specific title or caption to name the operation the diagram explains.
When a diagram has small labels, include full-size links for the delivered theme variants
alongside its inline view. Preserve the caption and citations next to the diagram.

### Alternatives checked

Summarize each material alternative evaluated by
[Investigation Reasoning](../../investigation-reasoning/SKILL.md) in one row. Name the
prediction, the verdict (**Supported**, **Contradicted** or **Unresolved**) and the
decisive observation or blocked check with its scope and linked evidence. Include
counterevidence. Missing coverage leaves a candidate unresolved. Keep the detailed
test and provenance in the linked analysis. Link open questions to Evidence gaps.

### Evidence gaps

List only unknowns that affect a decision. For each, name what is missing, the conclusion
it blocks and the smallest observation that would resolve it. Cite the attempted check
or identify unavailable provenance. Keep the limitation next to the affected claim too.
Leave collection history and routine access failures in coverage unless they change a
verdict. A proposed check does not authorize additional access.

### Remediation timeline

When there are dated response actions, use a separate UTC table with the same precision
and citation rules as the [incident timeline](#timeline). Label each action by its
evidenced stage, such as **Requested**, **Applied**, **Rolled back** or **Validated**.
Separate requests, deployment, execution and verification. Link to the measured outcome
and the validation gate. An alert closing or a recovery after a restart cannot establish
a durable fix. Keep undated proposals in Next Steps and investigator activity
in the continuation record. Retain intervention markers on relevant graphs.

## Rules

- **Keep prose decision-focused.** Give each paragraph or bullet a job: state a finding,
  explain its impact or uncertainty, specify an action or verification step, or point to
  evidence. Before rendering, remove dated status lines already covered by the timeline,
  statements that repeat a heading, chart, caption or table, and routine process narration.
  Move required report metadata to its designated line. Keep decision-relevant status,
  scope, qualifications, actions, citations and text alternatives. When removing a repeated
  claim, retain its evidence link with the surviving claim.
- **Nothing new in the opening.** Every sentence and table row restates a finding or proposal
  recorded in the detail, with the same evidence identifiers and the same qualification. A
  candidate stays a candidate; a correlation stays a correlation.
- **Choose the headline graphs by what they prove.** Show the reported symptom first.
  Distinguish a measured mechanism from an unconfirmed trigger. A pattern whose graph stays in the detail
  gets a row in the evidence table that links to its figure.
- **A moved graph leaves a cross-reference.** The detail section that owned the graph links
  to its figure in the opening. A flapping-alert pair moves as one unit with its caption;
  [Diagramming Style](../../diagramming-style/references/flapping-alert-graphs.md) owns its
  pairing and placement.
- **Raw listings go in an appendix.** A table that lists one row per alert, pod, request or
  similar record, and runs past about eight rows, moves unchanged to an `## Appendix: <subject>`
  section after the Evidence index. The section that cites it keeps a one-sentence summary of
  what the rows show and a link to the appendix. Use an appendix link, not a Markdown footnote:
  the HTML generator and Confluence do not render footnotes. Tables that carry the argument
  (the remediation and evidence tables, short comparisons) stay where they are.
- **Keep only useful text beside visuals.** Follow Diagramming Style's
  [guidance for self-explanatory visuals](../../diagramming-style/references/diagramming-style.md#self-explanatory-visuals).
  Retain evidence links and material qualifications when tightening a caption.
- **Number figures in order of appearance.** When restructuring an existing report, record
  the old-to-new numbering in the continuation record.
- **Hold the opening to the first 20%.** Measure where the opening ends in each selected
  format (line position against total lines for Markdown, rendered page height for HTML, page
  count for PDF) and record the figures in the validation receipt. The Markdown ratio is a
  source-length proxy, not rendered-layout acceptance. When required visuals make 20% unreachable,
  keep the bottom line, first visual and the selected flow's decision tables inside the
  first fifth and record the overage. Preserve required graphs, captions, Timeline and
  validation checks.
- **Preserve wording in layout-only revisions.** Update figure numbers, cross-references and
  the record of the restructure. Apply the concision rules when editing the prose. Save the
  prior files before replacing them and regenerate each selected format from the revised source.

## Skeleton

This skeleton shows Telemetry first. Use the [exposure report flow](#affected-resource-inventories)
for the corresponding section order in a CVE or affected-resource report.

```markdown
# <Report title>

<verified metadata including Last Updated Month D, YYYY, without report generation duration>

<optional current status, when it affects a decision>

## Key Findings

**Bottom line.** <what happened; what the evidence shows; what is unproven; remediation state> [E1](…)

### 1. <Measured symptom>

<optional baseline, incident and recovery comparison with units and times> [E4](…)

<a id="figure-1"></a>

<figure or required pair and complete caption>

<remaining numbered headline findings with their figures and captions>

## Next Steps

| Remediation | What it addresses | Status |
|---|---|---|
| <a id="remediation-apply-stopgap"></a> **P0 · <owner> applies the stopgap** | <symptom> | Observed once [E2](…) |
| <a id="remediation-test-fix"></a> **P1 · <owner> tests the fix** | Candidate cause: <cause> | Proposed, pending <gate> [E3](…) |

<current production change status>

- <Distinct check and evidence that would confirm or refute it> [E4](…)

## Evidence

### What the evidence shows

| Question | What the evidence shows | Status |
|---|---|---|
| What caused it? | <measured fact> [E4](…) | Verified for <scope>; not <limit> |

See the [Timeline](#timeline), [causal flow](#causal-flow), [alternatives](#alternatives-checked),
[gaps](#evidence-gaps) and [response actions](#remediation-timeline).

### Timeline

<UTC date> · [<measured signal>](#figure-1)

| Time (UTC) | Event | Chart |
|---|---|---|
| <timestamp> | **Record** · <source> · **<change observed>.** <measurement> [E4](…) | [<metric during onset>](#figure-1) |
| <timestamp> | **Record** · <alert source> · **<alert fired>.** <observed state> [E5](…) | |

### Supporting detail

<full finding with linked evidence and headline figure references>

### Causal flow

<numbered themed figure with descriptive alt text>

**Figure <n>.** <mechanism, evidence for the links and scope limit> [E6](…)

### Alternatives checked

| Candidate | Verdict | Evidence |
|---|---|---|
| <prediction> | Unresolved | <bounded check and missing observation> [E7](…) |

### Evidence gaps

- **<unknown>.** <decision blocked> [E7](…). <smallest next check>.

### Remediation timeline

<UTC date> · [Measured outcome](#figure-1)

| Time (UTC) | Event |
|---|---|
| <timestamp> | **Record** · <change log> · **Applied.** <observed action and target> [E8](…) |
```

## Graph coverage review

Review each finding and supporting section for comparisons, recurrence, and other data
patterns. Include evidence added during follow-up, particularly counts and classifications
in screenshot or attachment cross-checks, transcript reviews, and related-incident sections.
These comparisons qualify even when they appear only in prose and the report already has a
timeline. Match each pattern to the figure that displays that comparison.

Record the counted unit, sample window, categories, and denominator when available.
For each telemetry figure, read the actual query, transformations and display settings.
Explain any likely misreading beside the figure without waiting for a reader to ask.
For related graphs with different units or populations, use a short **Graph / What it
measures** table. Link the scoped Explore view and supporting Assistant conversation
separately when available. Check the links, scope and time range on read-back.

For example, an extrapolated counter increase can be fractional. With a 30-minute
lookback evaluated every minute, one event can produce about 30 positive samples.
The strip shows overlapping windows and cannot establish outage duration. A positive-only
filter can leave blanks both for zero increases and missing scrapes. Distinguish counts
of affected series from failure totals and fleet pools from a verified site pool.
State when the mapping is uncertain. Apply only the limits supported by the actual query.

For a screenshot comparison, show the count of reviewed images by visible symptom and, when
supported, by period. Cite the inspected source and disclose any inaccessible attachments.
Count distinct incidents only when the evidence can link and deduplicate the images to events.
When evidence supports a qualitative comparison only, describe the observations and the
missing data for a quantitative figure.

When a cross-check bears on a timeline entry, annotate the entry and link to the comparison
figure and its source evidence. A verified incident match requires evidence of incident
identity. Label a date-range overlap and a shared visible symptom as such, and preserve the
counted unit and denominator. If the capture time is unknown, use a callout beside the
entry without plotting the image at the incident start time. Keep causal uncertainty
visible. Follow [Diagramming Style's event overlays](../../diagramming-style/references/event-overlays.md)
for positioning and rendering the annotation.

Recheck the mapping after refreshing evidence or revising the report. In every selected
format, inspect the rendered figures and verify their values, timing, and populations
against the cited evidence and any accompanying table. If a figure lives in another section,
confirm that the cross-reference lands on it. Apply Diagramming Style's theme, caption,
rendering, and visual verification requirements, and record any missing graph or failed
render explicitly.

## Checklist

- [ ] The report opens with its title; no preamble sits above it in any format or publication.
- [ ] Where telemetry exists, the symptom graph follows the bottom line and links to
      the applicable Timeline under Evidence. Headline figures precede Next Steps.
- [ ] Key Findings, Next Steps and Evidence appear in order. Verify Last Updated and
      remove legacy contents menus, report generation time and missing token placeholders
      from the header. Check the printed output includes every group.
- [ ] Every opening claim and table row matches the detail in wording strength and citation.
- [ ] Each causal arrow is supported within the stated scope. All graph themes and captions
      pass Diagramming Style checks.
- [ ] Each material alternative has a verdict and evidence. Decision-changing gaps identify
      the blocked conclusion and the next check.
- [ ] Incident and remediation timelines match cited timestamps and chart markers, retain
      gaps and distinguish applied actions, measured outcomes and validated fixes.
- [ ] Each moved graph has a cross-reference in its detail section; figures are numbered in
      order of appearance.
- [ ] Raw row listings sit in an appendix, each with a summary and link where it is cited.
- [ ] The opening's end position is measured and recorded for each selected format.
