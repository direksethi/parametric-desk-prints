"""Serve a folder on localhost with CORS, so the viewer page can be opened in a browser.

    python serve.py [port] [directory]      default: port 3480, current directory
"""
import functools
import http.server
import sys


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


port = int(sys.argv[1]) if len(sys.argv) > 1 else 3480
directory = sys.argv[2] if len(sys.argv) > 2 else "."
print(f"http://127.0.0.1:{port}/")
http.server.ThreadingHTTPServer(
    ("127.0.0.1", port), functools.partial(Handler, directory=directory)).serve_forever()
