#!/usr/bin/env python3
"""Capture sanitized context observations; skip unsupported runtimes before reading input."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import re
from pathlib import Path
import sys

from collect_token_usage import digest, identity, require, timestamp, unique_object, EvidenceError

SCHEMA = 'investigation-context-observation/v1'


def detect(env):
    codex = bool(env.get('CODEX_THREAD_ID'))
    claude = env.get('CLAUDECODE') == '1'
    return 'codex' if codex and not claude else 'claude' if claude and not codex else 'unsupported'


def numeric(value, maximum=None):
    require(value is None or type(value) in (int, float) and math.isfinite(value)
            and value >= 0 and (maximum is None or value <= maximum), 'invalid_context_value')
    return value


def adapt(host, data, session):
    result = dict.fromkeys(('used_tokens', 'window_tokens', 'used_percent', 'free_percent',
                            'compaction_id', 'compaction_state'))
    if host == 'claude':
        require(data.get('session_id', data.get('sessionId')) == session, 'context_session_mismatch')
        window = data.get('context_window')
        if isinstance(window, dict):
            result['window_tokens'] = numeric(window.get('context_window_size'))
            # Claude resets current_usage after compact; old percentages are then stale.
            if window.get('current_usage') and any(window['current_usage'].values()):
                result['used_percent'] = numeric(window.get('used_percentage'), 100)
                result['free_percent'] = numeric(window.get('remaining_percentage'), 100)
                values = window['current_usage']
                fields = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
                if all(type(values.get(key, 0)) is int for key in fields):
                    result['used_tokens'] = sum(numeric(values.get(key, 0)) for key in fields)
        elif data.get('type') == 'system' and data.get('subtype') == 'compact_boundary':
            result.update(compaction_id=identity(data.get('uuid')), compaction_state='completed')
        else:
            raise EvidenceError('unsupported_context_record')
    else:
        require(host == 'codex', 'unsupported_context_host')
        payload = data.get('payload', {})
        if data.get('type') == 'event_msg' and payload.get('type') == 'token_count':
            info = payload.get('info') or {}
            result['window_tokens'] = numeric(info.get('model_context_window'))
            result['used_tokens'] = numeric((info.get('last_token_usage') or {}).get('total_tokens'))
        elif data.get('method') == 'thread/tokenUsage/updated':
            params = data['params']
            require(params['threadId'] == session, 'context_session_mismatch')
            info = params['tokenUsage']
            result['window_tokens'] = numeric(info.get('modelContextWindow'))
            result['used_tokens'] = numeric((info.get('last') or {}).get('totalTokens'))
        elif data.get('method') in ('item/started', 'item/completed'):
            params = data['params']
            require(params['threadId'] == session and params['item']['type'] == 'contextCompaction',
                    'unsupported_context_record')
            result.update(compaction_id=identity(params['item']['id']),
                          compaction_state=data['method'].split('/')[1])
        elif data.get('type') == 'compacted':
            result.update(compaction_id=identity(payload.get('compaction_response_id') or digest(data)),
                          compaction_state='completed')
        else:
            raise EvidenceError('unsupported_context_record')
        if result['used_tokens'] is not None and result['window_tokens']:
            result['used_percent'] = min(100, 100 * result['used_tokens'] / result['window_tokens'])
            result['free_percent'] = 100 - result['used_percent']
    used, free = result['used_percent'], result['free_percent']
    require(used is None or free is None or abs(used + free - 100) <= 1, 'context_percent_mismatch')
    return result


def observation(host, native, task, session):
    require(re.fullmatch(r'docs/tasks/TASK-[a-z0-9-]+\.md', task), 'invalid_task_artifact')
    captured = datetime.now(timezone.utc)
    observed = native.get('timestamp')
    if observed is not None:
        require(timestamp(observed) <= captured, 'context_observation_in_future')
    else:
        observed = captured.isoformat()
    return {'schema': SCHEMA, 'host': host, 'task_artifact': task, 'session_id': identity(session),
            'observed_at': observed, 'captured_at': captured.isoformat(),
            'native_sha256': digest(native), **adapt(host, native, session)}


def summarize(records, task, start, end):
    start, end = timestamp(start), timestamp(end)
    require(start <= end, 'invalid_window')
    sessions = {}
    for row in records:
        require(row.get('schema') == SCHEMA and row['task_artifact'] == task, 'context_scope_mismatch')
        require(row['host'] in ('codex', 'claude'), 'unsupported_context_host')
        if not start <= timestamp(row['observed_at']) <= end:
            continue
        for key in ('used_tokens', 'window_tokens', 'used_percent', 'free_percent'):
            numeric(row[key], 100 if key.endswith('percent') else None)
        identity(row['session_id'])
        require(row['compaction_state'] in (None, 'started', 'completed'), 'invalid_compaction_state')
        if row['compaction_state']:
            identity(row['compaction_id'])
        require(row['compaction_state'] is None or row['compaction_id'] is not None, 'invalid_compaction_state')
        # Retain the defined metadata only; never propagate arbitrary saved JSON fields.
        row = {key: row[key] for key in ('schema', 'host', 'task_artifact', 'session_id', 'observed_at',
               'native_sha256', 'captured_at', 'used_tokens', 'window_tokens', 'used_percent', 'free_percent',
               'compaction_id', 'compaction_state')}
        require(re.fullmatch(r'[0-9a-f]{64}', row['native_sha256']), 'invalid_context_proof')
        require(timestamp(row['observed_at']) <= timestamp(row['captured_at']), 'invalid_context_time')
        used, free_value = row['used_percent'], row['free_percent']
        require(used is None or free_value is None or abs(used + free_value - 100) <= 1,
                'context_percent_mismatch')
        key = row['host'], row['session_id']
        sessions.setdefault(key, []).append(row)
    output = []
    for (host, session), values in sessions.items():
        values.sort(key=lambda row: timestamp(row['observed_at']))
        snapshots = [row for row in values if row['compaction_state'] is None]
        percentages = [row['used_percent'] for row in snapshots if row['used_percent'] is not None]
        free = [row['free_percent'] for row in snapshots if row['free_percent'] is not None]
        compact = {row['compaction_id'] for row in values if row['compaction_state'] == 'completed'}
        output.append({'host': host, 'session_id': session, 'snapshot_count': len(snapshots),
            'peak_used_percent': max(percentages, default=None), 'minimum_free_percent': min(free, default=None),
            'latest': snapshots[-1] if snapshots else None,
            'observed_completed_compactions': len(compact) if compact else None})
    known = [row['observed_completed_compactions'] for row in output
             if row['observed_completed_compactions'] is not None]
    return {'schema': 'investigation-context-usage/v1', 'task_artifact': task,
            'from': start.isoformat(), 'to': end.isoformat(),
            'observed_completed_compactions': sum(known) if known else None, 'sessions': output}


def render(data):
    count = data['observed_completed_compactions']
    lines = ['### Context usage', '', 'Observed completed compactions (all recorded sessions): '
             + ('unavailable' if count is None else str(count)), '', '| Host / session | Peak used % | Minimum free % | Observed completed compactions |',
             '| --- | --- | --- | --- |']
    for row in data['sessions']:
        def number(value):
            return 'unavailable' if value is None else str(round(value, 2))
        lines.append('| ' + ' | '.join([row['host'] + ' / ' + row['session_id'],
                     number(row['peak_used_percent']), number(row['minimum_free_percent']),
                     number(row['observed_completed_compactions'])]) + ' |')
    return '\n'.join(lines) + '\n'



def read_bounded(path, limit):
    path = Path(path)
    require(path.is_absolute() and path.is_file() and not path.is_symlink()
            and not any(parent.is_symlink() for parent in path.parents), 'unsafe_context_source')
    require(path.stat().st_size <= limit, 'context_source_size_limit')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, 'context_source_size_limit')
    return raw


def collect(manifest_path):
    manifest = json.loads(read_bounded(manifest_path, 1024 * 1024), object_pairs_hook=unique_object)
    require(manifest['schema'] == 'investigation-context-bindings/v1', 'invalid_context_manifest')
    require(isinstance(manifest['sources'], list) and 0 < len(manifest['sources']) <= 10000,
            'context_source_limit')
    records = []
    for item in manifest['sources']:
        raw = read_bounded(item['path'], 16384)
        require(hashlib.sha256(raw).hexdigest() == item['sha256'], 'context_proof_mismatch')
        records.append(json.loads(raw, object_pairs_hook=unique_object))
    return summarize(records, manifest['task_artifact'], manifest['from'], manifest['to'])


def progress(row):
    def number(value):
        return 'unavailable' if value is None else str(round(value, 2)) + '%'
    return ('Context (' + row['host'] + '/' + row['session_id'] + '): '
            + number(row['used_percent']) + ' used / ' + number(row['free_percent'])
            + ' free; compaction: ' + (row['compaction_state'] or 'no event in this observation')
            + '; observed ' + row['observed_at'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('detect', 'capture', 'summarize'))
    parser.add_argument('--host', default='auto')
    parser.add_argument('--task-artifact')
    parser.add_argument('--session-id')
    parser.add_argument('--output')
    parser.add_argument('--manifest')
    args = parser.parse_args(argv)
    host = detect(os.environ) if args.host == 'auto' else args.host
    if args.command != 'summarize' and host not in ('codex', 'claude'):
        print(json.dumps({'status': 'skipped', 'reason': 'unsupported_or_ambiguous_host'}))
        return 0
    try:
        if args.command == 'detect':
            print(json.dumps({'status': 'supported', 'host': host}))
            return 0
        if args.command == 'capture':
            raw = sys.stdin.read(1024 * 1024 + 1)
            require(len(raw) <= 1024 * 1024, 'context_input_size_limit')
            row = observation(host, json.loads(raw, object_pairs_hook=unique_object),
                              args.task_artifact, args.session_id)
            path = Path(args.output)
            require(path.is_absolute() and not any(p.is_symlink() for p in path.parents), 'unsafe_context_output')
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as stream:
                json.dump(row, stream, allow_nan=False)
            print(json.dumps({'observation': row, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                              'progress': progress(row)}, allow_nan=False))
        else:
            data = collect(args.manifest)
            print(json.dumps({'summary': data, 'details': render(data)}, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(json.dumps({'status': 'failed', 'code': error.code if isinstance(error, EvidenceError)
                          else 'invalid_context_evidence'}), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
