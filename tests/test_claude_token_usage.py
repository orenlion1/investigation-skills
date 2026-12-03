"""Claude and Codex share accounting gates while retaining provider semantics."""
import copy
import json
import unittest
import test_token_usage as fixtures


class ClaudeTokenTests(unittest.TestCase):
    source = fixtures.TokenUsageTests.source
    proof = fixtures.TokenUsageTests.proof
    # Reuse filesystem/proof helpers, not Codex-specific behavior tests.
    def setUp(self):
        fixture = fixtures.TokenUsageTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root = fixture.root
        self.records = [self.row('user', 'request', None, 0,
                                message={'role': 'user', 'content': 'run ' + fixtures.TASK}),
            self.row('assistant', 'a', 'request', 2, message={'id': 'msg-1', 'model': 'claude-example',
                'usage': {'input_tokens': 100, 'cache_creation_input_tokens': 20,
                          'cache_read_input_tokens': 50, 'output_tokens': 10}})]

    @staticmethod
    def row(kind, uuid, parent, second, **extra):
        return {'type': kind, 'uuid': uuid, 'parentUuid': parent, 'sessionId': 'root',
                'timestamp': f'2026-10-16T10:00:{second:02d}Z', **extra}

    def manifest(self):
        return {'schema': 'investigation-token-usage-bindings/v1', 'task_artifact': fixtures.TASK,
                'sources': [self.source(self.records)],
                'bindings': [{'thread_id': 'root', 'turn_id': 'request', 'proof': self.proof(1)}],
                'window': {'from': self.records[0]['timestamp'], 'to': self.records[-1]['timestamp'],
                           'start': self.proof(1), 'end': self.proof(len(self.records))}}


    def test_native_cache_semantics_and_response_dedup(self):
        self.records.append(copy.deepcopy(self.records[-1]))
        result = fixtures.collector.collect(self.manifest())
        self.assertEqual(result['usage']['tokens']['input_tokens'], 170)
        self.assertEqual(result['usage']['tokens']['total_tokens'], 180)
        self.assertEqual(result['usage']['tokens']['cached_input_tokens'], 50)
        self.assertIsNone(result['usage']['tokens']['reasoning_output_tokens'])
        self.assertEqual(result['usage']['record_count'], 1)
        self.assertEqual(result['sessions'][0]['host'], 'claude')


    def test_conflicts_other_tasks_and_missing_cache_fields_fail_or_stay_unknown(self):
        self.records.append(copy.deepcopy(self.records[-1]))
        self.records[-1]['message']['usage']['output_tokens'] = 20
        with self.assertRaises(ValueError):
            fixtures.collector.collect(self.manifest())
        self.records.pop()
        self.records[0]['message']['content'] = 'run docs/tasks/TASK-other.md'
        with self.assertRaises(ValueError):
            fixtures.collector.collect(self.manifest())
        self.records[0]['message']['content'] = 'run ' + fixtures.TASK
        del self.records[1]['message']['usage']['cache_read_input_tokens']
        result = fixtures.collector.collect(self.manifest())
        self.assertIsNone(result['usage']['tokens']['total_tokens'])


    def test_unbound_revision_and_tool_results(self):
        self.records.extend([self.row('user', 'tool', 'a', 3,
            message={'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 't', 'content': 'PRIVATE'}]}),
            self.row('user', 'other', 'tool', 4, message={'role': 'user', 'content': 'Unrelated request'}),
            self.row('assistant', 'b', 'other', 5, message={**self.records[1]['message'], 'id': 'msg-2'})])
        manifest = self.manifest()
        # End in admitted original turn; later unrelated responses cannot enter the population.
        manifest['window']['end'] = self.proof(3)
        manifest['window']['to'] = self.records[2]['timestamp']
        result = fixtures.collector.collect(manifest)
        self.assertEqual(result['usage']['tokens']['total_tokens'], 180)
        self.assertNotIn('PRIVATE', json.dumps(result))


    def test_child_dispatch_is_hashed_and_prompt_bound(self):
        prompt = 'Inspect errors only'
        self.records[1]['message']['content'] = [{'type': 'tool_use', 'id': 'tool-1',
            'name': 'Agent', 'input': {'prompt': prompt}}]
        self.records.append(self.row('user', 'result', 'a', 8,
            message={'content': [{'type': 'tool_result', 'tool_use_id': 'tool-1', 'content': 'PRIVATE'}]},
            toolUseResult={'agentId': 'child'}))
        child = [self.row('user', 'child-request', None, 3, agentId='child', isSidechain=True,
                          message={'content': prompt}),
                 self.row('assistant', 'child-response', 'child-request', 4, agentId='child', isSidechain=True,
                          message={**self.records[1]['message'], 'id': 'child-msg'})]
        manifest = self.manifest()
        selected = self.source(child, 'child')
        selected.update(agent_id='child', parent_link={**self.proof(3),
            'child_prompt': self.proof(1, child, 'child')})
        manifest['sources'].append(selected)
        result = fixtures.collector.collect(manifest)
        self.assertEqual(result['usage']['tokens']['total_tokens'], 360)
        self.assertEqual(result['child_usage']['tokens']['total_tokens'], 180)
        self.assertNotIn('PRIVATE', json.dumps(result))
        selected['parent_link']['sha256'] = 'wrong'
        with self.assertRaises(ValueError):
            fixtures.collector.collect(manifest)
        manifest['sources'].pop()
        self.assertIn('expected_source_missing', {gap['reason'] for gap in
                      fixtures.collector.collect(manifest)['coverage']['gaps']})

    def test_shorthand_requires_successful_native_bash_result(self):
        self.records[0]['message']['content'] = 'run task'
        self.records[1]['message']['content'] = [{'type': 'tool_use', 'id': 'bash-1',
                                                'name': 'Bash', 'input': {'command': 'finalize'}}]
        self.records.append(self.row('user', 'tool-result', 'a', 3, cwd=str(self.root),
            message={'content': [{'type': 'tool_result', 'tool_use_id': 'bash-1', 'content': 'ok'}]},
            toolUseResult={'stdout': 'Finalized: ' + str(self.root / fixtures.TASK) + '\n',
                           'interrupted': False}))
        manifest = self.manifest()
        manifest['bindings'][0]['task_resolution'] = self.proof(3)
        self.assertEqual(fixtures.collector.collect(manifest)['usage']['tokens']['total_tokens'], 180)
        self.records[2]['message']['content'][0]['is_error'] = True
        manifest = self.manifest()
        manifest['bindings'][0]['task_resolution'] = self.proof(3)
        with self.assertRaises(ValueError):
            fixtures.collector.collect(manifest)

    def test_collector_skips_unknown_host_before_manifest_read(self):
        import subprocess
        import sys
        result = subprocess.run([sys.executable, str(fixtures.SCRIPT), '--host', 'other',
                                 '--manifest', '/does/not/exist'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'skipped')

    def test_continuation_uses_native_uuid_and_hashed_user_record(self):
        self.records.extend([self.row('user', 'revision', 'a', 3,
                                      message={'content': 'Improve the captions'}),
                             self.row('assistant', 'b', 'revision', 4,
                                      message={**self.records[1]['message'], 'id': 'msg-2'})])
        manifest = self.manifest()
        manifest['bindings'].append({'thread_id': 'root', 'turn_id': 'revision',
            'continuation_of': 'request', 'proof': self.proof(3)})
        result = fixtures.collector.collect(manifest)
        self.assertEqual(result['usage']['tokens']['total_tokens'], 360)
        manifest['bindings'][1]['proof']['sha256'] = 'wrong'
        with self.assertRaises(ValueError):
            fixtures.collector.collect(manifest)

    def test_compaction_marker_is_not_zero_cost_or_extra_tokens(self):
        self.records.append(self.row('system', 'compact', 'a', 3, subtype='compact_boundary'))
        result = fixtures.collector.collect(self.manifest())
        self.assertEqual(result['usage']['tokens']['total_tokens'], 180)
        self.assertIsNone(result['compaction_usage']['tokens']['total_tokens'])
        self.assertIn('compaction_usage_unavailable', {gap['reason'] for gap in result['coverage']['gaps']})

    def test_missing_usage_in_partly_metered_turn_is_a_coverage_gap(self):
        self.records.append(self.row('assistant', 'unmetered', 'a', 3,
                                     message={'id': 'msg-no-usage', 'model': 'claude-example'}))
        result = fixtures.collector.collect(self.manifest())
        self.assertEqual(result['usage']['tokens']['total_tokens'], 180)
        self.assertEqual(result['coverage']['status'], 'partial')
        self.assertIn('claude_response_usage_unavailable', {gap['reason'] for gap in result['coverage']['gaps']})
