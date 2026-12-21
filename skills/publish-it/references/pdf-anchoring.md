# Render a PDF with section navigation

For an explicitly selected PDF output, render from the same canonical report content as the
other formats. Use verified standalone report HTML with semantic headings, unique fragment
targets, and ordinary links such as `[Next steps](#next-steps)` rendered as HTML anchors.
For PDF-only output, generate the print HTML in private scratch space with any required local
assets. The HTML intermediate is outside the selected deliverables.

Apply the [timeline contract](timelines.md) to each event sequence and verify the rendered result.

Use [render_anchored_pdf.py](../scripts/render_anchored_pdf.py) with an installed Chromium
browser that supports PDF document outlines and the pinned [PDF validation dependencies](../scripts/requirements.txt).
Render only reviewed report HTML and assets in the authorized workspace. Run before visual QA,
report hashing, Doc Storage, or any hosted publication that depends on the PDF.

```sh
python3 render_anchored_pdf.py report.html report.pdf --browser /path/to/chromium
```

The browser generates clickable PDF bookmarks for the headings and preserves internal
fragment links. Ensure the print layout expands the contents and report sections, exposes their links, and makes each
remediation permalink lands on the exact ranked row. The helper checks bookmark titles and order, in-document link destinations and
valid target pages before writing a new PDF. It keeps the HTML source intact. If the browser
cannot preserve navigation, correct the print source or renderer and rerender before delivery.
Inspect the final PDF in a viewer and click a representative bookmark and cross-page link.
These PDF navigation checks are independent of the report's external evidence-link audit.

When publishing an existing report, use the verified saved PDF and its archived revision.
A PDF render request and a hosted publication request have separate outcomes. Preserve the
same evidence cutoff and settings across the selected outputs.
