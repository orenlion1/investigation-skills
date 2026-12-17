# Slack-only report contract

Use this contract for the `slack-only` report mode. The saved questionnaire or direct request supplies the channel and analysis scope; follow the main skill's artifact-name precedence and evidence safeguards.

Analyze the Slack channel supplied with this prompt as either a channel ID (for example, `C0123456789`) or an exact channel name (with or without `#`) using only the installed Slack plugin. Require exactly one input channel. Resolve an ID to its exact channel name; resolve a name to its exact channel ID. If the input is missing, inaccessible, archived and unreadable, or matches more than one channel, stop without guessing and report the specific resolution failure. Do not use Grafana, Jira, web search, local caches, or any other evidence source.

Collect every accessible page of channel messages and every thread reply. Inspect material [Slack screenshots](slack-screenshot-evidence.md) through the Slack plugin. Deduplicate by Slack timestamp, resolve human display names, preserve stable Slack links, and report pagination, thread, or access gaps. Exclude patient identifiers, case or person IDs, request or correlation IDs, full tenant GUIDs, secrets, and message text that is not needed to support the analysis.

Create a concise, executive-ready PDF at `output/pdf/<incident-slug>-slack-incident-review.pdf`. Apply the [PDF verification workflow](incident-questionnaire.md#4-render-and-verify-the-artifacts), including visual inspection, link checks, and text extraction.

Apply the [shared visualization contract](report-visualizations.md), which describes the reusable visual system without requiring a historical PDF. Render its source-linked vertical timeline, incident-specific failure-propagation diagram and Slack activity chart; do not substitute prose or tables for these three visuals. Integrate only Slack-supported actions and attributed automated status/notes, retaining actor, scope, proposed/approved/executed/verified state, result and source link. A dense action ledger can supplement the milestone view. External links in Slack do not authorize reading Grafana, Jira, Confluence or change systems in this mode. Historical references may inform formatting only; do not reuse their incident data. Use the shared contract for callouts, duration tables, comparison panels, contributor/topic summaries and full-page visual QA.

Apply [critical evidence reconciliation](critical-evidence.md) using Slack alone. Preserve material claims, scoped corrections and retractions in Root Cause, timeline and diagrams; update every affected projection on refresh without reading linked external systems.

Include only Slack-supported facts:

1. Incident name: derive it from the exact channel name by removing `incident-YYYY-MM-DD-`, converting the slug to a readable title, preserving known acronyms, and formatting a leading client name or acronym as `<Client> - <Title>`.
2. Date: use the date encoded in the channel name and state the channel creation timestamp with timezone.
3. Root cause: state the confirmed proximate failure mode separately from any unresolved deeper trigger. Require corroborating human-authored Slack evidence. Treat automated causal claims as hypotheses. Distinguish app-delivered, explicitly attributed human commander updates from Assistant-generated analysis, and corroborate their human account with other human evidence. If Slack does not establish a cause, say so.
4. Investigation duration: apply the [investigation-duration contract](investigation-duration.md), using actual channel creation and the earliest complete human-supported causal explanation in Slack. Do not end at initial symptom recognition or an incomplete proximate observation. Present concise elapsed time, local endpoints/timezone and evidence links; verify arithmetic internally. Missing endpoints remain `Not established`.
5. Remediation: separate temporary recovery, permanent corrective action, follow-up, and preventive mitigation. Label each action as implemented, verified, proposed, or unknown; do not invent owners, tickets, or outcomes.
6. Evidence: list the minimum human-authored Slack observations that support the root cause, impact, remediation, and recovery. Attribute automated notes separately and never present them as human-confirmed.
7. Timeline (Slack only): build the required vertical Slack-only timeline, normalized to one stated timezone. Include channel creation, first symptom or report, key hypotheses or decisions, root-cause identification, mitigation, recovery verification, and resolution only when supported. Link each event to its Slack message; explicitly mark unavailable links.
8. Qualifying human commenters and stats: count unique human-authored messages after deduplication. A substantive message contributes incident information, analysis, a question, a decision, or a proposed action; exclude bots, apps, service accounts, system events, join notices, emoji-only responses, acknowledgements, greetings, and other social-only messages. Qualifying commenters have at least two substantive messages. Show the qualifying human total as **Investigation participants** in the header. State total human messages, total substantive human messages, total qualifying commenters, and for each qualifier list display name, substantive-message count, total-message count, thread-reply count, and percentage of all substantive human messages. Sort by substantive count descending, then display name alphabetically.
9. Top discussion points: report up to three topics ranked by substantive-message frequency and sustained human participation. For each, give the supporting message count, participant count, concise summary, and representative Slack links. Do not invent a third topic.

PDF structure:

- Title and header metrics from the [report template](report-template.md). State review completeness and reasons in `COVERAGE AND METHOD` and in the handoff.
- INCIDENT NAME AND DATE
- ROOT CAUSE
- INVESTIGATION DURATION
- REMEDIATION
- EVIDENCE
- SLACK-ONLY TIMELINE
- FAILURE PROPAGATION
- SLACK ACTIVITY TREND
- QUALIFYING HUMAN COMMENTERS AND STATS
- TOP DISCUSSION POINTS
- COVERAGE AND METHOD

In `COVERAGE AND METHOD`, state the supplied input, exact resolved channel name and ID, channel permalink, earliest and latest Slack timestamps analyzed, unique messages reviewed, top-level and thread-reply counts, pagination and thread coverage, timezone, exclusions, bot-note handling, and every cap, truncation, failed input, or data gap. Mark the report `Degraded` when a material field or source page is unavailable. Do not add unsupported incident-system links or generic limitation boilerplate.
