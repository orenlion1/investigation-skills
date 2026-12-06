"""Runner-owned Claude Messages gateway. The executor receives a loopback endpoint."""
from contextlib import contextmanager
import http.client
import live_eval_meter
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from socketserver import ThreadingMixIn
import threading
import time
from urllib.parse import urlunsplit

PROVIDER = 'api.anthropic.com'
LISTEN = ('127.0.0.1', 3128)
ENDPOINT = urlunsplit(('http', '%s:%d' % LISTEN, '', '', ''))
PATHS = frozenset(('/v1/messages', '/v1/messages/count_tokens'))
HEADERS = ('anthropic-version', 'anthropic-beta', 'user-agent')
# Protocol options emitted by the pinned Claude Code runner. Provider-hosted tools and
# external connectors are deliberately excluded.
BETAS = frozenset((
    'claude-code-20250219', 'interleaved-thinking-2025-05-14',
    'context-management-2025-06-27', 'per-turn-control-2026-07-01',
    'mid-conversation-tool-changes-2026-07-01', 'thinking-token-count-2026-05-13',
    'advanced-tool-use-2025-11-20', 'effort-2025-11-24',
))
MESSAGE_FIELDS = frozenset((
    'model', 'messages', 'system', 'tools', 'tool_choice', 'context_management',
    'max_tokens', 'metadata', 'output_config', 'stream', 'thinking',
))
TOOL_FIELDS = frozenset(('type', 'name', 'description', 'input_schema', 'cache_control', 'defer_loading'))
CONTENT_TYPES = frozenset((
    'text', 'thinking', 'redacted_thinking', 'tool_use', 'tool_result', 'tool_reference', 'image', 'document',
))
MAX_BODY = 32 * 1024 * 1024
FEDERATION_FIELDS = ('federation_rule_id', 'organization_id', 'service_account_id', 'workspace_id')


def exchange(assertion, env):
    """Exchange a runner-owned GitHub assertion for a workspace-bound bearer token."""
    data = {field: env['ANTHROPIC_' + field.upper()] for field in FEDERATION_FIELDS}
    data.update(assertion=assertion, grant_type='urn:ietf:params:oauth:grant-type:jwt-bearer')
    connection = http.client.HTTPSConnection(PROVIDER, timeout=30)
    try:
        connection.request('POST', '/v1/oauth/token', json.dumps(data), {'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError('Federated token exchange was refused')
        payload = json.loads(response.read(65536))
        token, lifetime = payload['access_token'], payload['expires_in']
        if (not isinstance(token, str) or not token.startswith('sk-ant-oat')
                or not token.isascii() or not token.isprintable() or any(c.isspace() for c in token)
                or type(lifetime) is not int or lifetime < 30):
            raise ValueError('Invalid federated token response')
        return token, lifetime
    finally:
        connection.close()


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate inference field')
    return result


def reject_constant(_value):
    raise ValueError('Invalid JSON number')


def validate_content(content, allowed_types=CONTENT_TYPES):
    pending = [(content, allowed_types)]
    while pending:
        value, permitted = pending.pop()
        if isinstance(value, str):
            continue
        if not isinstance(value, list):
            raise ValueError('Invalid inference content')
        for block in value:
            if not isinstance(block, dict) or block.get('type') not in permitted:
                raise ValueError('Unsupported inference content')
            kind = block['type']
            if kind in ('image', 'document'):
                source = block.get('source')
                supported = ('base64',) if kind == 'image' else ('base64', 'text', 'content')
                if not isinstance(source, dict) or source.get('type') not in supported:
                    raise ValueError('Unsupported media source')
                if source['type'] == 'content':
                    pending.append((source.get('content'), frozenset(('text', 'image'))))
            elif kind == 'tool_result' and 'content' in block:
                pending.append((block['content'], CONTENT_TYPES))


def validate_request(body, beta_headers):
    if any(beta.strip() not in BETAS for header in beta_headers for beta in header.split(',')):
        raise ValueError('Unsupported inference beta')
    payload = json.loads(body.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    if not isinstance(payload, dict) or payload.keys() - MESSAGE_FIELDS:
        raise ValueError('Unsupported inference fields')
    tools = payload.get('tools', [])
    if not isinstance(tools, list) or any(
        not isinstance(tool, dict) or tool.keys() - TOOL_FIELDS
        or tool.get('type', 'custom') != 'custom' or not isinstance(tool.get('input_schema'), dict)
        for tool in tools
    ):
        raise ValueError('Only client-defined tools are supported')
    messages = payload.get('messages')
    if not isinstance(messages, list) or not messages:
        raise ValueError('Inference messages are required')
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError('Invalid inference message')
        role = message.get('role')
        if role == 'system':
            if message.keys() - {'role', 'content', 'output_config'}:
                raise ValueError('Unsupported system message fields')
            validate_content(message.get('content'), frozenset(('text',)))
        else:
            if role not in ('user', 'assistant') or message.keys() - {'role', 'content'}:
                raise ValueError('Invalid inference message')
            validate_content(message.get('content'))
    if 'system' in payload:
        validate_content(payload['system'], frozenset(('text',)))

    return payload


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def log_message(self, *_args):
        # Do not copy any request fields or model data to runner logs.
        pass

    def do_POST(self):
        if self.path.split('?', 1)[0] not in PATHS or self.path.partition('?')[2] not in ('', 'beta=true'):
            self.send_error(404)
            return
        lengths = self.headers.get_all('Content-Length', [])
        if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdecimal()
                or len(lengths[0]) > 8 or self.headers.get('Transfer-Encoding') is not None):
            self.send_error(400)
            return
        size = int(lengths[0])
        if not 0 < size <= MAX_BODY:
            self.send_error(413)
            return
        started = False
        try:
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError('Incomplete inference request')
            betas = self.headers.get_all('anthropic-beta', [])
            if len(betas) > 1:
                raise ValueError('Duplicate inference beta header')
            payload = validate_request(body, betas)
            meter = self.server.meter
            if meter and payload.get('model') != meter.model:
                raise ValueError('Model differs from dispatch')

        except (OSError, ValueError, TypeError, RecursionError):
            self.send_error(400, 'Unsupported evaluation request')
            return
        if not self.server.request_lock.acquire(blocking=False):
            self.send_error(429)
            return
        upstream = http.client.HTTPSConnection(PROVIDER, timeout=120)
        try:
            self.server.requests += 1
            if self.server.requests > 256:
                self.send_error(429)
                return
            headers = {key: self.headers[key] for key in HEADERS if key in self.headers}
            headers.update({'Authorization': 'Bearer ' + self.server.bearer(),
                            'Content-Type': 'application/json', 'Accept-Encoding': 'identity'})
            entries = None
            if meter and self.path.split('?')[0] == '/v1/messages':
                counting = {key: value for key, value in payload.items()
                            if key not in ('max_tokens', 'stream', 'metadata')}
                count_path = self.path.replace('/v1/messages', '/v1/messages/count_tokens', 1)
                upstream.request('POST', count_path, json.dumps(counting), headers)
                counted = upstream.getresponse()
                if counted.status != 200:
                    self.send_error(502)
                    return
                estimate = json.loads(counted.read(65536))['input_tokens']
                entries = meter.admit(payload, estimate)
                body = json.dumps(payload).encode()
            upstream.request('POST', self.path, body, headers)
            reply = upstream.getresponse()
            if 300 <= reply.status < 400:
                self.send_error(502)
                return
            started = True
            self.send_response(reply.status)
            for name in ('Content-Type', 'Retry-After', 'Request-Id'):
                if name in reply.headers:
                    self.send_header(name, reply.headers[name])
            self.end_headers()
            if entries is not None and reply.status == 200:
                usage = live_eval_meter.forward_usage(reply, self.wfile)
                meter.finish(entries, usage)
                return
            while chunk := reply.read1(16384):
                self.wfile.write(chunk)
                self.wfile.flush()
        except (OSError, ValueError, KeyError, http.client.HTTPException):
            if not started:
                self.send_error(502)
        finally:
            upstream.close()
            self.server.request_lock.release()


@contextmanager
def serve(assertion, env, address=LISTEN, *, meter=None):
    """Bind for one CLI invocation and refresh credentials outside the evaluation UID."""
    token = None
    deadline = 0

    def bearer():
        nonlocal token, deadline
        if time.monotonic() >= deadline:
            token, lifetime = exchange(assertion(), env)
            deadline = time.monotonic() + lifetime - 30
        return token

    # Wait for handlers to finalize the ledger before the invocation returns.
    class Gateway(ThreadingMixIn, HTTPServer):
        daemon_threads = False
        allow_reuse_address = True
        lock = threading.Lock()

        def bearer(self):
            with self.lock:
                return bearer()

        def handle_error(self, *_args):
            # The standard implementation prints tracebacks with untrusted input.
            pass

    with Gateway(address, Handler) as gateway:
        gateway.meter = meter
        gateway.request_lock = threading.Lock()
        gateway.requests = 0
        thread = threading.Thread(target=gateway.serve_forever, daemon=True)
        thread.start()
        try:
            yield gateway.server_address
        finally:
            gateway.shutdown()
            thread.join()
