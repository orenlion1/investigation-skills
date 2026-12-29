#!/usr/bin/env python3
"""Prepare, stage and verify documented snapshots in a configured store."""
import argparse
import base64
from datetime import date
import hashlib
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

class DocsError(ValueError):
    """A safe diagnostic; never include credentials or provider response bodies."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DocsError('duplicate JSON key')
        result[key] = value
    return result


def normalize_remote(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value):
        raise DocsError('invalid Git remote')
    if value.startswith('git@') and ':' in value:
        host, path = value[4:].split(':', 1)
        ssh = True
    else:
        try:
            parsed = urlsplit(value)
        except ValueError as error:
            raise DocsError('invalid Git remote URL') from error
        if (parsed.scheme not in {'https', 'ssh'} or parsed.query or parsed.fragment
                or parsed.password or (parsed.scheme == 'https' and parsed.username)
                or (parsed.scheme == 'ssh' and parsed.username != 'git')):
            raise DocsError('use a credential-free HTTPS or SSH Git remote')
        try:
            if parsed.port is not None:
                raise DocsError('custom Git remote ports are unsupported')
        except ValueError as error:
            raise DocsError('invalid Git remote port') from error
        host, path = parsed.hostname, parsed.path[1:] if parsed.path.startswith('/') else parsed.path
        ssh = parsed.scheme == 'ssh'
    if ssh and host and host.lower() == 'ssh.bitbucket.org':
        host = 'bitbucket.org'
    path = path.removesuffix('/')
    if path.endswith('.git'):
        path = path[:-4]
    parts = path.split('/')
    if (not host or not re.fullmatch(r'[A-Za-z0-9.-]+', host)
            or len(parts) != 2 or any(p in {'.', '..', ''} or not re.fullmatch(r'[A-Za-z0-9_.-]+', p) for p in parts)):
        raise DocsError('Git remote must identify one owner and repository')
    return 'https://' + host.lower() + '/' + '/'.join(p.lower() for p in parts)


def branch_ref(branch):
    if not branch:
        raise DocsError('supply a valid branch name')
    ref = 'refs/heads/' + branch
    result = subprocess.run(['git', 'check-ref-format', ref], capture_output=True)
    if result.returncode or not branch.isprintable():
        raise DocsError('supply a valid branch name')
    return ref


def repository_destination(value, uri):
    parts = uri.path.split('/', 4)
    if uri.scheme == 'https' and uri.netloc.lower() == 'bitbucket.org' and len(parts) == 5 and parts[3] == 'src':
        branch = parts[4].removesuffix('/')
        if '/' in branch:
            raise DocsError('use a Bitbucket branch URL without a directory; encode slashes in branch names')
        branch = unquote(branch, errors='strict')
        branch_ref(branch)
        if uri.query or uri.fragment:
            raise DocsError('use a Bitbucket repository or branch URL without a query or fragment')
        return normalize_remote(uri._replace(path='/'.join(parts[:3])).geturl()), branch
    return normalize_remote(value), None


def literal_path(value):
    if (not isinstance(value, (str, Path)) or not str(value)
            or any(c in str(value) for c in '\\$~*?[]') or any(ord(c) < 32 for c in str(value))):
        raise DocsError('checkout must be a literal absolute path')
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts or path == Path(path.anchor):
        raise DocsError('checkout must be a non-root absolute path without traversal')
    return path


def no_symlinks(path):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise DocsError('symlink in selected path')
        if item != path and item.exists() and not item.is_dir():
            raise DocsError('selected path has a non-directory ancestor')
    if path.parent.is_dir():
        if any(p.name != path.name and p.name.casefold() == path.name.casefold() for p in path.parent.iterdir()):
            raise DocsError('case-folded path collision')


def git(root, *args, binary=False):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=not binary)
    if result.returncode:
        raise DocsError('cannot verify selected Git repository')
    return result.stdout if binary else result.stdout.strip()


def repository(root):
    path = literal_path(Path(root).absolute())
    no_symlinks(path)
    if not path.is_dir() or Path(git(path, 'rev-parse', '--show-toplevel')).resolve() != path.resolve():
        raise DocsError('select an existing Git checkout root')
    return path


def source_repository(root):
    source = repository(root)
    remotes = git(source, 'remote').splitlines()
    remote = 'origin' if 'origin' in remotes else remotes[0] if len(remotes) == 1 else None
    if remote is None:
        common = Path(git(source, 'rev-parse', '--path-format=absolute', '--git-common-dir'))
        checkout = common.parent if common.name == '.git' else common
        return source, checkout.as_uri(), checkout.name
    value = git(source, 'remote', 'get-url', remote)
    try:
        identity = normalize_remote(value)
    except DocsError:
        # Keep arbitrary Git transports out of manifest text. Their fetch URLs can carry
        # credentials or local paths. The digest still binds the reviewed source identity.
        parsed = urlsplit(value)
        if parsed.scheme == 'file' and not parsed.netloc:
            path = unquote(parsed.path, errors='strict')
            value = Path(path).resolve().as_uri()
        elif ':' not in value:
            path = str((source / value).resolve())
            value = Path(path).as_uri()
        else:
            path = parsed.path if '://' in value else value.split(':', 1)[1]
        name = unquote(path.rstrip('/').rsplit('/', 1)[-1], errors='strict').removesuffix('.git')
        return source, 'sha256:' + digest(value.encode('utf-8')), name
    return source, identity, identity.rsplit('/', 1)[-1]


LEGACY_MANIFEST_SCHEMA = 'doc-storage-manifest/v1'
MANIFEST_SCHEMA = 'doc-storage-manifest/v2'


def relative_file(value):
    if (not isinstance(value, str) or not value or '\\' in value
            or any(ord(c) < 32 for c in value) or Path(value).is_absolute()
            or any(p in {'', '.', '..'} or p.startswith('.') for p in value.split('/'))
            or any(p.lower().startswith('rollout-') for p in value.split('/'))):
        raise DocsError('snapshot paths must be source-relative workflow files without hidden metadata')
    return Path(value)


def file_record(path):
    no_symlinks(path)
    if not path.is_file():
        raise DocsError('snapshot file is missing or not regular')
    data = path.read_bytes()
    mode = '100755' if path.stat().st_mode & 0o111 else '100644'
    return data, mode


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    # Git names objects by SHA-1; this matches those names and protects nothing.
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data,
                        usedforsecurity=False).hexdigest()


def task_logs(root, slug, log_directory):
    if slug is None:
        return []
    if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
        raise DocsError('supply a verified task slug')
    directory = root / relative_file(log_directory)
    no_symlinks(directory)
    parents = [p for p in [directory / ('LOG-' + slug + '.md'), directory / ('LOG-' + slug)] if p.exists()]
    if len(parents) != 1:
        raise DocsError('task publication requires exactly one parent log')
    children = [p for p in directory.glob('LOG-' + slug + '-*') if re.fullmatch(r'LOG-' + re.escape(slug) + r'-[A-Z0-9]+(?:-[A-Z0-9]+)*(?:\.md)?', p.name)]
    assets = directory / 'assets' / slug
    no_symlinks(assets)
    selected = parents + children
    if assets.exists():
        for path in assets.rglob('*'):
            if any(p.startswith('.') for p in path.relative_to(assets).parts):
                continue
            if path.is_symlink():
                raise DocsError('symlink in task log assets')
            if path.is_file():
                selected.append(path)
    return [p.relative_to(root).as_posix() for p in selected]


def independent(source, target):
    no_symlinks(target)
    if source == target or source in target.parents or target in source.parents:
        raise DocsError('source and storage roots must be independent')


def resolve_storage(root, profile, profile_helper, checkout):
    source, source_remote, name = source_repository(root)
    selection = ['show', '--profile', profile] if profile is not None else ['settings-show']
    result = subprocess.run(
        [sys.executable, '-B', str(profile_helper), '--repository-root', str(source), *selection],
        capture_output=True, text=True)
    if result.returncode:
        raise DocsError('Config Manager could not read the selected profile; run its show command'
                        if profile is not None else
                        'Config Manager could not read the workspace settings; run its settings-show command')
    shown = json.loads(result.stdout)
    if profile is not None:
        value = shown['fields'].get('DOCUMENT_STORAGE')
    else:
        value = shown['settings'].get('DOCUMENT_STORAGE', {}).get('effective')
        if not value:
            raise DocsError('set Document storage in the default settings group or select a profile')
    info = storage_info(source, source_remote, value, checkout)
    return source, dict(info, source_name=name)


def storage_info(source, source_remote, value, checkout):
    if not value:
        raise DocsError('selected profile requires a Document storage field')
    uri = urlsplit(value)
    if uri.scheme == 'file':
        if checkout is not None or uri.netloc or uri.query or uri.fragment:
            raise DocsError('use file:///absolute/path for a directory store without a checkout')
        target = literal_path(unquote(uri.path, errors='strict'))
        independent(source, target)
        if not target.is_dir():
            raise DocsError('create the authorized directory store before using it')
        if (target / '.git').exists() or any((p / '.git').exists() for p in target.parents):
            raise DocsError('directory stores must be outside Git worktrees')
        return {'kind': 'directory', 'source_remote': source_remote,
                'destination': target.as_uri(), 'root': str(target)}
    remote, base_branch = repository_destination(value, uri)
    provider = {'github.com': 'github', 'bitbucket.org': 'bitbucket'}.get(urlsplit(remote).hostname)
    if provider is None:
        raise DocsError('use a GitHub or Bitbucket Cloud repository, or file:///absolute/path')
    if remote == source_remote:
        raise DocsError('source and storage repository must differ')
    target = literal_path(checkout if checkout is not None else source.parent / remote.rsplit('/', 1)[1])
    independent(source, target)
    checkout_remote(target, remote)
    info = {'kind': provider, 'source_remote': source_remote, 'destination': remote, 'root': str(target)}
    if base_branch is not None:
        info['base_branch'] = base_branch
    return info


def checkout_remote(target, remote):
    repository(target)
    fetch = git(target, 'remote', 'get-url', '--all', 'origin').splitlines()
    push = git(target, 'remote', 'get-url', '--push', '--all', 'origin').splitlines()
    if not fetch or not push or any(normalize_remote(url) != remote for url in fetch + push):
        raise DocsError('storage checkout origin does not match the profile destination')
    return fetch[0]


def archive_prefix(info, task_name=None):
    """Archive under the source name, or under one dated task folder inside it."""
    name = info['source_name']
    if not name or name.startswith('.') or any(c in '/\\' or ord(c) < 32 for c in name):
        raise DocsError('source repository name must be one visible directory component')
    if task_name is None:
        return Path(name)
    if not isinstance(task_name, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*', task_name):
        raise DocsError('task name must be YYYY-MM-DD followed by a lowercase task slug')
    try:
        date.fromisoformat(task_name[:10])
    except ValueError as error:
        raise DocsError('task name must contain a valid calendar date') from error
    return Path(name) / task_name


def archive_root(root, prefix):
    for path in (root / prefix.parent, root / prefix):
        no_symlinks(path)
        if path.exists() and not path.is_dir():
            raise DocsError('archive namespace is not a directory')
    return root / prefix


def prepare_snapshot(source, info, files, task_name, slug=None, log_directory='logs', replace_owned=False):
    prefix = archive_prefix(info, task_name)
    target_root = archive_root(Path(info['root']), prefix)
    selected = list(files) + task_logs(source, slug, log_directory)
    entries, seen = [], {}
    for name in selected:
        relative = relative_file(name).as_posix()
        folded = relative.casefold()
        if folded in seen:
            if seen[folded] == relative:
                continue
            raise DocsError('case-folded snapshot path collision')
        seen[folded] = relative
        data, mode = file_record(source / relative)
        target = target_root / relative
        no_symlinks(target)
        previous, previous_mode = file_record(target) if target.exists() else (None, None)
        if previous is not None and (previous, previous_mode) != (data, mode) and not replace_owned:
            raise DocsError('different destination file exists; verify ownership before preparing an update')
        entries.append({'path': relative, 'sha256': digest(data), 'blob': git_blob(data), 'mode': mode,
                        'previous_sha256': digest(previous) if previous is not None else None,
                        'previous_mode': previous_mode})
    if not entries:
        raise DocsError('publication snapshot has no files')
    manifest = {'schema': MANIFEST_SCHEMA, 'source_remote': info['source_remote'],
                'destination': info['destination'], 'archive_prefix': prefix.as_posix(),
                'slug': slug, 'log_directory': log_directory,
                'files': sorted(entries, key=lambda entry: entry['path'])}
    if 'base_branch' in info:
        manifest['base_branch'] = info['base_branch']
    validate_manifest(info, manifest)
    return manifest


def validate_manifest(info, manifest, *, historical=False):
    identity = {'source_remote', 'destination'}
    if 'base_branch' in info:
        identity.add('base_branch')
    schema = manifest.get('schema') if isinstance(manifest, dict) else None
    required = identity | {'schema', 'slug', 'log_directory', 'files'}
    if schema == MANIFEST_SCHEMA:
        required.add('archive_prefix')
    elif schema == LEGACY_MANIFEST_SCHEMA and historical:
        pass
    else:
        raise DocsError('prepare a new manifest before writing or merging')
    if (set(manifest) != required
            or any(manifest[k] != info[k] for k in identity)
            or not isinstance(manifest['files'], list) or not manifest['files']):
        raise DocsError('snapshot identity or schema mismatch')
    prefix = Path()
    if schema == MANIFEST_SCHEMA:
        selected = manifest['archive_prefix']
        if not isinstance(selected, str):
            raise DocsError('snapshot archive prefix is invalid')
        _, separator, task_name = selected.partition('/')
        prefix = archive_prefix(info, task_name if separator else None)
        if selected != prefix.as_posix():
            raise DocsError('snapshot archive does not match the source repository and task name')
    relative_file(manifest['log_directory'])
    paths = set()
    components = {}
    for entry in manifest['files']:
        if not isinstance(entry, dict) or set(entry) != {'path', 'sha256', 'blob', 'mode', 'previous_sha256', 'previous_mode'}:
            raise DocsError('invalid snapshot entry')
        path = relative_file(entry['path']).as_posix()
        if path.casefold() in paths:
            raise DocsError('duplicate snapshot path')
        paths.add(path.casefold())
        for item in (Path(path), *Path(path).parents):
            name = item.as_posix()
            if components.setdefault(name.casefold(), name) != name:
                raise DocsError('case-folded snapshot component collision')
        for field, length in [('sha256', 64), ('blob', 40)]:
            if not isinstance(entry[field], str) or not re.fullmatch('[0-9a-f]{' + str(length) + '}', entry[field]):
                raise DocsError('invalid snapshot digest')
        if entry['mode'] not in {'100644', '100755'} or entry['previous_mode'] not in {None, '100644', '100755'}:
            raise DocsError('invalid snapshot file mode')
        if entry['previous_sha256'] is not None and (not isinstance(entry['previous_sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', entry['previous_sha256'])):
            raise DocsError('invalid snapshot baseline')
    if any(parent.as_posix().casefold() in paths for name in paths for parent in Path(name).parents):
        raise DocsError('snapshot path cannot be both a directory and a file')
    slug = manifest['slug']
    if slug is not None:
        if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise DocsError('invalid snapshot task slug')
        stem = manifest['log_directory'] + '/LOG-' + slug
        if sum(p in paths for p in [stem.casefold(), (stem + '.md').casefold()]) != 1:
            raise DocsError('snapshot omits its mandatory parent log')
    return prefix


def stage_snapshot(source, info, manifest, allow_public=False):
    prefix = validate_manifest(info, manifest)
    require_not_public(info, allow_public)
    # Serialize cooperating writers even when they use different profiles for this directory.
    target_root = Path(info['root'])
    lock = os.open(target_root, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return write_snapshot(source, target_root, manifest, prefix)
    finally:
        os.close(lock)


def write_snapshot(source, target_root, manifest, prefix):
    paths = {x['path'] for x in manifest['files']}
    if not set(task_logs(source, manifest['slug'], manifest['log_directory'])) <= paths:
        raise DocsError('snapshot omits task logs or assets created before staging')
    pending = []
    destination = archive_root(target_root, prefix)
    for entry in manifest['files']:
        data, mode = file_record(source / entry['path'])
        if digest(data) != entry['sha256'] or git_blob(data) != entry['blob'] or mode != entry['mode']:
            raise DocsError('local snapshot changed; prepare a new reviewed snapshot')
        target = destination / entry['path']
        no_symlinks(target)
        old, old_mode = file_record(target) if target.exists() else (None, None)
        old_hash = digest(old) if old is not None else None
        if (old_hash, old_mode) not in {(entry['sha256'], entry['mode']), (entry['previous_sha256'], entry['previous_mode'])}:
            raise DocsError('documentation changed after snapshot preparation; user bytes preserved')
        pending.append((entry, data, target, old_hash, old_mode))
    # All predictable conflicts are rejected before the first destination write.
    for entry, data, target, old_hash, old_mode in pending:
        if (old_hash, old_mode) == (entry['sha256'], entry['mode']):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        no_symlinks(target)
        current, current_mode = file_record(target) if target.exists() else (None, None)
        if (digest(current) if current is not None else None, current_mode) != (old_hash, old_mode):
            raise DocsError('documentation changed at write boundary; user bytes preserved')
        fd, temporary = tempfile.mkstemp(prefix='.doc-storage-', dir=target.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o700 if entry['mode'] == '100755' else 0o600)
            if old_hash is None:
                os.link(temporary, target)
            else:
                os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return {'staged_files': [(prefix / e['path']).as_posix() for e in manifest['files']],
            'archive_prefix': prefix.as_posix(),
            'documentation_root': str(target_root), 'git_index_changed': False}


def gh_json(*args, allow_missing=False):
    result = subprocess.run(['gh', *args], capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
    except (ValueError, TypeError) as error:
        raise DocsError('GitHub CLI operation did not return verifiable JSON') from error
    if result.returncode:
        if allow_missing and isinstance(data, dict) and data.get('message') in {'Branch not protected', 'Not Found'}:
            return None
        raise DocsError('GitHub operation failed; no delivery success claimed')
    return data


def github_repository(info):
    if info['kind'] != 'github':
        raise DocsError('gate is GitHub-only; review Bitbucket pull requests in the host workflow')
    return urlsplit(info['destination']).path.lstrip('/')


def anonymous_status(url):
    """Return the HTTP status an unauthenticated reader gets."""
    try:
        with urlopen(Request(url, headers={'User-Agent': 'doc-storage'}), timeout=30) as response:
            return response.status
    except HTTPError as error:
        error.close()
        return error.code
    except (URLError, OSError) as error:
        raise DocsError('cannot determine whether the storage repository is public') from error


def require_not_public(info, allow_public=False):
    """Working documents can hold private evidence, so an unknown visibility also stops the transfer."""
    if allow_public or info['kind'] == 'directory':
        return
    if info['kind'] == 'github':
        visibility = gh_json('api', 'repos/' + github_repository(info)).get('visibility')
        public = {'public': True, 'private': False, 'internal': False}.get(visibility)
    else:
        # The endpoint an anonymous `git clone` reads first.
        status = anonymous_status(info['destination'] + '/info/refs?service=git-upload-pack')
        public = {200: True, 401: False, 403: False, 404: False}.get(status)
    if public is None:
        raise DocsError('cannot determine whether the storage repository is public')
    if public:
        raise DocsError('storage repository is public; pass --allow-public only when publishing '
                        'these documents is authorized')


def verify_git_snapshot(remote, files, revision, branch=None, base_branch=None, prefix=Path()):
    with tempfile.TemporaryDirectory(prefix='doc-storage-verify-') as directory:
        git(directory, 'init', '--bare', '--template=')
        if branch is not None or base_branch is not None:
            ref = branch_ref(branch if branch is not None else base_branch)
        else:
            refs = git(directory, 'ls-remote', '--symref', '--', remote, 'HEAD')
            head, separator, _ = refs.partition('\tHEAD')
            if not separator or not head.startswith('ref: refs/heads/'):
                raise DocsError('Bitbucket did not advertise a default branch')
            ref = branch_ref(head.removeprefix('ref: refs/heads/'))
        # Fetch from the selected origin into a fresh object database. Local refs and objects
        # cannot satisfy this check. PR head checks only need the branch tip.
        depth = ['--depth=1'] if branch is not None else []
        git(directory, 'fetch', '--no-tags', '--no-recurse-submodules', *depth,
            '--', remote, ref + ':refs/doc-storage/verified')
        fetched = 'refs/doc-storage/verified'
        if branch is not None:
            if git(directory, 'rev-parse', fetched) != revision:
                raise DocsError('Bitbucket branch head differs from the reviewed revision')
        else:
            try:
                git(directory, 'merge-base', '--is-ancestor', revision, fetched)
            except DocsError as error:
                raise DocsError('revision is not reachable from the selected Bitbucket base branch') from error
        for item in files:
            path = (prefix / item['path']).as_posix()
            entry = git(directory, 'ls-tree', '-z', revision, '--', ':(literal)' + path, binary=True)
            expected = f"{item['mode']} blob {item['blob']}\t{path}\0".encode('utf-8')
            if entry != expected:
                raise DocsError('hosted snapshot file is missing, stale or has an unexpected mode')
            data = git(directory, 'cat-file', 'blob', item['blob'], binary=True)
            if digest(data) != item['sha256']:
                raise DocsError('hosted file bytes differ from the reviewed snapshot')
    return ref.removeprefix('refs/heads/')


def verify_snapshot(info, manifest, revision=None, branch=None):
    prefix = validate_manifest(info, manifest, historical=True)
    if branch is not None and info['kind'] != 'bitbucket':
        raise DocsError('the verification branch option applies to Bitbucket')
    if info['kind'] == 'directory':
        if revision is not None:
            raise DocsError('directory verification takes no revision')
        destination = archive_root(Path(info['root']), prefix)
        for item in manifest['files']:
            data, mode = file_record(destination / item['path'])
            if (digest(data), mode) != (item['sha256'], item['mode']):
                raise DocsError('stored file differs from the reviewed snapshot')
        return {'verified': True, 'destination': info['destination'], 'archive_prefix': prefix.as_posix(),
                'files': len(manifest['files'])}
    if not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise DocsError('verify an exact hosted revision')
    if info['kind'] == 'bitbucket':
        remote = checkout_remote(info['root'], info['destination'])
        verified_branch = verify_git_snapshot(remote, manifest['files'], revision, branch,
                                              info.get('base_branch'), prefix)
        return {'verified': True, 'revision': revision, 'destination': info['destination'],
                'branch': verified_branch, 'archive_prefix': prefix.as_posix(),
                'files': len(manifest['files'])}
    repo = github_repository(info)
    tree = gh_json('api', f'repos/{repo}/git/trees/{revision}?recursive=1')
    if tree.get('truncated'):
        raise DocsError('hosted tree was truncated; verification incomplete')
    entries = {x['path']: x for x in tree['tree']}
    for item in manifest['files']:
        path = (prefix / item['path']).as_posix()
        remote = entries.get(path)
        if remote is None or remote.get('type') != 'blob' or remote.get('mode') != item['mode'] or remote.get('sha') != item['blob']:
            raise DocsError('hosted snapshot file is missing, stale or has an unexpected mode')
        content = gh_json('api', f'repos/{repo}/contents/{quote(path, safe="/")}?ref={revision}')
        if content.get('encoding') != 'base64':
            content = gh_json('api', f'repos/{repo}/git/blobs/{item["blob"]}')
        if content.get('encoding') != 'base64':
            raise DocsError('hosted file bytes unavailable; verification incomplete')
        try:
            data = base64.b64decode(content['content'], validate=False)
        except (ValueError, TypeError) as error:
            raise DocsError('hosted file bytes invalid') from error
        if digest(data) != item['sha256']:
            raise DocsError('hosted file bytes differ from the reviewed snapshot')
    return {'verified': True, 'revision': revision, 'destination': info['destination'],
            'archive_prefix': prefix.as_posix(), 'files': len(manifest['files'])}


def delivery_gate(info, manifest, pull_request, expected_head, allow_public=False):
    if not isinstance(expected_head, str) or not re.fullmatch(r'[0-9a-f]{40}', expected_head):
        raise DocsError('gate requires an exact reviewed head SHA')
    if not isinstance(pull_request, int) or isinstance(pull_request, bool) or pull_request < 1:
        raise DocsError('gate requires a positive pull-request number')
    prefix = validate_manifest(info, manifest)
    repo = github_repository(info)
    # Visibility can change between staging and merge.
    require_not_public(info, allow_public)
    pr = gh_json('pr', 'view', str(pull_request), '--repo', repo, '--json',
                 'state,isDraft,headRefOid,baseRefName,mergeStateStatus,mergeable,reviewDecision,url')
    if (pr['state'] != 'OPEN' or pr['isDraft'] or pr['headRefOid'] != expected_head
            or pr['mergeStateStatus'] != 'CLEAN' or pr['mergeable'] != 'MERGEABLE'
            or pr['reviewDecision'] not in {'', None, 'APPROVED'}):
        raise DocsError('PR head, checks, review or merge state is not ready')
    base = gh_json('api', f'repos/{repo}')['default_branch']
    if pr['baseRefName'] != base:
        raise DocsError('documentation PR must target its verified default branch')
    rules = gh_json('api', f'repos/{repo}/rules/branches/{quote(base, safe="")}')
    classic = gh_json('api', f'repos/{repo}/branches/{quote(base, safe="")}/protection', allow_missing=True)
    required = []
    for rule in rules:
        if rule['type'] == 'required_status_checks':
            required.extend(rule['parameters']['required_status_checks'])
        if rule['type'] == 'pull_request' and rule['parameters'].get('required_approving_review_count', 0) and pr['reviewDecision'] != 'APPROVED':
            raise DocsError('independent approving review is required')
    if classic:
        status = classic.get('required_status_checks') or {}
        required.extend({'context': x['context'], 'integration_id': x.get('app_id')} for x in status.get('checks', []))
        required.extend({'context': x} for x in status.get('contexts', []))
        if (classic.get('required_pull_request_reviews') or {}).get('required_approving_review_count', 0) and pr['reviewDecision'] != 'APPROVED':
            raise DocsError('independent approving review is required')
    runs = []
    if required:
        pages = gh_json('api', '--paginate', '--slurp',
                        f'repos/{repo}/commits/{expected_head}/check-runs?filter=all')
        runs = [run for page in pages for run in page['check_runs']]
    statuses = None
    for check in required:
        candidates = [x for x in runs if x['name'] == check['context'] and x['head_sha'] == expected_head
                      and (check.get('integration_id') is None or x['app']['id'] == check['integration_id'])]
        if candidates:
            latest = max(candidates, key=lambda x: x['id'])
            passed = latest['status'] == 'completed' and latest['conclusion'] == 'success'
        elif check.get('integration_id') is None:
            if statuses is None:
                statuses = gh_json('api', f'repos/{repo}/commits/{expected_head}/status')['statuses']
            candidates = [x for x in statuses if x['context'] == check['context']]
            passed = bool(candidates) and max(candidates, key=lambda x: x['id'])['state'] == 'success'
        else:
            passed = False
        if not passed:
            raise DocsError('required CI is absent or unsuccessful for the expected head')
    pages = gh_json('api', '--paginate', '--slurp', f'repos/{repo}/pulls/{pull_request}/files')
    allowed = {(prefix / x['path']).as_posix() for x in manifest['files']}
    if any(x['filename'] not in allowed or x.get('previous_filename', x['filename']) not in allowed
           for page in pages for x in page):
        raise DocsError('documentation PR changes files outside its reviewed manifest')
    verify_snapshot(info, manifest, expected_head)
    return {'ready': True, 'head': expected_head, 'pull_request': pr['url'], 'base': base,
            'required_checks': sorted({x['context'] for x in required})}


def read_manifest(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise DocsError('cannot read a valid snapshot manifest') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository-root', type=Path, required=True)
    parser.add_argument('--profile', help='saved profile; omit to use the workspace settings')
    parser.add_argument('--profile-helper', type=Path, default=Path(__file__).resolve().parents[2]
                        / 'config-manager/scripts/profile_env.py')
    parser.add_argument('--checkout', type=Path, help='Exact storage worktree root')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('resolve')
    prepare = commands.add_parser('prepare')
    prepare.add_argument('--task-name', help='Use a dated YYYY-MM-DD-task-slug folder for this task')
    prepare.add_argument('--file', action='append', default=[])
    prepare.add_argument('--slug', help='Include the selected task’s logs and log assets')
    prepare.add_argument('--log-directory', default='logs')
    prepare.add_argument('--replace-owned', action='store_true',
                         help='Allow changes to reviewed destination files owned by this task')
    for name in ('stage', 'gate', 'verify'):
        command = commands.add_parser(name, help='GitHub pull request merge checks' if name == 'gate' else None)
        command.add_argument('--manifest', type=Path, required=True)
        if name != 'verify':
            command.add_argument('--allow-public', action='store_true',
                                 help='Permit a public storage repository for documents authorized for publication')
        if name == 'gate':
            command.add_argument('--pull-request', required=True, type=int)
            command.add_argument('--expected-head', required=True)
        if name == 'verify':
            command.add_argument('--revision')
            command.add_argument('--branch', help='Bitbucket pull request source branch')
    args = parser.parse_args()
    try:
        source, info = resolve_storage(args.repository_root, args.profile, args.profile_helper,
                                       args.checkout)
        if args.command == 'resolve':
            result = info
        elif args.command == 'prepare':
            result = prepare_snapshot(source, info, args.file, args.task_name, args.slug, args.log_directory,
                                      args.replace_owned)
        else:
            manifest = read_manifest(args.manifest)
            if args.command == 'stage':
                result = stage_snapshot(source, info, manifest, args.allow_public)
            elif args.command == 'gate':
                result = delivery_gate(info, manifest, args.pull_request, args.expected_head,
                                       args.allow_public)
            else:
                result = verify_snapshot(info, manifest, args.revision, args.branch)
        print(json.dumps(result, sort_keys=True))
        return 0
    except DocsError as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
    except (ValueError, TypeError, KeyError, AttributeError, OSError):
        print(json.dumps({'error': 'storage input, filesystem operation or provider response invalid'}),
              file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
