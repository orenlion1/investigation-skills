import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from live_eval_meter import Meter, forward_usage


class ProviderAccountingTests(unittest.TestCase):
    def test_reserve_limit_and_reconcile_provider_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / 'ledger'
            meter = Meter('claude-sonnet-5-5', .01, ledger, 'executor')
            payload = {'max_tokens': 10000}
            entries = meter.admit(payload, 1000)
            self.assertEqual(payload['max_tokens'], 600)
            with self.assertRaises(ValueError):
                meter.admit(payload, 1)
            meter.finish(entries, {'input_tokens': 1000, 'output_tokens': 400})
            self.assertEqual(json.loads(ledger.read_text())['cost_usd'], .006)
            with self.assertRaises(ValueError):
                meter.admit(payload, 2000)

    def test_stream_requires_final_provider_usage(self):
        start = {'type': 'message_start', 'message': {'usage': {'input_tokens': 3}}}
        delta = {'type': 'message_delta', 'usage': {'output_tokens': 5}}
        stream = b''.join(b'data: ' + json.dumps(event).encode() + b'\n\n'
                          for event in [start, delta, {'type': 'message_stop'}])
        for data in [stream, stream.split(b'data: ')[1]]:
            reply = io.BytesIO(data)
            reply.headers = {'Content-Type': 'text/event-stream'}
            if data == stream:
                self.assertEqual(forward_usage(reply, io.BytesIO()), {'input_tokens': 3, 'output_tokens': 5})
            else:
                with self.assertRaises(ValueError):
                    forward_usage(reply, io.BytesIO())
