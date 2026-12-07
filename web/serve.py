"""
Local HTTP server for the ORT Series Blueprint AI Reference Web Workspace (Section 14).
Serves the project root so the web UI can load live JSONs, original page scans,
OCR bounding-box overlays, and generated pilot previews without CORS issues.
"""

import http.server
import socketserver
import webbrowser
from pathlib import Path

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
PORT = 8765


class RootHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PROJECT_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    with socketserver.TCPServer(("127.0.0.1", PORT), RootHandler) as httpd:
        url = f"http://127.0.0.1:{PORT}/web/index.html"
        print(f"ORT Series Blueprint Reference Workspace running at {url}")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
