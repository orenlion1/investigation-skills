"""Exercise profile-backed snapshots across real temporary stores."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STORAGE = ROOT / 'skills/doc-storage/scripts/doc_storage.py'
PROFILE = ROOT / 'skills/config-manager/scripts/profile_env.py'


class DocStorageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name).resolve()
        self.source = self.workspace / 'source'
        self.target = self.workspace / 'delivery-docs'
        self.source.mkdir()
        self.target.mkdir()
        self.git_init(self.source, 'source')
        self.write(self.source, 'templates/TASK.md', (ROOT / 'templates/TASK.md').read_bytes())
        self.write(self.source, '.gitignore', b'.env\n')
        self.task = 'docs/tasks/TASK-checkout.md'
        self.report = 'docs/reports/REPORT-checkout.md'
        self.task_data = b'[Report](../reports/REPORT-checkout.md)\n'
        self.write(self.source, self.task, self.task_data)
        self.write(self.source, self.report, b'Report body\n')
        self.manifest = self.workspace / 'snapshot.json'
        self.task_name = '2026-12-14-checkout'
        self.archive = self.target / 'source'

    def git_init(self, path, name):
        subprocess.run(['git', 'init', '-q', path], check=True)
        subprocess.run(['git', '-C', path, 'remote', 'add', 'origin',
                        'https://github.com/archive-test/' + name], check=True)

    def write(self, root, name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def command(self, script, *args, expected=0):
        result = subprocess.run([sys.executable, '-B', script, '--repository-root',
                                 self.source, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return json.loads(result.stdout if expected == 0 else result.stderr)

    def configure(self, value):
        self.command(PROFILE, 'set', '--profile', 'archive', '--field',
                     'DOCUMENT_STORAGE=' + value)

    def storage(self, *args, **kwargs):
        return self.command(STORAGE, '--profile', 'archive', *args, **kwargs)

    def prepare(self, *args):
        manifest = self.storage('prepare',
                                '--file', self.task, '--file', self.report, *args)
        self.manifest.write_text(json.dumps(manifest), encoding='utf-8')

    def test_directory_snapshot_retries_and_verifies_exact_bytes(self):
        self.configure(self.target.as_uri())
        self.prepare()
        for _ in range(2):
            receipt = self.storage('stage', '--manifest', self.manifest)
            self.assertCountEqual(receipt['staged_files'],
                                  [f'source/{path}' for path in (self.task, self.report)])
        result = self.storage('verify', '--manifest', self.manifest)
        self.assertEqual(result['files'], 2)
        self.assertEqual((self.archive / self.task).read_bytes(), self.task_data)
        self.write(self.archive, self.task, b'Destination changed')
        self.storage('verify', '--manifest', self.manifest, expected=2)

    def test_existing_dated_archive_keeps_its_original_path(self):
        self.configure(self.target.as_uri())
        dated = self.archive / self.task_name
        self.write(dated, self.task, self.task_data)
        self.prepare('--task-name', self.task_name)
        self.storage('stage', '--manifest', self.manifest)
        self.assertEqual(self.storage('verify', '--manifest', self.manifest)['files'], 2)
        self.assertEqual((dated / self.report).read_bytes(), b'Report body\n')
        self.assertFalse((self.archive / self.report).exists())

    def test_stale_input_blocks_all_writes_and_existing_documents_require_review(self):
        self.configure(self.target.as_uri())
        self.prepare()
        self.write(self.source, self.task, b'Changed')
        self.storage('stage', '--manifest', self.manifest, expected=2)
        self.assertEqual(list(self.target.iterdir()), [])
        self.write(self.archive, self.task, b'Unrelated')
        self.storage('prepare', '--file', self.task, expected=2)
        self.prepare('--replace-owned')
        self.write(self.archive, self.task, b'Concurrent change')
        self.storage('stage', '--manifest', self.manifest, expected=2)
        self.assertEqual((self.archive / self.task).read_bytes(), b'Concurrent change')
        self.assertFalse((self.archive / self.report).exists())

    def test_github_checkout_origin_and_index_are_verified(self):
        self.git_init(self.target, 'delivery-docs')
        self.configure('https://github.com/archive-test/delivery-docs')
        self.prepare()
        # Exercise the visibility check without using a developer's GitHub account.
        gh = self.workspace / 'gh'
        gh.write_text(
            '#!/bin/sh\n'
            '[ "$*" = "api repos/archive-test/delivery-docs" ] || exit 1\n'
            'printf \'{"visibility":"%s"}\\n\' "$TEST_VISIBILITY"\n',
            encoding='utf-8')
        gh.chmod(0o700)
        with patch.dict(os.environ, PATH=str(self.workspace) + os.pathsep + os.environ['PATH']):
            for visibility, reason in (('public', 'storage repository is public'),
                                       ('unknown', 'cannot determine whether')):
                with self.subTest(visibility=visibility):
                    os.environ['TEST_VISIBILITY'] = visibility
                    error = self.storage('stage', '--manifest', self.manifest, expected=2)
                    self.assertIn(reason, error['error'])
                    self.assertFalse(self.archive.exists())
            os.environ['TEST_VISIBILITY'] = 'private'
            self.storage('stage', '--manifest', self.manifest)
        self.assertTrue((self.archive / self.report).is_file())
        result = subprocess.check_output(['git', '-C', self.target, 'ls-files'])
        self.assertEqual(result, b'')
        self.configure('https://github.com/archive-test/source')
        self.storage('--checkout', self.target, 'resolve', expected=2)

    def test_manifest_is_bound_to_the_profile_destination(self):
        self.configure(self.target.as_uri())
        self.prepare()
        other = self.workspace / 'other'
        other.mkdir()
        self.configure(other.as_uri())
        self.storage('stage', '--manifest', self.manifest, expected=2)
        self.assertEqual(list(other.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
