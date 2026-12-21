# Grafana Notebooks publication

Use this workflow for an explicitly authorized Grafana Notebook. Resolve the stack, organization
and Notebook UID from an existing viewer link before updating. Use the supported Notebook
editor on that stack. Verify the audience and data source access separately. A copied link
preserves the Notebook's access controls. Preserve the saved evidence cutoffs, apply the
[required reference preflight](../SKILL.md#required-reference-preflight) to the authored
content, and use verified archive links for cited files. Check any live query against the
saved evidence and [graph coverage](graph-coverage.md).

Apply the [timeline contract](timelines.md) to each event sequence and verify the rendered result.

## Add heading links

Use Markdown headings in rendered text cells. On versions supporting Markdown heading anchors,
write a table of contents near the top or add named Markdown links next to sections. For example:

```markdown
- [Next steps](#next-steps)
- [Evidence](#evidence)

## Next steps
```

Grafana derives the fragment from rendered heading text by trimming and lowercasing it,
removing punctuation other than hyphens and underscores, and replacing each whitespace
character with a hyphen. Letters and numbers can be Unicode. For example, “Sun & Wind
Assessment” yields `#sun--wind-assessment`. Repeated slugs are disambiguated in document
order with `-1`, `-2` and subsequent available suffixes across rendered cells. Use distinct
heading titles where practical and recheck links after any rename or reorder. A same-cell
link can prefer a local heading with the same base slug. Use the ordinary unprefixed fragment
in Markdown links, even when the rendered DOM id starts with `notebook-heading-`.

In viewer mode, activate each link and copy the resulting Notebook URL to share the section.
Preserve the Notebook's path, organization and relevant time-range parameters before the
fragment. Check a cross-cell link, a duplicate heading if present and a copied URL in a fresh
viewer tab. Verify they land on the expected visible heading and keep the intended Notebook
and viewer context. Review the saved Notebook and record which section URLs were verified.

Notebooks are version-dependent. When the deployed renderer does not support heading links,
use the built-in outline if available and pair the normal viewer URL with the exact heading
name. Record the deep-link limitation. If the caller requires a direct section link, report
that requirement as unresolved on that stack. Use the supported Markdown renderer and keep
its sanitization enabled.

See [Grafana Notebooks](https://grafana.com/docs/grafana/latest/visualizations/notebooks/) and
the upstream [heading renderer tests](https://github.com/grafana/grafana/blob/245bff35ca89776c537c1ed55b659210c4298789/public/app/features/notebook/scene/layout-notebook/cells/MarkdownCell.test.tsx).
