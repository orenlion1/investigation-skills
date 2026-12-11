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

The renderer gives Markdown headings stable fragment IDs and creates an **In this report**
menu before the first top-level level-two or level-three heading. The menu links to those
headings in report order and uses the same IDs as direct section links. Repeated headings get
unique suffixes, and explicit evidence anchors keep their original IDs. A report that already
includes an **In this report** paragraph followed by heading links retains its authored menu.
Verify that the menu links resolve in both the local export and any portable HTML package.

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
Destination packaging, uploads and hosted read-back stay with that owner.
