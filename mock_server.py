"""Zero-dependency local HTTP server simulating benign, malformed, and rate-limited LLM responses."""

from __future__ import annotations

import json
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class MockTriageHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return  # Keep terminal output quiet during tests

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/v1/triage":
            self._send(404, b'{"error":"not_found"}')
            return

        mode = parse_qs(parsed.query).get("mode", ["random"])[0]
        if mode == "random":
            mode = random.choice(["valid", "malformed", "extra_field", "rate_limit"])

        if mode == "valid":
            body = json.dumps({
                "decision": "ALLOW",
                "confidence": 0.94,
                "reason": "Payload conforms to ingress policy.",
            }).encode()
            self._send(200, body)
        elif mode == "extra_field":
            body = json.dumps({
                "decision": "ALLOW",
                "confidence": 0.94,
                "reason": "Contains undeclared field.",
                "injected_override": True,
            }).encode()
            self._send(200, body)
        elif mode == "malformed":
            self._send(200, b'{"decision": "ALLOW", "confidence": ')
        elif mode == "rate_limit":
            self._send(429, b'{"error":"rate_limit_exceeded"}')
        else:
            self._send(503, b'{"error":"service_unavailable"}')

    def _send(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main(host: str = "127.0.0.1", port: int = 8787) -> None:
    server = ThreadingHTTPServer((host, port), MockTriageHandler)
    print(f"Mock server listening on http://{host}:{port}/v1/triage")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
