import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / 'scripts/rank_notations.py'
EXAMPLE = SKILL / 'assets/notation-evaluation.json'
GUIDE = SKILL / 'references/notation-selection.md'


class RankNotationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('rank_notations', SCRIPT)
        cls.rank = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.rank)

    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text(encoding='utf-8'))

    def candidate(self, notation, score):
        return {'notation': notation,
                'scores': {criterion: score for criterion in self.rank.CRITERIA},
                'notes': {criterion: 'observed in the draft' for criterion in self.rank.CRITERIA}}

    def test_example_ranks_by_weighted_total_and_lists_the_ineligible_candidate(self):
        result = self.rank.evaluate(self.data)
        self.assertEqual([(e['rank'], e['notation'], e['total']) for e in result['ranked']],
                         [(1, 'c4-context', 37), (2, 'component-flow', 33), (3, 'sequence', 30)])
        self.assertEqual(result['maximum'], 45)
        self.assertEqual([e['notation'] for e in result['ineligible']], ['er'])
        self.assertEqual(result['c4_ranks_highest'], 'yes')

    def test_c4_verdict_covers_no_tied_and_not_evaluated(self):
        cases = {'no': [('c4-container', 1), ('sequence', 2)],
                 'within margin': [('c4-container', 2), ('sequence', 2)],
                 'yes': [('c4-container', 2), ('c4-component', 2), ('sequence', 1)],
                 'not evaluated': [('component-flow', 1), ('sequence', 2)]}
        for verdict, candidates in cases.items():
            with self.subTest(verdict=verdict):
                self.data['candidates'] = [self.candidate(*entry) for entry in candidates]
                self.assertEqual(self.rank.evaluate(self.data)['c4_ranks_highest'], verdict)

    def test_a_lead_inside_the_margin_is_not_a_c4_win_in_either_direction(self):
        for c4_audience, other_audience in ((3, 3), (3, 2)):
            with self.subTest(c4_audience=c4_audience):
                c4, other = self.candidate('c4-container', 2), self.candidate('sequence', 2)
                c4['scores']['upkeep'] = 3            # weight 1: a one-point lead
                c4['scores']['audience'] = c4_audience
                other['scores']['audience'] = other_audience
                self.data['candidates'] = [c4, other]
                result = self.rank.evaluate(self.data)
                lead = result['ranked'][0]['total'] - result['ranked'][1]['total']
                expected = 'within margin' if lead < self.rank.MARGIN else 'yes'
                self.assertEqual(result['c4_ranks_highest'], expected)
        self.data['candidates'] = [self.candidate('sequence', 2), self.candidate('c4-context', 2)]
        self.data['candidates'][0]['scores']['upkeep'] = 3
        result = self.rank.evaluate(self.data)
        self.assertEqual(result['leaders'], ['sequence'])
        self.assertEqual(result['c4_ranks_highest'], 'within margin')
        self.assertIn('not distinguished: sequence, c4-context', self.rank.markdown(result))

    def test_ties_share_a_rank_and_are_reported(self):
        self.data['candidates'] = [self.candidate('sequence', 2), self.candidate('c4-dynamic', 2),
                                   self.candidate('er', 1)]
        result = self.rank.evaluate(self.data)
        self.assertEqual([e['rank'] for e in result['ranked']], [1, 1, 3])
        self.assertIn('(tie)', self.rank.markdown(result))

    def test_weight_override_needs_a_reason_and_changes_the_total(self):
        self.data['weights'] = {'flow_order': 5}
        with self.assertRaisesRegex(ValueError, 'weights_reason'):
            self.rank.evaluate(self.data)
        self.data['weights_reason'] = 'The reader asked only about request order.'
        result = self.rank.evaluate(self.data)
        self.assertEqual(result['ranked'][0]['notation'], 'c4-context')
        self.assertEqual(result['ranked'][0]['total'], 40)
        self.assertEqual({e['notation']: e['total'] for e in result['ranked']}['sequence'], 39)

    def test_invalid_evaluations_fail(self):
        def broken(change):
            data = copy.deepcopy(self.data)
            change(data)
            return data
        cases = {
            'note for audience': lambda d: d['candidates'][0]['notes'].pop('audience'),
            'integer from 0 to 3': lambda d: d['candidates'][0]['scores'].update(audience=4),
            'cover exactly': lambda d: d['candidates'][0]['scores'].pop('upkeep'),
            'duplicate notation': lambda d: d['candidates'][1].update(notation='c4-context'),
            'at least two': lambda d: d.update(candidates=d['candidates'][:1]),
            'question': lambda d: d.update(question=' '),
            'unknown criterion': lambda d: d.update(weights={'beauty': 3}, weights_reason='x'),
            'ineligible': lambda d: d['candidates'][3].update(ineligible=''),
            'no eligible': lambda d: [c.update(ineligible='cannot express it')
                                      for c in d['candidates']],
        }
        for message, change in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.rank.evaluate(broken(change))

    def test_guide_documents_every_criterion_and_weight(self):
        guide = GUIDE.read_text(encoding='utf-8')
        for criterion, weight in self.rank.CRITERIA.items():
            self.assertIn(f'| `{criterion}` | {weight} |', guide)

    def test_command_prints_markdown_or_json_and_rejects_bad_input(self):
        run = lambda *args: subprocess.run([sys.executable, str(SCRIPT), *args],
                                           capture_output=True, text=True)
        result = run(str(EXAMPLE))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('| 1 | c4-context | 37 |', result.stdout)
        self.assertIn('C4 ranks highest: yes.', result.stdout)
        self.assertEqual(json.loads(run(str(EXAMPLE), '--json').stdout)['leaders'], ['c4-context'])
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / 'bad.json'
            bad.write_text('{"question": "q"}', encoding='utf-8')
            result = run(str(bad))
        self.assertEqual(result.returncode, 2)
        self.assertIn('audience', result.stderr)
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
