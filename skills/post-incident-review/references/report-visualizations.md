# Incident report visualizations

Use this shared visual contract with the selected evidence-mode contract when
creating or refreshing a report. It applies to Markdown and rendered output;
formatting references never widen the permitted incident evidence sources.

## Select patterns from the evidence

Historical reviews demonstrate complementary patterns: vertical source-linked
timelines, action ledgers, causal chains, duration accounting, comparative signal
charts, Slack activity charts, contributor tables, and discussion-topic cards.
Adopt their visual grammar rather than their incident-specific facts, queries,
causal stages, counts, defects, or output paths. When the user supplies design
references, inspect every report's overview and its relevant full-size pages.
Record which patterns were selected and why in task-owned provenance. Reference
PDFs are optional design inputs, never runtime dependencies or incident evidence.
Do not require an external historical folder, copy its private reports into the
skill, or change those reports unless separately requested.

## Shared page and callout system

- Use Letter pages, generous margins, navy text, restrained blue/teal/orange/slate
  accents, and compact border-light tables. Preserve descriptive blue hyperlinks.
- Use one page-finalization frame: small uppercase running header, generated date,
  thin pale rules above/below the body, and centered page numbers. Reserve both
  zones before body layout; no decorative full-width color bars.
- Include investigation duration and **Investigation participants** in the title
  block of channel-backed reports. Use the same verified endpoints and qualifying
  human count as the body. Keep environment in Impact and report completeness in
  Evidence quality and the handoff.
- Put ROOT CAUSE below the title block and INVESTIGATION DURATION immediately
  below it. Use matching left-label/right-content callouts with short vertical
  accent lines of equal height and weight: blue root-cause label/orange accent,
  teal duration label/accent. Preserve unknown values explicitly. Place a compact
  SLACK CHANNEL callout beneath the duration using a slate accent and descriptive
  channel link; full-cross-source reports also show the verified incident link.
- Measure wrapping at the actual drawing font and size. Grow cards and rows to fit;
  keep headings with content and repeat table headers across page breaks. Keep
  numeric columns right-aligned to separate edges without crowding labels.

## One integrated action chronology

Build one canonical event ledger before drawing. Each event records the event
time and timezone, actor or unassigned actor, action, affected scope, action state,
observed result, evidence type, and stable source link. Distinguish execution time
from the later time an author reported it; if execution time is unavailable, label
the entry as reported-at. Keep untimed retrospective statements in a clearly
labeled group rather than assigning a fabricated place on the clock.

In full-cross-source mode, merge permitted Slack, Grafana, linked change, Jira,
and Confluence events into this ledger. Deduplicate mirrored status messages and
notes while retaining corroborating links. Separate automated analysis from app-delivered human commander updates; retain explicit human attribution and corroboration rather than classifying every app post as an automated hypothesis. In Slack-only mode, every evidence
link and event must come from the installed Slack plugin, including any attributed
bot/status event. Do not query the linked external systems in that mode.

Render a vertical timeline with a thin pale-blue spine, circular markers,
timestamps in a narrow left column, and actor, source/type, action and result on
the right. Use blue for human Slack actions, orange for incident lifecycle/status,
teal for automated investigation notes, and slate for other permitted records;
always print source labels so color is not the only distinction. Apply the same
style to any supporting infrastructure or remediation chronology. On narrow
screens move the timestamp above the event and keep the spine on the left.
In print, keep each marker with the event and repeat the time context after
page breaks. Follow the [publication handoff](publication-handoff.md#publish-and-verify)
for native viewer limits. Label detected,
declared, mitigated, recovered, and resolved milestones only when supported.
Space events for legibility and state that the spine is chronological, not an
elapsed-time axis. Link each event to its evidence. For dense histories, show key
milestones on the visual spine and retain a detailed action ledger alongside it,
both derived from the same event records; do not maintain conflicting source-only
timelines. A table supplements, rather than replaces, the graphical timeline.

Use explicit action states: proposed, requested, approved, executed, verified,
retracted, or unknown. Approval, a planned deployment, a successful pipeline,
service restart, client recovery, incident resolution and administrative closure
are different events. Retain failed interventions, corrected hypotheses, patch
retractions and timestamp conflicts with attribution. A ticket creation time is
not the time its described production action occurred. Duration accounting tables
may compare supported endpoints but must not substitute lifecycle duration for
investigation or customer-impact duration.

Use [critical evidence reconciliation](critical-evidence.md) for key-evidence updates. Derive claim-evolution panels, timeline events and causal-branch dispositions from the same reconciled claims. Include material allegations and their correction/retraction with authors, reported-at times and links; keep withdrawn hypotheses out of the solid causal path. Refresh every affected visual, caption and retained source together with Root Cause, even when the message set is unchanged.

## Causal and comparison diagrams

Draw an incident-specific left-to-right chain of rounded pale-blue boxes with
teal arrows and a pale-teal impact box. Measure each label before drawing; use
stacked rows or another readable layout if necessary. Dashed boundaries/links and
an explicit hypothesis label identify unconfirmed stages. Do not impose the
gateway/SendDirectly/red-banner chain from an unrelated incident.

Where it explains the evidence, add a compact configured-versus-observed or
before/after comparison, with the process/environment and source beneath each
observation. Correct configuration on disk does not establish effective runtime
configuration. A reported successful mitigation does not prove a deeper trigger.

## Two distinct time-series families

Treat [Slack screenshots](slack-screenshot-evidence.md) as source-linked observations.
A safe screenshot or a bounded summary with a permalink can supplement either evidence
mode. Preserve posted-at time separately from the screenshot clock. A screenshot
with unknown sample coverage cannot supply a deterministic operational baseline.

**Operational signal comparison (conditional).** Plot incident versus comparable
baseline only when relevant deterministic samples are accessible. State source,
context, datasource, expression/signal, units, exact windows, timezone, step,
aggregation/rolling interval and caps. Use blue for incident, slate for baseline,
an honest shared scale, and a non-overlapping orange peak annotation. Distinguish
source measurements from attributed summaries and disclose downsampling. A
missing query or unsupported baseline stays an evidence gap; never manufacture
samples, borrow an unrelated signal, or relabel Slack counts as telemetry.

**Slack activity (both channel-backed modes).** Plot substantive human messages
in blue and bot/app incident notes in slate using explicit, local-clock-aligned
bins, with timezone, messages-per-bin units, legend and peak annotation. Derive
the chart and contributor statistics from the same timestamp-deduplicated message
classification. Exclude system/join events and non-substantive human chatter;
state any further bot exclusions. A zero is valid only for a fully collected
interval with no qualifying messages. Inaccessible, partially covered or unknown
intervals are disconnected gaps. Caption this as communication activity; it does
not measure request volume, impact, service health or recovery.

For a full-cross-source review, retain a fixed chart snapshot with the panel and
query provenance in the archived report. Explicit requests for a live Page companion
follow the [Assistant evidence contract](grafana-assistant-evidence.md#add-datasource-backed-graphs-on-explicit-request).

Keep legends, ticks and annotations outside competing marks and within the body
frame. Include text interpretations, compact data summaries and source links in
Markdown. Retain editable diagram/data sources and reproducible report builders
as task-owned supporting artifacts under the naming contract when needed for
rehydration; do not rely on a disposable /tmp script. Do not add a plotting runtime
unless the chosen rendering path actually requires it.

## Supporting summaries and verification

Use contributor tables with distinct numeric columns and a stated denominator.
Topic cards can show ranked discussion themes, supporting counts/participants
when actually classified, and representative source links. Do not infer counts
from visual prominence. Keep implemented fixes separate from tracked/proposed
corrective actions and preserve evidence quality/open questions.

Validate the shared source data, ordering, timezone conversion, classifications,
counts, duration arithmetic, source labels and links before rendering. Verify
Markdown/PDF content and chart-data agreement. Render a whole-report overview,
then inspect every page at full rendering resolution: diagrams, label wrapping,
headers/footers, page numbers, axis units, legends, peaks, confidence markings,
table columns and link rectangles. Check page boxes, nonempty extracted text,
required sections and bounded text/annotations. Reject clipped labels, crossing
connectors, stray lines and missing page frames even if text extraction passes.
Stage and replace the owned report pair only under the questionnaire contract's
verification, rollback and indexing rules; index only verified supporting assets.
