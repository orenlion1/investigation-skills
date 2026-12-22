# HTML report generation

Investigation Delivery owns local HTML generation and its verification, including reports
that are never published. Resolve effective output choices and themes through
[Profile Manager](../../profile-manager/references/profile-store.md#report-formats) and the
[delivery contract](delivery-contract.md#report-formats) before dependency setup. Do not
copy setting defaults here. A selected format does not authorize publication.

Generate the selected HTML from the canonical content shared by all selected outputs, or
reuse verified HTML from that same content. Keep source revision, evidence window and
accounting cutoff frozen when rendering existing findings. Never reuse stale same-name
output or overwrite a collision. An HTML-only input requires no delivered Markdown/PDF
companion. For a PDF-only source without canonical text, inspect and faithfully convert it
with suitable PDF tooling; disclose conversion limitations and verify the derivative.

## Appearance

Resolve `HTML theme` from the saved task/profile under
[Profile Manager's contract](../../profile-manager/references/profile-store.md#html-theme).
Generate and validate one separate export per owner-resolved theme.
Pass each individual theme to the helper with `--theme`; never pass the whole list to a
single invocation. Resolve a theme suffix for each output and keep each receipt with its
variant through packaging and attachment inventory. An explicit scalar still selects one export.
The helper's omitted `--theme` retains system-following output; callers must pass resolved themes.
The fixed modes set the page color scheme and theme-aware picture selection, so a light export
uses light diagrams even in a dark browser, and vice versa. System mode retains media queries.
No JavaScript or browser storage is needed. Fixed mode supports single `prefers-color-scheme`
source conditions; unsupported compound theme conditions fail rather than selecting a guessed image.
Images without theme variants retain their original bytes; inspect their readability in the chosen mode.

Keep existing exports and frozen report source intact. For an explicitly requested additional
variant, resolve a descriptive `light` or `dark` suffix through Workflow Artifact Naming.
Record the theme and input/output hashes in its receipt. Verify fixed modes under both host
preferences, and system mode under each, checking canvas colors, selected pictures and captions.

## Generator

Author [Telemetry first](../../report-authoring/references/report-layout.md#opening-section)
in the shared source. HTML stacks the graph, caption and Timeline in authored order, including
in portable packages. The renderer preserves section order and never guesses a signal or
moves existing evidence.

Author Key Findings, Next Steps and Evidence as level-two headings, with supporting
sections under Evidence. Use the Token Usage metadata line with Last Updated, omitting
unavailable token totals from the header. The renderer replaces legacy contents navigation
with three fragment links styled as tabs. Key Findings opens first. Verify keyboard access,
cross-panel citations, unique anchors and full print visibility without scripts.
Use independent native disclosures with visible fragment permalinks throughout all
three panels, nesting by heading level. Start nested disclosures open. Check real body
content after one click and again after reopening each section at wide and narrow widths.
Use the [visible content gate](../../publish-it/references/visible-content.md) on local and
portable reports. Keep the # link on the final title line with 8px inline-start padding
and no intervening whitespace. Measure open and closed sections at 320, 390 and 1280px.
Verify duplicate labels resolve separately,
links reveal closed ancestors, toggling one sibling leaves others unchanged, and print
shows every section in local and portable exports.

The ranked Next Steps table renders one shareable link per remediation row. Put an explicit
`<a id="remediation-apply-stopgap"></a>` in the first cell of a saved action to give that row a
stable identity across edits. The renderer puts the ID on the row and respects an existing
self-link. For legacy Markdown without explicit row anchors it derives a fallback from the action
label rather than the row number or rank. Verify each row link in the delivered HTML and PDF.

For [Report Authoring's Timeline](../../report-authoring/references/report-layout.md#timeline),
use the [shared timeline style](../../publish-it/references/timelines.md). The renderer
embeds [the shipped CSS](../../publish-it/assets/timeline.css) only for recognized
chronologies. It checks the first top-level table under a level-two or level-three
heading named Timeline or ending in “timeline” or “timeline and interpretation”.
Use a populated table with these columns in order.

1. `Time (UTC)`, `Time (zone)` with the actual zone, `Time`, `UTC` or `UTC in <period>`.
   Retain the date and timezone beside the timeline if absent from the header.
2. `Event`, `Observation` or `Observed event`. Start with the bold source label from
   Report Authoring. Unclassified legacy observations keep their text and a slate
   marker. The helper never infers an actor from a link or an action from prose.
3. Optional `Chart` or `Limit`. Keep other details and citations in the event.

The same markup works for a private print intermediate when PDF alone is selected.
Check the time and event text, source colors, chronology caption and every linked
row in each selected output. Verify the mobile layout and page breaks in print.

The renderer highlights the row reached by a direct link.
A chart cell with only a local Markdown image renders a keyboard-operable
**Show chart** disclosure. A chart link stays visible. Use links for full-size or
theme-paired figures and keep findings and citations in the event cell. The portable
HTML download preserves these controls and embeds supported images. For a native
Confluence page, keep the chart link or native media next to the event.
Plain timestamps link to their rows in this export. Formatted content and
authored links stay intact. Row IDs follow event order, so use evidence IDs for citations.
Check the timeline links, timestamp wrapping, causal figure captions, verdict cells and gap
lists at narrow and full widths. Use ordinary themed figures, Markdown tables and lists for
the supporting sections. The renderer
does not derive causes, verdicts or actions from text.

Use Python 3.10+ with [pinned Markdown rendering dependencies](../scripts/requirements.txt),
installed through `python -m pip install -r skills/investigation-delivery/scripts/requirements.txt` in a
compatible user-scoped virtual environment. No PDF runtime is needed for HTML generation.
The helper uses the [markdown-it-py token and rendering API](https://github.com/executablebooks/markdown-it-py/blob/master/docs/using.md).
Resolve the title, slug and `.html` output through Workflow Artifact Naming before running:

```sh
python skills/investigation-delivery/scripts/generate_html.py --title 'Investigation title' --theme light --output /resolved/REPORT-slug-light.html
```

Supply the canonical content on stdin using a structured process input, keeping private content
out of command arguments and shell interpolation. This internal Markdown representation does
not require a `.md` report file. If Markdown is also selected, `--source /resolved/REPORT-slug.md`
reads its saved bytes instead; the HTML must share its directory so relative links stay valid.
With stdin, author relative links for the resolved output directory. Output creation is exclusive;
regeneration writes to a newly resolved staging location, never over an existing artifact.

The renderer preserves tables, fenced code, links, image paths, captions and safe empty evidence
anchors (`<a id="E1"></a>`), figure wrappers and theme-aware `picture`/`source`/`img`
markup. Figure URLs and attributes are allowlisted; scripts, event handlers, inline styles and
unsupported source lists fail before output creation. Headings receive deterministic unique IDs. Raw executable HTML and
unsupported HTML markup fail before output creation; convert unsupported formatting faithfully
and disclose any derivative, rather than silently dropping content. No URLs are fetched and no
remote scripts, fonts or style sheets are added. The JSON receipt records canonical input and
HTML SHA-256 hashes; it is generation evidence, not reference or browser acceptance.

## Validate local delivery

Keep linked diagrams and cited local assets in their verified relative layout. This is a
portable HTML-plus-assets package, not a promise that one file embeds every image. Run
[Report Authoring](../../report-authoring/SKILL.md) on selected HTML, and visually check
readability, tables, every diagram and adjacent caption, internal anchors and external
references. Read back the generated bytes, selected theme and source/hash receipt. A render
or hash match alone is not reference or browser acceptance.

For separately authorized publication, hand the verified HTML, its receipt and linked
assets to [Publish It's packaging workflow](../../publish-it/references/html-packaging.md).
Page composition and hosted read-back stay with Publish It. Doc Storage owns file archives.
