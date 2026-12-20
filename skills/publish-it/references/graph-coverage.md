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
  --layout chart-layout.json --bindings pages.bindings.json
```

Example reviewed inventory for one live chart and one static fallback

```json
{
  "reviewed": true,
  "graphs": {
    "traffic": {
      "source": "E1 panel 4", "mode": "live",
      "windows": {"event": {"from": "2026-01-02T01:00:00Z", "to": "2026-01-02T02:00:00Z"}},
      "target": {"datasourceUid": "metrics", "query": {"expr": "sum by (zone) (up)", "range": true}}
    },
    "history": {
      "source": "E2 figure 3", "mode": "static", "reason": "Historical source retired",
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
