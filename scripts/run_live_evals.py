"""Run the pinned behavioral harness through this host's isolated, metered CI shim."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / 'skills/skill-ownership/scripts/run-skill-quality-gate.sh'
SHIM = ROOT / 'scripts/live-evals-runner'


def validate_environment(env):
    required = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
                'GITHUB_REF': 'refs/heads/main', 'LIVE_EVAL_ISOLATION_USER': 'live-eval',
                'LIVE_EVAL_OIDC_AUDIENCE': 'https://api.anthropic.com'}
    if (any(env.get(key) != value for key, value in required.items())
            or not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', env.get('SKILL', ''))):
        raise ValueError('Expected a protected live-eval job for one selected skill')


def prepare(work, cases, log):
    # Reuse the carried pin and have the quality gate independently check this checkout.
    gate = GATE.read_text()
    revision, = re.findall(r'^readonly harness_revision=([0-9a-f]{40})$', gate, re.M)
    repository, = re.findall(r'^readonly harness_repository=(https://github.com/[\w.-]+/[\w.-]+)$', gate, re.M)
    harness = work / 'upstream'
    for command in (
        ['git', 'init', '-q', harness],
        ['git', '-C', harness, 'fetch', '-q', '--depth=1', repository, revision],
        ['git', '-C', harness, 'checkout', '-q', '--detach', 'FETCH_HEAD'],
        [ROOT / 'scripts/run-skill-quality-gate.sh', '--harness-dir', harness, '--cases-dir', cases],
    ):
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    # Stage only the verified harness script. Cases and fixtures belong to this repository.
    (work / 'scripts').mkdir()
    shutil.copyfile(harness / 'scripts/run-evals.js', work / 'scripts/run-evals.js')


def report(results, skill, cases):
    """Emit counts and failed positions only. Keep model text and grading files private."""
    passed = True
    for case in cases:
        number = case['id']
        total = len(case['expectations'])
        path = results / f'{skill}.eval-{number}.grading.json'
        if not path.is_file():
            print(f'case {number}: ungraded')
            passed = False
            continue
        grades = json.loads(path.read_text())['expectations']
        if len(grades) != total or not total:
            raise ValueError('Unexpected grade count')
        failures = [i for i, item in enumerate(grades, 1) if item['passed'] is not True]
        print(f'case {number}: {total - len(failures)}/{total} expectations passed'
              + (f' (failed positions {failures})' if failures else ''))
        if failures:
            passed = False
    return bool(cases) and passed


def execute(work, cases, env, log):
    validate_environment(env)
    skill = env['SKILL']
    selected = cases / f'{skill}.json'
    planned = json.loads(selected.read_text())['evals']
    (work / 'evals/cases').mkdir(parents=True)
    shutil.copyfile(selected, work / 'evals/cases' / selected.name)
    shutil.copytree(ROOT / 'skill_evals/fixtures', work / 'evals/fixtures')
    (work / 'skills' / skill).mkdir(parents=True)
    shutil.copyfile(ROOT / 'skills' / skill / 'SKILL.md', work / 'skills' / skill / 'SKILL.md')
    # Keep the shim next to its gateway, sandbox and metering modules. Never fall back to
    # a system claude executable. The shim stages tracked package references for the executor.
    path = str(SHIM) + os.pathsep + env['PATH']
    if shutil.which('claude', path=path) != str(SHIM / 'claude'):
        raise ValueError('Metered live-eval shim unavailable')
    result = subprocess.run(['node', str(work / 'scripts/run-evals.js'), '--behavioral', skill],
                            env={**env, 'PATH': path}, stdout=log, stderr=subprocess.STDOUT)
    return report(work / 'evals/results', skill, planned) and result.returncode == 0


def main():
    validate_environment(os.environ)
    cases = Path(os.environ['RUNNER_TEMP']) / 'live-eval-cases'
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as log:
        work = Path(tmp)
        prepare(work, cases, log)
        print('Pinned harness and selected-case preflight passed.', flush=True)
        return 0 if execute(work, cases, os.environ, log) else 1


if __name__ == '__main__':
    raise SystemExit(main())
