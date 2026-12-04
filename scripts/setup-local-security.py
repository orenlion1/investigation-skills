#!/usr/bin/env python3
"""Set up the private disclosure preflight and the live-eval federation rule."""

import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import tempfile
import warnings


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'orenlion1/investigation-skills'
PROFILE = 'public-repo-security'
WORKFLOW = 'live-behavioral-evals.yml'
ENVIRONMENT = 'live-evals'
AUDIENCE = 'https://api.anthropic.com'
MAX_BYTES = 48 * 1024


def read_fingerprints(path):
    with path.open('rb') as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('The approved fingerprint file exceeds the supported size.')
    try:
        entries = json.loads(data)
    except (UnicodeError, ValueError):
        raise ValueError('The fingerprint file must contain approved JSON.') from None
    if not isinstance(entries, list) or not entries or any(
        not isinstance(entry, dict) or set(entry) != {'length', 'sha256'}
        or type(entry['length']) is not int or not 3 <= entry['length'] <= 128
        or not isinstance(entry['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', entry['sha256'])
        for entry in entries
    ):
        raise ValueError('Expected a nonempty list of approved length and sha256 entries.')
    return entries


def generate_fingerprints(identifiers):
    normalize = runpy.run_path(str(ROOT / 'scripts' / 'scan-institutional-data.py'))['normalize']
    entries = []
    seen = set()
    for identifier in identifiers:
        canonical = normalize(identifier)
        if not 3 <= len(canonical) <= 128:
            raise ValueError('Each approved identifier must normalize to between 3 and 128 letters or digits.')
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        if digest not in seen:
            entries.append({'length': len(canonical), 'sha256': digest})
            seen.add(digest)
    if not entries:
        raise ValueError('Enter the complete approved identifier list before generating a file.')
    return entries


def private_entry():
    print('Enter the exact approved identifiers, one per prompt. Submit a blank entry to finish.', flush=True)
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        try:
            return generate_fingerprints(iter(lambda: getpass.getpass('Approved identifier: '), ''))
        except (EOFError, getpass.GetPassWarning):
            raise ValueError('Private entry requires a terminal that can hide input.') from None


def setup_fingerprints(source, *, from_identifiers=False):
    destination = Path.home() / '.config' / 'disclosure' / 'private-fingerprints.json'
    if destination.resolve() == ROOT or ROOT in destination.resolve().parents:
        raise ValueError('The destination for private fingerprints must be outside this checkout.')
    if destination.is_symlink() or destination.parent.is_symlink():
        raise ValueError('The disclosure directory and fingerprint file must use regular paths.')
    if source:
        mode = source.stat().st_mode
        if not stat.S_ISREG(mode) or ROOT in source.resolve().parents:
            raise ValueError('Use an approved regular file outside this checkout.')
        entries = read_fingerprints(source)
    elif from_identifiers:
        entries = private_entry()
    else:
        entries = None
    if entries is not None:
        payload = (json.dumps(entries, separators=(',', ':')) + '\n').encode()
        if len(payload) > MAX_BYTES:
            raise ValueError('The generated fingerprint file exceeds the supported size.')
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not destination.exists():
            with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
                temporary = Path(handle.name)
                try:
                    handle.write(payload)
                    handle.flush()
                    os.link(temporary, destination)
                finally:
                    temporary.unlink()
        elif not destination.is_file() or read_fingerprints(destination) != entries:
            raise ValueError('The existing local fingerprint file differs. Review it before replacing it.')
    elif not destination.is_file():
        raise ValueError('Supply approved JSON with --fingerprints PATH, or use --from-approved-identifiers.')
    read_fingerprints(destination)
    if stat.S_IMODE(destination.stat().st_mode) != 0o600:
        raise ValueError('Set the local fingerprint file permissions to 0600, then retry.')
    environment = dict(os.environ, DISCLOSURE_PRIVATE_FINGERPRINTS_FILE=str(destination))
    environment.pop('DISCLOSURE_PRIVATE_FINGERPRINTS', None)
    subprocess.run(['bash', 'scripts/check-disclosure.sh', '--require-private-fingerprints'],
                   cwd=ROOT, env=environment, check=True)
    print('Private disclosure preflight passed.', flush=True)


def api_json(command, label):
    result = subprocess.run(command, capture_output=True, text=True, timeout=45, cwd=ROOT)
    if result.returncode:
        raise ValueError(f'{label} failed. Check the requested service and authentication.')
    try:
        return json.loads(result.stdout)
    except ValueError:
        raise ValueError(f'{label} returned an unexpected response.') from None


def github(path):
    return api_json(['gh', 'api', '--hostname', 'github.com', f'repos/{REPOSITORY}/{path}'], 'GitHub read')


def configure_federation():
    workflow = github(f'actions/workflows/{WORKFLOW}')
    if workflow.get('state') != 'disabled_manually':
        raise ValueError('Pause the live-eval workflow before tightening its federation rule.')
    environment_path = f'environments/{ENVIRONMENT}'
    restriction = github(environment_path).get('deployment_branch_policy') or {}
    policies = github(f'{environment_path}/deployment-branch-policies')['branch_policies']
    if not restriction.get('custom_branch_policies') or restriction.get('protected_branches') or [
        (policy['name'], policy['type']) for policy in policies
    ] != [('main', 'branch')]:
        raise ValueError('The live-evals environment must allow exactly the main branch.')
    identity = github('actions/oidc/customization/sub')
    prefix = identity.get('sub_claim_prefix', '')
    if not identity.get('use_default') or not identity.get('use_immutable_subject') or not re.fullmatch(
        r'repo:orenlion1@\d+/investigation-skills@\d+', prefix
    ):
        raise ValueError('GitHub did not confirm the expected immutable OIDC subject format.')

    rule_id = github('actions/variables/ANTHROPIC_FEDERATION_RULE_ID')['value']
    service_account = github('actions/variables/ANTHROPIC_SERVICE_ACCOUNT_ID')['value']
    ant = ['ant', '--profile', PROFILE, '--format', 'json', '--base-url', AUDIENCE]
    rule_command = [*ant, 'organization:federation:rules']
    rule_option = ['--federation-rule-id', rule_id]
    rule = api_json([*rule_command, 'retrieve', *rule_option], 'Anthropic rule read')
    if rule['id'] != rule_id or rule.get('target', {}).get('service_account_id') != service_account:
        raise ValueError('The federation rule does not target the GitHub-configured service account.')
    issuer = api_json([*ant, 'organization:federation:issuers', 'retrieve',
                       '--federation-issuer-id', rule['issuer_id']], 'Anthropic issuer read')
    if issuer.get('issuer_url') != 'https://token.actions.githubusercontent.com':
        raise ValueError('The configured Anthropic rule uses an unexpected identity issuer.')

    ref = 'refs/heads/main'
    subject = f'{prefix}:environment:{ENVIRONMENT}'
    required = {'repository': REPOSITORY, 'ref': ref, 'environment': ENVIRONMENT,
                'workflow_ref': f'{REPOSITORY}/.github/workflows/{WORKFLOW}@{ref}',
                'event_name': 'workflow_dispatch'}
    match = {key: value for key, value in (rule.get('match') or {}).items() if value is not None}
    claims = match.get('claims', {})
    if any(key in claims and claims[key] != value for key, value in required.items()):
        raise ValueError('An existing claim conflicts with this workflow. Review the rule before changing it.')
    if match.get('audience', AUDIENCE) != AUDIENCE:
        raise ValueError('The existing rule has a different audience. Review it before changing it.')
    prior = match.get('subject_prefix')
    if prior and prior != subject and not (prior.endswith('*') and subject.startswith(prior[:-1])):
        # Existing main-only matches use the ref context until an environment is attached.
        if prior != f'{prefix}:ref:{ref}':
            raise ValueError('The existing subject does not match this workflow. Review the rule before changing it.')
    desired = dict(match, audience=AUDIENCE, subject_prefix=subject, claims={**claims, **required})
    if match != desired:
        api_json([*rule_command, 'update', *rule_option, '--match', json.dumps(desired)],
                 'Anthropic rule update')
    verified = api_json([*rule_command, 'retrieve', *rule_option], 'Anthropic rule read-back')
    verified_match = {key: value for key, value in verified.get('match', {}).items() if value is not None}
    if verified_match != desired:
        raise ValueError('The Anthropic rule read-back did not match the required restrictions.')
    print('Anthropic federation restrictions verified. The live-eval workflow is still paused.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--fingerprints', type=Path, help='Original approved JSON file outside this checkout')
    source.add_argument('--from-approved-identifiers', action='store_true',
                        help='Generate JSON by entering the complete approved list through hidden terminal prompts')
    parser.add_argument('--anthropic-login', action='store_true', help='Sign in through the browser as an Anthropic admin')
    parser.add_argument('--configure-federation', action='store_true', help='Tighten and verify the live-eval rule')
    args = parser.parse_args()
    try:
        if args.fingerprints or args.from_approved_identifiers or not (args.anthropic_login or args.configure_federation):
            setup_fingerprints(args.fingerprints, from_identifiers=args.from_approved_identifiers)
        if args.anthropic_login:
            subprocess.run(['ant', '--profile', PROFILE, 'auth', 'login', '--admin',
                            '--console-url', 'https://platform.claude.com'], check=True)
        if args.configure_federation:
            configure_federation()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        message = str(error) if isinstance(error, ValueError) else 'A prerequisite or checked command failed.'
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
