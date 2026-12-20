#!/usr/bin/env python3
"""Check investigation opening order and publication-owned reference coverage."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[2] / 'publish-it/scripts/check_reference_links.py'
_spec = importlib.util.spec_from_file_location('publication_reference_runtime', _path)
_runtime = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_runtime)
globals().update({key: value for key, value in vars(_runtime).items() if not key.startswith('_')})

def verify_freshness(receipt, paths):
    _runtime.verify_freshness(receipt, paths)
    if receipt.get('passed') is False:
        raise ValueError('incomplete opening review')


def main():
    import argparse
    import hashlib
    import json
    import sys
    from headline_order import check, outline, validate_plan

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--artifact', action='append', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    baseline = parser.add_mutually_exclusive_group()
    baseline.add_argument('--previous', type=Path, help='prior receipt for a fresh local ranking')
    baseline.add_argument('--approved', type=Path, help='passing local receipt for publication checks')
    args = parser.parse_args()
    inputs = [args.manifest, *args.artifact]
    if args.approved:
        inputs.append(args.approved)
    if args.previous:
        inputs.append(args.previous)
    if args.output.is_symlink() or args.output.resolve() in {path.resolve() for path in inputs}:
        parser.error('coverage output must be a separate owned file')
    try:
        data = json.loads(args.manifest.read_text())
        receipt = _runtime.build_receipt(args.artifact, data)
        plan = data.get('opening')
        errors = []
        try:
            validate_plan(plan, data['references'])
            if args.previous:
                prior = _runtime.read_artifact(args.previous)
                previous = json.loads(prior)
                if not isinstance(previous, dict) or previous.get('schema') != 'reference-link-coverage/v1':
                    raise ValueError('expected prior coverage receipt')
                receipt['previous_sha256'] = hashlib.sha256(prior).hexdigest()
                old_plan = previous.get('opening')
                if isinstance(old_plan, dict) and old_plan.get('mode') == 'telemetry':
                    for field in ('inputs', 'claims'):
                        inventory = old_plan.get(field)
                        if isinstance(inventory, dict) and inventory.keys() - plan.get(field, {}).keys():
                            raise ValueError(f'prior {field} missing: retain explicit dispositions')
                    prior_claims = old_plan.get('claims')
                    if isinstance(prior_claims, dict):
                        for key, claim in prior_claims.items():
                            if not isinstance(claim, dict):
                                raise ValueError(f'{key}: malformed prior claim')
                            current = plan['claims'][key]
                            if set(claim.get('sources', [])) - set(current['sources']):
                                raise ValueError(f'{key}: retain prior claim sources')
                            if claim.get('confidence') == 'high' and current.get('confidence') != 'high':
                                raise ValueError(f'{key}: preserve the original source confidence')
                    prior_inputs = old_plan.get('inputs')
                    if isinstance(prior_inputs, dict):
                        for key, source in prior_inputs.items():
                            if not isinstance(source, dict):
                                continue
                            current = plan['inputs'][key]
                            if current['kind'] != source.get('kind'):
                                raise ValueError('prior source kind changed')
                            if (current['kind'] == 'rhyming-incident'
                                    and set(source.get('linked', [])) - set(current['linked'])):
                                raise ValueError('prior investigation link disappeared')
                if (plan['mode'] == 'telemetry' and isinstance(old_plan, dict)
                        and old_plan.get('review_id') == plan['review_id']):
                    raise ValueError('re-evaluate candidates under a fresh review_id even after a pass')
            if args.approved:
                approved = json.loads(args.approved.read_text())
                if (not isinstance(approved, dict)
                        or approved.get('schema') != 'reference-link-coverage/v1'
                        or approved.get('passed') is not True or approved.get('unresolved') != 0
                        or approved.get('opening_errors') != [] or not approved.get('artifacts')
                        or approved.get('opening') != plan):
                    raise ValueError('opening differs from approved local review or approval missing')
        except ValueError as error:
            errors.append({'review': str(error)})
        else:
            if plan['mode'] == 'telemetry':
                for path, record in zip(args.artifact, receipt['artifacts']):
                    raw = _runtime.read_artifact(path)
                    if hashlib.sha256(raw).hexdigest() != record['sha256']:
                        raise ValueError('artifact changed during opening review')
                    events = outline(raw, path.suffix.lower())
                    try:
                        check(events, plan)
                    except ValueError as error:
                        errors.append({'artifact': path.name, 'error': str(error)})
        receipt.update(opening=plan, opening_errors=errors, passed=not (errors or receipt['unresolved']))
        _runtime.write_receipt(args.output, receipt)
        print(f"{receipt['unresolved']} unresolved references, {len(errors)} opening errors")
        return int(not receipt['passed'])
    except (ValueError, OSError, ImportError, KeyError, RuntimeError) as error:
        try:
            _runtime.write_receipt(args.output, {'status': 'unavailable', 'passed': False,
                                                'unresolved': None})
        except OSError:
            pass
        print(f'Validation unavailable ({type(error).__name__}).', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
