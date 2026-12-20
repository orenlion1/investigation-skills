"""Offline revision and publication checks using synthetic telemetry only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/report-authoring/scripts'
GENERATOR = ROOT / 'skills/investigation-delivery/scripts/generate_html.py'
LEAD = '1. Worker failures preceded the connection peak'
GRAPH = 'Figure 1. Site connections'
OLD = 'Figure 2. Earlier error counts'
INTRO = '# Display investigation\n\n## Key findings\n\n**Bottom line.** Timing alone cannot prove cause. [Evidence](https://example.org/record)\n\n'
CURRENT = f'### {LEAD}\n\n![Connections](new.png)\n\n{GRAPH} over five hours.\n\n'
HISTORY = f'## Historical evidence\n\n![Errors](old.png)\n\n{OLD}.\n'
ACTIONS = '### Proposed remediation\n\nVerify recovery.\n\n'


class HeadlineOrder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.plan = dict(mode='telemetry', rationale='The new traces separate two windows.',
                         findings=[dict(heading=LEAD, figures=[GRAPH])], retained=[OLD])
        self.data = dict(schema='reference-links/v1', reviewed=True, opening=self.plan,
                         references=[dict(id='trace', type='trace', identity='trace', labels=['Evidence'],
                                          source='synthetic', url='https://example.org/record',
                                          provenance='verified')])

    def check(self, *names, passes=True, approved=None):
        manifest = self.root / 'review.json'
        manifest.write_text(json.dumps(self.data))
        receipt = self.root / 'coverage.json'
        command = [sys.executable, str(SCRIPTS / 'check_reference_links.py'),
                   '--manifest', str(manifest), '--output', str(receipt)]
        if approved:
            command += ['--approved', str(approved)]
        for name in names:
            command += ['--artifact', str(self.root / name)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if passes else 1, result.stderr + result.stdout)
        report = json.loads(receipt.read_text())
        self.assertEqual(report['unresolved'], 0)
        self.assertEqual(report['passed'], passes)
        if not passes:
            self.assertTrue(report['opening_errors'])

    def test_summary_only_revision_and_lost_history_block_delivery(self):
        path = self.root / 'report.md'
        original = '1. Errors peaked during startup'
        previous = OLD.replace('2.', '1.')
        earlier = f'### {original}\n\n![Errors](old.png)\n\n{previous}.\n\n'
        self.data['opening'] = dict(mode='telemetry', rationale='Only startup counts available.',
                                    findings=[dict(heading=original, figures=[previous])], retained=[])
        path.write_text(INTRO.replace('Timing alone cannot prove cause.', 'Startup spike.') + earlier + ACTIONS)
        self.check(path.name)
        self.data['opening'] = self.plan
        path.write_text(INTRO + earlier + ACTIONS + CURRENT)
        self.check(path.name, passes=False)
        path.write_text(INTRO + CURRENT + ACTIONS)
        self.check(path.name, passes=False)
        path.write_text(INTRO + CURRENT + ACTIONS + HISTORY)
        self.check(path.name)

    def test_each_selected_theme_and_reordered_published_readback(self):
        for theme in ['light', 'dark']:
            subprocess.run([sys.executable, str(GENERATOR), '--title', 'Example', '--theme', theme,
                            '--output', str(self.root / (theme + '.html'))],
                           input=INTRO + CURRENT + ACTIONS + HISTORY, text=True, capture_output=True, check=True)
        self.check('light.html')
        self.check('light.html', 'dark.html')
        page = self.root / 'published.html'
        page.write_text(MarkdownIt().render(INTRO + ACTIONS + CURRENT + HISTORY))
        self.check('light.html', page.name, passes=False)
        self.check(page.name, passes=False)

    def test_navigation_links_hidden_images_and_unrelated_graphs_cannot_stand_in(self):
        for change in ['<nav>Contents</nav>\n\n' + CURRENT,
                       CURRENT.replace('![Connections]', 'Table of contents\n\n![Connections]'),
                       CURRENT.replace('![Connections]', '[Connections]'),
                       CURRENT.replace('![Connections](new.png)', '<img hidden src="new.png">'),
                       CURRENT.replace('![Connections]', '![Old](old.png)\n\n![Connections]'),
                       CURRENT.replace(GRAPH, 'Figure 1. Unrelated'),
                       CURRENT.replace(LEAD, '1. Previous theory')]:
            with self.subTest(change=change):
                (self.root / 'report.html').write_text(MarkdownIt().render(INTRO + change + HISTORY))
                self.check('report.html', passes=False)

    def test_approved_static_opening_cannot_prove_live_graph_coverage(self):
        # The saved report groups two signals into a single headline figure.
        source = self.root / 'report.md'
        source.write_text(INTRO + CURRENT + HISTORY)
        self.check(source.name)
        approved = self.root / 'approved.json'
        (self.root / 'coverage.json').rename(approved)
        page = self.root / 'page.html'
        page.write_text(MarkdownIt().render(source.read_text()))
        self.check(page.name, approved=approved)

        windows = {'event': {'from': '2026-01-01T00:00Z', 'to': '2026-01-01T05:00Z'}}
        targets = {'sites': {'datasourceUid': 'metrics', 'query': {'expr': 'sum by (site) (connections)'}},
                   'errors': {'datasourceUid': 'logs', 'query': {'expr': 'sum(count_over_time({job="api"}[10m]))'}}}
        inventory = {'reviewed': True, 'graphs': {
            key: dict(mode='live', source=GRAPH, target=target, windows=windows)
            for key, target in targets.items()}}
        panels = {'sites': dict(mode='live', binding='sites')}
        layout = dict(windows=windows, panels=panels)
        command = [sys.executable, str(ROOT / 'skills/publish-it/scripts/check_graph_coverage.py')]
        for key, obj in [('inventory', inventory), ('bindings', targets), ('layout', layout)]:
            path = self.root / (key + '.json')
            path.write_text(json.dumps(obj))
            command.extend(['--' + key, str(path)])
        # Even a correct binding left unused by the page must fail.
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('missing graph', result.stderr)
        panels['errors'] = dict(mode='live', binding='errors')
        (self.root / 'layout.json').write_text(json.dumps(layout))
        subprocess.run(command, check=True, capture_output=True)

    def test_published_page_cannot_redefine_the_approved_ranking(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + CURRENT + HISTORY)
        self.check(path.name)
        approved = self.root / 'approved.json'
        (self.root / 'coverage.json').rename(approved)
        page = self.root / 'page.html'
        page.write_text(MarkdownIt().render(path.read_text()))
        self.check(page.name, approved=approved)
        self.plan['findings'][0]['heading'] = '1. New theory'
        page.write_text(page.read_text().replace(LEAD, '1. New theory'))
        self.check(page.name, approved=approved, passes=False)
        approved.write_text(json.dumps({'passed': True, 'opening': self.plan}))
        self.check(page.name, approved=approved, passes=False)

    def test_valid_links_cannot_override_a_displaced_second_graph(self):
        self.plan['findings'][0]['figures'].append('Figure 2. Worker failures')
        self.plan['retained'] = [OLD.replace('2.', '3.')]
        second = '![Failures](failures.png)\n\nFigure 2. Worker failures.\n\n'
        history = HISTORY.replace('2.', '3.')
        page = self.root / 'report.html'
        ordered = MarkdownIt().render(INTRO + CURRENT + second + ACTIONS + history)
        page.write_text(ordered)
        self.check(page.name)
        approved = self.root / 'approved.json'
        (self.root / 'coverage.json').rename(approved)
        for name in ['composed.html', 'saved.html']:
            with self.subTest(name=name):
                artifact = self.root / name
                artifact.write_text(MarkdownIt().render(INTRO + CURRENT + ACTIONS + second + history))
                self.check(name, passes=False, approved=approved)
                artifact.write_text(ordered)
                self.check(name, approved=approved)

    def test_retained_history_can_follow_another_supporting_chart(self):
        path = self.root / 'report.md'
        self.plan['retained'] = [OLD.replace('2.', '3.')]
        other = '![Rate](rate.png)\n\nFigure 2. Rate.\n\n'
        path.write_text(INTRO + CURRENT + ACTIONS + other + HISTORY.replace('2.', '3.'))
        self.check(path.name)
        path.write_text(INTRO + CURRENT + ACTIONS + other + HISTORY.replace('2.', '3.').replace('counts', 'countsheet'))
        self.check(path.name, passes=False)

    def test_review_required_and_scoped_exceptions(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + ACTIONS)
        for invalid in [None, {}, {'mode': 'source-only'}, {'mode': 'skip', 'rationale': 'skip'},
                        dict(self.plan, findings=[]), dict(self.plan, retained=[GRAPH])]:
            self.data['opening'] = invalid
            self.check(path.name, passes=False)
        for mode in ['source-only', 'exposure', 'telemetry-unavailable']:
            self.data['opening'] = dict(mode=mode, rationale='Inventory only.')
            self.check(path.name)

    def test_pair_then_timeline_then_mechanism_before_actions(self):
        path = self.root / 'report.md'
        mechanism = '2. Queue drained'
        self.plan['findings'][0]['figures'].append('Figure 2. Duration')
        self.plan['findings'].append(dict(heading=mechanism, figures=['Figure 3. Queue']))
        self.plan['retained'] = []
        duration = '![Duration](time.png)\n\nFigure 2. Duration.\n\n'
        timeline = '### Timeline\n\n| Time | Event |\n| --- | --- |\n| 10 | Peak |\n\n'
        last = f'### {mechanism}\n\n![Queue](queue.png)\n\nFigure 3. Queue.\n\n'
        path.write_text(INTRO + CURRENT + duration + timeline + last + ACTIONS)
        self.check(path.name)
        for bad in [timeline + duration + last, duration + timeline + ACTIONS + last, duration + ACTIONS + last]:
            path.write_text(INTRO + CURRENT + bad)
            self.check(path.name, passes=False)

    def test_pdf_only_reads_geometry_and_requires_visible_figure(self):
        import pymupdf
        for include in [True, False]:
            path = self.root / 'report.pdf'
            with pymupdf.open() as doc:
                page = doc.new_page()
                for y, text in [(340, OLD), (50, 'Key findings'), (72, 'Bottom line. Evidence'),
                                (100, LEAD), (210, GRAPH), (240, 'Historical observations')]:
                    page.insert_text((50, y), text)
                if include:
                    page.draw_rect((50, 120, 250, 190))
                page.draw_rect((50, 250, 250, 320))
                page.insert_link({'kind': pymupdf.LINK_URI, 'from': page.search_for('Evidence')[0],
                                  'uri': 'https://example.org/record'})
                doc.save(path)
            self.check(path.name, passes=include)
