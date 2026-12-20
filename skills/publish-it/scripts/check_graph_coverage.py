#!/usr/bin/env python3
"""Compare reviewed dashboard evidence to the page's chart layout and data bindings."""
import argparse
import json
import re
import sys
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate key')
    return result


def read(path):
    value = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError('expected object')
    return value


def text(value):
    return isinstance(value, str) and bool(value.strip())


READING_FIELDS = {'measure', 'population', 'window', 'limits'}


def validate(spec, require_reading):
    if require_reading or (isinstance(spec, dict) and 'reading' in spec):
        reading = spec.get('reading') if isinstance(spec, dict) else None
        if (not isinstance(reading, dict) or set(reading) != READING_FIELDS
                or not all(text(value) for value in reading.values())):
            raise ValueError('incomplete chart interpretation')
    if not isinstance(spec, dict) or not text(spec.get('source')):
        raise ValueError('missing evidence source')
    mode = spec.get('mode')
    if mode == 'static':
        if not text(spec.get('reason')) or not re.fullmatch('[0-9a-f]{64}', spec.get('sha256', '')):
            raise ValueError('static evidence needs a reason and figure digest')
        return
    if mode not in ('live', 'linked'):
        raise ValueError('unknown capability')
    target = spec.get('target')
    if not isinstance(target, dict) or not text(target.get('datasourceUid')):
        raise ValueError('missing datasource')
    query = target.get('query')
    if not isinstance(query, dict) or not query or not any(text(v) for v in query.values()):
        raise ValueError('missing query')
    windows = spec.get('windows')
    if not isinstance(windows, dict) or not windows:
        raise ValueError('missing windows')
    for key, window in windows.items():
        if not text(key) or not isinstance(window, dict) or not all(text(window.get(k)) for k in ('from', 'to')):
            raise ValueError('missing range')


def canonical(value):
    # JSON booleans and numbers are distinct even though Python compares True == 1.
    return json.dumps(value, sort_keys=True, allow_nan=False)


def compare(inventory, layout, bindings, require_reading=False):
    graphs = inventory.get('graphs')
    if inventory.get('reviewed') is not True or not isinstance(graphs, dict) or not graphs:
        raise ValueError('reviewed graphs required')
    panels = layout.get('panels')
    if not isinstance(panels, dict):
        raise ValueError('missing panel map')
    errors = []
    for index, (key, spec) in enumerate(graphs.items(), 1):
        if not text(key):
            raise ValueError('missing graph identity')
        validate(spec, require_reading)
        panel = panels.get(key)
        if not isinstance(panel, dict):
            problem = 'missing graph'
        elif panel.get('mode') != spec['mode']:
            problem = 'wrong rendering mode'
        elif 'reading' in spec and panel.get('reading') != spec['reading']:
            problem = 'missing or changed chart interpretation'
        elif spec['mode'] == 'static':
            problem = None if panel.get('sha256') == spec['sha256'] and 'binding' not in panel else 'wrong static figure'
        else:
            binding = bindings.get(panel.get('binding'))
            if not isinstance(binding, dict) or not text(panel.get('binding')):
                problem = 'missing binding'
            elif canonical({k: v for k, v in binding.items() if k != 'title'}) != canonical(spec['target']):
                problem = 'different datasource or query'
            elif canonical(layout.get('windows')) != canonical(spec['windows']):
                problem = 'different time windows'
            else:
                problem = None
        if problem:
            errors.append(f'Graph {index}: {problem}')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--layout', type=Path, required=True)
    parser.add_argument('--bindings', type=Path)
    parser.add_argument('--require-reading', action='store_true',
                        help='require reviewed interpretation for every graph, including static figures')
    args = parser.parse_args()
    try:
        inventory = read(args.inventory)
        errors = compare(inventory, read(args.layout), read(args.bindings) if args.bindings else {},
                         require_reading=args.require_reading)
    except (OSError, TypeError, ValueError, RecursionError):
        print('Graph coverage unavailable. Check input files and reviewed inventory.', file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    print(f"{len(inventory['graphs'])} reviewed graphs, {len(errors)} mismatches")
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
