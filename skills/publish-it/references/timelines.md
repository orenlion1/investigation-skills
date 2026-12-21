# Publish a source-linked timeline

Use the post-incident review style for **each** event chronology, including incident,
infrastructure and remediation timelines. Preserve the author's section boundaries
and anchors. Never turn a measurement series, duration table or ranked action plan
into an event history. Apply this on first publication, a targeted restyle and
every subsequent update. Honor the selected outputs and existing write authority.

## Read the events once

Inventory the saved sections and their ordered events before composing any surface.
Reuse that ledger for every view. Keep each event's stable identity, date, timezone,
precision or interval, reported-at distinction, actor, source type, scope, action,
state, observed result, caveats, chart references and evidence links. Preserve
unknowns, conflicts, retractions and simultaneous events. Group undated records
separately. Keep a request distinct from execution and closure distinct from recovery.
Never classify an event from a URL or invent a missing measurement or attribution.

## Visual contract

Show a thin pale-blue vertical spine between a narrow, right-aligned timestamp column
and the event text. Align a circular marker to the first line of each event. Start the
text with a visible source label, then show actor, action, result and linked evidence.
Place limits beside their event. State the timezone and explain that spacing shows
order only, independent of elapsed time. On small screens move the time above the
text, keeping the spine on the left. Let long labels and links wrap.

| Source label | Marker and label | HTML row class |
| --- | --- | --- |
| Slack (human action) | Blue | `timeline-human` |
| Grafana incident or Incident status (lifecycle change) | Orange | `timeline-status` |
| Automated investigation (machine-authored note) | Teal | `timeline-automated` |
| Record (other evidence, for example a change log) | Slate | `timeline-record` |

Keep the actual source name visible. A human update relayed by an app remains human.
Use slate for unclassified records and retain the original wording. Never rely on
color alone. For dense histories, present key milestones and keep the full linked
ledger available in the same section. A plain table, screenshot or link alone is
insufficient.

## Render the selected view

- **Grafana Pages** and **HTML** use [the shared stylesheet](../assets/timeline.css).
  Use the active host color scheme, or the selected fixed export scheme. Keep the
  table semantic and borderless. Render reviewed text as escaped content and use
  supported links. Port the CSS into the Page's own styles, without bundling report
  files. Keep existing row IDs and heading permalinks. Example markup for one row
  follows. Use real evidence destinations in the delivered view.

  ```html
  <table class="report-timeline">
    <caption>12 March · UTC · Spacing shows order only.</caption>
    <thead><tr><th>Time</th><th>Event</th></tr></thead>
    <tbody>
      <tr id="restart-request" class="timeline-human">
        <td><a href="#restart-request">09:14</a></td>
        <td><strong class="timeline-source">Slack</strong> · Operations requested a restart.
          Execution unverified. <a href="#E1">E1</a></td>
      </tr>
    </tbody>
  </table>
  ```

- **PDF** uses the same print layout or an equivalent vector drawing from the ledger.
  Preserve selectable text, link rectangles and bookmarks. Keep a marker with its
  event, repeat time context on continuation pages and stop the spine at page
  boundaries. Expand charts for print or retain their visible links. Inspect the
  actual PDF for splits, lost colors, clipping and hidden evidence.
- **Grafana Notebooks** use rendered Markdown text cells. **Confluence** uses
  native rich text and links. Prefer a supported vertical visualization or verified
  existing inline figure with the linked text alongside. If the host strips styling,
  use a visible circular marker for each native block and a vertical rule or
  connector between blocks. Keep the time first and the source label in bold.
  Use supported source colors where possible. For example, render the following as
  separate lines using Markdown hard breaks or equivalent native paragraphs.

  ```markdown
  12 March · UTC · Spacing shows order only.

  ● 09:14 · **Slack** · Operations requested a restart. [Request](#request)\
  │\
  ● 09:19 · **Incident status** · Response began. [Record](#response)
  ```

  Keep links clickable outside any image, code block or diagram. Check the saved
  viewer for missing glyphs, stripped line breaks and inaccessible media. If even
  this layout cannot render, preserve the linked chronology, identify the exact
  limitation and report visual parity as incomplete. Never bypass sanitization,
  upload an attachment or enable another format to work around it.

## Verify each surface

Before writing and on exact read-back, compare every timeline and its event order,
timestamps, source labels, action states, results, limits, anchors and destinations
against the ledger. Check the expanded ledger too. Run the normal reference and
graph checks. Inspect the rendered markers, connectors, wrapping and evidence links
in both supported themes and at narrow and wide widths. Check PDF page breaks
separately. Record each surface's revision, representation, verified links and
any fallback or unavailable viewer check. A successful build or matching text
cannot establish visual parity.
