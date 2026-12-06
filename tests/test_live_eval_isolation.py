import os
import contextlib
import hashlib
import io
import json
import http.client
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import live_eval_gateway as gateway  # noqa: E402
import live_eval_sandbox as sandbox  # noqa: E402

SHIM = ROOT / 'scripts' / 'live-evals-runner' / 'claude'


class ExecutorTraceTests(unittest.TestCase):
    def test_large_image_payload_is_referenced_without_losing_text_or_mutating_raw(self):
        data = 'a' * 11000000
        raw = {'content': [{'type': 'image', 'source': {'type': 'base64',
                'media_type': 'image/png', 'data': data}}, {'type': 'text', 'text': 'actual check'}],
               'tool_use_result': {'type': 'image', 'file': {'base64': data, 'type': 'image/png',
                                   'dimensions': {'originalWidth': 900}}},
               'is_error': False}
        compact = sandbox.compact_image_payloads(raw)
        self.assertLess(len(json.dumps(compact)), 2000)
        self.assertIn(hashlib.sha256(data.encode()).hexdigest(), json.dumps(compact))
        self.assertEqual(compact['content'][1], raw['content'][1])
        self.assertFalse(compact['is_error'])
        self.assertEqual(raw['content'][0]['source']['data'], data)
        self.assertEqual(compact['tool_use_result']['file']['dimensions'], {'originalWidth': 900})
        self.assertEqual(raw['tool_use_result']['file']['base64'], data)

    def test_executor_relays_compacted_records_and_returns_numeric_cost(self):
        row = {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': 'AAAA'}}
        result = {'type': 'result', 'total_cost_usd': 0.0125}
        script = f'import sys; print({json.dumps(json.dumps(row))}); print({json.dumps(json.dumps(result))}); sys.exit(7)'
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sandbox.run_claude([sys.executable, '-c', script], True), (7, 0.0125))
            self.assertIn('base64_sha256', output.getvalue())
            self.assertNotIn('AAAA', output.getvalue())

    def test_grader_relays_only_result_text_and_rejects_invalid_cost(self):
        result = {'type': 'result', 'result': '{"passed": true}', 'total_cost_usd': True}
        script = f'print({json.dumps(json.dumps(result))})'
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sandbox.run_claude([sys.executable, '-c', script], False), (1, None))
            self.assertEqual(output.getvalue(), '{"passed": true}\n')


class IsolationFlagTests(unittest.TestCase):
    def test_prepared_tools_are_available_without_inheriting_ambient_path(self):
        with tempfile.TemporaryDirectory() as directory:
            tools = Path(directory) / 'bin'
            tools.mkdir()
            python = tools / 'python3'
            python.write_text('#!/bin/sh\nprintf prepared-runtime')
            python.chmod(0o755)
            child = sandbox.isolated_environment(
                {'PATH': '/untrusted/ambient', 'LIVE_EVAL_TOOLS_BIN': str(tools)},
                directory, 'http://localhost:3128', '/opt/claude/bin/claude')
            result = subprocess.run(['python3'], env=child, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout, 'prepared-runtime')
            self.assertNotIn('/untrusted/ambient', child['PATH'])
            self.assertNotIn('LIVE_EVAL_TOOLS_BIN', child)

    def test_prepared_tools_refuse_relative_or_missing_directory(self):
        for directory in ('relative/bin', '/missing-eval-runtime/bin'):
            with self.subTest(directory=directory), self.assertRaises(ValueError):
                sandbox.isolated_environment({'LIVE_EVAL_TOOLS_BIN': directory},
                                             '/tmp/home', 'http://localhost:3128', '/opt/bin/claude')

    def test_executor_loses_web_tools_and_mcp_servers(self):
        flags = sandbox.isolation_flags(['-p', '--output-format', 'stream-json'])
        self.assertEqual(flags, ['--strict-mcp-config', '--disallowedTools', 'WebFetch', 'WebSearch'])

    def test_grader_gets_no_tools(self):
        self.assertEqual(sandbox.isolation_flags(['-p']), ['--strict-mcp-config', '--tools', ''])

    def test_isolated_environment_passes_only_allowlisted_variables(self):
        env = {'PATH': os.environ['PATH'], 'ANTHROPIC_MODEL': 'm', 'ANTHROPIC_FEDERATION_RULE_ID': 'r',
               'ACTIONS_ID_TOKEN_REQUEST_TOKEN': 'secret', 'GITHUB_TOKEN': 'secret', 'HOME': '/home/runner'}
        child = sandbox.isolated_environment(env, '/tmp/h', 'http://localhost:3128', '/opt/c/bin/claude')
        self.assertNotIn('ACTIONS_ID_TOKEN_REQUEST_TOKEN', child)
        self.assertNotIn('GITHUB_TOKEN', child)
        self.assertEqual(child['HOME'], '/tmp/h')
        self.assertEqual(child['ANTHROPIC_BASE_URL'], 'http://localhost:3128')
        self.assertNotIn('HTTPS_PROXY', child)
        self.assertNotIn('ANTHROPIC_FEDERATION_RULE_ID', child)
        self.assertNotIn('ANTHROPIC_IDENTITY_TOKEN_FILE', child)
        self.assertEqual(child['ANTHROPIC_MODEL'], 'm')
        self.assertTrue(child['PATH'].startswith('/opt/c/bin:'))
        command = sandbox.isolated_command('live-eval', child, '/opt/c/bin/claude', ['-p'], '/tmp/work')
        self.assertEqual(command[:8], ['sudo', '-n', '-u', 'live-eval', '--', 'env', '-i', '--chdir=/tmp/work'])
        self.assertEqual(command[-2:], ['/opt/c/bin/claude', '-p'])

    def test_shim_refuses_in_ci_without_an_isolation_user(self):
        tmp = Path(tempfile.mkdtemp())
        env = {**os.environ, 'GITHUB_ACTIONS': 'true', 'LIVE_EVAL_REAL_CLAUDE': '/bin/echo',
               'LIVE_EVAL_LEDGER': str(tmp / 'ledger.jsonl'), 'LIVE_EVAL_PROJECTS': str(tmp / 'projects')}
        env.pop('LIVE_EVAL_ISOLATION_USER', None)
        result = subprocess.run([sys.executable, str(SHIM), '-p'], input='x', capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 75)
        self.assertIn('LIVE_EVAL_ISOLATION_USER', result.stderr)


class SkillPackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'checkout'
        self.repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        self.catalog = self.repo / 'skills'
        for relative, text in {
            'report-authoring/SKILL.md': 'Read references/evidence.md',
            'report-authoring/references/evidence.md': 'Use the actual stack',
            'diagramming-style/SKILL.md': 'Read references/style.md',
            'diagramming-style/references/style.md': 'Render both themes',
            'diagramming-style/scripts/render.py': '# renderer',
        }.items():
            path = self.catalog / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        subprocess.run(['git', '-C', str(self.repo), 'add', 'skills'], check=True)
        (self.repo / '.env').write_text('PRIVATE')
        (self.catalog / 'report-authoring' / 'untracked-secret').write_text('PRIVATE')
        self.work = self.root / 'work'
        self.work.mkdir()

    def test_executor_receives_complete_tracked_packages_and_reference_location(self):
        argv = ['-p', '--output-format', 'stream-json', '--append-system-prompt', 'skill instructions']
        actual = sandbox.stage_skill_catalog(self.catalog, self.work, argv)
        package = self.work / '.eval-skills'
        self.assertEqual((package / 'report-authoring/references/evidence.md').read_text(),
                         'Use the actual stack')
        self.assertTrue((package / 'diagramming-style/scripts/render.py').is_file())
        self.assertFalse((package / 'report-authoring/untracked-secret').exists())
        self.assertFalse((package / '.env').exists())
        self.assertFalse((package / '.git').exists())
        prompt = actual[actual.index('--append-system-prompt') + 1]
        self.assertIn('skill instructions', prompt)
        self.assertIn(str(package), prompt)
        self.assertNotIn(str(self.repo), prompt)
        self.assertEqual(argv[-1], 'skill instructions')

    def test_isolated_executor_can_find_references_but_receives_no_checkout_location(self):
        original_run = subprocess.run
        launched = []
        home = self.root / 'home'
        home.mkdir()

        def run(command, **kwargs):
            if command[0] == 'git':
                return original_run(command, **kwargs)
            if '--append-system-prompt' in command:
                launched.append(command)
                prompt = command[command.index('--append-system-prompt') + 1]
                self.assertIn(str(self.work / '.eval-skills'), prompt)
                self.assertNotIn(str(self.repo), prompt)
                self.assertTrue((self.work / '.eval-skills/report-authoring/references/evidence.md').is_file())
                self.assertFalse(any(v.startswith('LIVE_EVAL_SKILLS_DIR=') for v in command))
            return subprocess.CompletedProcess(command, 0)

        with patch.object(sandbox.os, 'getcwd', return_value=str(self.work)), \
                patch.object(sandbox.tempfile, 'mkdtemp', return_value=str(home)), \
                patch.object(sandbox, 'run_claude', side_effect=lambda command, *args: (run(command).returncode, 0.1)), \
                patch.object(sandbox.subprocess, 'run', side_effect=run):
            code = sandbox.run_isolated('eval', 'http://localhost:3128', '/bin/claude',
                                        ['-p', '--output-format', 'stream-json',
                                         '--append-system-prompt', 'skill instructions'],
                                        {'LIVE_EVAL_SKILLS_DIR': str(self.catalog)})
        self.assertEqual(code, (0, 0.1))
        self.assertEqual(len(launched), 1)
        self.assertIn('--no-session-persistence', launched[0])

    def test_grader_does_not_receive_skill_packages(self):
        def temporary(prefix):
            directory = self.root / prefix
            directory.mkdir()
            return str(directory)

        with patch.object(sandbox.tempfile, 'mkdtemp', side_effect=temporary), \
                patch.object(sandbox, 'stage_skill_catalog', side_effect=AssertionError('grader packages')), \
                patch.object(sandbox, 'run_claude', return_value=(0, 0.1)) as run_claude, \
                patch.object(sandbox.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)):
            self.assertEqual(sandbox.run_isolated(
                'eval', 'http://localhost:3128', '/bin/claude', ['-p'],
                {'LIVE_EVAL_SKILLS_DIR': str(self.catalog)}), (0, 0.1))
        command, executor, _ = run_claude.call_args.args
        self.assertFalse(executor)
        self.assertEqual(command[-3:], ['--output-format', 'json', '--no-session-persistence'])

    def test_package_rejects_symlinks_and_existing_destination(self):
        target = self.catalog / 'report-authoring/references/evidence.md'
        target.unlink()
        target.symlink_to(self.repo / '.env')
        with self.assertRaises(ValueError):
            sandbox.stage_skill_catalog(self.catalog, self.work, ['--append-system-prompt', 'x'])
        self.assertFalse((self.work / '.eval-skills').exists())
        target.unlink()
        target.write_text('safe')
        (self.work / '.eval-skills').mkdir()
        with self.assertRaises(FileExistsError):
            sandbox.stage_skill_catalog(self.catalog, self.work, ['--append-system-prompt', 'x'])

    def test_package_rejects_directory_symlinks_before_copying(self):
        reference = self.catalog / 'report-authoring/references'
        (reference / 'evidence.md').unlink()
        reference.rmdir()
        reference.symlink_to(self.repo, target_is_directory=True)
        with self.assertRaises(ValueError):
            sandbox.stage_skill_catalog(self.catalog, self.work, ['--append-system-prompt', 'x'])
        self.assertFalse((self.work / '.eval-skills').exists())


class GatewayTests(unittest.TestCase):
    REQUEST = {'model': 'fixture-model', 'messages': [{'role': 'user', 'content': 'fixture'}]}

    def request(self, address, path, payload=None, **headers):
        with contextlib.closing(http.client.HTTPConnection(*address, timeout=5)) as client:
            body = json.dumps(self.REQUEST if payload is None else payload).encode()
            client.request('POST', path, body, {'Authorization': 'Bearer executor-value',
                                                'X-API-Key': 'executor-value', **headers})
            reply = client.getresponse()
            return reply.status, reply.read()

    def test_only_messages_receive_runner_credentials(self):
        response = type('Response', (), {
            'status': 200, 'headers': {'Content-Type': 'application/json'},
            'read1': io.BytesIO(b'{}').read1,
        })()
        with patch.object(gateway, 'exchange', return_value=('provider-value', 120)) as exchange, \
                patch.object(gateway.http.client, 'HTTPSConnection') as upstream, \
                gateway.serve(lambda: 'github-value', {}, ('127.0.0.1', 0)) as address:
            self.assertEqual(self.request(address, '/v1/oauth/token')[0], 404)
            exchange.assert_not_called()
            upstream.assert_not_called()
            upstream.return_value.getresponse.return_value = response
            self.assertEqual(self.request(address, '/v1/messages?beta=true'), (200, b'{}'))
            exchange.assert_called_once_with('github-value', {})
            upstream.assert_called_once_with(gateway.PROVIDER, timeout=120)
            method, path, body, headers = upstream.return_value.request.call_args.args
            self.assertEqual((method, path), ('POST', '/v1/messages?beta=true'))
            self.assertEqual(json.loads(body), self.REQUEST)
            self.assertEqual(headers['Authorization'], 'Bearer provider-value')
            self.assertNotIn('X-API-Key', headers)

    def test_provider_capabilities_are_rejected_before_credential_exchange(self):
        rejected = [
            ({**self.REQUEST, 'mcp_servers': []}, {}),
            ({**self.REQUEST, 'tools': [{'type': 'server_fixture'}]}, {}),
            ({**self.REQUEST, 'messages': [{'role': 'user', 'content': [
                {'type': 'image', 'source': {'type': 'url'}}]}]}, {}),
            (self.REQUEST, {'anthropic-beta': 'unapproved-fixture'}),
        ]
        with patch.object(gateway, 'exchange') as exchange, \
                patch.object(gateway.http.client, 'HTTPSConnection') as upstream, \
                gateway.serve(lambda: 'github-value', {}, ('127.0.0.1', 0)) as address:
            for payload, headers in rejected:
                with self.subTest(payload=payload, headers=headers):
                    status, data = self.request(address, '/v1/messages?beta=true', payload, **headers)
                    self.assertEqual(status, 400)
                    self.assertNotIn(b'fixture', data)
            exchange.assert_not_called()
            upstream.assert_not_called()

    def test_accepts_client_tool_results_and_inline_images(self):
        payload = {**self.REQUEST, 'tools': [{'name': 'Read', 'input_schema': {'type': 'object'},
                                              'defer_loading': True}],
                   'messages': [{'role': 'user', 'content': [{'type': 'tool_result',
                                'tool_use_id': 'fixture', 'content': [{'type': 'image',
                                 'source': {'type': 'base64', 'data': 'AA=='}}]}]},
                                {'role': 'system', 'content': [], 'output_config': {'effort': 'low'}}]}
        gateway.validate_request(json.dumps(payload).encode(), ['advanced-tool-use-2025-11-20'])

    def test_exchange_failure_never_reaches_messages_upstream(self):
        with patch.object(gateway, 'exchange', side_effect=ValueError('private value')), \
                patch.object(gateway.http.client, 'HTTPSConnection') as upstream, \
                gateway.serve(lambda: 'github-value', {}, ('127.0.0.1', 0)) as address:
            status, data = self.request(address, '/v1/messages')
            self.assertEqual(status, 502)
            self.assertNotIn(b'private value', data)
            upstream.return_value.request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
