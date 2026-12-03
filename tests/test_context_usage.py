"""Host routing, native adapter semantics and sanitized context observations."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/token-usage/scripts'
sys.path.insert(0, str(SCRIPTS))
try:
    import context_usage as context
except ImportError:
    context = None
finally:
    sys.path.pop(0)


class ContextTests(unittest.TestCase):
    def test_host_detection_fails_closed(self):
        self.assertIsNotNone(context)
        self.assertEqual(context.detect({'CODEX_THREAD_ID': 'abc'}), 'codex')
        self.assertEqual(context.detect({'CLAUDECODE': '1'}), 'claude')
        self.assertEqual(context.detect({}), 'unsupported')
        self.assertEqual(context.detect({'CODEX_THREAD_ID': 'abc', 'CLAUDECODE': '1'}), 'unsupported')

    def test_unsupported_host_does_not_read_stdin_or_create_files(self):
        result = subprocess.run([sys.executable, str(SCRIPTS / 'context_usage.py'),
                                 'capture', '--host', 'other'], input='not json',
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'skipped')

    def test_codex_uses_last_context_not_cumulative_tokens(self):
        self.assertIsNotNone(context)
        data = {'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {
            'model_context_window': 1000, 'last_token_usage': {'total_tokens': 300},
            'total_token_usage': {'total_tokens': 9000}}}}
        result = context.adapt('codex', data, 's')
        self.assertEqual(result['used_percent'], 30)
        self.assertEqual(result['free_percent'], 70)
        self.assertEqual(result['used_tokens'], 300)

    def test_claude_preserves_native_percent_and_unknown_after_compaction(self):
        self.assertIsNotNone(context)
        data = {'session_id': 's', 'context_window': {'used_percentage': 23,
            'remaining_percentage': 77, 'context_window_size': 1000,
            'current_usage': {'input_tokens': 100, 'cache_read_input_tokens': 130}}}
        result = context.adapt('claude', data, 's')
        self.assertEqual((result['used_percent'], result['used_tokens']), (23, 230))
        data['context_window']['current_usage'] = None
        result = context.adapt('claude', data, 's')
        self.assertIsNone(result['used_percent'])
        with self.assertRaises(ValueError):
            context.adapt('claude', data, 'other')

    def test_deduplicates_completed_compactions_without_adding_percentages(self):
        self.assertIsNotNone(context)
        def row(host, session, native):
            return context.observation(host, native, 'docs/tasks/TASK-example.md', session)
        sample = row('claude', 's', {'session_id': 's', 'context_window': {
            'used_percentage': 40, 'remaining_percentage': 60,
            'current_usage': {'input_tokens': 400}, 'context_window_size': 1000}})
        event = row('claude', 's', {'type': 'system', 'subtype': 'compact_boundary',
                                  'sessionId': 's', 'uuid': 'compact-1'})
        other = row('codex', 'child', {'method': 'item/started', 'params': {
            'threadId': 'child', 'item': {'type': 'contextCompaction', 'id': 'c'}}})
        result = context.summarize([sample, event, event, other],
                                   'docs/tasks/TASK-example.md', sample['observed_at'], other['observed_at'])
        self.assertEqual(result['observed_completed_compactions'], 1)
        self.assertEqual(result['sessions'][0]['minimum_free_percent'], 60)
        self.assertNotIn('total_percent', result)
        self.assertEqual(result['sessions'][1]['observed_completed_compactions'], None)

    def test_invalid_telemetry_rejected(self):
        self.assertIsNotNone(context)
        for value in (-1, True, float('nan'), 101):
            with self.subTest(value=value), self.assertRaises(ValueError):
                context.adapt('claude', {'session_id': 's', 'context_window': {
                    'used_percentage': value, 'current_usage': {'input_tokens': 1}}}, 's')

    def test_capture_preserves_native_observation_time(self):
        native = {'type': 'compacted', 'timestamp': '2026-10-16T10:00:00Z',
                  'payload': {'compaction_response_id': 'c'}}
        row = context.observation('codex', native, 'docs/tasks/TASK-example.md', 's')
        self.assertEqual(row['observed_at'], native['timestamp'])
        self.assertGreater(row['captured_at'], row['observed_at'])
        native['timestamp'] = '2999-01-01T00:00:00Z'
        with self.assertRaises(ValueError):
            context.observation('codex', native, 'docs/tasks/TASK-example.md', 's')

    def test_context_file_reads_are_regular_and_bounded(self):
        from unittest.mock import patch
        import io
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root).resolve()
            with self.assertRaises(ValueError):
                context.read_bounded(directory, 10)
            source = directory / 'sample.json'
            source.write_bytes(b'12345678901')
            with self.assertRaises(ValueError):
                context.read_bounded(source, 10)
            source.write_bytes(b'1')
            # A growing source must be capped even after an acceptable stat.
            with patch.object(Path, 'open', return_value=io.BytesIO(b'x' * 100)):
                with self.assertRaises(ValueError):
                    context.read_bounded(source, 10)

    def test_capture_saves_private_sanitized_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root).resolve() / 'sample.json'
            payload = {'session_id': 's', 'context_window': {}, 'secret': 'PRIVATE'}
            args = [sys.executable, str(SCRIPTS / 'context_usage.py'), 'capture', '--host', 'claude',
                    '--task-artifact', 'docs/tasks/TASK-example.md', '--session-id', 's', '--output', str(output)]
            run = subprocess.run(args, input=json.dumps(payload), capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            self.assertNotIn('PRIVATE', output.read_text() + run.stdout)
            self.assertNotEqual(subprocess.run(args, input=json.dumps(payload), capture_output=True,
                                               text=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
