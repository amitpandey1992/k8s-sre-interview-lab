import os
import time
import random
from http.server import BaseHTTPRequestHandler, HTTPServer

APP_VERSION = os.getenv("APP_VERSION", "v1")
PORT = int(os.getenv("PORT", "8080"))
FAIL_STARTUP = os.getenv("FAIL_STARTUP", "false").lower() == "true"

if FAIL_STARTUP:
    raise RuntimeError("FATAL: REQUIRED_CONFIG missing or FAIL_STARTUP=true")

REQUEST_COUNT = 0
ERROR_5XX_COUNT = 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global REQUEST_COUNT, ERROR_5XX_COUNT
        REQUEST_COUNT += 1

        if self.path == "/healthz":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"ok\n")
            return

        if self.path == "/metrics":
            body = (
                "# HELP http_requests_total Total HTTP requests\n"
                "# TYPE http_requests_total counter\n"
                f'http_requests_total{{service="bond-pricing",status="200"}} {REQUEST_COUNT - ERROR_5XX_COUNT}\n'
                f'http_requests_total{{service="bond-pricing",status="500"}} {ERROR_5XX_COUNT}\n'
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/simulate-500":
            ERROR_5XX_COUNT += 1
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b'{"error":"simulated downstream pricing timeout"}\n')
            return

        time.sleep(random.uniform(0.002, 0.015))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(
            f'{{"service":"bond-pricing","version":"{APP_VERSION}","status":"healthy"}}\n'.encode()
        )


if __name__ == "__main__":
    print(f"Starting bond-pricing {APP_VERSION} on port {PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
