# Grafana Assistant findings and graphs

Use this in the full-cross-source evidence mode for the linked Grafana Assistant
investigation. The [mode contract](full-cross-source-report.md) defines the
allowed sources, incident identity, and prerequisite access checks.

## Resolve and read the investigation

- Read the exact incident's Assistant reference and verify its workspace URL and
  canonical investigation ID against the incident record. The workspace URL may
  contain a chat ID. Match both IDs on the investigation detail and use the
  canonical investigation ID for the installed CLI's evidence, narrative, and
  tool-call commands. Check the installed help before choosing command arguments.
- Retrieve the report spec, narrative, panel evidence, and corresponding tool
  inputs and results read-only. Inspect the panel IDs cited by material findings.
  Use the panel's tool-call ID to recover full inputs when the evidence listing
  truncates a query. Keep raw tool output private and publish bounded findings.
- Run the configured Grafana context check first. If the initial context lacks a
  permission, an already authorized user OAuth context on the same verified
  stack may provide the missing read access. Verify and pass the context
  explicitly. Preserve the host authentication settings and report unresolved
  permission or evidence gaps. Never launch or resume Assistant on a read request.

## Reconcile and reproduce

- Identify which graphs support onset, intermediate interventions, mitigation,
  recovery, or a competing hypothesis. For each included panel retain panel ID,
  source link, datasource UID and type, exact query, filters, units, time range,
  timezone, step or statistic, caps, errors, and the resulting series coverage.
  Identify any narrowed scope or equivalent query model and why it is comparable.
  Where a relevant baseline is available, use an equivalent interval and
  aggregation on the same source. Keep gaps as gaps.
- Re-run important metrics through the host's approved read path. Keep account,
  tenant, datasource and region within authorized scope. Resolve and set a
  permitted Region before every regional read, including CloudWatch reads
  through Grafana. Avoid embedding credentials, raw SQL payloads, or private
  identifiers from tool results.
- Compare the Assistant's claims to the returned samples and human evidence.
  Distinguish total database load from non-CPU load, averages from sampled
  counts, and instance-level signals from tenant or customer impact. Use the
  verified units and values when the Assistant rounds or mixes series. Keep an
  earlier telemetry onset, documented impact, the confirmed blocking window,
  and investigation duration separate.
- Integrate verified findings and material discrepancies in Root Cause, the
  chronology, relevant graphs, and the evidence-quality section. Preserve the
  supported duration unless the evidence changes a qualifying endpoint. Report
  claims that remain attributed to the Assistant and unavailable or unreproduced
  evidence. Use fixed, source-linked chart snapshots in Markdown/PDF.

## Add datasource-backed graphs on explicit request

A published Grafana Page may add an explicitly requested interactive companion
to the fixed review. Apply the [publication handoff](publication-handoff.md).
Build the live panels in the host's Page source. Keep the PDF and the report's
evidence, conclusions, and incident windows fixed. Ordinary publication uses
the frozen report without adding live queries.

- Import only graphs with a verified datasource, a reproducible read-only
  query, and a permitted viewer audience. Use the installed Grafana Pages SDK,
  named bindings in its supported schema, and the plugin's native frontend model.
  Keep stable panel attribution and depict the verified incident windows by
  default. A rolling current view is separate and clearly labeled. If provided,
  use bounded refresh controls and pause automatic refresh when hidden.
- Confirm both the read-back with the explicit datasource and the rendered
  Grafana Page actually return samples. A direct API query can succeed while the
  frontend omits a required query-mode field and returns no data. For CloudWatch
  Metric Search in Builder mode, verify the installed plugin's mode fields
  and exact dimensions before publishing. Do not label unavailable data zero.
  Show loading, empty, and query-error states without substituting a live graph
  from an unrelated datasource.
- Check incident and rolling views, when present, in the exact built revision.
  Verify actual plotted data, units, timestamps, filters, source attribution,
  mobile legibility and refresh behavior. Read back the published page,
  datasource bindings, chart code, and fixed PDF. Report which panels worked
  under the tested viewer permissions and which were left as snapshots or
  unavailable.
