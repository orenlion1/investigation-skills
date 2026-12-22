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


def candidate(source, figures, directness=2):
    return dict(source=source, why='Measured at the affected site in both windows.',
                scores=dict(directness=directness, scope=2, timing=2, coverage=2), figures=figures)


def finding(heading, *figures):
    return dict(heading=heading, figures=list(figures),
                candidates=[candidate('Site samples', list(figures))])


def claim(heading):
    return dict(claim='Connection timing', sources=['samples'], status='confirmed',
                evidence='Site counters', why='Direct observation in both windows.',
                scores=dict(impact=2, discrimination=2, action=2), decision=heading)


class HeadlineOrder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.plan = dict(mode='telemetry', review_id='review-1', rationale='The new traces separate two windows.',
                         inputs={'samples': dict(kind='metrics', scope='Incident')}, claims={'site': claim(LEAD)},
                         findings=[finding(LEAD, GRAPH)], retained=[OLD])
        self.data = dict(schema='reference-links/v1', reviewed=True, opening=self.plan,
                         references=[dict(id='trace', type='trace', identity='trace', labels=['Evidence'],
                                          source='synthetic', url='https://example.org/record',
                                          provenance='verified')])

    def check(self, *names, passes=True, approved=None, previous=None):
        manifest = self.root / 'review.json'
        manifest.write_text(json.dumps(self.data))
        receipt = self.root / 'coverage.json'
        command = [sys.executable, str(SCRIPTS / 'check_reference_links.py'),
                   '--manifest', str(manifest), '--output', str(receipt)]
        if previous:
            command += ['--previous', str(previous)]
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

    def test_combined_next_steps_preserves_the_reviewed_ranked_table(self):
        first = 'P0 · Support verifies recovery'
        second = 'P1 · Engineering tests the fix'
        self.plan['next_steps'] = [first, second]
        report = self.root / 'report.md'
        table = '## Next Steps\n\n| Remediation | Status |\n| --- | --- |\n'
        actions = f'{table}| {first} | Proposed |\n| {second} | Proposed |\n\n- Check logs.\n\n'
        report.write_text(INTRO + CURRENT + actions + HISTORY)
        self.check(report.name)
        report.write_text(INTRO + CURRENT + actions + ACTIONS + HISTORY)
        self.check(report.name, passes=False)
        report.write_text(INTRO + CURRENT + f'{table}| {second} | Proposed |\n'
                          f'| {first} | Proposed |\n\n' + HISTORY)
        self.check(report.name, passes=False)
        report.write_text(INTRO + CURRENT + f'{table}| {first} | Proposed |\n\n'
                          f'- {second}\n\n' + HISTORY)
        self.check(report.name, passes=False)

    def test_passing_opening_is_a_baseline_and_can_be_replaced_or_retained(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + CURRENT + HISTORY)
        self.check(path.name)
        previous = self.root / 'previous.json'
        (self.root / 'coverage.json').rename(previous)
        self.check(path.name, passes=False, previous=previous)
        self.plan.update(review_id='review-2', rationale='Same site plot still best after checking coverage.')
        self.check(path.name, previous=previous)
        # The heading and references still pass, but the strongest chart is buried.
        lead = self.plan['findings'][0]
        lead['candidates'][0]['scores']['directness'] = 1
        lead['candidates'].append(candidate('Worker counters', []))
        self.check(path.name, passes=False, previous=previous)
        self.assertIn('stronger graph', (self.root / 'coverage.json').read_text())
        replacement = 'Figure 1. Worker counters'
        lead['figures'] = [replacement]
        lead['candidates'][0]['figures'] = []
        lead['candidates'][1]['figures'] = [replacement]
        self.plan.update(review_id='review-3', rationale='Direct counters now outrank site traffic.')
        self.plan['retained'] = ['Figure 2. Site connections', 'Figure 3. Earlier error counts']
        revised = CURRENT.replace(GRAPH, replacement).replace('new.png', 'workers.png')
        path.write_text(INTRO + revised + HISTORY.replace(OLD, 'Figure 2. Site connections')
                        .replace('old.png', 'new.png') + HISTORY.replace('2.', '3.'))
        self.check(path.name, previous=previous)
        current = self.root / 'current.json'
        (self.root / 'coverage.json').rename(current)
        self.check(path.name, approved=current)
        self.check(path.name, approved=previous, passes=False)
        self.assertTrue(json.loads(previous.read_text())['passed'])

    def test_source_coverage_and_dispositions_survive_a_passing_opening(self):
        path = self.root / 'report.md'
        url = 'https://example.org/a/grafana-assistant-app/workspace/synthetic'
        self.data['references'][0]['url'] = url
        path.write_text((INTRO + CURRENT + HISTORY).replace('https://example.org/record', url))
        self.check(path.name, passes=False)
        inputs = self.plan['inputs']
        inputs.update(trace=dict(kind='workspace', conversation='Read to current cutoff',
                                 panels='Client activity panel', report='High confidence in a freeze'),
                      chat=dict(kind='thread', parent='Warning', replies='All', corrections='Peak revised'))
        claims = self.plan['claims']
        claims['freeze'] = dict(claim('support'), sources=['trace', 'chat'], status='inconclusive',
                                why='No client join', claim='Freeze', evidence='Only server samples')
        self.check(path.name)
        prior = self.root / 'prior.json'
        (self.root / 'coverage.json').rename(prior)
        self.plan['review_id'] = 'review-2'
        for source, field in [('trace', 'report'), ('trace', 'conversation'), ('trace', 'panels'),
                              ('chat', 'replies'), ('chat', 'corrections')]:
            value = inputs[source].pop(field)
            self.check(path.name, previous=prior, passes=False)
            inputs[source][field] = value
        for field, bad in [('why', ''), ('status', 'high confidence'), ('sources', ['unknown']),
                           ('scores', {}), ('decision', 'absent heading')]:
            old = claims['freeze'][field]
            claims['freeze'][field] = bad
            self.check(path.name, previous=prior, passes=False)
            claims['freeze'][field] = old
        claims['site']['sources'] += ['trace', 'chat']
        saved = claims.pop('freeze')
        self.check(path.name, previous=prior, passes=False)
        claims['freeze'] = dict(saved, decision='omit', why='Superseded by corrected client trace')
        self.check(path.name, previous=prior)
        # Both inputs are still in the inventory and used by the site finding.
        # The historical claim must keep its own original source relationships.
        claims['freeze']['sources'] = ['trace']
        self.check(path.name, previous=prior, passes=False)
        claims['freeze']['sources'] = ['trace', 'chat', 'samples']
        self.check(path.name, previous=prior)

    def test_each_incident_must_account_for_each_linked_investigation(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + CURRENT + HISTORY)
        inputs = self.plan['inputs']
        inputs['older'] = dict(kind='rhyming-incident', scope='Older outage', linked=['first', 'other'],
                               coverage='Two linked investigations')
        self.plan['claims']['site']['sources'].extend(['older', 'first'])
        inputs['first'] = dict(kind='workspace', report='Cause disputed', conversation='Read',
                               panels='Event log')
        self.check(path.name, passes=False)
        inputs['other'] = dict(kind='workspace', report='Access denied', conversation='Access denied',
                               panels='Access denied')
        self.plan['claims']['missing'] = dict(claim('support'), sources=['other'],
                                              status='unverified', why='Access denied')
        self.check(path.name, passes=False)
        self.plan['claims']['missing']['sources'].append('older')
        self.check(path.name)
        prior = self.root / 'prior.json'
        (self.root / 'coverage.json').rename(prior)
        self.plan['review_id'] = 'review-3'
        inputs['older']['linked'].remove('other')
        self.check(path.name, previous=prior, passes=False)

    def test_finding_rank_precedes_valid_chart_scores(self):
        path = self.root / 'report.md'
        second = '2. Client stopped sending requests'
        self.plan['findings'].append(finding(second, 'Figure 2. Client requests'))
        self.plan['retained'] = []
        self.plan['claims']['client'] = claim(second)
        self.plan['claims']['site']['scores']['impact'] = 0
        path.write_text(INTRO + CURRENT + f'### {second}\n\n![Client](client.png)\n\nFigure 2. Client requests.\n')
        self.check(path.name, passes=False)
        self.assertIn('stronger finding', (self.root / 'coverage.json').read_text())

    def test_high_confidence_attribution_must_remain_visible_in_the_opening(self):
        path = self.root / 'report.md'
        phrase = 'The Assistant report assigns high confidence.'
        path.write_text(INTRO + CURRENT + HISTORY + phrase)
        self.plan['claims']['site']['confidence'] = 'high'
        self.check(path.name, passes=False)
        self.plan['claims']['site']['attribution'] = phrase
        self.check(path.name, passes=False)
        path.write_text(INTRO.replace('Timing alone', phrase + ' Timing alone') + CURRENT + HISTORY)
        self.check(path.name)

    def test_correcting_a_source_does_not_erase_its_assessment(self):
        path = self.root / 'report.md'
        phrase = 'The investigation rated the trigger highly likely.'
        attributed = INTRO.replace('Timing alone', phrase + ' Timing alone') + CURRENT + HISTORY
        path.write_text(attributed)
        trigger = dict(claim('support'), claim='Shared trigger', confidence='high',
                       attribution=phrase, status='inconclusive', why='Only timing is known')
        self.plan['claims']['trigger'] = trigger
        self.check(path.name)
        prior = self.root / 'prior.json'
        (self.root / 'coverage.json').rename(prior)
        self.plan['review_id'] = 'correction'
        path.write_text(INTRO + CURRENT + HISTORY + phrase)
        self.check(path.name, previous=prior, passes=False)
        trigger.update(decision='omit', status='contradicted', evidence='Later independent failure',
                       why='The later failure rules out an exclusive trigger')
        self.check(path.name, previous=prior, passes=False)
        path.write_text(attributed)
        self.check(path.name, previous=prior)
        del trigger['attribution']
        self.check(path.name, previous=prior, passes=False)
        del trigger['confidence']
        self.check(path.name, previous=prior, passes=False)

    def test_candidate_inventory_is_complete_and_well_formed(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + CURRENT + HISTORY)
        lead = self.plan['findings'][0]
        item = candidate('Site', [GRAPH])
        for bad in [[], [item, item], [candidate('Site', [])], [candidate('Site', [GRAPH], True)],
                    [candidate('Site', [GRAPH], 3)], [dict(item, scores={})], [dict(item, why='')]]:
            with self.subTest(bad=bad):
                lead['candidates'] = bad
                self.check(path.name, passes=False)

    def test_legacy_pass_and_tied_scores_do_not_freeze_the_lead(self):
        path = self.root / 'report.md'
        path.write_text(INTRO + CURRENT + HISTORY)
        previous = self.root / 'legacy.json'
        previous.write_text(json.dumps(dict(schema='reference-link-coverage/v1', passed=True,
                                            opening=dict(mode='telemetry', findings=[]))))
        self.plan['findings'][0]['candidates'].append(candidate('Equivalent site series', []))
        self.check(path.name, previous=previous)

    def test_summary_only_revision_and_lost_history_block_delivery(self):
        path = self.root / 'report.md'
        original = '1. Errors peaked during startup'
        previous = OLD.replace('2.', '1.')
        earlier = f'### {original}\n\n![Errors](old.png)\n\n{previous}.\n\n'
        self.data['opening'] = dict(mode='telemetry', review_id='review-1', rationale='Only startup counts available.',
                                    inputs=self.plan['inputs'], claims={'site': claim(original)},
                                    findings=[finding(original, previous)], retained=[])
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

    def test_tabs_and_title_case_preserve_the_reviewed_opening(self):
        # Use a specific citation label distinct from the Evidence navigation link.
        self.data['references'][0]['labels'] = ['Trace record']
        intro = INTRO.replace('[Evidence]', '[Trace record]').replace('Key findings', 'Key Findings')
        content = intro + CURRENT + '## Next Steps\n\nVerify.\n\n' + HISTORY
        path = self.root / 'tabs.html'
        subprocess.run([sys.executable, str(GENERATOR), '--title', 'Example', '--output', str(path)],
                       input=content, text=True, capture_output=True, check=True)
        self.check(path.name)

    def test_compact_markdown_contents_do_not_replace_the_opening(self):
        report = self.root / 'report.md'
        content = INTRO.replace('## Key findings', '**In this report**\n\n'
                                '[Key findings](#key-findings) · [Historical evidence](#historical-evidence)\n\n'
                                '## Key findings')
        report.write_text(content + CURRENT + HISTORY)
        self.check(report.name)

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
        self.plan['findings'][0]['candidates'].append(candidate('Counter comparison', ['Figure 2. Worker failures']))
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
        self.plan['findings'][0]['candidates'].append(candidate('Counter comparison', ['Figure 2. Duration']))
        self.plan['claims']['queue'] = claim(mechanism)
        self.plan['findings'].append(finding(mechanism, 'Figure 3. Queue'))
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
