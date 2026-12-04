"""Runner-owned Claude Messages gateway. The executor receives a loopback endpoint."""
from contextlib import contextmanager
import http.client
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
        upstream = http.client.HTTPSConnection(PROVIDER, timeout=120)
        try:
            body = self.rfile.read(size)
            if len(body) != size:
                self.send_error(400)
                return
            headers = {key: self.headers[key] for key in HEADERS if key in self.headers}
            headers.update({'Authorization': 'Bearer ' + self.server.bearer(),
                            'Content-Type': 'application/json', 'Accept-Encoding': 'identity'})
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
            while chunk := reply.read1(16384):
                self.wfile.write(chunk)
                self.wfile.flush()
        except (OSError, ValueError, KeyError, http.client.HTTPException):
            if not started:
                self.send_error(502)
        finally:
            upstream.close()


@contextmanager
def serve(assertion, env, address=LISTEN):
    """Bind for one CLI invocation and refresh credentials outside the evaluation UID."""
    token = None
    deadline = 0

    def bearer():
        nonlocal token, deadline
        if time.monotonic() >= deadline:
            token, lifetime = exchange(assertion(), env)
            deadline = time.monotonic() + lifetime - 30
        return token

    # Daemon handlers bound cleanup when an evaluated process leaves a request incomplete.
    class Gateway(ThreadingMixIn, HTTPServer):
        daemon_threads = True
        allow_reuse_address = True
        lock = threading.Lock()

        def bearer(self):
            with self.lock:
                return bearer()

        def handle_error(self, *_args):
            # The standard implementation prints tracebacks with untrusted input.
            pass

    with Gateway(address, Handler) as gateway:
        thread = threading.Thread(target=gateway.serve_forever, daemon=True)
        thread.start()
        try:
            yield gateway.server_address
        finally:
            gateway.shutdown()
            thread.join()
