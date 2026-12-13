#!/usr/bin/env python3
"""Rank candidate diagram notations from recorded rubric scores (stdlib only).

Reads the evaluation described in references/notation-evaluation.md and prints the ranking.
It adds up what was recorded; it does not judge a diagram. Every score needs a note saying
what was observed, and a candidate that cannot express the subject is listed, not ranked.
"""
import argparse
import json
from pathlib import Path
import sys

# Criterion -> default weight. Scores run from 0 (fails) to 3 (fully meets).
CRITERIA = {
    'answers_question': 3,
    'audience': 3,
    'standalone': 2,
    'economy': 2,
    'flow_order': 2,
    'delivery': 2,
    'upkeep': 1,
}
MAX_SCORE = 3
C4_PREFIX = 'c4-'
# A lead smaller than this is not a finding, so candidates this close to the top contend.
MARGIN = 3


def text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name} must be a non-empty string')
    return value.strip()


def weights_of(data):
    weights = dict(CRITERIA)
    overrides = data.get('weights', {})
    if not isinstance(overrides, dict):
        raise ValueError('weights must be an object')
    if overrides:
        text(data.get('weights_reason'), 'weights_reason')
    for criterion, weight in overrides.items():
        if criterion not in CRITERIA:
            raise ValueError(f'unknown criterion in weights: {criterion}')
        if isinstance(weight, bool) or not isinstance(weight, int) or not 0 <= weight <= 5:
            raise ValueError(f'weight for {criterion} must be an integer from 0 to 5')
        weights[criterion] = weight
    if not any(weights.values()):
        raise ValueError('at least one criterion needs a weight above 0')
    return weights


def evaluate(data):
    """Validate one evaluation and return its ranking."""
    if not isinstance(data, dict):
        raise ValueError('evaluation must be a JSON object')
    question = text(data.get('question'), 'question')
    audience = text(data.get('audience'), 'audience')
    weights = weights_of(data)
    candidates = data.get('candidates')
    if not isinstance(candidates, list) or len(candidates) < 2:
        raise ValueError('candidates must list at least two notations')
    ranked, ineligible, seen = [], [], set()
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise ValueError('each candidate must be an object')
        notation = text(candidate.get('notation'), 'notation')
        if notation in seen:
            raise ValueError(f'duplicate notation: {notation}')
        seen.add(notation)
        if 'ineligible' in candidate:
            ineligible.append({'notation': notation,
                               'reason': text(candidate['ineligible'], f'{notation}: ineligible')})
            continue
        scores, notes = candidate.get('scores'), candidate.get('notes')
        if not isinstance(scores, dict) or not isinstance(notes, dict):
            raise ValueError(f'{notation}: scores and notes must be objects')
        if set(scores) != set(CRITERIA):
            raise ValueError(f'{notation}: scores must cover exactly ' + ', '.join(CRITERIA))
        for criterion, score in scores.items():
            if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= MAX_SCORE:
                raise ValueError(f'{notation}: {criterion} must be an integer from 0 to {MAX_SCORE}')
            text(notes.get(criterion), f'{notation}: note for {criterion}')
        ranked.append({'notation': notation, 'scores': scores,
                       'total': sum(weights[c] * scores[c] for c in CRITERIA)})
    if not ranked:
        raise ValueError('no eligible candidate to rank')
    ranked.sort(key=lambda entry: (-entry['total'], entry['notation']))
    for entry in ranked:
        entry['rank'] = 1 + sum(other['total'] > entry['total'] for other in ranked)
    leaders = [entry['notation'] for entry in ranked if entry['rank'] == 1]
    contenders = [entry['notation'] for entry in ranked
                  if ranked[0]['total'] - entry['total'] < MARGIN]
    c4_contends = [name for name in contenders if name.startswith(C4_PREFIX)]
    if not any(name.startswith(C4_PREFIX) for name in seen):
        c4 = 'not evaluated'
    elif len(c4_contends) == len(contenders):
        c4 = 'yes'
    elif c4_contends:
        c4 = 'within margin'
    else:
        c4 = 'no'
    return {'question': question, 'audience': audience, 'weights': weights,
            'maximum': MAX_SCORE * sum(weights.values()), 'ranked': ranked,
            'ineligible': ineligible, 'leaders': leaders, 'contenders': contenders,
            'margin': MARGIN, 'c4_ranks_highest': c4}


def markdown(result):
    criteria = list(CRITERIA)
    lines = [f"Question: {result['question']}", f"Audience: {result['audience']}", '',
             '| Rank | Notation | Total | ' + ' | '.join(criteria) + ' |',
             '| ---: | --- | ---: | ' + ' | '.join('---:' for _ in criteria) + ' |']
    for entry in result['ranked']:
        lines.append(f"| {entry['rank']} | {entry['notation']} | {entry['total']} | "
                     + ' | '.join(str(entry['scores'][c]) for c in criteria) + ' |')
    lines += ['', 'Weights: ' + ', '.join(f"{c} {result['weights'][c]}" for c in criteria)
              + f"; maximum {result['maximum']}."]
    for entry in result['ineligible']:
        lines.append(f"Not ranked: {entry['notation']} ({entry['reason']})")
    lines.append('Highest: ' + ', '.join(result['leaders'])
                 + ('' if len(result['leaders']) == 1 else ' (tie)') + '.')
    if len(result['contenders']) > 1:
        lines.append(f"Within {result['margin']} points of the lead, so not distinguished: "
                     + ', '.join(result['contenders']) + '.')
    lines.append(f"C4 ranks highest: {result['c4_ranks_highest']}.")
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('evaluation', type=Path, help='JSON evaluation with scores and notes')
    parser.add_argument('--json', action='store_true', help='print the ranking as JSON')
    arguments = parser.parse_args(argv)
    try:
        result = evaluate(json.loads(arguments.evaluation.read_text(encoding='utf-8')))
    except (OSError, ValueError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(result, indent=2) + '\n' if arguments.json else markdown(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
