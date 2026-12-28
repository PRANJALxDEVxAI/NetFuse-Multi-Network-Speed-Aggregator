"""
Local HTTP server for testing NetFuse without the internet.

    python tools/test_server/range_server.py --size-mb 64 --rate-kbps 2000

/file.bin    supports byte ranges
/redirect    redirects to /file.bin
/norange     ignores the Range header
"""

import argparse
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_server(data: bytes, port: int = 0, rate_kbps: int = 0):
    """rate_kbps limits each connection (KiB per second). 0 means no limit."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "/file.bin")
                self.end_headers()
                return

            start, end, status = 0, len(data) - 1, 200
            header = self.headers.get("Range", "")
            if header.startswith("bytes=") and self.path != "/norange":
                first, last = header[6:].split("-")
                start = int(first)
                end = int(last) if last else end
                status = 206

            self.send_response(status)
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            self.server.requests.append((self.client_address[0], start, end))

            try:
                for offset in range(start, end + 1, 32 * 1024):
                    piece = data[offset:min(offset + 32 * 1024, end + 1)]
                    self.wfile.write(piece)
                    if rate_kbps:
                        time.sleep(len(piece) / (rate_kbps * 1024))
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.requests = []
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--size-mb", type=int, default=64)
    parser.add_argument("--rate-kbps", type=int, default=0)
    args = parser.parse_args()
    server = make_server(os.urandom(args.size_mb * 1024 * 1024), args.port, args.rate_kbps)
    print(f"Serving on http://127.0.0.1:{args.port}/file.bin")
    server.serve_forever()


if __name__ == "__main__":
    main()
