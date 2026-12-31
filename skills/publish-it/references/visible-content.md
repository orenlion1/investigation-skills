# Verify visible content

Run before publishing and on the saved revision. Compare every tab and subsection against
the approved source at narrow and wide widths. Record expected paragraphs, table rows,
charts and captions, controls and destinations before editing. Only outer Evidence sections
start closed. Their first expansion must expose the underlying content immediately.
Keep child groups initially open, then remember independent user choices across toggles
and tab switches. A disclosure with only closed child headings fails this check.

For Grafana and interactive HTML, place each # permalink immediately after the last
title word. Use an inline link with no preceding whitespace or margin, 8px inline-start
padding and a word joiner before # to prevent wrapping on its own. Use section-link,
heading-permalink or section-permalink as the link class. Keep the chevron at the edge
independently. Never distribute the title and link with space-between.

Test at 1280 × 800, 390 × 844 and 320 × 640 CSS pixels in the report frame, including
long titles. The gate measures each tab and section heading from the document top in
viewport heights, accounting for any automatic scroll. A distance of exactly two viewport
heights is allowed. Anything farther blocks publication. Move each distant section to its own tab and retest.
Measure the default view and repeat with preceding sections expanded in source order.
Check that sticky controls never cover a target. Record both distances with the revision.

The gate measures the gap from the last line to the link content edge (8px ±0.5px) initially, expanded, collapsed and reopened.
Only a standalone timeline chart switch needs no heading link. Check the exact draft
and repeat on the saved revision. Missing, wrapped or misplaced links block publication
or verification. Preserve the last verified revision and report any failed read-back.
Native Confluence controls retain platform spacing.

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

For nested tabs, supply `tab` as an array of selectors from outermost to innermost.
For Grafana, supply each entry's `permalink` from the canonical published URL and stable
section ID. Compare the actual link with this independent expectation. For a fresh
section link or tab reload, mark the expected entry with `arrival: true`. The gate checks
the selected path and expanded heading before any click can mask a navigation error.
Run each arrival in a new viewer. Verify that the target is in view and the address
remains on the intended publication. Record `screens` and `expandedScreens` per heading.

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
