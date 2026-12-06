"""Runner-owned request admission and accounting for standard first-party inference."""
import json
import math
import os
from pathlib import Path

# Standard list prices per million tokens (input, output). Cache writes cost up to 2x.
RATES = {'claude-sonnet-5-5': (2, 10), 'claude-fable-5-2': (8, 40)}


def token_count(value):
    if type(value) is not int or value < 0:
        raise ValueError('Invalid provider token count')
    return value


class Meter:
    def __init__(self, model, budget, ledger, role):
        self.model = model
        self.input_rate, self.output_rate = RATES[model]
        self.budget = float(budget)
        if not math.isfinite(self.budget) or self.budget <= 0:
            raise ValueError('Invalid evaluation allocation')
        self.ledger = Path(ledger)
        self.role = role

    def admit(self, payload, estimated_input):
        entries = [json.loads(line) for line in self.ledger.read_text().splitlines()] if self.ledger.exists() else []
        if len(entries) >= 2048 or any(entry['cost_usd'] is None for entry in entries):
            raise ValueError('Allocation unavailable')
        remaining = self.budget - sum(entry['cost_usd'] for entry in entries)
        # Reserve the most expensive cache-write class for every estimated input token.
        available = int((remaining * 1_000_000 - 2 * self.input_rate * token_count(estimated_input))
                        / self.output_rate)
        limit = min(token_count(payload['max_tokens']), available, 128000)
        if limit <= 0:
            raise ValueError('Allocation exhausted')
        payload['max_tokens'] = limit
        entry = {'role': self.role, 'models': [self.model], 'cost_usd': None}
        entries.append(entry)
        self.save(entries)
        return entries

    def save(self, entries):
        temporary = self.ledger.with_suffix('.pending')
        temporary.write_text(''.join(json.dumps(entry) + '\n' for entry in entries))
        os.replace(temporary, self.ledger)

    def finish(self, entries, usage):
        inp = token_count(usage['input_tokens'])
        out = token_count(usage['output_tokens'])
        cached = token_count(usage.get('cache_read_input_tokens', 0))
        created = token_count(usage.get('cache_creation_input_tokens', 0))
        cache = usage.get('cache_creation') or {}
        short = token_count(cache.get('ephemeral_5m_input_tokens', 0))
        if short > created:
            raise ValueError('Invalid cache usage')
        # Use the higher write rate for provider records without a TTL breakdown.
        total = (inp + short * 1.25 + (created - short) * 2) * self.input_rate
        entries[-1]['cost_usd'] = (total + cached * .2 + out * self.output_rate) / 1_000_000
        self.save(entries)


def forward_usage(reply, writer):
    """Forward one bounded provider response and read its final cumulative usage."""
    if 'text/event-stream' not in reply.headers.get('Content-Type', ''):
        data = reply.read(32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError('Oversize provider reply')
        writer.write(data)
        return json.loads(data)['usage']
    usage = {}
    complete = False
    for line in iter(lambda: reply.readline(4 * 1024 * 1024 + 1), b''):
        if len(line) > 4 * 1024 * 1024:
            raise ValueError('Oversize provider event')
        writer.write(line)
        writer.flush()
        if line.startswith(b'data:'):
            event = json.loads(line[5:])
            if event.get('type') == 'message_start':
                usage.update(event['message']['usage'])
            elif event.get('type') == 'message_delta':
                usage.update(event['usage'])
            elif event.get('type') == 'message_stop':
                complete = True
    if not complete:
        raise ValueError('Incomplete provider accounting')
    return usage
