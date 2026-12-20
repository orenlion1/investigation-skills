# Dashboard evidence on a published page

Before composing, inventory every material graph from the reviewed evidence, including graphs
grouped together in a saved figure. Decide per graph, destination and intended reader. Verify
the actual host, renderer, integration, access and authorized query scope. Never grant new
access, embed credentials, expand filters or start a fresh investigation to make a graph work.

1. Use a live graph when supported. Otherwise use a supported data-source-linked chart
   that renders the source data for the reader. A dashboard hyperlink alone cannot do this.
2. When neither works, show the saved static graph inline with its period, source link,
   units, caption and limitation. If inline media are unavailable use a verified accessible
   link directly to the static figure with its caption. Record why the fallback was needed.
   Never treat missing implementation or a mismatched query as a capability limitation.
3. Keep the frozen evidence alongside refreshable charts. Place headline graphs under their
   finding, label both forms, expose all comparison windows and distinguish data gaps,
   positive-only series and errors from measured zero. Viewer-time results cannot revise
   the saved conclusions. Preserve time zone, sampling, dimensions, transformations and
   caveats. If a reader's query fails, keep static evidence readable and explain the gap.

## Explain the measurement

Reopen the source review on every revision, even after a passing check. Preserve the
host's approved finding order, source attribution, corrections, confidence and causal
limits. A graph cannot establish a stronger conclusion than its reviewed finding.
If the source or a counterexample changes the ranking, return it to the author for
reassessment before writing. Keep verified Explore and conversation links distinct.

Read the actual query, grouped labels, transformations and display filters. Explain the
measurement beside each graph without waiting for a reader to ask. For related graphs
use a **Graph / What it measures** table to distinguish units and populations. For
example, a counter increase may be fractional through extrapolation. One event in a
rolling window can produce many positive samples. Strip width cannot establish downtime.
Blank spans can hide filtered zeros or missing samples. Distinguish affected series from
events and shared resources from a verified site. Apply only relevant qualifications.

Use `--require-reading` for new and revised publications. In each reviewed graph supply
a `reading` object with the four nonempty strings below. In each corresponding layout
panel transcribe the visible caption, guide or table cells independently, using the same
fields. Match the approved wording after normalizing whitespace in both inputs. Repeat
for any saved fallback and on published read-back. The check detects missing or changed
explanations. Inspect proximity, visibility, evidence links and accuracy separately.
Legacy inventories without readings remain usable to audit historical bindings only.

## Check both versions

Run [check_graph_coverage.py](../scripts/check_graph_coverage.py) before the first write
and again on the exact published revision. Keep inputs private. Derive the reviewed inventory
from the source independently of the candidate. Keep it unchanged across checks. Use the
actual rendered panel configuration and bindings from each version. For hosts without
native JSON, normalize the page representation, including linked chart targets, to these
fields. Never fill missing page fields from the inventory. Use one check per shared set of
window controls. Check every group.

```sh
python3 skills/publish-it/scripts/check_graph_coverage.py --inventory reviewed.json \
  --layout chart-layout.json --bindings pages.bindings.json --require-reading
```

Example reviewed inventory for one live chart and one static fallback

```json
{
  "reviewed": true,
  "graphs": {
    "traffic": {
      "source": "E1 panel 4", "mode": "live",
      "reading": {
        "measure": "Reporting targets marked up", "population": "Grouped by zone",
        "window": "01:00–02:00 UTC", "limits": "Missing targets may have stopped reporting."
      },
      "windows": {"event": {"from": "2026-01-02T01:00:00Z", "to": "2026-01-02T02:00:00Z"}},
      "target": {"datasourceUid": "metrics", "query": {"expr": "sum by (zone) (up)", "range": true}}
    },
    "history": {
      "source": "E2 figure 3", "mode": "static", "reason": "Historical source retired",
      "reading": {
        "measure": "Requests per minute", "population": "All sites",
        "window": "Previous day, 01:00–02:00 UTC", "limits": "Site attribution unavailable."
      },
      "sha256": "3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a3a"
    }
  }
}
```

The layout contains the actual shared `windows` object and a `panels` object keyed by
graph ID. Each panel has its `mode` and `binding` key, or for static graphs a `sha256`
computed from the displayed or resolved figure bytes. Omit `--bindings` for static-only
groups. For `live` and `linked`, resolve the actual binding to its full query and source
configuration. The validator compares it exactly except for the display title. Include
resolved variables, intervals and transformations where used. Preserve unrelated panels.
An unavailable check or mismatch blocks the affected write or verified status. A passing
configuration check still requires inspecting rendered charts, reader access, both window
controls where applicable, refresh behavior, loading, empty and error states and static
fallbacks. Record unavailable viewer checks separately.
