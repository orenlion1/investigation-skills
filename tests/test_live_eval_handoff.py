"""Exercise the protected workflow handoff without credentials or inference."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import run_live_evals as live
from select_live_eval_cases import select


class LiveHandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.cases = self.work / 'cases'
        select(ROOT / 'skill_evals/cases', self.cases, 'report-authoring', '20')
        self.env = dict(GITHUB_ACTIONS='true', GITHUB_REF='refs/heads/main',
                        GITHUB_EVENT_NAME='workflow_dispatch', LIVE_EVAL_ISOLATION_USER='live-eval',
                        LIVE_EVAL_OIDC_AUDIENCE='https://api.anthropic.com', SKILL='report-authoring',
                        PATH=os.environ['PATH'])

    def test_workflow_uses_protected_handoff(self):
        workflow = (ROOT / '.github/workflows/live-behavioral-evals.yml').read_text()
        self.assertIn('python3 scripts/run_live_evals.py', workflow)
        self.assertNotIn('--execute-behavioral', workflow)
        self.assertIn('python3 scripts/live_eval_sandbox.py selftest', workflow)
        self.assertIn('python3 scripts/live_eval_spend.py summary', workflow)

    def test_refuse_unprotected_context_before_execution(self):
        for key in ('GITHUB_REF', 'GITHUB_EVENT_NAME', 'LIVE_EVAL_ISOLATION_USER',
                    'LIVE_EVAL_OIDC_AUDIENCE', 'GITHUB_ACTIONS', 'SKILL'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                live.validate_environment({**self.env, key: '../other'})

    def test_only_selected_case_and_metered_shim_reach_harness(self):
        def fake_node(command, **kwargs):
            self.assertEqual(command[-2:], ['--behavioral', 'report-authoring'])
            self.assertEqual(kwargs['env']['PATH'].split(os.pathsep)[0],
                             str(ROOT / 'scripts/live-evals-runner'))
            base = Path(command[1]).parents[1]
            data = json.loads((base / 'evals/cases/report-authoring.json').read_text())
            self.assertEqual([item['id'] for item in data['evals']], [20])
            self.assertTrue((base / 'skills/report-authoring/SKILL.md').is_file())
            result = base / 'evals/results/report-authoring.eval-20.grading.json'
            result.parent.mkdir(exist_ok=True)
            result.write_text(json.dumps({'expectations': [
                {'passed': i != 2, 'evidence': 'private text'} for i in range(5)]}))
            return subprocess.CompletedProcess(command, 1)

        script = self.work / 'scripts/run-evals.js'
        script.parent.mkdir()
        script.touch()
        output = io.StringIO()
        with patch.object(live.subprocess, 'run', side_effect=fake_node), contextlib.redirect_stdout(output):
            self.assertFalse(live.execute(self.work, self.cases, self.env, io.StringIO()))
        self.assertIn('case 20: 4/5', output.getvalue())
        self.assertNotIn('private text', output.getvalue())

    def test_complete_grades_and_missing_shim(self):
        cases = [{'id': 20, 'expectations': ['one', 'two']}]
        grade = self.work / 'report-authoring.eval-20.grading.json'
        grade.write_text(json.dumps({'expectations': [{'passed': True}] * 2}))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(live.report(self.work, 'report-authoring', cases))
        with patch.object(live.shutil, 'which', return_value='/usr/bin/claude'):
            with self.assertRaisesRegex(ValueError, 'shim unavailable'):
                live.execute(self.work, self.cases, self.env, io.StringIO())

    def test_missing_grade_never_counts_as_success(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(live.report(self.work, 'report-authoring', [{'id': 20, 'expectations': ['x']}]))
