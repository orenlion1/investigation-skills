"""A carried Config Manager operates with only a receiving repo's own template."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProfilePortabilityTests(unittest.TestCase):
    def test_standalone_host_template_crud_compose_and_load(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            shutil.copytree(ROOT / 'skills/config-manager', root / 'skills/config-manager',
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            (root / 'custom').mkdir()
            (root / 'custom/input.md').write_text('# Work\n\n## Resources\n\n- Repository: `<repository>`\n\n## Requirements\n\nDo the work.\n')
            (root / 'config-manager.json').write_text(json.dumps({
                'schema': 'config-manager-host/v1', 'template': 'custom/input.md'}))
            (root / 'draft.md').write_bytes((root / 'custom/input.md').read_bytes())
            helper = root / 'skills/config-manager/scripts/profile_env.py'
            def run(*args, code=0):
                result = subprocess.run([sys.executable, str(helper), '--repository-root', str(root), *args],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                return json.loads(result.stdout) if code == 0 else result.stderr
            schema = run('schema')
            self.assertEqual([field['field'] for field in schema['fields']], ['REPOSITORY'])
            for args in [('ignore',), ('init',), ('set', '--profile', 'host', '--field', 'REPOSITORY=acme/service'),
                         ('set', '--profile', 'other', '--field', 'REPOSITORY=acme/service'),
                         ('compose', '--profile', 'host', '--profile', 'other', '--into', 'composed'),
                         ('load', '--profile', 'composed', '--task', 'draft.md')]:
                run(*args)
            self.assertIn('acme/service', (root / 'draft.md').read_text())
            self.assertEqual(sorted(p.name for p in (root / 'skills').iterdir()), ['config-manager'])
            self.assertEqual((root / '.env').stat().st_mode & 0o777, 0o600)
            before = (root / '.env').read_bytes()
            (root / 'config-manager.json').write_text('{"schema":"bad"}')
            run('set', '--profile', 'host', '--field', 'REPOSITORY=acme/other', code=2)
            self.assertEqual(before, (root / '.env').read_bytes())
            # The former host-owned file still resolves alone, and is ambiguous beside the new one.
            (root / 'profile-manager.json').write_text(json.dumps({
                'schema': 'profile-manager-host/v1', 'template': 'custom/input.md'}))
            self.assertIn('keep one', run('schema', code=2))
            (root / 'config-manager.json').unlink()
            self.assertEqual(run('schema')['template'], schema['template'])


if __name__ == '__main__':
    unittest.main()
