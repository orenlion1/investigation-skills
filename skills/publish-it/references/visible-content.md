# Verify visible content

Run before publishing and on the saved revision. Compare every tab and subsection against
the approved source at narrow and wide widths. Record expected paragraphs, table rows,
charts and captions, controls and destinations before editing. Only outer Evidence sections
start closed. Their first expansion must expose the underlying content immediately.
Keep child groups initially open, then remember independent user choices across toggles
and tab switches. A disclosure with only closed child headings fails this check.

Use [the browser check](../scripts/check_report_visibility.mjs) for interactive HTML and
Grafana. Import checkReportVisibility and run it with frame.evaluate(checkReportVisibility,
plan) in the report frame after data settles. Use a fresh frame for each independent initial
state. Each plan entry specifies an optional tab selector, a unique toggle selector and a
nonempty content array scoped to that section. Each content check gives a selector and
exact positive visible count from the source, plus optional text or href. For example:

```json
[{"tab":"#report-tab-2","toggle":"#ownership > button","content":[
  {"selector":"#teams tbody tr","count":4,"text":"Operations"},
  {"selector":"#breakdown svg","count":1},
  {"selector":"#breakdown a.source","count":1,"href":"#source-1"}
]}]
```

Use an isolated report document. Inventory all native summaries and expanded-state buttons,
including resource trees and controls inside widgets. Require one plan entry per control.
Count visible body elements only. A summary, heading or wrapper around closed children
cannot satisfy the check. Exercise default and filtered states with separate complete plans.
Repeat on the published revision before recording success.

Open parents before testing children. Check first expansion, collapse and reopen. Verify
keyboard activation, linked arrivals, sibling independence and actual chart pixels separately.
Scope tab CSS to the tablist and scope filter buttons to their own container. Compare
computed tab borders, selected underline, font weight, padding and focus across the set.
For native Confluence controls, perform the same reader checks using supported controls.
For static outputs verify every group is visible, with working destinations and no clipping.

Stop before publishing on a missing or unverifiable result. Keep the last published
revision live. Check the saved version again after publication. If it fails, identify
the affected revision and prior verified version, report the gap and use an authorized
correction or restoration. Never assume publication automatically rolls back.
