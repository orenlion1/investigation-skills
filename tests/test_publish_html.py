"""Exercise HTML generation, including delivery without a Markdown artifact."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import test_profile_manager as profiles

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / 'skills/investigation-delivery/scripts/generate_html.py'
CONTENT = '''# Example investigation

[Evidence](#E1) and [findings](#findings).

<a id="E1"></a>

## Findings

| Signal | Result |
| --- | --- |
| Errors | None |

![Flow](assets/flow.svg)

Figure 1. Verified flow.

## Findings

```text
<literal example>
```
'''


class HtmlGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / 'REPORT-example.html'

    def generate(self, content=CONTENT, *arguments):
        return subprocess.run([sys.executable, str(GENERATOR), '--output', str(self.output),
                               '--title', 'Example <investigation>', *arguments],
                              input=content, text=True, capture_output=True)

    def test_stdin_produces_html_without_markdown_or_pdf_and_preserves_references(self):
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt['source_sha256'], hashlib.sha256(CONTENT.encode()).hexdigest())
        self.assertEqual(receipt['html_sha256'], hashlib.sha256(self.output.read_bytes()).hexdigest())
        html = self.output.read_text()
        for expected in ('<!doctype html>', '<title>Example &lt;investigation&gt;</title>',
                         'id="E1"', 'href="#E1"', 'id="findings"', 'id="findings-1"',
                         '<table>', 'src="assets/flow.svg"', 'Figure 1. Verified flow.',
                         '&lt;literal example&gt;'):
            self.assertIn(expected, html)
        self.assertEqual(list(self.root.iterdir()), [self.output])

    def test_theme_picture_and_wrappers_preserve_figures_and_markdown_captions(self):
        content = ('<div class="figure-pair">\n\n<picture>'
                   '<source media="(prefers-color-scheme: dark)" srcset="assets/dark.png">'
                   '<img src="assets/light.png" alt="CPU &amp; state"></picture>\n\n'
                   '**Figure 1.** Evidence remains adjacent.\n\n</div>')
        result = self.generate(content)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        for expected in ('<div class="figure-pair">', '<picture>', 'srcset="assets/dark.png"',
                         'src="assets/light.png"', 'alt="CPU &amp; state"',
                         '<strong>Figure 1.</strong> Evidence remains adjacent.'):
            self.assertIn(expected, html)

    def test_partial_report_keeps_unique_heading_ids(self):
        result = self.generate(
            '# Title\n\nPreamble.\n\n<a id="findings"></a>\n\n'
            '## Findings\n\n### **Details** & examples\n\n'
            '## Findings\n\n#### Appendix\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertNotIn('<nav', html)
        self.assertLess(html.index('Preamble.'), html.index('id="findings"'))
        first_section = html.split('<details class="report-content-section" open>', 1)[1].split('</details>', 1)[0]
        self.assertIn('id="findings"', first_section)
        for name in ('findings', 'findings-1', 'details--examples', 'findings-2', 'appendix'):
            self.assertEqual(html.count(f'id="{name}"'), 1)
        self.assertLess(html.index('id="details--examples"'), html.index('id="findings-2"'))

    def test_generated_navigation_precedes_key_findings_and_keeps_charts_in_order(self):
        result = self.generate(
            '# Title\n\n## Key findings\n\n**Bottom line.** Latency rose.\n\n'
            '### 1. Latency peaked\n\n![Latency](assets/latency.png)\n\n'
            'Figure 1. Observed latency.\n\n### Timeline\n\n'
            'Time (UTC) | Event\n---|---\n12:00 | Peak\n\n'
            '### Proposed remediation\n\n### What the evidence shows\n\n'
            '### Before validation\n\n## Next Steps\n\n## Supporting detail\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        markers = ('class="report-tabs"', 'id="key-findings"', 'Bottom line.',
                   'src="assets/latency.png"', 'Figure 1.', 'id="timeline"', 'id="timeline-event-1"',
                   'id="proposed-remediation"', 'id="what-the-evidence-shows"', 'id="before-validation"',
                   'id="next-steps"', 'id="supporting-detail"')
        positions = [html.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))
        nav = html.split('<nav', 1)[1].split('</nav>', 1)[0]
        self.assertEqual(nav.count('<a '), 3)
        for slug, name in [('key-findings', 'Key Findings'), ('next-steps', 'Next Steps'), ('evidence', 'Evidence')]:
            self.assertIn(f'href="#{slug}">{name}</a>', nav)
        self.assertNotIn('In this report', html)

    def test_partial_report_retains_diagnostic_sections_and_distinct_timelines(self):
        result = self.generate(
            '## Key findings\n\n![Signal](signal.png)\n\n'
            '### Timeline\n\nTime (UTC) | Event\n---|---\n12:00 | Alert\n\n'
            '### Proposed remediation\n\n## Analysis\n\n'
            '### Causal flow\n\n![Timeout path](flow.png)\n\n'
            'Figure 2. Proxy timeout [E1](#E1).\n\n'
            '### Alternatives checked\n\nCandidate | Verdict | Evidence\n---|---|---\n'
            'Bad release | Unresolved | Missing build ID [E1](#E1)\n\n'
            '### Evidence gaps\n\n- Build ID needed to match the revision.\n\n'
            '### Remediation timeline\n\nTime (UTC) | Event\n---|---\n'
            '12:00 | **Requested.** Restart [E1](#E1)\n\n'
            '### Details\n\n## Evidence index\n\n<a id="E1"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        for slug in ('timeline', 'causal-flow', 'alternatives-checked', 'evidence-gaps',
                     'remediation-timeline'):
            self.assertEqual(html.count(f'id="{slug}"'), 1)
        self.assertIn('id="details"', html)
        for slug in ('timeline', 'remediation-timeline'):
            self.assertIn(f'<tr id="{slug}-event-1">', html)
            self.assertIn(f'<a href="#{slug}-event-1">12:00</a>', html)
        self.assertEqual(html.count('<table class="report-timeline">'), 2)
        self.assertIn('<td>Unresolved</td>', html)
        self.assertIn('Figure 2. Proxy timeout <a href="#E1">E1</a>', html)

    def test_remediation_only_starts_supporting_detail_without_an_incident_timeline(self):
        result = self.generate(
            '## Key findings\n\n![Signal](signal.png)\n\n'
            '## Remediation timeline\n\nTime (UTC) | Event\n---|---\n'
            '12:03 | Rollback requested\n\n## Evidence index\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertLess(html.index('id="key-findings"'),
                        html.index('id="remediation-timeline"'))
        self.assertIn('id="remediation-timeline-event-1"', html)
        self.assertNotIn('id="timeline"', html)
        self.assertNotIn('Alternatives checked', html)

    def test_named_chronologies_share_the_source_palette_and_preserve_limits(self):
        result = self.generate(
            '## Infrastructure timeline and interpretation\n\n'
            'UTC in March 2026 | Observed event | Limit\n---|---|---\n'
            '12 · 09:15–09:20 | **Record** · Scaling [E1](#E1) | Unconfirmed\n\n'
            '### Response timeline\n\nTime (EST) | Observation\n---|---\n'
            '09:10:40.123 | **Slack** · Requested [E1](#E1)\n'
            '09:10:40.123 | **Grafana incident** · Declared\n'
            '09:11 | **Automated investigation** · Possible trigger\n'
            '09:12 | **Incident status** · Resolved\n'
            '09:13 | **Requested** · See **Slack** [log](https://example.org/log)\n\n'
            '<a id="E1"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertIn((ROOT / 'skills/publish-it/assets/timeline.css').read_text(), html)
        self.assertEqual(html.count('<table class="report-timeline">'), 2)
        self.assertEqual(html.count('Spacing does not represent elapsed time.'), 2)
        self.assertIn('<caption>UTC in March 2026', html)
        self.assertIn('<caption>Time (EST)', html)
        self.assertIn('<td class="timeline-limit">Unconfirmed</td>', html)
        self.assertIn('12 · 09:15–09:20', html)
        self.assertEqual(html.count('09:10:40.123'), 2)
        self.assertEqual(html.count('href="#E1"'), 2)
        self.assertEqual(html.count('class="timeline-source"'), 5)
        self.assertIn('id="infrastructure-timeline-and-interpretation-event-1" class="timeline-record"', html)
        for i, role in enumerate(('human', 'status', 'automated', 'status'), 1):
            self.assertIn(f'id="response-timeline-event-{i}" class="timeline-{role}"', html)
        self.assertIn('<tr id="response-timeline-event-5">', html)
        self.assertIn('<strong>Requested</strong> · See <strong>Slack</strong>', html)

    def test_metrics_and_duration_tables_do_not_become_timelines(self):
        result = self.generate(
            '## Capacity\n\nTime | Event\n---|---\n10 | Sample\n\n'
            '## Worker timeline\n\nTime (UTC) | Count\n---|---\n10 | 1\n\n'
            '## Duration timeline\n\nDuration | Event\n---|---\n10m | Response')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('report-timeline', self.output.read_text())

    def test_timeline_keeps_order_precision_citations_and_section_links(self):
        result = self.generate(
            '# Title\n\n<a id="timeline"></a>\n\n## Key findings\n\n'
            + ''.join(f'### Detail {n}\n\n' for n in range(8))
            + '## Timeline\n\n12 December 2026\n\n'
            '| Time (UTC) | Event |\n|---|---|\n'
            '| 04:51:05.391 | **Disconnect** [E1](#E1) |\n'
            '| 04:51:30 | CPU & backlog |\n\n## Evidence index\n\n<a id="E1"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertIn('id="timeline-1"', html)
        self.assertIn('id="detail-0"', html)
        self.assertIn('<table class="report-timeline">', html)
        self.assertIn('<tr id="timeline-1-event-1">', html)
        self.assertIn('<a href="#timeline-1-event-1">04:51:05.391</a>', html)
        self.assertLess(html.index('04:51:05.391'), html.index('04:51:30'))
        self.assertIn('<strong>Disconnect</strong> <a href="#E1">E1</a>', html)
        self.assertIn('CPU &amp; backlog', html)

    def test_timeline_avoids_duplicate_ids_nested_links_and_empty_tables(self):
        result = self.generate(
            '## Timeline\n\nTime | Event\n---|---\n\n'
            '## Incident timeline\n\nTime | Event\n---|---\n'
            '12:00 | Onset\n[12:05](#source) | Alert\n\n'
            '### Incident timeline event 1\n\n<a id="source"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertEqual(html.count('<table class="report-timeline">'), 1)
        self.assertIn('<td><a href="#incident-timeline-event-1-1">12:00</a></td>', html)
        self.assertIn('<td><a href="#source">12:05</a></td>', html)

    def test_optional_timeline_chart_discloses_images_and_keeps_evidence_links(self):
        result = self.generate(
            '## Timeline\n\nTime (UTC) | Event | Chart\n---|---|---\n'
            '12:00 | CPU peaked [E1](#E1) | ![CPU peak](assets/cpu.png)\n'
            '12:10 | CPU fell | [CPU overview](#overview)\n'
            '12:15 | Alert closed |\n\n'
            '### Overview\n\n<a id="E1"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertIn('<table class="report-timeline">', html)
        self.assertIn('<a href="#timeline-event-1">12:00</a>', html)
        self.assertIn('.report-timeline tr:target', html)
        self.assertIn('<summary>Show chart</summary><img src="assets/cpu.png" '
                      'alt="CPU peak" /></details>', html)
        self.assertIn('CPU peaked <a href="#E1">E1</a>', html)
        self.assertIn('<a href="#overview">CPU overview</a>', html)
        self.assertIn('id="timeline-event-3"', html)

    def test_only_the_first_matching_timeline_table_gets_event_styling(self):
        table = '| Time | Observation |\n|---|---|\n| 12:00 | One |\n\n'
        result = self.generate(
            '## Incident timeline\n\nTimes are UTC.\n\n' + table + table
            + '### Detail\n\n' + table + '## Timeline\n\n'
            + table.replace('Time', 'Region') + '## Timeline\n\n### Other\n\n' + table)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertEqual(html.count('<table class="report-timeline">'), 1)
        self.assertEqual(html.count('<table>'), 4)
        self.assertLess(html.index('<table class="report-timeline">'), html.index('<table>'))

    def test_report_metadata_excludes_generation_time_but_keeps_incident_duration(self):
        result = self.generate('# Report\n\nOriginal date · Original report took 29m 55s · Last Updated May 2, 2026\n\n'
                               '## Key Findings\n\nIncident lasted 29m 55s.\n\n## Next Steps\n\nCheck.\n\n'
                               '## Evidence\n\n### Timeline\n\nObservation')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertNotIn('Original report took', html)
        self.assertIn('Last Updated May 2, 2026', html)
        self.assertIn('Incident lasted 29m 55s.', html)
        self.assertEqual(html.count('id="evidence"'), 1)
        self.assertLess(html.index('id="evidence"'), html.index('id="timeline"'))

    def test_legacy_missing_total_is_replaced_only_in_metadata(self):
        result = self.generate('# Report\n\nScope | Report processing duration: 30 seconds | Token count unavailable\n\n'
                               '## Key Findings\n\nObservation\n\n## Next Steps\n\nCheck\n\n## Evidence\n\n'
                               'Log | Token count unavailable')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertIn('Scope | Last Updated ', html)
        self.assertNotIn('Report processing duration:', html)
        self.assertIn('Log | Token count unavailable', html)

    def test_nested_subsections_have_unique_permalinks_across_tabs(self):
        result = self.generate('# Title\n\n## Key Findings\n\n### Signal\n\nOne\n\n'
                               '## Next Steps\n\n### Signal\n\nTwo\n\n## Evidence\n\n'
                               '### Signal\n\n#### Detail\n\nEntry\n\n##### More\n\nNote\n\n###### Last\n\nEnd')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        for slug in ('signal', 'signal-1', 'signal-2', 'detail'):
            self.assertEqual(html.count(f'class="section-permalink" href="#{slug}"'), 1)
            self.assertEqual(html.count(f'id="{slug}"'), 1)
        self.assertEqual(html.count('class="report-content-section" open'), 7)
        for level in range(2, 7):
            self.assertIn(f'</h{level}><a class="section-permalink"', html)
        self.assertEqual(html.count('&#8288;#</a>'), 8)
        self.assertIn('padding-inline-start: 8px', html)
        self.assertIn(':is(h2, h3, h4, h5, h6) {display: inline}', html)
        self.assertEqual(html.count('class="report-content-section"><summary>'), 1)
        self.assertIn('<details class="report-content-section" open><summary><h4', html)
        self.assertIn('End</p>\n</div></details>\n</div></details>', html)

    def test_legacy_menu_is_removed(self):
        result = self.generate('# Title\n\n**In this report**\n\n'
                               '[Read findings](#findings)\n\n## Findings\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertNotIn('In this report', html)
        self.assertIn('id="findings"', html)

    def test_primary_sections_open_and_supporting_sections_collapse_with_anchors(self):
        result = self.generate(
            '# Report\n\n## Key findings\n\nCurrent observations.\n\n## Next Steps\n\n'
            '<a id="supporting-alias"></a>\n\n## Evidence index\n\n### Sources\n\nSource notes.')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertEqual(html.count('<div class="report-panel '), 3)
        self.assertIn('<h2 id="evidence">Evidence</h2>', html)
        self.assertIn('@media screen', html)
        self.assertIn(
            '<details class="report-content-section"><summary><h2>Evidence index</h2>', html)
        evidence = html.split('id="evidence-index">', 1)[1].split('</details>', 1)[0]
        self.assertIn('id="supporting-alias"', evidence)
        self.assertIn('id="sources"', evidence)
        self.assertIn('.report-content-section::details-content {content-visibility: visible}', html)

    def test_late_authored_contents_removed_without_losing_headings(self):
        result = self.generate('# Title\n\n## Findings\n\n**In this report**\n\n'
                               '[Read findings](#findings)\n\n## Evidence')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertNotIn('In this report', html)
        self.assertLess(html.index('id="findings"'), html.index('id="evidence"'))

    def test_remediation_links_preserve_authored_ids_and_ranked_rows(self):
        result = self.generate(
            '# Incident\n\n## Next Steps\n\n'
            '| Remediation | What it addresses | Status |\n| --- | --- | --- |\n'
            '| <a id="remediation-enable-alb-logging"></a> **P0 · Enable logs** | [Evidence](#E1) | Proposed |\n'
            '| P1 · [Verify trace](https://example.com/check) | Missing data | Pending |\n'
            '| P1 · Verify trace | Separate probe | Pending |\n\n'
            '## Evidence index\n\n<a id="E1"></a>')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        first, second, third = ('remediation-enable-alb-logging', 'remediation-verify-trace',
                                'remediation-verify-trace-1')
        positions = [html.index(f'<tr id="{ident}">') for ident in (first, second, third)]
        self.assertEqual(positions, sorted(positions))
        for ident in (first, second, third):
            self.assertEqual(html.count(f'id="{ident}"'), 1)
            self.assertIn(f'href="#{ident}" class="remediation-permalink"', html)
        self.assertIn('aria-label="Link to P0 · Enable logs"', html)
        self.assertIn('<a href="https://example.com/check">Verify trace</a>', html)
        self.assertIn('<a href="#E1">Evidence</a>', html)

    def test_raw_figure_urls_and_attributes_cannot_execute_code(self):
        for raw in ('<img src="javascript:alert(1)">',
                    '<source srcset="javascript:alert(1)">',
                    '<img src="java&#10;script:alert(1)">',
                    '<div style="background:url(javascript:alert(1))">',
                    '<img src="safe.png" src="javascript:alert(1)">'):
            self.assertEqual(self.generate(raw).returncode, 2, raw)
            self.assertFalse(self.output.exists())

    def test_html_theme_selects_page_and_picture_policy(self):
        content = ('<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark.png">'
                   '<img src="assets/light.png" alt="CPU"></picture>')
        for theme in ('light', 'dark', 'system'):
            result = self.generate(content, '--theme', theme)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['theme'], theme)
            html = self.output.read_text()
            self.assertIn('data-theme="' + theme + '"', html)
            if theme == 'system':
                self.assertIn('media="(prefers-color-scheme: dark)"', html)
            else:
                self.assertIn('media="' + ('all' if theme == 'dark' else 'not all') + '"', html)
                self.assertNotIn('@media (prefers-color-scheme: dark)', html)
            self.output.unlink()
        self.assertNotEqual(self.generate(content, '--theme', 'invalid').returncode, 0)
        self.assertFalse(self.output.exists())

    def test_saved_source_is_preserved_and_output_cannot_overwrite(self):
        source = self.root / 'REPORT-example.md'
        source.write_text(CONTENT)
        result = self.generate('', '--source', str(source))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(source.read_text(), CONTENT)
        before = self.output.read_bytes()
        self.assertEqual(self.generate('# Different').returncode, 2)
        self.assertEqual(self.output.read_bytes(), before)

    def test_unsupported_active_html_fails_before_creating_output(self):
        for content in ('<script>alert(1)</script>', '<img src=x onerror="alert(1)">',
                        '<a id="bad" onclick="alert(1)"></a>'):
            result = self.generate(content)
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertFalse(self.output.exists())

    def test_duplicate_anchor_and_moved_source_are_rejected(self):
        result = self.generate('<a id="E1"></a>\n\n<a id="E1"></a>')
        self.assertEqual(result.returncode, 2)
        source = self.root / 'nested' / 'report.md'
        source.parent.mkdir()
        source.write_text(CONTENT)
        self.assertEqual(self.generate('', '--source', str(source)).returncode, 2)
        self.assertFalse(self.output.exists())

    def test_profile_html_only_generates_no_disabled_deliverables(self):
        fixture = profiles.ProfileStoreTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.ignore_and_init()
        fixture.ok('set', '--profile', 'html-only', '--field', 'REPO=service-a',
                   '--field', 'GENERATE_MARKDOWN=disabled', '--field', 'GENERATE_PDF=disabled',
                   '--field', 'GENERATE_HTML=enabled')
        task = fixture.root / 'TASK.md'
        task.write_text('## Resources\n')
        loaded = fixture.ok('load', '--profile', 'html-only', '--task', str(task))
        self.assertTrue(loaded['verified'])
        for label, choice in (('Markdown', 'disabled'), ('PDF', 'disabled'), ('HTML', 'enabled')):
            self.assertIn('- Generate ' + label + ': `' + choice + '`', task.read_text())
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.output.is_file())
        self.assertEqual(list(self.root.glob('*.md')), [])
        self.assertEqual(list(self.root.glob('*.pdf')), [])


if __name__ == '__main__':
    unittest.main()
