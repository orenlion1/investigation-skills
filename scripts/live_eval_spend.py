"""Meter and cap the model spend of the Live Behavioral Evals workflow.

The runner shim in scripts/live-evals-runner/claude wraps every model call the eval harness
makes, appends its list-price cost to a ledger, and refuses further calls once the job's
share of the monthly budget is spent. CI uses the result stream's numeric cost and local
runs use Claude's session accounting.
The `month` command sums the spend artifacts of this month's earlier runs; the `summary`
command turns a ledger into the spend artifact and a job summary.

This is a guard against accidental overspend, not against someone who can delete
artifacts or edit the workflow; pair it with a spend limit on the API key's workspace.
"""
import argparse
import datetime
import io
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import live_eval_meter
import live_eval_gateway
import live_eval_sandbox

SPEND_ARTIFACT_PREFIX = 'live-evals-spend-'
# Spend artifacts are small JSON files; refuse anything that could exhaust memory.
MAX_SPEND_ZIP_BYTES = 1 << 20
MAX_SPEND_RECORD_BYTES = 64 << 10
# GitHub's variables for minting OIDC tokens. The shim uses them; the model under test never
# receives them, so it cannot mint tokens of its own.
OIDC_REQUEST_VARIABLES = ('ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN')
REFUSED_EXIT = 75
TOKEN_ATTEMPTS = 5
TOKEN_RETRY_SECONDS = 2
GITHUB_ATTEMPTS = 5
GITHUB_RETRY_SECONDS = 2


def snapshot(projects):
    """Map each session file to its modification time."""
    if not projects.is_dir():
        return {}
    return {p: p.stat().st_mtime_ns for p in projects.glob('*/*.jsonl')}


def session_cost(path):
    """Return (cost, models) for one session file; cost is None when none was recorded."""
    cost, models = None, set()
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            value = record.get('totalCostUSD')
            if isinstance(value, (int, float)):
                cost = value if cost is None else max(cost, value)
            message = record.get('message')
            if record.get('type') == 'assistant' and isinstance(message, dict) and message.get('model'):
                models.add(message['model'])
    return cost, sorted(models)


def read_ledger(ledger):
    entries = []
    if ledger.is_file():
        for line in ledger.read_text(encoding='utf-8').splitlines():
            if line.strip():
                entries.append(json.loads(line))
    return entries


def totals(entries):
    known = [e['cost_usd'] for e in entries if isinstance(e.get('cost_usd'), (int, float))]
    return {'calls': len(entries), 'total_usd': round(sum(known), 6), 'max_call_usd': max(known, default=0.0),
            'unknown_cost_calls': len(entries) - len(known)}


def refusal(entries, budget):
    """Return a reason to refuse the next call, or None."""
    t = totals(entries)
    if t['unknown_cost_calls']:
        return 'a previous call recorded no cost, so spend cannot be tracked'
    if budget is not None and t['total_usd'] + t['max_call_usd'] > budget:
        return (f"this job has spent ${t['total_usd']:.2f} of its ${budget:.2f} share of the monthly "
                f"live-eval budget, and the next call could cost about ${t['max_call_usd']:.2f}")
    return None


def mint_identity_token(audience, env):
    """Request a fresh GitHub Actions OIDC token for the audience."""
    url = env['ACTIONS_ID_TOKEN_REQUEST_URL']
    separator = '&' if '?' in url else '?'
    request = urllib.request.Request(url + separator + urllib.parse.urlencode({'audience': audience}))
    request.add_header('Authorization', 'Bearer ' + env['ACTIONS_ID_TOKEN_REQUEST_TOKEN'])
    # GitHub's token service occasionally answers 5xx; one failure must not end the skill's run.
    for attempt in range(TOKEN_ATTEMPTS):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                value = json.loads(response.read()).get('value')
            break
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == TOKEN_ATTEMPTS - 1:
                raise
        except urllib.error.URLError:
            if attempt == TOKEN_ATTEMPTS - 1:
                raise
        time.sleep(TOKEN_RETRY_SECONDS * 2 ** attempt)
    if not value:
        raise RuntimeError('GitHub returned no OIDC token')
    return value


def child_environment(env, token_file=None):
    """The environment for the real claude: no token-minting variables, plus the token file."""
    child = {k: v for k, v in env.items() if k not in OIDC_REQUEST_VARIABLES}
    if token_file is not None:
        child['ANTHROPIC_IDENTITY_TOKEN_FILE'] = str(token_file)
    return child


def run_metered(argv, real, ledger, projects, budget, stdin=None, env=None):
    """Run the real claude, record what the call cost, and return its exit code.

    In CI the runner owns the OIDC assertions and the provider bearer tokens. The isolated
    Claude Code process can send only Messages requests through the loopback gateway.
    """
    env = dict(os.environ if env is None else env)
    reason = refusal(read_ledger(ledger), budget)
    if reason:
        print(f'live-eval budget reached: {reason}; no model call was made.', file=sys.stderr)
        return REFUSED_EXIT
    user = env.get('LIVE_EVAL_ISOLATION_USER')
    if env.get('GITHUB_ACTIONS') == 'true' and not user:
        print('live-eval isolation: LIVE_EVAL_ISOLATION_USER is not set in CI; no model call was made.',
              file=sys.stderr)
        return REFUSED_EXIT
    audience = env.get('LIVE_EVAL_OIDC_AUDIENCE')
    if env.get('GITHUB_ACTIONS') == 'true' and not audience:
        print('live-eval gateway requires GitHub OIDC in CI.', file=sys.stderr)
        return REFUSED_EXIT
    if audience:
        if not all(env.get(name) for name in OIDC_REQUEST_VARIABLES):
            print('live-eval OIDC: the job has no id-token: write permission; no model call was made.',
                  file=sys.stderr)
            return REFUSED_EXIT
    args = [*argv, *live_eval_sandbox.isolation_flags(argv)]
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    touched, models = [], set()
    if user:
        if not audience:
            print('live-eval gateway requires a configured OIDC audience.', file=sys.stderr)
            return REFUSED_EXIT
        role = 'executor' if '--output-format' in argv else 'grader'
        meter = live_eval_meter.Meter(env['ANTHROPIC_MODEL'], budget, ledger, role)
        with live_eval_gateway.serve(lambda: mint_identity_token(audience, env), env, meter=meter):
            code, _ = live_eval_sandbox.run_isolated(user, live_eval_gateway.ENDPOINT, real, args, env,
                                                       stdin=stdin)
        return code
    else:
        token = mint_identity_token(audience, env) if audience else None
        before = snapshot(projects)
        token_dir = None
        token_file = None
        if token is not None:
            token_dir = tempfile.mkdtemp(prefix='live-eval-oidc-')
            token_file = Path(token_dir) / 'identity-token'
            fd = os.open(token_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as handle:
                handle.write(token)
        try:
            code = subprocess.run([real, *args], stdin=stdin, check=False,
                                  env=child_environment(env, token_file)).returncode
        finally:
            if token_dir:
                shutil.rmtree(token_dir, ignore_errors=True)
        touched = [p for p, mtime in snapshot(projects).items() if before.get(p) != mtime]
        cost = None
        for path in touched:
            value, used = session_cost(path)
            models.update(used)
            if value is not None:
                cost = (cost or 0.0) + value
    role = 'executor' if '--output-format' in argv else 'grader'
    entry = {'started': started, 'role': role, 'exit_code': code, 'cost_usd': cost, 'models': sorted(models),
             'sessions': [p.name for p in touched]}
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, 'a', encoding='utf-8') as handle:
        handle.write(json.dumps(entry) + '\n')
    return code


def month_start(now):
    return now.astimezone(datetime.timezone.utc).strftime('%Y-%m-01')


def _reject_constant(name):
    raise ValueError(f'non-finite number {name} in spend record')


def validate_record(record, run_id=None):
    """Return the record when its spend fields are well formed, else raise ValueError.

    A record can only lower or raise month-to-date spend through these fields, so they must be
    finite, non-negative numbers and, when known, belong to the run that uploaded them.
    """
    if not isinstance(record, dict):
        raise ValueError('spend record is not a JSON object')
    total = record.get('total_usd', 0)
    if isinstance(total, bool) or not isinstance(total, (int, float)) or not math.isfinite(total) or total < 0:
        raise ValueError(f'spend record has an invalid total_usd: {total!r}')
    unknown = record.get('unknown_cost_calls', 0)
    if isinstance(unknown, bool) or not isinstance(unknown, int) or unknown < 0:
        raise ValueError(f'spend record has an invalid unknown_cost_calls: {unknown!r}')
    if run_id is not None and str(record.get('run_id')) != str(run_id):
        raise ValueError(f'spend record names run {record.get("run_id")!r}, not the run {run_id} that uploaded it')
    return record


def spend_records(blobs, run_ids=None):
    """Read and validate every JSON spend record from spend artifacts (zip bytes).

    When run_ids is given, it pairs each blob with the run that uploaded it.
    """
    records = []
    for index, blob in enumerate(blobs):
        if len(blob) > MAX_SPEND_ZIP_BYTES:
            raise ValueError('spend artifact is larger than a spend record can be')
        run_id = run_ids[index] if run_ids is not None else None
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            for info in archive.infolist():
                if not info.filename.endswith('.json'):
                    continue
                if info.file_size > MAX_SPEND_RECORD_BYTES:
                    raise ValueError(f'spend record {info.filename} is too large')
                record = json.loads(archive.read(info), parse_constant=_reject_constant)
                records.append(validate_record(record, run_id))
    return records


def sum_spend_zips(blobs):
    """Sum total_usd across spend artifacts (zip bytes)."""
    records = spend_records(blobs)
    return round(sum(float(r.get('total_usd') or 0) for r in records), 6), len(records)


def measured_costs(records, model=None):
    """Return each skill's highest single-job cost this month, for one model when given.

    The highest job is used because a job cut short by its share records less than a full run.
    """
    costs = {}
    for record in records:
        skill, cost = record.get('skill'), float(record.get('total_usd') or 0)
        if not skill or cost <= 0 or (model and record.get('model') != model):
            continue
        costs[skill] = max(costs.get(skill, 0.0), cost)
    return costs


def github(path, token, raw=False):
    request = urllib.request.Request('https://api.github.com/' + path.lstrip('/'))
    request.add_header('Accept', 'application/vnd.github+json')
    request.add_header('X-GitHub-Api-Version', '2022-11-28')
    # Not forwarded on the redirect to the pre-signed artifact download URL.
    request.add_unredirected_header('Authorization', 'Bearer ' + token)
    for attempt in range(GITHUB_ATTEMPTS):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            break
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == GITHUB_ATTEMPTS - 1:
                raise
        except urllib.error.URLError:
            if attempt == GITHUB_ATTEMPTS - 1:
                raise
        time.sleep(GITHUB_RETRY_SECONDS * 2 ** attempt)
    return body if raw else json.loads(body)


def trusted_run(run, repository, workflow):
    """Only manual runs of the workflow on main in this repository may report spend.

    Pull requests, including ones from forks that edit the workflow, are listed under the same
    workflow and can upload artifacts with any name and content.
    """
    head = run.get('head_repository') or {}
    return (run.get('event') == 'workflow_dispatch' and run.get('head_branch') == 'main'
            and head.get('full_name') == repository
            and run.get('path') == f'.github/workflows/{workflow}')


def month_spend(repository, workflow, current_run, token, now):
    created = urllib.parse.quote('>=' + month_start(now))
    blobs, run_ids, page = [], [], 1
    while True:
        runs = github(f'repos/{repository}/actions/workflows/{workflow}/runs?event=workflow_dispatch&branch=main'
                      f'&created={created}&per_page=100&page={page}', token)
        for run in runs['workflow_runs']:
            if not trusted_run(run, repository, workflow):
                continue
            artifacts = github(f"repos/{repository}/actions/runs/{run['id']}/artifacts?per_page=100", token)
            for artifact in artifacts['artifacts']:
                if artifact['name'].startswith(SPEND_ARTIFACT_PREFIX):
                    if artifact.get('expired'):
                        raise SystemExit(f"spend artifact {artifact['name']} expired; month-to-date spend is unknown")
                    blobs.append(github(f"repos/{repository}/actions/artifacts/{artifact['id']}/zip", token, raw=True))
                    run_ids.append(run['id'])
        if len(runs['workflow_runs']) < 100:
            break
        page += 1
    try:
        return spend_records(blobs, run_ids)
    except (ValueError, zipfile.BadZipFile) as error:
        raise SystemExit(f'Earlier evaluation spend is unreadable ({error}). Reconcile before dispatch.')


def allot(remaining, evals, measured=None):
    """Split the remaining budget across skills in proportion to their expected cost.

    A skill's expected cost is its measured cost this month. A skill with no measurement is
    estimated from its eval count at the median measured cost per eval, so with no
    measurements at all the split is by eval count.
    """
    counts = {skill: max(int(n), 0) for skill, n in evals.items()}
    measured = {s: c for s, c in (measured or {}).items() if s in counts and counts[s] > 0 and c > 0}
    per_eval = statistics.median(c / counts[s] for s, c in measured.items()) if measured else 1.0
    weights = {s: measured.get(s, n * per_eval) for s, n in counts.items()}
    total = sum(weights.values())
    if total <= 0:
        return {skill: 0.0 for skill in evals}
    return {skill: round(max(remaining, 0) * w / total, 4) for skill, w in weights.items()}


def output(**values):
    target = os.environ.get('GITHUB_OUTPUT')
    lines = ''.join(f'{k}={v}\n' for k, v in values.items())
    if target:
        with open(target, 'a', encoding='utf-8') as handle:
            handle.write(lines)
    print(lines, end='')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    m = sub.add_parser('month', help='check the monthly budget before a run')
    m.add_argument('--budget', type=float, required=True)
    m.add_argument('--evals', required=True,
                   help='JSON object mapping each skill in this run to its eval count')
    m.add_argument('--repository', required=True)
    m.add_argument('--workflow', required=True)
    m.add_argument('--run-id', required=True)
    m.add_argument('--model', help='weight shares by earlier jobs that used this model')
    s = sub.add_parser('summary', help='write the spend artifact and a job summary from a ledger')
    s.add_argument('--ledger', type=Path, required=True)
    s.add_argument('--output', type=Path, required=True)
    s.add_argument('--skill', required=True)
    s.add_argument('--model', required=True)
    s.add_argument('--run-id', required=True)
    args = parser.parse_args(argv)
    now = datetime.datetime.now(datetime.timezone.utc)
    if args.command == 'month':
        token = os.environ.get('GITHUB_TOKEN')
        if not token:
            raise SystemExit('GITHUB_TOKEN is required to read earlier spend')
        records = month_spend(args.repository, args.workflow, args.run_id, token, now)
        if any(record.get('unknown_cost_calls') for record in records):
            raise SystemExit('Earlier evaluation spend is incomplete. Reconcile before dispatch.')
        spent, files = round(sum(float(r.get('total_usd', 0)) for r in records), 6), len(records)
        remaining = round(args.budget - spent, 6)
        shares = allot(remaining, json.loads(args.evals), measured_costs(records, args.model))
        output(spent=f'{spent:.4f}', remaining=f'{remaining:.4f}', artifacts=files,
               shares=json.dumps(shares, separators=(',', ':')))
        if remaining <= 0:
            print(f'::error::Live evals are paused: ${spent:.2f} of the ${args.budget:.2f} budget for '
                  f'{now:%B %Y} is spent. They resume on the first of next month (UTC).')
            return 1
        return 0
    entries = read_ledger(args.ledger)
    t = totals(entries)
    record = {'run_id': args.run_id, 'skill': args.skill, 'model': args.model, 'month': f'{now:%Y-%m}', **t,
              'by_role': {role: round(sum(e['cost_usd'] or 0 for e in entries if e['role'] == role), 6)
                          for role in ('executor', 'grader')}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    summary = (f"### Live eval spend: {args.skill}\n\n| Calls | Executor | Grader | Total | Unknown-cost calls |\n"
               f"|---:|---:|---:|---:|---:|\n| {t['calls']} | ${record['by_role']['executor']:.4f} | "
               f"${record['by_role']['grader']:.4f} | ${t['total_usd']:.4f} | {t['unknown_cost_calls']} |\n\n"
               'Gateway costs use provider usage and standard list prices.\n')
    target = os.environ.get('GITHUB_STEP_SUMMARY')
    if target:
        with open(target, 'a', encoding='utf-8') as handle:
            handle.write(summary)
    print(summary)
    return 0


if __name__ == '__main__':
    sys.exit(main())
