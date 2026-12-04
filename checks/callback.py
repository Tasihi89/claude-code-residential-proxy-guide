#!/usr/bin/env python3
"""Simulate two local browser callbacks. No OAuth credentials or external requests."""

import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def main():
    pending = {"localhost", "127.0.0.1"}
    path = "/probe/" + secrets.token_urlsafe(18)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            host = self.headers.get("Host", "").lower()
            names = ("localhost", "127.0.0.1")
            name = next((n for n in names if host == f"{n}:{self.server.server_port}"), None)
            if not name or self.path != path:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"Local callback OK ({name})".encode())
            if name in pending:
                pending.remove(name)
                print(f"PASS  {name}", flush=True)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 1
        print("在同一专用浏览器分别打开这两行地址，3 分钟内均须返回 OK。", flush=True)
        for name in sorted(pending):
            print(f"http://{name}:{server.server_port}{path}", flush=True)
        deadline = time.monotonic() + 180
        while pending and time.monotonic() < deadline:
            server.handle_request()
    if pending:
        print("未收到回调：" + ", ".join(sorted(pending)), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
