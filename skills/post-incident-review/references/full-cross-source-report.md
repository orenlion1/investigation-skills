# Full cross-source report contract

Use this contract for the `full-cross-source` report mode. The saved questionnaire or direct request supplies the channel and analysis scope; follow the main skill's artifact-name precedence and evidence safeguards.

Analyze Slack channel `<channel ID>` across all accessible history, including thread replies, and correlate it with the linked Grafana incident and Grafana Assistant investigation.

## Slack collection

1. Resolve the channel ID to its exact channel name. If the channel cannot be resolved or accessed, stop and report the reason.
2. Derive the Grafana incident name from the resolved Slack channel name. Remove the `incident-YYYY-MM-DD-` prefix, convert the remaining hyphen-separated slug to a human-readable title, preserve known acronyms, and normalize the separator after the leading client acronym or name. Example: `#incident-2026-08-23-exampleco-slow-job-processing` becomes `ExampleCo - Slow Job Processing`. Use this derived name to locate the Grafana incident and require an exact normalized title match; do not select a merely similar incident.
3. Inspect the channel's Bookmarks and extract the URL from the bookmark named `Grafana Incident`. If bookmarks are inaccessible, do not guess: use the exact channel-derived incident name to find the matching Grafana incident or investigation, then use its `Overview URL` only after verifying the exact normalized title match. State which source supplied the incident URL.
4. Hyperlink every reference to the Grafana incident using the verified incident title as the link text. For example, render `[ExampleCo - Slow Job Processing](https://example.invalid/source)`, not `Open incident`, `Grafana Incident 1025`, a bare URL, or another generic label.
5. Detect Jira issue keys in Slack messages, Grafana notes, remediation, follow-up work, evidence, and timeline events. Resolve each key to its canonical Jira browse URL and verify the ticket title from Jira or a trustworthy Jira link unfurl in Slack. Hyperlink every reference and format its link text exactly as `<ticket title> [<Jira ID>]`; for example, `[Investigate incident Gateway requests piling up in IIS [<Jira ID>]](https://example.invalid/source)`. If the title is inaccessible, use `[<Jira ID>](https://example.invalid/source)` and state that the title could not be read. Do not emit an unlinked Jira key, invent a title, or guess a Jira URL.
6. Retrieve every accessible page of channel messages and thread replies. Inspect material [Slack screenshots](slack-screenshot-evidence.md). Do not treat a partial page, search sample, or capped result as the complete history. Deduplicate messages by Slack timestamp.
7. Find messages from the Grafana bot in which `@Service Account: extsvc-grafana-assistant-app` added a note. Extract the linked Grafana investigation URL and summarize the bot's root-cause and other substantive notes in a dedicated `Grafana bot notes` section. Clearly label these as automated findings rather than human-confirmed evidence. Do not confuse the investigation link with the Grafana Incident link.

## Grafana investigation evidence

Apply the [Assistant evidence and live graph contract](grafana-assistant-evidence.md)
for identifier resolution, panel reproduction, and an explicitly requested live Page companion.

8. Use `gcx` read-only with the verified stack context. First run `gcx config check --context <context>` and stop if the context is invalid, offline, or points to an unexpected stack. Pass the verified context explicitly on every gcx command. When the first context lacks permissions, follow the same-stack OAuth checks in the Assistant evidence contract. Preserve the current context.
9. Follow the Grafana investigation link. If the workspace UUID is not accepted by `gcx assistant investigations get`, list investigations over the incident date range with `--include-legacy`, match the exact channel-derived incident title, and use the returned canonical investigation ID. Do not choose a merely similar incident.
10. Retrieve the canonical investigation detail, narrative, and tool calls. Record the investigation ID, state, incident `Overview URL`, incident start, declared time, resolution time when present, severity, hypotheses, causal chain, recommendations, and evidence gaps.
11. Identify the investigation panels supporting the root cause and extract their exact datasource, query, time range, step, result summary, panel reference, cap, truncation, timeout, and data-gap warnings. Never hide a query limit or failed tool call.
12. Re-run the important deterministic panel queries with purpose-built gcx commands and structured output. When the investigation supplies a relevant expression, reproduce the incident signal and a comparable baseline using that expression and its actual datasource. Do not impose a gateway/concurrency signal on an unrelated incident. Report the live read-back values rather than relying only on the Assistant narrative.
13. Build a single chronological incident timeline across Slack and Grafana. Normalize timestamps to one explicitly stated timezone and include, when supported by evidence: first symptom, first human report, Grafana detection, incident declaration, investigation creation and bot notes, major hypotheses or decisions, mitigations, recovery verification, and resolution. Label every event with its source (`Slack`, `Grafana incident`, `Grafana investigation`, `Grafana query`, or the permitted linked record such as `Jira`/`Confluence`) and link to the source when a stable URL is available. When timestamps or event descriptions conflict, show the conflict and source attribution rather than silently choosing one.
14. Apply the [shared visualization contract](report-visualizations.md). Render a source-linked vertical action timeline and an incident-specific failure-propagation graph, plus a Slack activity trend from the same classified messages used for statistics. Integrate Slack actions, Grafana lifecycle events and permitted linked Jira/Confluence/change events into one canonical chronology; a dense action ledger may supplement its milestone view. Preserve actor, scope, action state, observed outcome, source and timestamp provenance, including later reports of earlier work, retractions and conflicting timestamps. Operational incident-versus-baseline charts are conditional on relevant deterministic data; disclose unavailable queries without inventing a replacement. For text-only output use Mermaid timeline/flow diagrams and compact chart-data summaries. The shared contract defines page framing, comparison diagrams, captions and visual QA.
15. Do not expose patient identifiers, case IDs, person IDs, request IDs, correlation IDs, or full tenant GUIDs from raw logs. Summarize only the minimum non-sensitive evidence needed to establish the failure mode and blast radius.

## Analysis rules

Apply [critical evidence reconciliation](critical-evidence.md) before causal synthesis and after evidence updates. Carry material release/provenance allegations and their supported dispositions into Root Cause, chronology and visualizations; a later resolution summary does not replace the complete claim history.

16. Count unique messages from human commenters only. Exclude bots, apps, automated messages, system events, channel-join notifications, and duplicate records.
17. Treat a message as substantive when it contributes information, analysis, a question, a decision, or a proposed action. Exclude emoji-only responses, acknowledgements, greetings, and other social-only messages.
18. Include only commenters with at least two substantive messages. Use **Investigation participants** in the report header for their total and list each qualifying commenter by display name with their substantive-message count, ordered from highest to lowest count. Break ties alphabetically.
19. Identify and concisely summarize the three most prominent discussion topics, based on message frequency and sustained participation. Do not invent a third topic when fewer than three are supported by the evidence.
20. Extract the incident's root cause from the combined Slack and Grafana evidence. State the confirmed failure mode separately from any unresolved deeper trigger. Do not treat an automated conclusion as human-confirmed without corroboration.
21. Present remediation as separate temporary recovery, permanent corrective action, follow-up, and preventive mitigation bullets. Clearly state when an action was only proposed or tracked rather than implemented.
22. Report `INVESTIGATION DURATION` immediately below `ROOT CAUSE` using the same callout treatment. Apply the [investigation-duration contract](investigation-duration.md): actual Slack channel creation to the earliest human-supported complete causal explanation, after checking later evidence. Keep initial symptom recognition, technical findings and resolution separate. Present concise elapsed time, local endpoints/timezone and descriptive evidence links; retain calculation checks internally. Missing endpoints remain `Not established`.
23. State the earliest and latest Slack timestamps analyzed, unique messages reviewed, thread coverage, pagination status, channel-derived incident name, incident-title match result, incident-URL source, Jira-link resolution status, investigation-duration provenance, timeline timezone, gcx context, canonical investigation ID and state, Grafana query windows, query caps, truncation, failed inputs, and data gaps. Do not include a generic `Limitation` line. If an observed issue materially makes the result incomplete, label the result partial and report the specific issue under `Coverage warning`.

## Required response structure

Begin the response exactly with:

`Analyzed Slack channel <channel name>`
`Root cause: <one-sentence summary of the confirmed failure mode and unresolved deeper trigger>`

`Investigation duration: <elapsed wall-clock time from exact Slack channel creation to human-supported complete causal explanation, with both timestamps; or not established with the specific missing evidence>`
- `Root-cause identification evidence: <qualifying human Slack message or sequence with stable links and corroboration>`
- `Bot-note handling: <whether a Grafana-bot claim was independently corroborated and whether it was excluded as the endpoint>`

`Grafana incident: [<verified incident title>](https://example.invalid/source)`

`Remediation:`
- `Temporary recovery: <action and verified outcome>`
- `Permanent corrective action: <implemented fix, tracked work, or none confirmed>`
- `Follow-up: <review, report, ticket, or meeting>`
- `Preventive mitigation: <implemented or proposed detection and prevention>`

`Evidence:`
- `<human-confirmed Slack observation>`
- `<deterministic Grafana observation>`
- `<recovery verification>`

`Grafana bot notes:`
- `Investigation: [Open investigation](https://example.invalid/source)`
- `Automated root-cause note: <concise summary>`
- `Other automated findings: <concise summary, if present>`

`Grafana investigation evidence:`
- `Context: <verified context>`
- `Canonical investigation: <ID> (<state>)`
- `Incident signal: <onset, early average, peak value, and peak time>`
- `Prior-day comparison: <average, peak value, and peak time>`
- `Direct incident evidence: <bounded summary and query cap>`
- `Blast radius: <bounded cross-tenant summary and query cap>`
- `Incident timeline: <important detected, declared, recovery, and resolved timestamps>`

`Cross-source incident timeline:`
`<integrated vertical action timeline with source labels, actors, action states, results and links; dense action ledger if useful; Mermaid for text-only output>`

`Failure propagation:`
`<graph or Mermaid flowchart>`

`Grafana log-derived trend:`
`<relevant incident-versus-baseline graph with query provenance, or explicit unavailable-data gap>`

`Slack activity trend:`
`<communication activity chart with explicit binning, classification, timezone and coverage; separate from operational telemetry>`

`Investigation evidence gaps:`
- `<unprofiled incident-relevant resources or dependency signals>`
- `<deployment or release evidence not queried>`
- `<tenant attribution, caps, truncation, timeouts, or data gaps>`

`Investigation participants: <qualifying human count>`
1. `<display name> - <substantive-message count>`

`Top discussion points:`
1. `<topic and concise summary>`
2. `<topic and concise summary>`
3. `<topic and concise summary, only if supported>`

`Analysis details:`
- `Channel-derived incident name: <derived name and exact normalized match result>`
- `Incident URL source: <Slack bookmark or exact-matched Grafana Overview URL>`
- `Jira link resolution: <ticket title [Jira ID], title-verification source, canonical browse URL, or explicit title-access gap>`
- `Investigation duration provenance: <channel creation source; qualifying human Slack message or sequence and stable links; bot-note corroboration status; complete-cause endpoint and earlier diagnostic milestones>`
- `Slack date range: <earliest through latest timestamp>`
- `Unique messages reviewed: <count>`
- `Thread and pagination coverage: <details>`
- `Grafana query provenance: <context, datasource, query windows, step, and rolling interval>`
- `Timeline provenance: <normalized timezone, source labels, source links, and any timestamp conflicts>`
- `Exclusions: <bots, automation, system events, duplicates, and non-substantive messages>`

Add `Coverage warning` only when a specific observed limitation materially makes the result partial.
