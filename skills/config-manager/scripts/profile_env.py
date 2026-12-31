#!/usr/bin/env python3
"""Local .env profiles and .settings groups derived from the host TASK template."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

INVALID_PREFIX = 'invalid '
MISSING_PROFILE = 'profile is not in the store: '
STORE_DESCRIPTION = 'profile store'
SETTINGS_SOURCE = 'settings:'
SETTINGS_FILENAME = '.settings'
GITIGNORE_FILENAME = '.gitignore'
SCHEMA = 'config-manager/v1'
PREFIX = 'PROFILE__'
SEPARATOR = '__'
HEADING = '## Resources'
MARKER = '# profile: '
MAX_ENV_BYTES = 262_144
MAX_TEMPLATE_BYTES = 262_144
MAX_TASK_BYTES = 1_048_576
MAX_VALUE_LENGTH = 512
MAX_ENDPOINT_BYTES = 8192
MAX_ENDPOINTS = 16
MAX_RESOURCE_LIST_BYTES = 8192
MAX_RESOURCE_LIST_ITEMS = 16
LIST_FIELDS = {'REPO': 'repository-or-array', 'SLACK_CHANNEL': 'channel-or-array',
               'PUBLISH': 'destination-or-array'}
HISTORICAL_WINDOW = 'RHYMING_HISTORICAL_WINDOW_DAYS'
INHERIT = '0INHERIT'
ROUTE = re.compile(r'0(SLACK_CHANNEL|RHYMING_ENDPOINTS)_FOR_([A-Z0-9]+(?:_[A-Z0-9]+)*)\Z')
SETTINGS_LINK = '0SETTINGS'
SETTINGS_PREFIX = 'SETTINGS__'
DEFAULT_SETTINGS_GROUP = 'default'
DEFAULT_HISTORICAL_WINDOW_DAYS = '7'
GENERATE_MARKDOWN = 'GENERATE_MARKDOWN'
GENERATE_HTML = 'GENERATE_HTML'
GENERATE_PDF = 'GENERATE_PDF'
GRAFANA_ASSISTANT = 'GRAFANA_ASSISTANT'
# Settings contract: every toggle setting takes exactly these two values.
ENABLED = 'enabled'
DISABLED = 'disabled'
TOGGLE_VALUES = (ENABLED, DISABLED)
TOGGLE_ERROR = '; expected ' + ENABLED + ' or ' + DISABLED
DEFAULT_GENERATE_MARKDOWN = DISABLED
DEFAULT_GENERATE_HTML = ENABLED
DEFAULT_GENERATE_PDF = DISABLED
DEFAULT_GRAFANA_ASSISTANT = ENABLED
FAN_OUT = 'FAN_OUT'
DEFAULT_FAN_OUT = ENABLED
HYDRATE_ON_PUBLISH = 'HYDRATE_ON_PUBLISH'
DEFAULT_HYDRATE_ON_PUBLISH = ENABLED
DOC_STORAGE_ARCHIVE = 'DOC_STORAGE_ARCHIVE'
DEFAULT_DOC_STORAGE_ARCHIVE = ENABLED
# Retired: one value for both settings above. Hosts whose template still offers it keep it.
HYDRATE_AND_STORE_ON_PUBLISH = 'HYDRATE_AND_STORE_ON_PUBLISH'
DEFAULT_HYDRATE_AND_STORE_ON_PUBLISH = ENABLED
SUCCESSORS = {HYDRATE_AND_STORE_ON_PUBLISH: (HYDRATE_ON_PUBLISH, DOC_STORAGE_ARCHIVE)}
CONTROL_DEFAULTS = {HYDRATE_ON_PUBLISH: DEFAULT_HYDRATE_ON_PUBLISH,
                    DOC_STORAGE_ARCHIVE: DEFAULT_DOC_STORAGE_ARCHIVE,
                    HYDRATE_AND_STORE_ON_PUBLISH: DEFAULT_HYDRATE_AND_STORE_ON_PUBLISH,
                    GENERATE_MARKDOWN: DEFAULT_GENERATE_MARKDOWN,
                    GENERATE_HTML: DEFAULT_GENERATE_HTML,
                    GENERATE_PDF: DEFAULT_GENERATE_PDF,
                    GRAFANA_ASSISTANT: DEFAULT_GRAFANA_ASSISTANT,
                    FAN_OUT: DEFAULT_FAN_OUT}
HTML_THEME = 'HTML_THEME'
HTML_THEMES = ('light', 'dark', 'system')
DEFAULT_HTML_THEME = 'light, dark'
SETTING_DEFAULTS = {**CONTROL_DEFAULTS, HTML_THEME: DEFAULT_HTML_THEME}
SETTINGS_FIELDS = frozenset(SETTING_DEFAULTS) | {
    'DOCUMENT_STORAGE', 'PUBLISH', 'RHYMING_ENDPOINTS', HISTORICAL_WINDOW,
}


LINT_MESSAGE = ('the profile store holds legacy or hand-edited settings; ask the user to run '
                '"lint profiles" (lint --fix) to update their .env')
TASK_LINT_MESSAGE = ('task Resources hold legacy, hand-edited or illegal settings; ask the user '
                     'to run "lint task <path>" (lint --task <path> --fix) and to replace any '
                     'value that needs a decision with a legal one')
DEFAULT_TASK_DIRECTORY = 'docs/tasks'
MAX_LINTED_TASKS = 200
# Values written before the contract; accepted on input and stored as their canonical value.
LEGACY_TOGGLE_VALUES = {GENERATE_PDF: {'T': ENABLED, 'F': DISABLED}}
ENDPOINT_KINDS = ('grafana-investigations', 'grafana-assistant-conversations',
                  'grafana-assistant-search', 'grafana-irm-incidents',
                  'confluence', 'slack', 'repository')
IGNORE_BLOCK = ('# Local resource-profile store; never commit.', '.env', '.env.*', '!.env.example')

NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
FIELD = re.compile(r'[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*\Z')
KEY = re.compile(r'[A-Za-z_]\w*\Z', re.ASCII)
BULLET = re.compile(r'- (?P<label>[^:`]+): (?P<rest>.+)\Z')
PLACEHOLDER = re.compile(r'`<[^`>]*>`\Z')
SUBFIELD = re.compile(r'(?P<sublabel>[A-Za-z][A-Za-z0-9 /]*) (?P<placeholder>`<[^`>]*>`)\Z')
EXAMPLES = re.compile(r'\(examples?:')
ASSIGNMENT = re.compile(r'(?:export\s+)?(?P<key>[A-Za-z_](?a:\w*))=(?P<value>.*)\Z')
QUOTED = re.compile(r'`([^`]*)`')
# Resource profiles hold resource identifiers; credentials belong in their own stores.
CREDENTIAL = re.compile(
    r'(?:AKIA|ASIA)[0-9A-Z]{16}|xox[abprs]-|-----BEGIN [A-Z ]*PRIVATE KEY'
    r'|gh[pousr]_[A-Za-z0-9]{16,}|glsa_[A-Za-z0-9]{16,}|eyJ[A-Za-z0-9_-]{20,}')


class ProfileError(ValueError):
    """Invalid schema, profile, store or destination; never repaired implicitly."""


def without_examples(line):
    """Drop a trailing "(example: ...)" note and the space before it."""
    line = line.rstrip()
    note = EXAMPLES.search(line)
    return line[:note.start()].rstrip() if note and line.endswith(')') else line


def check_file(info, description, limit):
    if not stat.S_ISREG(info.st_mode):
        raise ProfileError(description + ' must be a regular non-symlink file')
    if info.st_size > limit:
        raise ProfileError(description + ' exceeds ' + str(limit) + ' bytes')


def regular_file(path, description, limit):
    check_file(path.lstat(), description, limit)
    return path


def read_text(path, description, limit, *, newline=None):
    """Check and read the same descriptor, without following a substituted symlink."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            check_file(os.fstat(stream.fileno()), description, limit)
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ProfileError(description + ' exceeds ' + str(limit) + ' bytes')
        text = data.decode('utf-8')
        return text if newline == '' else text.replace('\r\n', '\n').replace('\r', '\n')
    except OSError as error:
        raise ProfileError(description + ' must be a readable regular non-symlink file') from error
    except UnicodeError as error:
        raise ProfileError('cannot read ' + description) from error


def repository_root(value):
    root = Path(value).resolve()
    if not root.is_dir():
        raise ProfileError('repository root must be an existing directory')
    return root


def profile_name(value):
    if not NAME.fullmatch(value):
        raise ProfileError('profile name must be lowercase kebab-case: ' + value)
    return value


def namespace(name):
    return PREFIX + profile_name(name).replace('-', '_').upper() + SEPARATOR


def profile_from_key(key):
    """Recover a profile name from a managed key; the double separator is structural."""
    parts = key[len(PREFIX):].split(SEPARATOR)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise ProfileError('managed key is not PROFILE__NAME__FIELD: ' + key)
    return parts[0].lower().replace('_', '-'), parts[1]


def normalize_label(label):
    key = re.sub(r'[^A-Za-z0-9]+', '_', re.sub(r'\([^)]*\)', ' ', label)).strip('_').upper()
    if not FIELD.fullmatch(key) or SEPARATOR in key:
        raise ProfileError('resource label does not normalize to a field key: ' + label.strip())
    return key


def squash(name):
    """Reduce a field name or label to its letters and digits for tolerant matching."""
    return re.sub(r'[^A-Za-z0-9]+', '', re.sub(r'\([^)]*\)', ' ', name)).upper()


def successors(field, schema):
    """Name the offered replacements for a retired setting this template no longer offers."""
    if field in schema['fields']:
        return ()
    return tuple(new for new in SUCCESSORS.get(field, ()) if new in schema['fields'])


def with_successors(values, schema):
    """Apply a retired setting to its replacements; an explicit replacement wins."""
    current = dict(values)
    for field, value in values.items():
        targets = successors(field, schema)
        if targets:
            del current[field]
        for target in targets:
            current.setdefault(target, value)
    return current


def resolve_field(name, schema):
    """Match a field name or template label regardless of case, spaces, hyphens or underscores."""
    wanted = squash(name)
    matches = [field for field in schema['fields'] if squash(field) == wanted]
    if not matches:
        matches = [bullet['keys'][0] for bullet in schema['bullets']
                   if squash(bullet['label']) == wanted]
    if len(matches) != 1 or not wanted:
        raise ProfileError('unknown field ' + ' '.join(name.split()).upper()
                           + '; the schema comes from the template')
    return matches[0]


def parse_assignment(assignment, schema):
    """Split FIELD=value or "field: value"; the first delimiter decides the form."""
    positions = [index for index in (assignment.find('='), assignment.find(':')) if index >= 0]
    if not positions:
        raise ProfileError('field must be FIELD=value or "field: value"')
    index = min(positions)
    value = assignment[index + 1:]
    if assignment[index] == ':':
        value = value.strip()
    return resolve_field(assignment[:index], schema), value


def section_bounds(lines, description):
    """Locate the single Resources section; its body ends at the next level-2 heading."""
    visible = list(active_lines(lines))
    starts = [index for index, line in visible if line.strip() == HEADING]
    if len(starts) != 1:
        raise ProfileError(description + ' needs exactly one "' + HEADING + '" section')
    start = starts[0]
    for index, line in visible:
        if index > start and line.startswith('## '):
            return start, index
    return start, len(lines)


def template_entries(primary, parts):
    entries = [(primary, None)]
    for part in parts[1:]:
        extra = SUBFIELD.fullmatch(part)
        if not extra:
            raise ProfileError('extra resource segment is not "Label `<placeholder>`": ' + part)
        sublabel = extra.group('sublabel').strip()
        entries.append((primary + '_' + normalize_label(sublabel), sublabel))
    return entries


def add_template_bullet(line, fields, bullets):
    match = BULLET.fullmatch(without_examples(line))
    if not match:
        raise ProfileError('resource bullet is not "- Label: `<placeholder>`": ' + line.strip())
    label = match.group('label').strip()
    primary = normalize_label(label)
    parts = match.group('rest').split('; ')
    if not PLACEHOLDER.fullmatch(parts[0]):
        raise ProfileError('resource bullet needs one backticked placeholder: ' + line.strip())
    entries = template_entries(primary, parts)
    bullet = {'label': label, 'keys': [key for key, _ in entries],
              'sublabels': {key: sub for key, sub in entries if sub is not None}}
    for key, sublabel in entries:
        if key in fields:
            raise ProfileError('duplicate derived field key: ' + key)
        fields[key] = {'field': key, 'label': label, 'sublabel': sublabel,
                       'requires': None if sublabel is None else primary}
    bullets.append(bullet)


def describe_resource_fields(fields):
    if 'RHYMING_ENDPOINTS' in fields:
        fields['RHYMING_ENDPOINTS'].update(
            type='endpoint-array', kinds=list(ENDPOINT_KINDS),
            max_bytes=MAX_ENDPOINT_BYTES, max_items=MAX_ENDPOINTS,
            required=['id', 'kind', 'target'],
            conditional={'grafana': ['context'], 'repository': ['provider']})
    for key, field_type in LIST_FIELDS.items():
        if key in fields:
            fields[key].update(type=field_type, max_items=MAX_RESOURCE_LIST_ITEMS,
                               max_item_characters=MAX_VALUE_LENGTH,
                               max_bytes=MAX_RESOURCE_LIST_BYTES)
    if HISTORICAL_WINDOW in fields:
        fields[HISTORICAL_WINDOW].update(
            type='positive-integer-days', default=DEFAULT_HISTORICAL_WINDOW_DAYS, resource=False,
            render_requires='RHYMING_ENDPOINTS')


def describe_setting_fields(fields):
    for key, default in SETTING_DEFAULTS.items():
        if key in fields:
            fields[key].update(type='enum', enum=list(HTML_THEMES if key == HTML_THEME else TOGGLE_VALUES), default=default,
                               resource=False)
            if key == HTML_THEME:
                fields[key].update(type='enum-or-array', max_items=len(HTML_THEMES),
                                   unique_items=True, input_forms=['scalar', 'comma-separated', 'json-array'])
            if key in LEGACY_TOGGLE_VALUES:
                fields[key].update(legacy_values=dict(LEGACY_TOGGLE_VALUES[key]))


def parse_template(text):
    """Derive the profile schema from the template's Resources bullets."""
    lines = text.splitlines()
    start, end = section_bounds(lines, 'template')
    bullets, fields = [], {}
    for _, line in active_lines(lines[start + 1:end]):
        if not line.startswith('- '):
            continue
        add_template_bullet(line, fields, bullets)
    if not fields:
        raise ProfileError('template Resources section declares no resource bullets')
    for retired, replacements in SUCCESSORS.items():
        if retired in fields and fields.keys() & set(replacements):
            raise ProfileError('template offers retired ' + retired + ' with its replacement; remove '
                               + retired)
    describe_resource_fields(fields)
    describe_setting_fields(fields)
    return {'schema': SCHEMA, 'fields': fields, 'bullets': bullets}


def active_lines(lines):
    """Yield indexed lines outside HTML comments, retaining original slot indices."""
    in_comment = False
    for index, line in enumerate(lines):
        if in_comment or line.lstrip().startswith('<!--'):
            for marker in re.finditer(r'<!--|-->', line):
                in_comment = marker.group() == '<!--'
        else:
            yield index, line
    if in_comment:
        raise ProfileError('unterminated HTML comment in Resources document')


def supplied_values(section_lines):
    """Report backticked values already present in a Resources section body."""
    supplied = []
    for _, line in active_lines(section_lines):
        if not line.startswith('- '):
            continue
        for value in QUOTED.findall(without_examples(line)):
            if value and not (value.startswith('<') and value.endswith('>')):
                supplied.append(value)
    return supplied


def check_value(value):
    if not isinstance(value, str) or value != value.strip() or not value:
        raise ProfileError('value must be non-empty without surrounding whitespace')
    if len(value) > MAX_VALUE_LENGTH:
        raise ProfileError('value exceeds ' + str(MAX_VALUE_LENGTH) + ' characters')
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ProfileError('value must not contain control characters')
    if "'" in value:
        raise ProfileError("value must not contain a single quote; the store quotes with '")
    if value.startswith('<') and value.endswith('>'):
        raise ProfileError('placeholders and examples are not resources: ' + value)
    if CREDENTIAL.search(value):
        raise ProfileError('value looks like a credential; profiles store resource identifiers only')
    return value


def reject_endpoint():
    raise ProfileError('invalid RHYMING_ENDPOINTS; see the endpoint schema contract')


def unique_endpoint_keys(pairs):
    result = {}
    for key, item in pairs:
        if key in result:
            reject_endpoint()
        result[key] = item
    return result


def validate_repository_url(url, provider):
    hosts = {'github': 'github.com', 'bitbucket': 'bitbucket.org'}
    repo_path = r'/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+'
    scoped_path = r'/src/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+'
    allowed_path = (repo_path + '(?:' + scoped_path + ')?/?'
                    if provider == 'bitbucket' else repo_path + '/?')
    if url.hostname != hosts.get(provider) or not re.fullmatch(allowed_path, url.path):
        reject_endpoint()


def validate_endpoint_url(endpoint, kind, target):
    url = urlsplit(target)
    decoded = unquote(target)
    if (url.scheme != 'https' or not url.hostname or url.username is not None
            or url.password is not None or url.query or url.fragment or url.port
            or any(ord(c) <= 32 or ord(c) == 127 or c in "`$<>\\'" for c in decoded)
            or any(part in {'.', '..'} for part in unquote(url.path).split('/'))):
        reject_endpoint()
    try:
        ipaddress.ip_address(url.hostname)
    except ValueError:
        if not re.fullmatch(r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+', url.hostname):
            reject_endpoint()
    else:
        reject_endpoint()
    if kind == 'confluence':
        if not url.hostname.endswith('.atlassian.net') or not url.path.startswith('/wiki/'):
            reject_endpoint()
    else:
        validate_repository_url(url, endpoint['provider'])


def validate_endpoint_target(endpoint, kind, target):
    if kind.startswith('grafana-'):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', endpoint['context']):
            reject_endpoint()
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _.:/-]*', target):
            reject_endpoint()
    elif kind == 'slack':
        if not re.fullmatch(r'(?:[CG][A-Z0-9]{8,}|#[a-z0-9][a-z0-9_-]*)', target):
            reject_endpoint()
    else:
        validate_endpoint_url(endpoint, kind, target)


def validate_endpoint(endpoint, ids):
    if not isinstance(endpoint, dict):
        reject_endpoint()
    kind = endpoint.get('kind')
    if kind not in ENDPOINT_KINDS:
        reject_endpoint()
    keys = {'id', 'kind', 'target'}
    if kind.startswith('grafana-'):
        keys.add('context')
    if kind == 'repository':
        keys.add('provider')
    if set(endpoint) != keys:
        reject_endpoint()
    for item in endpoint.values():
        check_value(item)
        if any(c in item for c in '`$<>\\'):
            reject_endpoint()
    identity, target = endpoint['id'], endpoint['target']
    if not NAME.fullmatch(identity) or identity in ids:
        reject_endpoint()
    ids.add(identity)
    validate_endpoint_target(endpoint, kind, target)


def validate_rhyming_endpoints(value):
    """Validate the entire optional JSON field before dispatch; never echo its values."""
    try:
        if not isinstance(value, str) or len(value.encode('utf-8')) > MAX_ENDPOINT_BYTES:
            reject_endpoint()
        if any(ord(c) < 32 or ord(c) == 127 or c in "'`" for c in value):
            reject_endpoint()
        endpoints = json.loads(value, object_pairs_hook=unique_endpoint_keys)
        if not isinstance(endpoints, list) or not 1 <= len(endpoints) <= MAX_ENDPOINTS:
            reject_endpoint()
        ids = set()
        for endpoint in endpoints:
            validate_endpoint(endpoint, ids)
        return endpoints
    except (ValueError, TypeError, RecursionError):
        reject_endpoint()


def toggle_value(field, value):
    """Translate any accepted spelling of a toggle value to its setting constant."""
    spelling = value.strip().casefold() if isinstance(value, str) else None
    for constant in TOGGLE_VALUES:
        if spelling == constant:
            return constant
    for legacy, constant in LEGACY_TOGGLE_VALUES.get(field, {}).items():
        if spelling == legacy.casefold():
            return constant
    raise ProfileError(INVALID_PREFIX + field + TOGGLE_ERROR)


def theme_entries(value):
    if not isinstance(value, str) or len(value) > MAX_VALUE_LENGTH:
        raise ValueError()
    entries = json.loads(value) if value.lstrip().startswith('[') else value.split(',')
    if not isinstance(entries, list) or not 1 <= len(entries) <= len(HTML_THEMES):
        raise ValueError()
    return entries


def normalize_themes(value):
    try:
        entries = theme_entries(value)
        themes = [entry.strip().casefold() for entry in entries]
        if any(theme not in HTML_THEMES for theme in themes) or len(set(themes)) != len(themes):
            raise ValueError()
    except (ValueError, TypeError, AttributeError, RecursionError):
        raise ProfileError('invalid HTML_THEME; expected unique light, dark or system themes')
    return ', '.join(themes)


def check_field(field, value):
    """Validate one field and return the value to use, canonical for toggle settings."""
    if field in CONTROL_DEFAULTS:
        return toggle_value(field, value)
    if field == HTML_THEME:
        return normalize_themes(value)
    if field in LIST_FIELDS:
        if isinstance(value, str) and not value.startswith('['):
            check_value(value)
        resource_values(value, field)
        return value
    if field == HISTORICAL_WINDOW:
        if (not isinstance(value, str) or len(value) > MAX_VALUE_LENGTH
                or not re.fullmatch(r'[1-9]\d*', value, re.ASCII)):
            raise ProfileError(INVALID_PREFIX + HISTORICAL_WINDOW + '; expected positive integer days')
        return value
    if field == 'RHYMING_ENDPOINTS':
        validate_rhyming_endpoints(value)
        return value
    return check_value(value)


def validate_resource_url(field, entry):
    if field not in ('REPO', 'PUBLISH') or '://' not in entry:
        return
    url = urlsplit(entry)
    ssh_identity = url.scheme == 'ssh' and url.username == 'git'
    if (url.username is not None and not ssh_identity) or url.password is not None:
        raise ValueError()
    # A Confluence page URL may carry its page ID in the query; a repository may not.
    if field == 'REPO' and (url.query or url.fragment):
        raise ValueError()


def resource_values(value, field):
    """Normalize bounded repository/channel/destination lists without rewriting stored values."""
    try:
        if (not isinstance(value, str) or value != value.strip()
                or len(value.encode('utf-8')) > MAX_RESOURCE_LIST_BYTES
                or any(ord(char) < 32 or ord(char) == 127 for char in value)):
            raise ValueError()
        entries = json.loads(value) if value.startswith('[') else [value]
        if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_RESOURCE_LIST_ITEMS:
            raise ValueError()
        seen = set()
        for entry in entries:
            check_value(entry)
            entry.encode('utf-8')
            if entry in seen or any(char in entry for char in '`<>\\\x85\u2028\u2029'):
                raise ValueError()
            validate_resource_url(field, entry)
            seen.add(entry)
        return entries
    except (ValueError, TypeError, RecursionError):
        raise ProfileError(INVALID_PREFIX + field + '; expected a resource or a bounded unique JSON array') from None


def assigned_keys(lines):
    """Return every assigned key, without interpreting any value."""
    keys = set()
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        match = ASSIGNMENT.fullmatch(stripped)
        if match:
            keys.add(match.group('key'))
    return keys


def parse_store(text, prefix=PREFIX):
    """Return (lines, managed) where managed maps line index to (key, value).

    Only keys inside the managed namespace are interpreted; every other line is
    preserved verbatim so unrelated environment entries and secrets stay untouched.
    """
    lines = text.splitlines()
    managed = {}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        match = ASSIGNMENT.fullmatch(stripped)
        if not match or not match.group('key').startswith(prefix):
            continue
        key, raw = match.group('key'), match.group('value').strip()
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
            value = raw[1:-1]
        elif raw and not any(character in raw for character in ' \t#"\'\\'):
            value = raw
        else:
            raise ProfileError('managed entry is not a plain or quoted value: ' + key)
        managed[index] = (key, value)
    return lines, managed


def load_store(path):
    if not os.path.lexists(path):
        return [], {}, False
    lines, managed = parse_store(read_text(path, STORE_DESCRIPTION, MAX_ENV_BYTES))
    return lines, managed, True


def profiles(managed, schema):
    found = {}
    for key, value in managed.values():
        name, field = profile_from_key(key)
        fields = found.setdefault(name, {})
        if field == SETTINGS_LINK and field in fields:
            raise ProfileError('duplicate settings link for profile ' + name)
        if ROUTE.fullmatch(field) and field in fields:
            raise ProfileError('duplicate profile route for ' + name)
        fields[field] = value
    return {name: with_successors(fields, schema) for name, fields in found.items()}


def tracked(root, relative):
    try:
        result = subprocess.run(['git', '-C', str(root), 'ls-files', '--error-unmatch', '--',
                                 relative], capture_output=True, check=False)
    except OSError:
        return None
    return result.returncode == 0


def ignored(root, relative):
    """True when Git ignores the path, False when it does not, None when unknown."""
    try:
        result = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', '--', relative],
                                capture_output=True, check=False)
    except OSError:
        return None
    if result.returncode in {0, 1}:
        return result.returncode == 0
    gitignore = root / GITIGNORE_FILENAME
    if os.path.lexists(gitignore):
        patterns = read_text(gitignore, 'gitignore', MAX_ENV_BYTES).splitlines()
        return relative in [line.strip() for line in patterns]
    return None


def require_untracked(root, env_path):
    relative = Path(os.path.relpath(env_path, root)).as_posix()
    if tracked(root, relative):
        raise ProfileError('store is tracked by Git; untrack it before storing profiles: ' + relative)
    return relative


def require_ignored(root, env_path):
    relative = require_untracked(root, env_path)
    if ignored(root, relative) is not True:
        raise ProfileError('store is not ignored by Git; run the ignore command first: ' + relative)
    return relative


def write_file(path, text, mode=0o600, enforce=False):
    """Replace the file atomically; keep an existing mode unless one is enforced."""
    if os.path.lexists(path):
        regular_file(path, 'destination', max(MAX_ENV_BYTES, MAX_TASK_BYTES))
        if not enforce:
            mode = stat.S_IMODE(path.stat().st_mode)
    handle, temporary = tempfile.mkstemp(dir=str(path.parent), prefix='.' + path.name + '.')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            stream.write(text)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except OSError as error:
        os.unlink(temporary)
        raise ProfileError('cannot write ' + str(path)) from error
    return mode


def render_store(lines, managed, name, values):
    """Rewrite managed lines for one profile, preserving every other line and its order."""
    space = namespace(name)
    owned = sorted(index for index, (key, _) in managed.items() if key.startswith(space))
    block = [space + field + "='" + values[field] + "'" for field in sorted(values)]
    kept = [line for index, line in enumerate(lines) if index not in set(owned)]
    if owned:
        anchor = owned[0]
        marker = anchor - 1
        if 0 <= marker < len(kept) and kept[marker].strip() == (MARKER + name).strip():
            if block:
                return kept[:anchor] + block + kept[anchor:]
            return kept[:marker] + kept[anchor:]
        return kept[:anchor] + block + kept[anchor:]
    if not block:
        return kept
    prefix = [] if not kept or not kept[-1].strip() else ['']
    return kept + prefix + [MARKER + name] + block


def resource_rank(field, schema):
    """Display resources, day windows, then presentation and execution settings."""
    definition = schema['fields'][field]
    if definition.get('type') == 'positive-integer-days':
        return 1
    return 2 if definition.get('resource') is False else 0


def render_values(schema, values, selected):
    values = dict(values)
    for field, default in SETTING_DEFAULTS.items():
        if selected is None and field in schema['fields']:
            values.setdefault(field, default)
    if 'RHYMING_ENDPOINTS' in values and HISTORICAL_WINDOW in schema['fields']:
        values.setdefault(HISTORICAL_WINDOW, DEFAULT_HISTORICAL_WINDOW_DAYS)
    for field, definition in schema['fields'].items():
        required = definition['requires']
        if field in values and required is not None and required not in values:
            raise ProfileError('field ' + field + ' requires ' + required)
    return values


def render_bullet(bullet, primary, values):
    if primary in LIST_FIELDS:
        return ['- ' + bullet['label'] + ': `' + entry + '`'
                       for entry in resource_values(values[primary], primary)]
    text = '- ' + bullet['label'] + ': `' + values[primary] + '`'
    for key in bullet['keys'][1:]:
        if key in values:
            text += '; ' + bullet['sublabels'][key] + ' `' + values[key] + '`'
    return [text]


def render_section(schema, values, *, selected=None):
    """Render the Resources section body from resolved values, omitting unset bullets."""
    values = render_values(schema, values, selected)
    actual_resources = False
    bullets = []
    for bullet in sorted(schema['bullets'],
                         key=lambda item: resource_rank(item['keys'][0], schema)):
        primary = bullet['keys'][0]
        if primary not in values or (selected is not None and primary not in selected):
            continue
        if primary == HISTORICAL_WINDOW and 'RHYMING_ENDPOINTS' not in values:
            continue
        if primary not in (*SETTING_DEFAULTS, HISTORICAL_WINDOW):
            actual_resources = True
        bullets.extend(render_bullet(bullet, primary, values))
    if selected is None and not actual_resources:
        raise ProfileError('profile supplies no actual resource for the Resources section')
    return bullets


def inheritance(specification, schema):
    """Parse a store-only link to a named environment and its selected fields."""
    source, separator, selection = specification.partition(':')
    fields = selection.split(',')
    if (not separator or not NAME.fullmatch(source) or len(set(fields)) != len(fields)
            or any(field not in schema['fields'] or field == 'REPO' for field in fields)):
        raise ProfileError('expected inheritance as PROFILE:FIELD[,FIELD] using non-REPO schema keys')
    return source, fields


def workspace_settings(schema):
    return schema.get('settings_groups', {}).get(DEFAULT_SETTINGS_GROUP, {})


def linked_settings(values, schema):
    group = values.get(SETTINGS_LINK)
    if group is None:
        return {}
    if not NAME.fullmatch(group):
        raise ProfileError('settings link must name a lowercase kebab-case group')
    settings = schema.get('settings_groups', {}).get(group)
    if settings is None:
        raise ProfileError('settings group is not in the store: ' + group)
    return settings


def routes_to(values, name):
    return any(match and match.group(2) == name.upper().replace('-', '_')
               for match in map(ROUTE.fullmatch, values))


def route_spec(key, value, schema):
    """Store-only routing overrides belong to an application and one environment."""
    field, environment = ROUTE.fullmatch(key).groups()
    if field not in schema['fields']:
        raise ProfileError('route field is absent from the template: ' + field)
    return environment.lower().replace('_', '-'), field, check_field(field, value)


def apply_linked_settings(values, schema, name, known, workspace, sources):
    direct = linked_settings(values, schema)
    if sources is not None:
        sources.update(dict.fromkeys(known, 'profile'))
    for field, value in direct.items():
        if field in workspace:
            continue
        if field in known and known[field] != value:
            raise ProfileError('profile ' + name + ' conflicts with its settings group on ' + field)
        known[field] = value
        if sources is not None:
            sources[field] = SETTINGS_SOURCE + values[SETTINGS_LINK]


def inherited_field(environment, inherited_settings, source, field, schema):
    inherited_value = inherited_settings.get(field)
    if field in environment:
        legacy_value = check_field(field, environment[field])
        if inherited_value is not None and inherited_value != legacy_value:
            raise ProfileError('profile ' + source + ' conflicts with its settings group on ' + field)
        inherited_value = legacy_value
    if inherited_value is None:
        if (environment.get(SETTINGS_LINK), field) in schema.get('skipped_settings', ()):
            return None
        raise ProfileError('environment profile ' + source + ' lacks ' + field)
    return inherited_value


def inheritance_environment(store_values, source):
    environment = store_values.get(source)
    if environment is None:
        raise ProfileError('environment profile is not in the store: ' + source)
    if INHERIT in environment:
        raise ProfileError('environment profile must be standalone: ' + source)
    return environment


def apply_inheritance(store_values, schema, values, known, sources):
    workspace = workspace_settings(schema)
    source, fields = inheritance(values[INHERIT], schema)
    environment = inheritance_environment(store_values, source)
    inherited_settings = linked_settings(environment, schema)
    for field in fields:
        if field in workspace:
            continue
        inherited_value = inherited_field(environment, inherited_settings, source, field, schema)
        if inherited_value is not None and field not in known:
            known[field] = inherited_value
            if sources is not None:
                sources[field] = 'inherited:' + source


def validate_route_target(key, value, schema, name, store_values):
    env, _, _ = route_spec(key, value, schema)
    if env == name or env not in store_values:
        raise ProfileError('route requires a distinct existing environment profile')
    if routes_to(store_values[env], name):
        raise ProfileError('ambiguous routing; only one application can own the route')


def validate_profile_routes(values, schema, name, store_values):
    for key, value in values.items():
        if ROUTE.fullmatch(key):
            validate_route_target(key, value, schema, name, store_values)


def resolve_profile(store_values, schema, name, sources=None):
    values = store_values.get(name)
    if values is None:
        raise ProfileError(MISSING_PROFILE + name)
    workspace = workspace_settings(schema)
    # Keep saved overrides as fallback data for fields the workspace does not manage.
    known = {field: check_field(field, value) for field, value in values.items()
             if field in schema['fields'] and field not in workspace}
    apply_linked_settings(values, schema, name, known, workspace, sources)
    if INHERIT in values:
        apply_inheritance(store_values, schema, values, known, sources)
    known.update(workspace)
    if sources is not None:
        sources.update(dict.fromkeys(workspace, SETTINGS_SOURCE + DEFAULT_SETTINGS_GROUP))
    validate_profile_routes(values, schema, name, store_values)
    unknown = sorted(field for field in values if field not in {INHERIT, SETTINGS_LINK}
                     and not ROUTE.fullmatch(field) and field not in schema['fields'])
    return known, unknown


def verify_profile_change(store, schema, name, values):
    prospective = dict(store)
    if values:
        prospective[name] = values
        known, _ = resolve_profile(prospective, schema, name)
        render_section(schema, known)
    else:
        prospective.pop(name, None)
    for dependent, fields in prospective.items():
        routed = routes_to(fields, name)
        if dependent != name and (routed or fields.get(INHERIT, '').partition(':')[0] == name):
            known, _ = resolve_profile(prospective, schema, dependent)
            render_section(schema, known)


def command_schema(arguments, context):
    return {'schema': SCHEMA, 'template': context['template_relative'],
            'fields': [dict(definition, storage=SETTINGS_FILENAME if key in SETTINGS_FIELDS else '.env')
                       for key, definition in sorted(context['schema']['fields'].items())]}


def command_list(arguments, context):
    store = profiles(context['managed'], context['schema'])
    return {'store': context['env_relative'], 'exists': context['exists'],
            'ignored': ignored(context['root'], context['env_relative']),
            'tracked': tracked(context['root'], context['env_relative']),
            'profiles': sorted(store), 'profile_count': len(store)}


def selection_label(names):
    return {'profile': names[0]} if len(names) == 1 else {'profiles': names}


def validate_selection(names, store, context):
    if len(set(names)) != len(names):
        raise ProfileError('select each profile only once')
    if any(name not in store for name in names):
        raise ProfileError('selected profile is not in the store')
    seen = set()
    for key, _ in context['managed'].values():
        identity = profile_from_key(key)
        if identity[0] in names and identity in seen:
            raise ProfileError('lint duplicate profile fields before combining profiles')
        seen.add(identity)


def profile_routes(values, schema):
    for key, value in values.items():
        if ROUTE.fullmatch(key):
            yield route_spec(key, value, schema)


def matching_routes(names, store, schema):
    for name in names:
        for env, field, value in profile_routes(store[name], schema):
            if env in names:
                yield name, field, value


def selected_routes(names, store, schema):
    routes = {}
    owner = None
    for name, field, value in matching_routes(names, store, schema):
        if len(names) != 2 or owner not in (None, name):
            raise ProfileError('ambiguous routing; select one environment and one application')
        owner = name
        routes[field] = value
    return routes, owner


def merge_selected_field(field, value, lists, values):
    if field in LIST_FIELDS:
        for entry in resource_values(value, field):
            if entry not in lists[field]:
                lists[field].append(entry)
    elif field in values and values[field] != value:
        raise ProfileError('conflicting field ' + field + '; align source profiles first')
    else:
        values[field] = value


def collect_selected_fields(order, store, schema, fixed):
    values, lists = {}, {field: [] for field in LIST_FIELDS}
    origins = {}
    for name in order:
        known, unknown = resolve_profile(store, schema, name)
        if unknown:
            raise ProfileError('source profile has unknown fields; verify the intended template')
        for field, value in known.items():
            if field in fixed:
                continue
            origins.setdefault(field, []).append(name)
            merge_selected_field(field, value, lists, values)
    return values, lists, origins


def store_list_values(values, lists):
    for field, entries in lists.items():
        if entries:
            value = entries[0] if len(entries) == 1 else json.dumps(
                entries, separators=(',', ':'), ensure_ascii=False)
            values[field] = check_field(field, value)


def resolve_selection(names, context, overrides=None, sources=None):
    """Resolve all selected profiles once, without persisting a combined profile."""
    store, schema = profiles(context['managed'], context['schema']), context['schema']
    overrides = overrides or {}
    if len(names) == 1:
        known, unknown = resolve_profile(store, schema, names[0], sources)
        known.update(overrides)
        return known, unknown
    validate_selection(names, store, context)
    workspace = workspace_settings(schema)
    routes, owner = selected_routes(names, store, schema)
    # A routed pair keeps application repositories first in either invocation order.
    order = sorted(names, key=lambda name: name != owner) if owner else names
    fixed = {**routes, **workspace, **overrides}
    values, lists, origins = collect_selected_fields(order, store, schema, fixed)
    store_list_values(values, lists)
    if sources is not None:
        sources.update({key: 'profile:' + ','.join(items) for key, items in origins.items()})
        if owner:
            sources.update(dict.fromkeys(routes, 'route:' + owner))
        sources.update(dict.fromkeys(workspace, SETTINGS_SOURCE + DEFAULT_SETTINGS_GROUP))
    values.update(fixed)
    render_section(schema, values)
    return values, []


def add_default_sources(context, known, sources):
    if context['settings_exists']:
        sources.update({field: 'default' for field in SETTING_DEFAULTS
                        if field in context['schema']['fields'] and field not in known})
        if ('RHYMING_ENDPOINTS' in known and HISTORICAL_WINDOW in context['schema']['fields']
                and HISTORICAL_WINDOW not in known):
            sources[HISTORICAL_WINDOW] = 'default'


def command_show(arguments, context):
    store = profiles(context['managed'], context['schema'])
    sources = {}
    known, unknown = resolve_selection(arguments.profile, context, sources=sources)
    values = store[arguments.profile[0]] if len(arguments.profile) == 1 else {}
    link = values.get(INHERIT)
    group = values.get(SETTINGS_LINK)
    add_default_sources(context, known, sources)
    return {**selection_label(arguments.profile), 'store': context['env_relative'], 'fields': known,
            **({'inherits': link} if link else {}),
            **({'settings_group': group} if group else {}),
            **({'field_sources': sources} if context['settings_exists'] or len(arguments.profile) > 1 else {}),
            'unknown_fields': unknown,
            'missing_fields': sorted(set(context['schema']['fields']) - set(known)),
            'effective_generate_markdown': known.get(GENERATE_MARKDOWN, DEFAULT_GENERATE_MARKDOWN)
            if GENERATE_MARKDOWN in context['schema']['fields'] else None,
            'effective_html_theme': known.get(HTML_THEME, DEFAULT_HTML_THEME)
            if HTML_THEME in context['schema']['fields'] else None,
            'effective_generate_html': known.get(GENERATE_HTML, DEFAULT_GENERATE_HTML)
            if GENERATE_HTML in context['schema']['fields'] else None,
            'effective_generate_pdf': known.get(GENERATE_PDF, DEFAULT_GENERATE_PDF)
            if GENERATE_PDF in context['schema']['fields'] else None,
            'effective_grafana_assistant': known.get(GRAFANA_ASSISTANT,
                                                    DEFAULT_GRAFANA_ASSISTANT)
            if GRAFANA_ASSISTANT in context['schema']['fields'] else None,
            'effective_hydrate_on_publish': known.get(HYDRATE_ON_PUBLISH, DEFAULT_HYDRATE_ON_PUBLISH)
            if HYDRATE_ON_PUBLISH in context['schema']['fields'] else None,
            'effective_doc_storage_archive': known.get(DOC_STORAGE_ARCHIVE, DEFAULT_DOC_STORAGE_ARCHIVE)
            if DOC_STORAGE_ARCHIVE in context['schema']['fields'] else None,
            'effective_hydrate_and_store_on_publish': known.get(
                HYDRATE_AND_STORE_ON_PUBLISH, DEFAULT_HYDRATE_AND_STORE_ON_PUBLISH)
            if HYDRATE_AND_STORE_ON_PUBLISH in context['schema']['fields'] else None,
            'effective_fan_out': known.get(FAN_OUT, DEFAULT_FAN_OUT)
            if FAN_OUT in context['schema']['fields'] else None}


def profile_edits(arguments, schema):
    updates, cleared = {}, []
    for assignment in arguments.field:
        field, value = parse_assignment(assignment, schema)
        if field in updates or field in cleared:
            raise ProfileError('duplicate explicit field ' + field)
        if value == '':
            cleared.append(field)
        else:
            updates[field] = check_field(field, value)
    workspace = workspace_settings(schema)
    shared_updates = sorted(workspace.keys() & updates.keys())
    if shared_updates:
        raise ProfileError('edit workspace settings with settings-set --group default: ' +
                           ', '.join(shared_updates))
    if not updates and not cleared and arguments.inherit is None and arguments.settings is None:
        raise ProfileError('supply at least one FIELD=value')
    return updates, cleared


def route_edits(arguments, store, name, updates, cleared):
    env = profile_name(arguments.route_for)
    if not store.get(name) or env not in store or env == name:
        raise ProfileError('routing requires two distinct existing profiles')
    if arguments.replace or arguments.inherit is not None or arguments.settings is not None:
        raise ProfileError('--route-for accepts only field edits')

    def route_key(field):
        key = '0' + field + '_FOR_' + env.upper().replace('-', '_')
        if not ROUTE.fullmatch(key):
            raise ProfileError('only SLACK_CHANNEL and RHYMING_ENDPOINTS support routing')
        return key

    updates = {route_key(field): value for field, value in updates.items()}
    cleared = [route_key(field) for field in cleared]
    return updates, cleared


def update_settings_link(arguments, existing, values):
    if arguments.settings:
        if arguments.settings == DEFAULT_SETTINGS_GROUP:
            raise ProfileError('workspace settings apply without a profile link')
        if arguments.settings.startswith('snapshot-') and arguments.settings != existing.get(SETTINGS_LINK):
            raise ProfileError('a composed snapshot group belongs to its original profile')
        values[SETTINGS_LINK] = profile_name(arguments.settings)
    elif arguments.settings == '':
        values.pop(SETTINGS_LINK, None)


def update_profile_links(arguments, existing, values, updates):
    if arguments.inherit:
        values[INHERIT] = arguments.inherit
    elif arguments.inherit == '':
        values.pop(INHERIT, None)
    update_settings_link(arguments, existing, values)
    if SETTINGS_LINK in values and SETTINGS_FIELDS.intersection(updates):
        raise ProfileError('edit linked workflow settings with settings-set')


def apply_legacy_defaults(arguments, context, existing, values, cleared):
    schema = context['schema']
    workspace = workspace_settings(schema)
    inherited = inheritance(values[INHERIT], schema)[1] if INHERIT in values else []
    legacy = SETTINGS_LINK not in values and not workspace and arguments.route_for is None
    if (legacy and values and not context['settings_exists'] and not arguments.settings_file
            and HISTORICAL_WINDOW in schema['fields'] and HISTORICAL_WINDOW not in cleared
            and HISTORICAL_WINDOW not in inherited and HISTORICAL_WINDOW not in workspace
            and (not existing or 'RHYMING_ENDPOINTS' in values)):
        values.setdefault(HISTORICAL_WINDOW, DEFAULT_HISTORICAL_WINDOW_DAYS)
    for field, default in SETTING_DEFAULTS.items():
        if (legacy and values and field in schema['fields'] and field not in cleared
                and field not in inherited and field not in workspace):
            values.setdefault(field, default)


def validate_profile_fields(schema, name, values):
    for field in values:
        if field in {INHERIT, SETTINGS_LINK} or ROUTE.fullmatch(field):
            continue
        if field not in schema['fields']:
            raise ProfileError('store holds unknown field ' + field + ' for profile ' + name)
        values[field] = check_field(field, values[field])


def command_set(arguments, context):
    name = profile_name(arguments.profile)
    schema = context['schema']
    updates, cleared = profile_edits(arguments, schema)
    store = profiles(context['managed'], context['schema'])
    existing = store.get(name, {})
    if arguments.route_for is not None:
        updates, cleared = route_edits(arguments, store, name, updates, cleared)
    values = {} if arguments.replace else dict(existing)
    values.update(updates)
    for field in cleared:
        values.pop(field, None)
    update_profile_links(arguments, existing, values, updates)
    apply_legacy_defaults(arguments, context, existing, values, cleared)
    validate_profile_fields(schema, name, values)
    verify_profile_change(store, schema, name, values)
    relative = require_ignored(context['root'], context['env_path'])
    lines = render_store(context['lines'], context['managed'], name, values)
    validate_store_size('\n'.join(lines) + ('\n' if lines else ''))
    result = {'profile': name, 'store': relative, 'fields': values,
              'added': sorted(set(values) - set(existing)),
              'updated': sorted(field for field in values
                                if field in existing and existing[field] != values[field]),
              'cleared': sorted(set(existing) - set(values)), 'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        result['mode'] = oct(write_file(context['env_path'],
                                        '\n'.join(lines) + ('\n' if lines else ''), enforce=True))
        _, written = parse_store(read_text(context['env_path'], STORE_DESCRIPTION, MAX_ENV_BYTES))
        if profiles(written, context['schema']).get(name, {}) != values:
            raise ProfileError('stored profile did not read back as written: ' + name)
    return result


def command_remove(arguments, context):
    name = profile_name(arguments.profile)
    store = profiles(context['managed'], context['schema'])
    if name not in store:
        raise ProfileError(MISSING_PROFILE + name)
    verify_profile_change(store, context['schema'], name, {})
    relative = require_untracked(context['root'], context['env_path'])
    lines = render_store(context['lines'], context['managed'], name, {})
    remaining = sorted(profiles(parse_store('\n'.join(lines))[1], context['schema']))
    result = {'profile': name, 'store': relative, 'removed': True,
              'remaining_profiles': remaining, 'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        result['mode'] = oct(write_file(context['env_path'],
                                        '\n'.join(lines) + ('\n' if lines else ''), enforce=True))
        _, written = parse_store(read_text(context['env_path'], STORE_DESCRIPTION, MAX_ENV_BYTES))
        if name in profiles(written, context['schema']):
            raise ProfileError('profile remained in the store after removal: ' + name)
    return result


def apply_snapshot_defaults(values, workspace, schema):
    for field in workspace:
        values.pop(field, None)
    # Defaults apply only after all stored source values have been reconciled.
    if values:
        for field, default in (*SETTING_DEFAULTS.items(),
                               (HISTORICAL_WINDOW, DEFAULT_HISTORICAL_WINDOW_DAYS)):
            if field in schema['fields'] and field not in workspace:
                values.setdefault(field, default)


def snapshot_settings(arguments, context, schema, target, values):
    snapshot = None
    settings_body = context['settings_body']
    if context['settings_exists'] or arguments.settings_file:
        selected = {field: values.pop(field) for field in sorted(SETTINGS_FIELDS.intersection(values))}
        if selected:
            groups = dict(schema['settings_groups'])
            snapshot = allocate_group(groups, selected, 'snapshot-' + target)
            if snapshot not in groups:
                groups[snapshot] = selected
                settings_body = settings_body_with_group(settings_body, snapshot, selected,
                                                         keep=unsupported_settings(settings_body, schema))
            values[SETTINGS_LINK] = snapshot
            schema = dict(schema, settings_groups=groups)
    return schema, settings_body, snapshot


def compose_store_body(context, target, values):
    # Preserve original newline bytes outside the destination profile as well as values.
    regular_file(context['env_path'], STORE_DESCRIPTION, MAX_ENV_BYTES)
    with context['env_path'].open(encoding='utf-8', newline='') as stream:
        original = stream.read()
    raw_lines = original.splitlines(keepends=True)
    space = namespace(target)
    owned = {index for index, (key, _) in context['managed'].items()
             if profile_from_key(key)[0] == target}
    block = ''.join(space + field + "='" + values[field] + "'\n" for field in sorted(values))
    if owned:
        body = ''.join((block if index == min(owned) else '')
                       + (line if index not in owned else '')
                       for index, line in enumerate(raw_lines))
    else:
        body = (original + ('\n' if original and not original.endswith('\n') else '')
                + ('\n' if original else '') + MARKER + target + '\n' + block)
    if len(body.encode('utf-8')) > MAX_ENV_BYTES:
        raise ProfileError('composed store exceeds maximum bytes')
    return original, body


def command_compose(arguments, context):
    """Persist a named snapshot from ordered sources, refusing scalar conflicts."""
    names = [profile_name(name) for name in arguments.profile]
    target = profile_name(arguments.into)
    if len(names) < 2 or len(set(names)) != len(names) or target in names:
        raise ProfileError('compose needs at least two unique sources and a separate target')
    store = profiles(context['managed'], context['schema'])
    if target in store and not arguments.replace:
        raise ProfileError('target profile already exists; use --replace to replace it')
    schema = context['schema']
    workspace = workspace_settings(schema)
    overrides = explicit_fields(arguments.field, schema)
    if workspace.keys() & overrides.keys():
        raise ProfileError('edit workspace settings with settings-set --group default')
    values, _ = resolve_selection(names, context, overrides)
    apply_snapshot_defaults(values, workspace, schema)
    effective = dict(values, **workspace)
    schema, settings_body, snapshot = snapshot_settings(arguments, context, schema, target, values)
    verify_profile_change(store, schema, target, values)
    relative = require_ignored(context['root'], context['env_path'])
    original, body = compose_store_body(context, target, values)
    result = {'profile': target, 'sources': names, 'store': relative,
              'fields': effective, 'replaced': target in store, 'dry_run': arguments.dry_run}
    if snapshot:
        result['settings_group'] = snapshot
        publish_settings(context, schema, settings_body, arguments.dry_run)
    if not arguments.dry_run:
        if read_store_bytes(context['env_path']) != original:
            raise ProfileError('profile store changed during composition')
        result['mode'] = oct(write_file(context['env_path'], body, enforce=True))
        _, written = parse_store(read_text(context['env_path'], STORE_DESCRIPTION, MAX_ENV_BYTES))
        expected = dict(store, **{target: values})
        if profiles(written, context['schema']) != expected:
            raise ProfileError('composed profile did not read back as written')
        result['verified'] = True
    return result


def command_init(arguments, context):
    if arguments.examples:
        return command_examples(arguments, context)
    relative = require_ignored(context['root'], context['env_path'])
    if context['exists']:
        return {'store': relative, 'created': False, 'already_present': True,
                'dry_run': arguments.dry_run}
    result = {'store': relative, 'created': not arguments.dry_run, 'already_present': False,
              'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        result['mode'] = oct(write_file(context['env_path'], '', enforce=True))
    return result


def command_remove_env(arguments, context):
    relative = require_untracked(context['root'], context['env_path'])
    if not context['exists']:
        raise ProfileError('store does not exist: ' + relative)
    unmanaged = sorted(key for key in assigned_keys(context['lines'])
                       if not key.startswith(PREFIX))
    if unmanaged and not arguments.force:
        raise ProfileError('store holds unmanaged keys (' + ', '.join(unmanaged) +
                           '); re-run with --force to delete the whole file')
    result = {'store': relative, 'deleted': not arguments.dry_run,
              'profiles': sorted(profiles(context['managed'], context['schema'])), 'unmanaged_keys': unmanaged,
              'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        regular_file(context['env_path'], STORE_DESCRIPTION, MAX_ENV_BYTES)
        context['env_path'].unlink()
        if os.path.lexists(context['env_path']):
            raise ProfileError('store still exists after deletion: ' + relative)
    return result


def missing_ignore_rules(root, relative, arguments, context):
    missing = [] if ignored(root, relative) is True else [relative]
    if arguments.settings:
        if context['settings_path'] != root / SETTINGS_FILENAME:
            raise ProfileError('add a Git ignore rule for the explicitly selected settings file')
        settings = require_untracked(root, context['settings_path'])
        if ignored(root, settings) is not True:
            missing.append(settings)
    return missing


def command_ignore(arguments, context):
    root, relative = context['root'], require_untracked(context['root'], context['env_path'])
    gitignore = root / GITIGNORE_FILENAME
    missing = missing_ignore_rules(root, relative, arguments, context)
    if not missing:
        return {'store': relative, 'gitignore': GITIGNORE_FILENAME, 'already_ignored': True,
                'appended': [], 'dry_run': arguments.dry_run}
    existing = read_text(gitignore, 'gitignore', MAX_ENV_BYTES) if os.path.lexists(gitignore) else ''
    present = {line.strip() for line in existing.splitlines()}
    patterns = list(IGNORE_BLOCK) if relative in missing else []
    if SETTINGS_FILENAME in missing:
        patterns.append('/.settings')
    appended = [line for line in patterns if line not in present]
    result = {'store': relative, 'gitignore': GITIGNORE_FILENAME, 'already_ignored': False,
              'appended': appended, 'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        separator = '' if not existing or existing.endswith('\n') else '\n'
        gap = '\n' if existing.strip() else ''
        write_file(gitignore, existing + separator + gap + '\n'.join(appended) + '\n', 0o644)
        for path in missing:
            if ignored(root, path) is not True:
                raise ProfileError('store is still not ignored after updating .gitignore: ' + path)
        result['verified'] = True
    return result


def command_setup(arguments, context):
    """Check a receiving repository for missing local stores; create only what is absent."""
    root = context['root']
    stores = ((context['env_path'], 'init'), (context['settings_path'], 'settings-init'))
    if [path for path, _ in stores] != [root / '.env', root / SETTINGS_FILENAME]:
        raise ProfileError('setup covers only the default .env and .settings stores')
    # Refuse a tracked store before either file or .gitignore changes.
    relatives = [require_untracked(root, path) for path, _ in stores]
    unignored = [relative for relative in relatives if ignored(root, relative) is not True]
    missing = [(path, command) for path, command in stores if not os.path.lexists(path)]
    result = {'template': context['template_relative'], 'unignored': unignored,
              'missing': [path.name for path, _ in missing], 'created': [],
              'profile_count': len(profiles(context['managed'], context['schema'])),
              'ready': not (unignored or missing), 'dry_run': arguments.dry_run}
    if arguments.dry_run or result['ready']:
        return result
    if unignored:
        command_ignore(argparse.Namespace(settings=True, dry_run=False), context)
    for path, command in missing:
        command_examples(argparse.Namespace(command=command, dry_run=False), context)
        result['created'].append(path.name)
    result['ready'] = all(ignored(root, relative) is True and os.path.lexists(path)
                          for relative, (path, _) in zip(relatives, stores))
    return result


def command_render(arguments, context):
    known, _ = resolve_selection(arguments.profile, context)
    bullets = render_section(context['schema'], known)
    print('\n'.join([HEADING, ''] + bullets))
    return None


class TaskResources(NamedTuple):
    path: Path
    lines: list[str]
    section: slice
    trailing_newline: bool
    values: dict[str, str]


def read_task_resources(arguments, context):
    task_path = Path(arguments.task)
    if not task_path.is_absolute():
        task_path = context['root'] / task_path
    if not os.path.lexists(task_path):
        raise ProfileError('task does not exist: ' + str(task_path))
    text = read_text(task_path, 'task', MAX_TASK_BYTES)
    lines = text.splitlines()
    start, end = section_bounds(lines, 'task')
    section = slice(start + 1, end)
    task_values, _ = task_fields(lines[section], context['schema'])
    return TaskResources(task_path, lines, section, text.endswith('\n'), task_values)


def destination_settings(arguments, context):
    """Use only the selected stores and let explicit TASK fields replace settings."""
    schema = context['schema']
    task = read_task_resources(arguments, context).values if arguments.task is not None else {}
    if not arguments.profile:
        workspace = workspace_settings(schema)
        values = {**workspace, **task}
        sources = dict.fromkeys(workspace, SETTINGS_SOURCE + DEFAULT_SETTINGS_GROUP)
    else:
        require_ignored(context['root'], context['env_path'])
        sources = {}
        values, unknown = resolve_selection(arguments.profile, context, task, sources)
        if unknown:
            raise ProfileError('profile has unknown fields; verify the intended template')
    sources.update(dict.fromkeys(task, 'task'))
    return values, sources


def command_destinations(arguments, context):
    """Return only the configured Publish entries, preserving their order."""
    values, sources = destination_settings(arguments, context)
    value = values.get('PUBLISH')
    return {'destinations': resource_values(value, 'PUBLISH') if value else [],
            'source': sources.get('PUBLISH', 'unset')}


def command_endpoints(arguments, context):
    """Read only selected, validated endpoint resources; do not authenticate or query."""
    known, _ = destination_settings(arguments, context)
    value = known.get('RHYMING_ENDPOINTS')
    selection = selection_label(arguments.profile) if arguments.profile else {}
    return {**selection,
            'endpoints': validate_rhyming_endpoints(value) if value else [],
            'historical_window_days': int(known.get(HISTORICAL_WINDOW,
                                                   DEFAULT_HISTORICAL_WINDOW_DAYS)) if value else None}


def resolve_setting_duplicates(entries, groups, warnings):
    for (group, field), items in entries.items():
        unique = {value for _, value in items}
        if len(unique) == 1:
            groups[group][field] = items[0][1]
            items = items[1:]
        for number, _ in items:
            warnings.append({'line': number, 'field': field, 'group': group,
                             'reason': 'conflicting settings' if len(unique) > 1 else 'duplicate setting',
                             'proposal': 'Keep one assignment and comment out the others.'})


def task_settings(body, schema):
    """Read managed lines independently. Never include rejected input in diagnostics."""
    groups, warnings, entries = {}, [], {}
    for number, line in enumerate(body.splitlines(), 1):
        stripped = re.sub(r'^export\s+', '', line.strip())
        if not stripped.startswith(SETTINGS_PREFIX):
            continue
        key = stripped.partition('=')[0].strip()
        issue = {'line': number, 'reason': 'invalid settings assignment',
                 'proposal': 'Correct the key and value or comment out this line.'}
        try:
            group, field = settings_key(key)
        except ProfileError:
            warnings.append(issue)
            continue
        if field in SETTINGS_FIELDS:
            issue.update(field=field, group=group)
        groups.setdefault(group, {})
        if field not in SETTINGS_FIELDS or not (field in schema['fields'] or successors(field, schema)):
            warnings.append(dict(issue, reason='unknown or unsupported setting',
                                 proposal='Leave out of this TASK or comment out the line.'))
            continue
        value = None
        try:
            _, managed = parse_store(line, SETTINGS_PREFIX)
            if not managed:
                raise ProfileError('malformed assignment')
            value = managed[0][1]
            value = check_field(field, value)
        except ProfileError:
            warnings.append(dict(issue, reason='invalid assignment or value',
                                 proposal=setting_proposal(field, value)))
            continue
        entries.setdefault((group, field), []).append((number, value))

    resolve_setting_duplicates(entries, groups, warnings)
    groups = {group: with_successors(values, schema) for group, values in groups.items()}
    return groups, sorted(warnings, key=lambda item: item['line'])


def setting_proposal(field, value):
    if field in CONTROL_DEFAULTS:
        alternative = {'off': DISABLED, 'on': ENABLED}.get((value or '').strip().lower())
        return 'Replace with ' + alternative + '.' if alternative else 'Choose enabled or disabled.'
    return {HTML_THEME: 'Choose unique light, dark or system themes.',
            HISTORICAL_WINDOW: 'Supply a positive whole number of days.',
            'RHYMING_ENDPOINTS': 'Supply a valid endpoint array with unique IDs.',
            'PUBLISH': 'Supply a destination or a unique list of destinations.'
            }.get(field, 'Supply a valid storage destination.')


def repaired_line(line, assignment, schema):
    """An empty replacement disables a reviewed line without deleting its contents."""
    if not assignment:
        return '# ' + line
    key, separator, value = assignment.partition('=')
    if not separator or not key.startswith(SETTINGS_PREFIX) or not KEY.fullmatch(key):
        raise ProfileError('expected a managed settings assignment')
    if any(char in value for char in "'\r\n") or len(value.splitlines()) != 1:
        raise ProfileError('expected a single-line setting')
    replacement = key + "='" + value + "'"
    groups, warnings = task_settings(replacement, schema)
    if warnings or not groups:
        raise ProfileError('invalid proposed setting')
    ending = line[len(line.rstrip('\r\n')):]
    return replacement + ending


def plan_repairs(arguments, context):
    path, _ = require_settings_store(context)
    body = context['settings_body']
    lines = body.splitlines(keepends=True)
    eligible = {item['line'] for item in context['warnings']}
    changed = set()
    for repair in arguments.repair:
        number, separator, assignment = repair.partition('=')
        if not separator or not re.fullmatch(r'[1-9]\d{0,8}', number, re.ASCII):
            raise ProfileError('expected --repair LINE=KEY=value or LINE=')
        index = int(number)
        if index not in eligible or index in changed:
            raise ProfileError('repair must identify a distinct flagged line')
        lines[index - 1] = repaired_line(lines[index - 1], assignment, context['schema'])
        changed.add(index)
    proposed = ''.join(lines)
    validate_store_size(proposed)
    groups, warnings = task_settings(proposed, context['schema'])
    if any(item['line'] in changed or item['line'] not in eligible for item in warnings):
        raise ProfileError('repair leaves a duplicate or conflicting assignment')
    review = json.dumps([str(path), body, proposed]).encode()
    approval = hashlib.sha256(review).hexdigest()
    if not arguments.dry_run and arguments.approve != approval:
        raise ProfileError('approval missing or settings changed; review a fresh preview')
    return proposed, groups, warnings, approval


def command_prepare_task(arguments, context):
    """Preview first, then reload approved repairs before writing the TASK once."""
    if arguments.approve and not arguments.repair:
        raise ProfileError('approval requires proposed repairs')
    if not arguments.repair:
        return prepare_resources(arguments, context)
    body, groups, warnings, approval = plan_repairs(arguments, context)
    preview = dict(context, schema=dict(context['schema'], settings_groups=groups), warnings=warnings)
    result = prepare_resources(argparse.Namespace(**{**vars(arguments), 'dry_run': True}), preview)
    if arguments.dry_run:
        return dict(result, approval=approval)
    path = context['settings_path']
    if read_store_bytes(path) != context['settings_body']:
        raise ProfileError('settings changed during the operation')
    write_file(path, body, enforce=True)
    fresh = build_context(arguments)
    if fresh['settings_body'] != body:
        raise ProfileError('settings did not read back as written')
    return prepare_resources(arguments, fresh)


def prepare_resources(arguments, context):
    context['schema']['skipped_settings'] = {
        (item['group'], item['field']) for item in context['warnings'] if 'group' in item}
    if arguments.profile:
        require_ignored(context['root'], context['env_path'])
    result = command_load(arguments, context)
    return dict(result, warnings=context['warnings'])


def write_task_resources(task_path, original, body, resources):
    if body != original:
        if len(body.encode('utf-8')) > MAX_TASK_BYTES:
            raise ProfileError('prepared task exceeds maximum bytes')
        if read_text(task_path, 'task', MAX_TASK_BYTES) != original:
            raise ProfileError('task changed during the operation')
        write_file(task_path, body)
    verified = read_text(task_path, 'task', MAX_TASK_BYTES).splitlines()
    start, end = section_bounds(verified, 'task')
    if [line for _, line in active_lines(verified[start + 1:end])
            if line.startswith('- ')] != resources:
        raise ProfileError('task Resources did not read back as written: ' + str(task_path))


def command_load(arguments, context):
    task = read_task_resources(arguments, context)
    task_path, section, task_values = task.path, task.lines[task.section], task.values
    task_values = {**task_values, **explicit_fields(arguments.field, context['schema'])}
    schema = context['schema']
    if arguments.profile:
        known, unknown = resolve_selection(arguments.profile, context, task_values)
        bullets = render_section(schema, known)
    else:
        known, unknown = {**workspace_settings(schema), **task_values}, []
        updates = {schema['fields'][key]['requires'] or key for key, value in known.items()
                   if task.values.get(key) != value}
        if 'RHYMING_ENDPOINTS' not in known:
            updates.discard(HISTORICAL_WINDOW)
        bullets = render_section(schema, known, selected=updates)
        schema = {'bullets': [b for b in schema['bullets'] if b['keys'][0] in updates],
                  'fields': schema['fields']}
    settings = {squash(field['label']) for field in context['schema']['fields'].values()
                if field.get('resource') is False} | {squash(field) for field in SUCCESSORS}
    supplied = supplied_values([line for _, line in active_lines(section)
                                if squash(line[2:].split(':', 1)[0]) not in settings])
    if arguments.profile and supplied and not arguments.replace:
        raise ProfileError('task Resources already supplies ' + ', '.join(supplied) +
                           '; re-run with --replace to rewrite while preserving user fields')
    if bullets:
        section = replace_resource_bullets(section, bullets, schema)
    resources = [line for _, line in active_lines(section) if line.startswith('- ')]
    original = '\n'.join(task.lines) + ('\n' if task.trailing_newline else '')
    task.lines[task.section] = section
    body = '\n'.join(task.lines) + ('\n' if task.trailing_newline else '')
    result = {**selection_label(arguments.profile or []), 'task': str(task_path), 'fields': known,
              'unknown_fields': unknown, 'resources': resources, 'replaced': bool(supplied),
              'dry_run': arguments.dry_run}
    if not arguments.dry_run:
        write_task_resources(task_path, original, body, resources)
        result['verified'] = True
    return result


def append_pending_bullets(updated, pending):
    if pending:
        # An empty/prose-only section has no existing bullet position to replace.
        if not updated or updated[-1].strip():
            updated.append('')
        updated.extend(bullet for group in pending.values() for bullet in group)
        updated.append('')


def replace_resource_bullets(section, bullets, schema):
    """Rank known bullets while retaining other lines in their existing positions."""
    labels = {squash(bullet['label']) for bullet in schema['bullets']}

    def field(line):
        return squash(line[2:].split(':', 1)[0]) if line.startswith('- ') else None

    pending = {}
    for bullet in bullets:
        pending.setdefault(field(bullet), []).append(bullet)
    positions = {index for index, line in active_lines(section) if field(line) in labels}
    last_positions = {field(section[index]): index for index in sorted(positions)}
    last_position = max(positions, default=None)
    updated = []
    for index, line in enumerate(section):
        key = field(line)
        if index in positions:
            if index == last_positions[key]:
                updated.extend(pending.pop(key, []))
            elif pending.get(key):
                updated.append(pending[key].pop(0))
        else:
            updated.append(line)
        # Fields absent from the task join the end of its existing resource list.
        if index == last_position:
            updated.extend(bullet for group in pending.values() for bullet in group)
            pending.clear()
    append_pending_bullets(updated, pending)
    ranks = {squash(bullet['label']): resource_rank(bullet['keys'][0], schema)
             for bullet in schema['bullets']}
    slots = {index for index, line in active_lines(updated) if field(line) in ranks}
    ordered = iter(sorted((updated[index] for index in sorted(slots)),
                          key=lambda line: ranks[field(line)]))
    return [next(ordered) if index in slots else line for index, line in enumerate(updated)]


def explicit_fields(assignments, schema):
    """Validate the user's highest-priority layer without mutating any source."""
    values = {}
    for assignment in assignments:
        field, value = parse_assignment(assignment, schema)
        if field in values:
            raise ProfileError('duplicate explicit field ' + field)
        values[field] = check_field(field, value)
    return values


def parse_task_bullet(bullet, match, primary):
    pattern = QUOTED.pattern + ''.join(
        r'(?:; ' + re.escape(bullet['sublabels'][key]) + r' `([^`]*)`)?'
        for key in bullet['keys'][1:])
    parsed = re.fullmatch(pattern, match.group('rest')) if match else None
    if parsed is None and primary in SETTING_DEFAULTS and match:
        # Settings also permit bare values; check_field validates them below.
        parsed = re.fullmatch(r'(.+)', match.group('rest').strip())
    if not parsed:
        if primary in SETTING_DEFAULTS:
            check_field(primary, '')
        raise ProfileError('invalid task resource field ' + primary)
    return parsed


def collect_task_values(bullet, parsed, lists, values):
    for key, value in zip(bullet['keys'], parsed.groups()):
        if value is None or (value.startswith('<') and value.endswith('>')):
            continue
        value = check_field(key, value)
        if key in LIST_FIELDS:
            lists[key].extend(resource_values(value, key))
        else:
            values[key] = value


def task_fields(lines, schema):
    """Collect explicit task fields; keep unrecognized settings such as Fan-out."""
    # Task labels match the template regardless of case, spaces, hyphens or underscores.
    definitions = {squash(bullet['label']): bullet for bullet in schema['bullets']}
    definitions.update({squash(field): {'label': field, 'keys': [field], 'sublabels': {}}
                        for field in SUCCESSORS if successors(field, schema)})
    values, preserved, seen = {}, [], set()
    lists = {field: [] for field in LIST_FIELDS}
    for _, line in active_lines(lines):
        match = BULLET.fullmatch(without_examples(line))
        # A malformed known label must not be silently replaced by a profile.
        label = line[2:].split(':', 1)[0].strip() if line.startswith('- ') else None
        key = squash(label) if label else None
        if key not in definitions:
            if line.strip():
                preserved.append(line)
            continue
        bullet = definitions[key]
        primary = bullet['keys'][0]
        if primary not in LIST_FIELDS and primary in seen:
            raise ProfileError('duplicate ' + bullet['label'] + ' setting in task Resources')
        seen.add(primary)
        parsed = parse_task_bullet(bullet, match, primary)
        collect_task_values(bullet, parsed, lists, values)
    store_list_values(values, lists)
    return with_successors(values, schema), preserved


def finding(rule, location, line, fixable, **details):
    """Describe one lint finding without ever including a stored value."""
    return dict(rule=rule, location=location, line=line, fixable=fixable, **details)


def value_rule(field, value):
    """Name a non-canonical value: a pre-contract legacy value, or a hand-edited spelling."""
    legacy = {key.casefold() for key in LEGACY_TOGGLE_VALUES.get(field, {})}
    return 'legacy-value' if value.strip().casefold() in legacy else 'value-spelling'


def lint_notice(context):
    """Tell the caller when the store needs the user's lint run; never fix it implicitly."""
    try:
        # Read the store again so a command that just rewrote entries reports its new state.
        lines, managed, exists = load_store(context['env_path'])
        findings = lint_store(lines, managed, context['schema'])[0] if exists else []
    except (ProfileError, OSError):
        return None
    if not findings:
        return None
    fixable = sum(1 for item in findings if item['fixable'])
    return {'findings': len(findings), 'fixable': fixable,
            'needs_decision': len(findings) - fixable,
            'rules': sorted({item['rule'] for item in findings}),
            'message': LINT_MESSAGE}


def canonical_store_value(field, value, schema):
    if ROUTE.fullmatch(field):
        canonical = route_spec(field, value, schema)[2]
    elif field == INHERIT:
        inheritance(value, schema)
        canonical = value
    elif field == SETTINGS_LINK:
        if not NAME.fullmatch(value):
            raise ProfileError('invalid settings group name')
        canonical = value
    else:
        canonical = check_field(field, value)
    return canonical


class StoreEntry(NamedTuple):
    key: str
    value: str
    name: str
    space: str
    field: str
    canonical: str


def lint_store_entry(index, managed, schema, only, findings):
    key, value = managed[index]
    try:
        name, raw_field = profile_from_key(key)
        space = namespace(name)
    except ProfileError:
        findings.append(finding('invalid-key', 'store', index + 1, False))
        return None
    if only is not None and name != only:
        return None
    where = {'profile': name}
    replacements = successors(raw_field, schema)
    if replacements:
        findings.append(finding('retired-setting', 'store', index + 1, False, field=raw_field,
                                replacements=list(replacements), **where))
        return None
    try:
        field = (raw_field if raw_field in {INHERIT, SETTINGS_LINK} or ROUTE.fullmatch(raw_field)
                 else resolve_field(raw_field, schema))
    except ProfileError:
        findings.append(finding('unknown-field', 'store', index + 1, False, **where))
        return None
    where['field'] = field
    try:
        canonical = canonical_store_value(field, value, schema)
    except ProfileError:
        findings.append(finding('invalid-value', 'store', index + 1, False, **where))
        return None
    return StoreEntry(key, value, name, space, field, canonical)


def lint_store_format(index, entry, lines, findings, replace):
    key, value, name, space, field, canonical = entry
    where = {'profile': name, 'field': field}
    if key != space + field:
        findings.append(finding('key-spelling', 'store', index + 1, True,
                                canonical=space + field, **where))
    if canonical != value:
        findings.append(finding(value_rule(field, value), 'store', index + 1, True,
                                canonical=canonical, **where))
    rendered = space + field + "='" + canonical + "'"
    if lines[index] != rendered:
        if key == space + field and canonical == value:
            findings.append(finding('formatting', 'store', index + 1, True, **where))
        replace[index] = rendered


def lint_store(lines, managed, schema, only=None):
    """Find hand-edited store entries; return (findings, lines with fixable ones resolved)."""
    findings, replace, drop, first = [], {}, set(), {}
    for index in sorted(managed):
        entry = lint_store_entry(index, managed, schema, only, findings)
        if entry is None:
            continue
        name, field, canonical = entry.name, entry.field, entry.canonical
        where = {'profile': name, 'field': field}
        if (name, field) in first:
            # A repeated setting is one finding: dropped when it agrees, left for the user
            # when it disagrees, since only they know which value was intended.
            same = first[(name, field)] == canonical
            findings.append(finding('duplicate' if same else 'conflicting-duplicate', 'store',
                                    index + 1, same, **where))
            if same:
                drop.add(index)
            continue
        first[(name, field)] = canonical
        lint_store_format(index, entry, lines, findings, replace)
    fixed = [replace.get(index, line) for index, line in enumerate(lines) if index not in drop]
    return findings, fixed


def lint_task_setting(index, bullet, rest, findings, replace, drop, first):
    primary = bullet['keys'][0]
    where = {'field': primary}
    quoted = QUOTED.fullmatch(rest)
    value = quoted.group(1) if quoted else rest.strip()
    if value.startswith('<') and value.endswith('>'):
        return
    try:
        canonical = check_field(primary, value)
    except ProfileError:
        findings.append(finding('invalid-value', 'task', index + 1, False, **where))
        return
    if not quoted or canonical != value:
        findings.append(finding(value_rule(primary, value), 'task', index + 1, True,
                                canonical=canonical, **where))
        replace[index] = '- ' + bullet['label'] + ': `' + canonical + '`'
    if primary in first:
        same = first[primary] == canonical
        findings.append(finding('duplicate' if same else 'conflicting-duplicate', 'task',
                                index + 1, same, **where))
        if same:
            drop.add(index)
    first.setdefault(primary, canonical)


def lint_task(lines, schema):
    """Find hand-edited Resources bullets; return (findings, lines with fixable ones resolved)."""
    start, end = section_bounds(lines, 'task')
    definitions = {squash(bullet['label']): bullet for bullet in schema['bullets']}
    findings, replace, drop, first = [], {}, set(), {}
    for index in range(start + 1, end):
        line = lines[index]
        match = BULLET.fullmatch(without_examples(line))
        if not match or squash(match.group('label')) not in definitions:
            continue
        bullet = definitions[squash(match.group('label'))]
        primary, rest = bullet['keys'][0], match.group('rest')
        where = {'field': primary}
        if match.group('label').strip() != bullet['label']:
            findings.append(finding('label-spelling', 'task', index + 1, True,
                                    canonical=bullet['label'], **where))
            replace[index] = '- ' + bullet['label'] + ': ' + rest
        if primary not in SETTING_DEFAULTS:
            continue
        lint_task_setting(index, bullet, rest, findings, replace, drop, first)
    fixed = [replace.get(index, line) for index, line in enumerate(lines) if index not in drop]
    if not any(not item['fixable'] for item in findings):
        try:
            bounds = section_bounds(fixed, 'task')
            task_fields(fixed[bounds[0] + 1:bounds[1]], schema)
        except ProfileError as error:
            findings.append(finding('invalid-resources', 'task', start + 1, False,
                                    detail=str(error)))
    return findings, fixed


def task_lint_notice(context, directory):
    """Scan saved tasks read-only so a store lint can prompt for the tasks that need one."""
    folder = Path(directory)
    if not folder.is_absolute():
        folder = context['root'] / folder
    if not folder.is_dir():
        return None
    tasks = []
    for path in sorted(folder.glob('TASK*.md'))[:MAX_LINTED_TASKS]:
        try:
            lines = read_text(path, 'task', MAX_TASK_BYTES).splitlines()
            findings = lint_task(lines, context['schema'])[0]
        except (ProfileError, OSError):
            continue
        if findings:
            fixable = sum(1 for item in findings if item['fixable'])
            tasks.append({'task': Path(os.path.relpath(path, context['root'])).as_posix(),
                          'findings': len(findings), 'fixable': fixable,
                          'needs_decision': len(findings) - fixable,
                          'rules': sorted({item['rule'] for item in findings})})
    return {'tasks': tasks, 'message': TASK_LINT_MESSAGE} if tasks else None


def plan_task_lint(arguments, context, findings, writes):
    task_path = None
    if arguments.task:
        task_path = Path(arguments.task)
        if not task_path.is_absolute():
            task_path = context['root'] / task_path
        if not os.path.lexists(task_path):
            raise ProfileError('task does not exist: ' + str(task_path))
        text = read_text(task_path, 'task', MAX_TASK_BYTES)
        lines = text.splitlines()
        found, fixed = lint_task(lines, context['schema'])
        findings.extend(found)
        if fixed != lines:
            writes.append(('task', task_path,
                           '\n'.join(fixed) + ('\n' if text.endswith('\n') else ''), False))
    return task_path


def apply_lint_fixes(writes, context, only, task_path):
    for location, path, body, enforce in writes:
        if location == 'store':
            require_ignored(context['root'], path)
        write_file(path, body, enforce=enforce)
    lines, managed = parse_store(read_text(context['env_path'], STORE_DESCRIPTION,
                                           MAX_ENV_BYTES)) if context['exists'] else ([], {})
    remaining = lint_store(lines, managed, context['schema'], only)[0]
    if task_path is not None:
        remaining += lint_task(read_text(task_path, 'task', MAX_TASK_BYTES).splitlines(),
                               context['schema'])[0]
    if any(item['fixable'] for item in remaining):
        raise ProfileError('lint fixes did not read back as written')


def plan_store_lint(context, only, findings, writes):
    if context['exists']:
        found, fixed = lint_store(context['lines'], context['managed'], context['schema'], only)
        findings.extend(found)
        if fixed != context['lines']:
            writes.append(('store', context['env_path'],
                           '\n'.join(fixed) + ('\n' if fixed else ''), True))


def command_lint(arguments, context):
    """Report hand-edited settings in the store and an optional task; --fix resolves them."""
    only = profile_name(arguments.profile) if arguments.profile else None
    findings, writes = [], []
    plan_store_lint(context, only, findings, writes)
    task_path = plan_task_lint(arguments, context, findings, writes)
    fixable = [item for item in findings if item['fixable']]
    applied = bool(arguments.fix and not arguments.dry_run and writes)
    if applied:
        apply_lint_fixes(writes, context, only, task_path)
    unresolved = [item for item in findings if not (applied and item['fixable'])]
    result = {'store': context['env_relative'] if context['exists'] else None,
              'task': str(task_path) if task_path is not None else None,
              'findings': findings, 'fixable': len(fixable),
              'unfixable': len(findings) - len(fixable), 'fixed': len(fixable) if applied else 0,
              'clean': not unresolved, 'dry_run': arguments.dry_run,
              'exit_status': 1 if unresolved else 0}
    if task_path is None:
        # A store lint never edits a task; it reports the tasks whose own lint is due.
        notice = task_lint_notice(context, arguments.task_dir)
        if notice:
            result['task_notice'] = notice
    return result



def read_store_bytes(path):
    if not os.path.lexists(path):
        return None
    return read_text(path, 'store', MAX_ENV_BYTES, newline='')


def settings_namespace(group):
    return SETTINGS_PREFIX + profile_name(group).replace('-', '_').upper() + SEPARATOR


def settings_key(key):
    parts = key[len(SETTINGS_PREFIX):].split(SEPARATOR)
    if len(parts) != 2:
        raise ProfileError('invalid settings key: ' + key)
    raw_group, field = parts
    group = raw_group.lower().replace('_', '-')
    if not NAME.fullmatch(group) or key != settings_namespace(group) + field:
        raise ProfileError('invalid settings key: ' + key)
    return group, field


def parse_settings(body, schema):
    groups = {}
    _, managed = parse_store(body, SETTINGS_PREFIX)
    for key, value in managed.values():
        group, field = settings_key(key)
        if field not in SETTINGS_FIELDS:
            raise ProfileError('field is not allowed in the settings store: ' + field)
        values = groups.setdefault(group, {})
        if field not in schema['fields'] and not successors(field, schema):
            continue  # Reported by unsupported_settings and preserved by every write.
        if field in values:
            raise ProfileError('duplicate settings field ' + field + ' in group ' + group)
        values[field] = check_field(field, value)
    return {group: with_successors(values, schema) for group, values in groups.items()}


def unsupported_settings(body, schema):
    """Name known settings that this host's template does not offer."""
    _, managed = parse_store(body, SETTINGS_PREFIX)
    fields = {key.rsplit(SEPARATOR, 1)[1] for key, _ in managed.values()}
    return sorted(field for field in (fields & SETTINGS_FIELDS) - set(schema['fields'])
                  if not successors(field, schema))


def settings_body_with_group(body, group, values, keep=()):
    prefix = settings_namespace(group)
    _, managed = parse_store(body, SETTINGS_PREFIX)
    owned = {index for index, (key, _) in managed.items()
             if key.startswith(prefix) and key[len(prefix):] not in keep}
    lines = body.splitlines(keepends=True)
    if not owned and lines and not lines[-1].endswith(('\n', '\r')):
        lines[-1] += '\n'
    block = ''.join(prefix + field + "='" + value + "'\n"
                    for field, value in sorted(values.items()))
    anchor = min(owned) if owned else len(lines)
    kept = [line for index, line in enumerate(lines) if index not in owned]
    return ''.join(kept[:anchor]) + block + ''.join(kept[anchor:])


def require_settings_store(context):
    path = context['settings_path']
    if path is None:
        raise ProfileError('supply --settings-file when using a custom profile store')
    return path, require_ignored(context['root'], path)


def validate_store_size(body):
    if len(body.encode('utf-8')) > MAX_ENV_BYTES:
        raise ProfileError('store exceeds maximum bytes')


def publish_settings(context, schema, body, dry_run):
    path, relative = require_settings_store(context)
    validate_store_size(body)
    if parse_settings(body, schema) != schema['settings_groups']:
        raise ProfileError('planned settings do not match the serialized store')
    if not dry_run and body != context['settings_body']:
        if (read_store_bytes(path) or '') != context['settings_body']:
            raise ProfileError('settings store changed during the operation')
        write_file(path, body, enforce=True)
        if parse_settings(read_store_bytes(path), schema) != schema['settings_groups']:
            raise ProfileError('settings groups did not read back as written')
    return relative


def settings_users(store, schema, group):
    direct = {name for name, fields in store.items() if fields.get(SETTINGS_LINK) == group}
    impacted = set(direct)
    for name, values in store.items():
        if INHERIT not in values:
            continue
        parent, fields = inheritance(values[INHERIT], schema)
        if parent in direct and SETTINGS_FIELDS.intersection(fields):
            impacted.add(name)
    return sorted(impacted)


# Each entry describes a supported workflow field. Host templates select the subset.
SETTING_HELP = {
    GRAFANA_ASSISTANT: 'Allow Grafana Assistant prompts, which can incur fees.',
    FAN_OUT: 'Delegate independent investigation work to sub-agents.',
    GENERATE_MARKDOWN: 'Generate the Markdown report.',
    GENERATE_HTML: 'Generate the HTML report.',
    HTML_THEME: 'Choose one or more HTML themes (light, dark, system).',
    GENERATE_PDF: 'Generate the PDF report.',
    HYDRATE_ON_PUBLISH: 'Update the saved TASK before publishing. Requires Hydrate Task and authorization.',
    DOC_STORAGE_ARCHIVE: 'Store the selected files in DOCUMENT_STORAGE before publishing. Requires authorization.',
    HYDRATE_AND_STORE_ON_PUBLISH: 'Retired. Sets both HYDRATE_ON_PUBLISH and DOC_STORAGE_ARCHIVE.',
    'DOCUMENT_STORAGE': 'Archive destination. Replace this synthetic URL before enabling.',
    'PUBLISH': 'Page destinations in order. Replace these synthetic URLs before enabling.',
    'RHYMING_ENDPOINTS': 'Historical search endpoints. Replace these synthetic targets before enabling.',
    HISTORICAL_WINDOW: 'Days to search when historical endpoints are configured.',
}
HELPER_COMMAND = 'python3 -B skills/config-manager/scripts/profile_env.py --repository-root . '
SETTING_LABELS = {FAN_OUT: 'fan-out'}
RESOURCE_EXAMPLES = {
    'REPO': 'example-service',
    'ARTIFACT_REPO': 'https://artifacts.example.org/repository/demo',
    'SLACK_CHANNEL': '#example-ops',
    'AWS_ACCOUNT': 'example-readonly',
    'AWS_REGION': 'us-east-1',
    'GRAFANA_CONTEXT': 'example',
    'GRAFANA_IRM_CONTEXT': 'example-irm',
    'DASHBOARD_REFERENCE': 'https://example.grafana.net/d/demo/service',
    'ALERT': 'Example latency alert',
    'ALERT_UID': 'demo-latency',
}


def command_settings_show(arguments, context):
    schema = context['schema']
    values = workspace_settings(schema)
    sources = dict.fromkeys(values, 'settings:default')
    if arguments.profile:
        sources = {}
        values, _ = resolve_selection(arguments.profile, context, sources=sources)
    settings = {}
    for field, description in SETTING_HELP.items():
        if field in schema['fields']:
            default = schema['fields'][field].get('default')
            settings[field] = {
                'description': description,
                'default': default,
                'effective': values.get(field, default),
                'source': sources.get(field, 'default' if default is not None else 'unset'),
            }
    return {'settings': settings}


def example_guide(settings, field, value):
    """Explain how to manage a new store, using a field this host's template declares."""
    assignment = " --field '" + field + '=' + value + "'"
    if settings:
        title = 'Workflow settings: how a run behaves. Managed by the config-manager skill.'
        requests = ('show settings', 'set ' + SETTING_LABELS.get(field, field) + ' to ' + value + ' for every profile',
                    'update settings')
        commands = (('Show every setting, its effective value and its source', 'settings-show'),
                    ('Preview a change for every profile, then repeat without --dry-run',
                     'settings-set --group default' + assignment + ' --dry-run'),
                    ('Save the change', 'settings-set --group default' + assignment),
                    ('Add examples for new settings after an upgrade', 'settings-update'),
                    ('Remove the workspace defaults', 'settings-remove --group default'))
    else:
        title = 'Resource profiles: what a task points at. Managed by the config-manager skill.'
        requests = ('add profile example', 'show profile example',
                    'load profile: example into docs/tasks/TASK.md')
        commands = (('Show the fields this repository supports', 'schema'),
                    ('Preview a profile, then repeat without --dry-run',
                     'set --profile example' + assignment + ' --dry-run'),
                    ('Save the profile', 'set --profile example' + assignment),
                    ('List profile names', 'list'),
                    ('Show one profile', 'show --profile example'),
                    ('Fill in the Resources section of a task',
                     'load --profile example --task docs/tasks/TASK.md'),
                    ('Add examples for new fields after an upgrade', 'update-env'),
                    ('Remove a profile', 'remove --profile example'))
    lines = [title, 'This file is private to this checkout. Never commit it or put credentials in it.', '',
             'Ask your coding agent:', *('  ' + request for request in requests), '',
             'Or run these from the repository root, with your own names and values:']
    for purpose, command in commands:
        lines += ['  ' + purpose + ':', '    ' + HELPER_COMMAND + command]
    return ''.join(('# ' + line).rstrip() + '\n' for line in lines)


def example_defaults(settings):
    if settings:
        prefix = settings_namespace(DEFAULT_SETTINGS_GROUP)
        examples = {**SETTING_DEFAULTS, HISTORICAL_WINDOW: DEFAULT_HISTORICAL_WINDOW_DAYS,
                    'DOCUMENT_STORAGE': 'https://github.com/example-org/investigation-docs',
                    'PUBLISH': '["https://example.atlassian.net/wiki/spaces/OPS/pages/123",'
                               '"https://example.grafana.net/a/grafana-assistant-app/pages?folder=demo"]',
                    'RHYMING_ENDPOINTS': '[{"id":"prior","kind":"confluence",'
                                          '"target":"https://example.atlassian.net/wiki/spaces/OPS/pages/456"}]'}
        header = ('# Workspace defaults. Or edit by hand: uncomment only the overrides you want.\n'
                  '# Toggles accept enabled or disabled. Destinations have no default.')
    else:
        prefix = namespace('example')
        examples = RESOURCE_EXAMPLES
        header = ('# Synthetic resource profile. Or edit by hand: replace EXAMPLE and the values before uncommenting.\n'
                  '# Keep credentials out of this file. Put workflow settings in .settings.')
    return prefix, examples, header


def missing_examples(settings, fields, existing, prefix, examples):
    seen = set()
    for line in existing.splitlines():
        match = ASSIGNMENT.fullmatch(line.strip().lstrip('#').strip())
        if match:
            seen.add(match.group('key'))
    lines, added = [], []
    for field in SETTING_HELP if settings else examples:
        if field not in examples or field not in fields or prefix + field in seen:
            continue
        if settings:
            lines.append('# ' + SETTING_HELP[field])
        lines.append("# " + prefix + field + "='" + examples[field] + "'")
        added.append(field)
    return lines, added


def example_block(settings, fields, existing=''):
    """Generate only inert comments for this host, preserving every existing byte."""
    prefix, examples, header = example_defaults(settings)
    lines, added = missing_examples(settings, fields, existing, prefix, examples)
    if not added:
        return '', []
    if not existing:
        field = FAN_OUT if FAN_OUT in added else added[0]
        value = DISABLED if field in CONTROL_DEFAULTS else examples[field]
        lines.insert(0, example_guide(settings, field, value) + '\n' + header + '\n')
    newline = '\r\n' if '\r\n' in existing else '\n'
    separator = '' if not existing or existing.endswith(('\n', '\r')) else newline
    return separator + ('\n'.join(lines) + '\n').replace('\n', newline), added


def command_examples(arguments, context):
    settings = arguments.command in {'settings-init', 'settings-update'}
    if settings:
        path, relative = require_settings_store(context)
    else:
        path = context['env_path']
        relative = require_ignored(context['root'], path)
    current = read_store_bytes(path)
    initializing = arguments.command in {'init', 'settings-init'}
    if current is None and not initializing:
        raise ProfileError('initialize ' + relative + ' before updating examples')
    body = current or ''
    block, fields = example_block(settings, context['schema']['fields'], body)
    if initializing and current is not None:
        block, fields = '', []
    planned = body + block
    validate_store_size(planned)
    changed = bool(block) or current is None
    if changed and not arguments.dry_run:
        if read_store_bytes(path) != current:
            raise ProfileError('store changed during the operation')
        write_file(path, planned, enforce=True)
        if read_store_bytes(path) != planned:
            raise ProfileError('example comments did not read back as written')
    return {'store': relative, 'added_examples': fields, 'already_present': current is not None,
            'created': current is None and not arguments.dry_run, 'dry_run': arguments.dry_run,
            'changed': changed, 'verified': not arguments.dry_run}


def command_settings_list(arguments, context):
    path = context['settings_path']
    groups = context['schema']['settings_groups']
    return {'store': Path(os.path.relpath(path, context['root'])).as_posix() if path else None,
            'groups': {name: sorted(fields) for name, fields in sorted(groups.items())}}


def command_settings_set(arguments, context):
    group = profile_name(arguments.group)
    if group.startswith('snapshot-'):
        raise ProfileError('snapshot groups are managed by compose')
    schema = context['schema']
    groups = dict(schema['settings_groups'])
    values = {} if arguments.replace else dict(groups.get(group, {}))
    seen = set()
    if not arguments.field:
        raise ProfileError('supply at least one FIELD=value')
    for assignment in arguments.field:
        field, value = parse_assignment(assignment, schema)
        if field not in SETTINGS_FIELDS:
            raise ProfileError('field belongs in the profile store: ' + field)
        if field in seen:
            raise ProfileError('duplicate settings field ' + field)
        seen.add(field)
        if value:
            values[field] = check_field(field, value)
        else:
            values.pop(field, None)
    if not values:
        raise ProfileError('use settings-remove to delete a group')
    groups[group] = values
    proposed = dict(schema, settings_groups=groups)
    store = profiles(context['managed'], context['schema'])
    affected = sorted(store) if group == DEFAULT_SETTINGS_GROUP else settings_users(store, schema, group)
    for name in affected:
        known, _ = resolve_profile(store, proposed, name)
        render_section(proposed, known)
    body = settings_body_with_group(context['settings_body'], group, values,
                                    keep=unsupported_settings(context['settings_body'], schema))
    relative = publish_settings(context, proposed, body, arguments.dry_run)
    return {'group': group, 'store': relative, 'fields': sorted(values),
            'affected_profiles': affected, 'dry_run': arguments.dry_run}


def command_settings_remove(arguments, context):
    group = profile_name(arguments.group)
    schema = context['schema']
    groups = dict(schema['settings_groups'])
    if group not in groups:
        raise ProfileError('settings group is not in the store: ' + group)
    store = profiles(context['managed'], context['schema'])
    linked = settings_users(store, schema, group)
    if linked:
        raise ProfileError('settings group is linked by: ' + ', '.join(linked))
    del groups[group]
    proposed = dict(schema, settings_groups=groups)
    affected = sorted(store) if group == DEFAULT_SETTINGS_GROUP else []
    for name in affected:
        known, _ = resolve_profile(store, proposed, name)
        render_section(proposed, known)
    body = settings_body_with_group(context['settings_body'], group, {})
    relative = publish_settings(context, proposed, body, arguments.dry_run)
    return {'group': group, 'store': relative, 'affected_profiles': affected,
            'dry_run': arguments.dry_run}


def allocate_group(groups, values, stem):
    payload = json.dumps(values, sort_keys=True, separators=(',', ':')).encode('utf-8')
    name = stem + '-' + hashlib.sha256(payload).hexdigest()[:16]
    if name in groups and groups[name] != values:
        raise ProfileError('generated settings group name conflicts with an existing group')
    return name


def migration_group(original, groups, values, name):
    current = original.get(SETTINGS_LINK)
    match = next((group for group, fields in sorted(groups.items())
                  if not group.startswith('snapshot-') and fields == values), None)
    group = current if current and groups[current] == values else match
    if current and current.startswith('snapshot-') and groups[current] != values:
        group = allocate_group(groups, values, 'snapshot-' + name)
    elif group is None:
        group = allocate_group(groups, values, 'migrated')
    return group


def plan_settings_migration(context, schema, store, selected):
    prospective = dict(store)
    groups = dict(schema['settings_groups'])
    body = context['settings_body']
    replacements = {}
    changes = []
    for name in selected:
        original = store[name]
        moved = SETTINGS_FIELDS.intersection(original, schema['fields']) - workspace_settings(schema).keys()
        if not moved:
            continue
        known, _ = resolve_profile(store, schema, name)
        values = dict(linked_settings(original, schema))
        values.update({field: known[field] for field in moved})
        group = migration_group(original, groups, values, name)
        if group not in groups:
            groups[group] = values
            body = settings_body_with_group(body, group, values, keep=unsupported_settings(body, schema))
        prospective[name] = {field: value for field, value in original.items() if field not in moved}
        prospective[name][SETTINGS_LINK] = group
        replacements[name] = moved
        changes.append({'profile': name, 'group': group, 'fields': sorted(moved)})
    return prospective, groups, body, replacements, changes


def verify_migration(store, schema, prospective, proposed, replacements):
    for name in store:
        before = resolve_profile(store, schema, name)
        after = resolve_profile(prospective, proposed, name)
        if before != after:
            raise ProfileError('migration changes effective fields for profile ' + name)
        if name in replacements and render_section(schema, before[0]) != render_section(proposed, after[0]):
            raise ProfileError('migration changes rendered resources for profile ' + name)


def migration_target(index, managed, replacements):
    if index not in managed:
        return None
    name, field = profile_from_key(managed[index][0])
    moved = replacements.get(name, set())
    if name in replacements and (field == SETTINGS_LINK or field in moved
                                 or moved.intersection(SUCCESSORS.get(field, ()))):
        return name
    return None


def migrated_store_body(original_body, managed, replacements, prospective):
    output = []
    written_links = set()
    for index, line in enumerate(original_body.splitlines(keepends=True)):
        name = migration_target(index, managed, replacements)
        if name is None:
            output.append(line)
            continue
        if name not in written_links:
            ending = '\r\n' if line.endswith('\r\n') else '\n'
            output.append(namespace(name) + SETTINGS_LINK + "='" +
                          prospective[name][SETTINGS_LINK] + "'" + ending)
            written_links.add(name)
    return ''.join(output)


def command_migrate_settings(arguments, context):
    schema = context['schema']
    store = profiles(context['managed'], context['schema'])
    selected = sorted(store) if not arguments.profile else [profile_name(arguments.profile)]
    if any(name not in store for name in selected):
        raise ProfileError(MISSING_PROFILE + selected[0])
    seen = set()
    for key, _ in context['managed'].values():
        identity = profile_from_key(key)
        if identity in seen:
            raise ProfileError('lint duplicate profile fields before migration: ' + identity[1])
        seen.add(identity)
    prospective, groups, body, replacements, changes = plan_settings_migration(context, schema, store, selected)
    proposed = dict(schema, settings_groups=groups)
    verify_migration(store, schema, prospective, proposed, replacements)
    dry_run = not arguments.apply
    if not changes:
        return {'profiles': changes, 'dry_run': dry_run, 'verified': True}
    env_path = context['env_path']
    require_ignored(context['root'], env_path)
    original_body = read_store_bytes(env_path)
    _, managed = parse_store(original_body)
    if managed != context['managed']:
        raise ProfileError('profile store changed during migration')
    env_body = migrated_store_body(original_body, managed, replacements, prospective)
    validate_store_size(env_body)
    if profiles(parse_store(env_body)[1], schema) != prospective:
        raise ProfileError('planned profile store differs from the migration result')
    # A retry reuses unreferenced groups written before the atomic .env replacement.
    relative = publish_settings(context, proposed, body, dry_run)
    if not dry_run:
        if read_store_bytes(env_path) != original_body:
            raise ProfileError('profile store changed during migration; rerun the preview')
        write_file(env_path, env_body, enforce=True)
        if profiles(parse_store(read_store_bytes(env_path))[1], schema) != prospective:
            raise ProfileError('migrated profiles did not read back as written')
    return {'profiles': changes, 'settings_store': relative, 'dry_run': dry_run, 'verified': True}


@contextmanager
def store_write_lock(arguments):
    """Serialize store mutations in the receiving worktree."""
    if arguments.command not in {
        'set', 'remove', 'remove-env', 'ignore', 'init', 'setup', 'compose', 'lint', 'prepare-task',
        'settings-init', 'settings-update', 'update-env', 'settings-set', 'settings-remove', 'migrate-settings',
    } or getattr(arguments, 'dry_run', False) or (
            arguments.command == 'migrate-settings' and not arguments.apply) or (
            arguments.command == 'lint' and not arguments.fix):
        yield
        return
    result = subprocess.run(['git', 'rev-parse', '--absolute-git-dir'],
                            cwd=repository_root(arguments.repository_root),
                            capture_output=True, text=True, check=False)
    if result.returncode != 0:
        if arguments.command in {'setup', 'settings-init', 'settings-update', 'update-env', 'prepare-task',
                                  'settings-set', 'settings-remove', 'migrate-settings'}:
            raise ProfileError('split store writes require an initialized Git worktree')
        yield
        return
    lock = Path(result.stdout.strip()) / 'config-manager.lock'
    descriptor = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'rb') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield



COMMANDS = {'schema': command_schema, 'list': command_list, 'show': command_show,
            'set': command_set, 'remove': command_remove, 'init': command_init,
            'remove-env': command_remove_env, 'ignore': command_ignore, 'setup': command_setup,
            'render': command_render, 'load': command_load, 'prepare-task': command_prepare_task, 'endpoints': command_endpoints,
            'destinations': command_destinations,
            'compose': command_compose, 'lint': command_lint,
            'settings-show': command_settings_show, 'settings-init': command_examples,
            'settings-update': command_examples, 'update-env': command_examples,
            'settings-list': command_settings_list, 'settings-set': command_settings_set,
            'settings-remove': command_settings_remove, 'migrate-settings': command_migrate_settings}


def add_profile_arguments(sub, command):
    if command == 'prepare-task':
        sub.add_argument('--repair', action='append', default=[], metavar='LINE=KEY=value')
        sub.add_argument('--approve', metavar='REVIEW_DIGEST')
    if command in {'settings-show', 'destinations', 'endpoints', 'prepare-task'}:
        sub.add_argument('--profile', action='append')
    if command == 'init':
        sub.add_argument('--examples', action='store_true')
    if command in {'show', 'render', 'load'}:
        sub.add_argument('--profile', required=True, action='append',
                         help='repeat for live composition without a saved profile')
    if command in {'set', 'remove'}:
        sub.add_argument('--profile', required=True)
    if command == 'compose':
        sub.add_argument('--profile', action='append', required=True,
                         help='source profile, repeated in merge order')
        sub.add_argument('--into', required=True, help='named destination profile in .env')
    if command in {'settings-set', 'settings-remove'}:
        sub.add_argument('--group', required=True)
    if command == 'migrate-settings':
        sub.add_argument('--profile', help='limit migration to one profile')
        mode = sub.add_mutually_exclusive_group()
        mode.add_argument('--apply', action='store_true')
        mode.add_argument('--dry-run', action='store_true')


def add_operation_arguments(sub, command):
    if command in {'set', 'compose', 'load', 'prepare-task', 'settings-set'}:
        sub.add_argument('--field', action='append', default=[], metavar='FIELD=value')
    if command == 'set':
        sub.add_argument('--inherit', metavar='PROFILE:FIELD[,FIELD]',
                         help='inherit selected environment fields; empty clears the link')
        sub.add_argument('--route-for', metavar='ENV',
                         help='set application Slack or historical search fields for one environment')
        sub.add_argument('--settings', metavar='GROUP',
                         help='link an existing settings group; empty clears the link')
    if command in {'set', 'load', 'prepare-task', 'compose', 'settings-set'}:
        sub.add_argument('--replace', action='store_true',
                         help='discard values this command would otherwise preserve')
    if command in {'load', 'prepare-task', 'destinations', 'endpoints'}:
        sub.add_argument('--task', required=command in {'load', 'prepare-task'})
    if command == 'lint':
        sub.add_argument('--profile', help='limit store findings to one profile')
        sub.add_argument('--task', help='also lint this task\'s Resources section')
        sub.add_argument('--task-dir', default=DEFAULT_TASK_DIRECTORY,
                         help='saved tasks to check, read-only, when no --task is given')
        sub.add_argument('--fix', action='store_true',
                         help='rewrite fixable findings in canonical form')
    if command == 'ignore':
        sub.add_argument('--settings', action='store_true',
                         help='also add the default .settings ignore rule')
    if command == 'remove-env':
        sub.add_argument('--force', action='store_true',
                         help='delete the store even though it holds unmanaged keys')
    if command not in {'schema', 'list', 'show', 'render', 'endpoints', 'destinations', 'settings-list', 'settings-show',
                       'migrate-settings'}:
        sub.add_argument('--dry-run', action='store_true')


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository-root', required=True)
    parser.add_argument('--env', help='profile store path; default <repository-root>/.env')
    parser.add_argument('--settings-file', help='settings store path; default .settings for .env')
    parser.add_argument('--template', help='TASK template; default <repository-root>/templates/TASK.md')
    subparsers = parser.add_subparsers(dest='command', required=True)
    for command in COMMANDS:
        sub = subparsers.add_parser(command)
        add_profile_arguments(sub, command)
        add_operation_arguments(sub, command)
    return parser


def read_host_config(config_path, schema):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ProfileError('duplicate config-manager configuration key')
            result[key] = value
        return result
    try:
        config = json.loads(read_text(config_path, 'config-manager configuration', MAX_TEMPLATE_BYTES),
                            object_pairs_hook=unique)
    except (ValueError, OSError) as error:
        raise ProfileError('invalid config-manager configuration') from error
    if (not isinstance(config, dict) or set(config) != {'schema', 'template'}
            or config['schema'] != schema
            or not isinstance(config['template'], str) or not config['template'].strip()):
        raise ProfileError('invalid config-manager configuration')
    return config


def host_template(root, explicit):
    """Select host-owned schema without copying an upstream investigation template."""
    config_path, schema = root / 'config-manager.json', 'config-manager-host/v1'
    # Receiving repositories own this file, so an update cannot rename it: read the former name too.
    legacy_path = root / 'profile-manager.json'
    if os.path.lexists(legacy_path):
        if os.path.lexists(config_path):
            raise ProfileError('both config-manager.json and the former profile-manager.json exist; keep one')
        config_path, schema = legacy_path, 'profile-manager-host/v1'
    config = None
    if os.path.lexists(config_path):
        config = read_host_config(config_path, schema)
    selected = explicit or (config['template'] if config else 'templates/TASK.md')
    template = Path(selected)
    if not template.is_absolute():
        template = root / template
    # A checked-in host file cannot authorize reading paths outside its repository.
    parent = template.parent.resolve()
    if not explicit and (not parent.is_relative_to(root) or template.name in ('', '.', '..')):
        raise ProfileError('configured TASK template must be inside the repository root')
    template = parent / template.name
    if not os.path.lexists(template):
        raise ProfileError('TASK template does not exist: ' + str(template))
    return template


def store_path(root, value):
    """Confine the store, which commands write and delete, to a file below the root."""
    env_path = Path(value) if value else Path('.env')
    if not env_path.is_absolute():
        env_path = root / env_path
    # Resolve the parent so `..` and directory symlinks cannot escape; the store itself
    # stays unresolved so a symlinked store is still refused as a non-regular file.
    if env_path.name in ('', '.', '..'):
        raise ProfileError('profile store must be a file inside the repository root')
    parent = env_path.parent.resolve()
    if parent != root and root not in parent.parents:
        raise ProfileError('profile store must be a file inside the repository root')
    return parent / env_path.name


def workspace_only(arguments):
    """Settings commands that never depend on the profile store."""
    return (arguments.command in {'schema', 'settings-list', 'settings-init', 'settings-update'}
            or arguments.command in {'settings-show', 'endpoints', 'destinations', 'prepare-task'} and not arguments.profile)


def settings_store_path(arguments, root, env_path):
    settings_value = arguments.settings_file or (SETTINGS_FILENAME if env_path == root / '.env' else None)
    settings_path = store_path(root, settings_value) if settings_value else None
    if settings_path == env_path or (settings_path is not None and settings_path.exists()
                                      and env_path.exists() and settings_path.samefile(env_path)):
        raise ProfileError('profile and settings stores must be distinct files')
    return settings_path


def build_context(arguments):
    root = repository_root(arguments.repository_root)
    env_path = store_path(root, arguments.env)
    template = host_template(root, arguments.template)
    lines, managed, exists = ([], {}, False) if workspace_only(arguments) else load_store(env_path)
    if not exists and getattr(arguments, 'profile', None) and arguments.command in {
            'show', 'render', 'endpoints', 'destinations', 'load', 'prepare-task', 'compose', 'settings-show'}:
        raise ProfileError('profile store does not exist: ' + env_path.relative_to(root).as_posix()
                           + '; run ' + ('setup' if env_path == root / '.env' else 'init')
                           + ' to create it, then add the profile')
    settings_path = settings_store_path(arguments, root, env_path)
    schema = parse_template(read_text(template, 'TASK template', MAX_TEMPLATE_BYTES))
    settings_body = read_store_bytes(settings_path) if settings_path and arguments.command != 'schema' else None
    if settings_body is not None and arguments.command not in {'ignore', 'setup'}:
        require_ignored(root, settings_path)
    warnings = []
    if arguments.command == 'prepare-task':
        schema['settings_groups'], warnings = task_settings(settings_body or '', schema)
    else:
        schema['settings_groups'] = parse_settings(settings_body or '', schema)
    return {'root': root, 'env_path': env_path, 'exists': exists, 'lines': lines,
            'settings_path': settings_path, 'settings_body': settings_body or '',
            'settings_exists': settings_body is not None, 'warnings': warnings,
            'managed': managed, 'template_path': template,
            'template_relative': Path(os.path.relpath(template, root)).as_posix(),
            'env_relative': Path(os.path.relpath(env_path, root)).as_posix(),
            'schema': schema}


def main():
    arguments = build_parser().parse_args()
    try:
        with store_write_lock(arguments):
            context = build_context(arguments)
            result = COMMANDS[arguments.command](arguments, context)
        status = result.pop('exit_status', 0) if isinstance(result, dict) else 0
        # Every other command reports, but never repairs, a store that needs linting.
        notice = (lint_notice(context) if arguments.command != 'lint' and not workspace_only(arguments)
                  else None)
        unsupported = ([] if arguments.command == 'prepare-task' else
                       unsupported_settings(context['settings_body'], context['schema']))
        if unsupported and isinstance(result, dict):
            result['unsupported_settings'] = unsupported
        elif unsupported:
            print('profile_env.py: settings not offered by the TASK template were ignored: '
                  + ', '.join(unsupported), file=sys.stderr)
        if notice and isinstance(result, dict):
            result['lint_notice'] = notice
        elif notice:
            print('profile_env.py: ' + notice['message'], file=sys.stderr)
        if result is not None:
            print(json.dumps(result, sort_keys=True))
        return status
    except (ProfileError, OSError, RuntimeError, UnicodeError) as error:
        print('profile_env.py: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
