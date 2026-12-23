"""Receiving repos get standalone skill runtime, not the source investigation workflow."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SELECTED = {'aws-architecture-diagrams', 'post-incident-review'}
ACCESS = {'aws-mcp', 'gcx-cli', 'rovo-dev-mcp', 'slack-mcp', 'nexus-registry-auth'}


class DistributionTests(unittest.TestCase):
    def test_refresh_requests_route_to_the_same_skill_sync_guide_as_the_readme(self):
        guide = re.compile(r'https://github\.com/orenlion1/skill-sync/blob/[0-9a-f]{40}/'
                           r'skills/skill-sync/references/on-demand\.md')
        readme = (ROOT / 'README.md').read_text()
        owner, = guide.findall(readme)
        for name in ('AGENTS.md', 'CLAUDE.md'):
            routes = (ROOT / name).read_text().splitlines()
            refresh, = [row for row in routes if owner in row]
            checkout, = [row for row in routes if row.startswith('| `get latest` ')]
            self.assertNotIn(owner, checkout)
            self.assertIn('Git', checkout)
            for command in ('check upstream', 'get latest upstream', 'sync skills from upstream',
                            'get latest upstream; push and merge'):
                self.assertIn(f'`{command}`', refresh)
                self.assertIn(f'`{command}`', readme)

    def test_workflow_skills_are_carried_from_their_own_canonical_source(self):
        lock = json.loads((ROOT / 'policy/skill-sync/workflow-skills.json').read_text())
        self.assertEqual(lock['upstream'], 'https://github.com/orenlion1/workflow-skills')
        workflow = {
            'doc-storage', 'hydrate-task', 'open-edit-close-execute', 'profile-manager', 'publish-it',
            'release-it', 'token-usage', 'workflow-artifact-naming',
        }
        self.assertEqual(set(lock['packages']), ACCESS | workflow)
        self.assertEqual(lock['local_adaptations'], [])
        for path in ('assets/timeline.css', 'references/timelines.md',
                     'scripts/package_confluence_html.py'):
            self.assertIn('skills/publish-it/' + path, lock['files'])
        catalog = json.loads((ROOT / 'skill-sync-catalog.json').read_text())
        self.assertFalse(set(lock['packages']) & set(catalog['packages']))

    def test_carried_profile_manager_resolves_host_templates_without_source_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(ROOT / 'skills/profile-manager', root / 'skills/profile-manager',
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            default = root / 'templates/TASK.md'
            default.parent.mkdir()
            default.write_text('## Resources\n- Repo: `<repository>`\n')
            alternate = root / 'templates/INPUT.md'
            alternate.write_text('## Resources\n- Slack channel: `<channel>`\n')
            config = root / 'profile-manager.json'
            cli = [sys.executable, str(root / 'skills/profile-manager/scripts/profile_env.py'),
                   '--repository-root', str(root)]

            def schema(*options, code=0):
                result = subprocess.run([*cli, *options, 'schema'], capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                return json.loads(result.stdout) if code == 0 else result.stderr

            self.assertEqual(schema()['template'], 'templates/TASK.md')
            self.assertFalse(config.exists())
            self.assertEqual(schema('--template', 'templates/INPUT.md')['template'],
                             'templates/INPUT.md')
            config.write_text(json.dumps({'schema': 'profile-manager-host/v1',
                                          'template': 'templates/INPUT.md'}))
            self.assertEqual(schema()['template'], 'templates/INPUT.md')
            self.assertEqual(schema('--template', 'templates/TASK.md')['template'],
                             'templates/TASK.md')
            config.write_text('{"schema":"unknown","template":"templates/INPUT.md"}')
            self.assertIn('invalid profile-manager configuration', schema(code=2))
            config.unlink()
            default.unlink()
            self.assertIn('TASK template does not exist', schema(code=2))
            self.assertFalse((root / '.env').exists())

    def test_exact_catalog_roots_and_independent_runtime_links(self):
        catalog = json.loads((ROOT / 'skill-sync-catalog.json').read_text())
        self.assertEqual(catalog['schema'], 'skill-sync-catalog/v1')
        self.assertEqual(set(catalog['roots']), SELECTED)
        self.assertEqual(set(catalog['packages']), SELECTED)
        for name, spec in catalog['packages'].items():
            self.assertEqual(spec['dependencies'], [], name)
        for name in SELECTED | ACCESS:
            directory = ROOT / 'skills' / name
            self.assertEqual((directory / 'LICENSE').read_bytes(), (ROOT / 'LICENSE').read_bytes())
            for markdown in directory.rglob('*.md'):
                for target in re.findall(r'\]\(([^)\s]+)\)', markdown.read_text()):
                    path = target.split('#')[0]
                    if not path or ':' in path:
                        continue
                    resolved = (markdown.parent / path).resolve()
                    self.assertTrue(resolved.is_relative_to(directory.resolve()),
                                    str(markdown.relative_to(ROOT)) + ' -> ' + target)
                    self.assertTrue(resolved.is_file(), target)

    def test_standalone_publication_and_provider_contracts_have_no_mandatory_siblings(self):
        publication = (ROOT / 'skills/publish-it/SKILL.md').read_text()
        contract = ' '.join(publication.split())
        self.assertIn('hosts without the field, skip this preparation', contract)
        self.assertIn('The default and saved settings grant no permission', contract)
        self.assertIn('TASK edit and separate archive transfer', contract)
        self.assertIn('Honor existing grants and separate Git merge gates', contract)
        self.assertIn('Stop before page writes on failure', contract)
        self.assertIn('obtain authorization before selecting another destination.', publication)
        self.assertIn('Never upload investigation files or derivatives as attachments', contract)
        self.assertIn('or use the page publisher to write to a repository', contract)
        self.assertIn('verified existing', publication)
        self.assertIn('[check_reference_links.py](scripts/check_reference_links.py)', publication)
        for old in ('Read effective settings and legacy-input validation through Profile Manager',
                    'Resolve themes through Profile Manager', 'Workflow Artifact Naming before writes'):
            self.assertNotIn(old, publication)
        html = (ROOT / 'skills/publish-it/references/confluence-html-only.md').read_text()
        self.assertIn('[verified Doc Storage snapshot](repository-publication.md)', html)
        self.assertNotIn('HTML artifacts directly to Report Authoring', html)
        aws = (ROOT / 'skills/aws-mcp/references/investigation-evidence.md').read_text()
        self.assertIn("Without one, use the caller's explicit resource configuration.", aws)

    def test_grafana_host_keeps_its_orchestration_and_matching_owners(self):
        # The portable launcher can omit these owners; this receiving host must retain them.
        host = ROOT / 'skills/investigation-delivery/references/host-integration.md'
        workflow = ROOT / 'skills/parallel-grafana-investigation/SKILL.md'
        for owner, target in (
                (ROOT / 'AGENTS.md', 'skills/parallel-grafana-investigation/SKILL.md'),
                (host, '../../parallel-grafana-investigation/SKILL.md'),
                (host, '../../rhyming-issue-search/references/assistant-search.md'),
                (workflow, '../gcx-cli/SKILL.md#resolve-the-context'),
                (ROOT / 'skills/rhyming-issue-search/references/endpoint-probes.md',
                 '../../gcx-cli/references/query-mechanics.md#irm-context-routing')):
            links = re.findall(r'\]\(([^)\s]+)\)', owner.read_text())
            self.assertIn(target, links, str(owner))
            self.assertTrue((owner.parent / target.split('#')[0]).is_file(), target)
        for name in ('Grafana context', 'Grafana IRM context', 'Grafana Assistant'):
            self.assertIn('- ' + name + ':', (ROOT / 'templates/TASK.md').read_text())

    def test_publisher_validator_runs_without_authoring_skill(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(ROOT / 'skills/publish-it', root / 'publish-it',
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            artifact = root / 'report.html'
            artifact.write_text('<html><body><a href="https://example.invalid/evidence">E1</a></body></html>')
            manifest = root / 'manifest.json'
            manifest.write_text(json.dumps({'schema':'reference-links/v1','reviewed':True,'references':[
                {'id':'E1','type':'evidence','identity':'synthetic','source':'https://example.invalid/evidence',
                 'provenance':'verified','url':'https://example.invalid/evidence','labels':['E1']}]}))
            result = subprocess.run([sys.executable, str(root / 'publish-it/scripts/validate_publication_source.py'),
                                     '--manifest', str(manifest), '--artifact', str(artifact),
                                     '--asset-root', str(root), '--output', str(root / 'receipt.json')],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(json.loads((root / 'receipt.json').read_text())['page_publication_allowed'])

    def test_source_host_still_loads_investigation_composition(self):
        root = (ROOT / 'AGENTS.md').read_text()
        delivery = (ROOT / 'skills/investigation-delivery/SKILL.md').read_text()
        host = (ROOT / 'skills/investigation-delivery/references/host-integration.md').read_text()
        self.assertIn('templated investigation continuation', root)
        self.assertIn('references/host-integration.md', delivery)
        for gate in ('Before execution, at least one actual', 'Before opening a templated-task editor',
                     'saved-and-closed', 'Parallel Grafana Investigation', 'Profile Manager',
                     'Report Authoring', 'Token Usage'):
            self.assertIn(gate, host)
        editor = (ROOT / 'skills/open-edit-close-execute/SKILL.md').read_text()
        self.assertNotIn('## Templated Task Continuation', editor)
        self.assertIn('caller', editor)


if __name__ == '__main__':
    unittest.main()
