# mini_api_server.py — Zero-dependency HTTP server & JSON API
from http.server import BaseHTTPRequestHandler, HTTPServer  # Built-in HTTP server & request handler
import json                                                 # Convert Python dicts <-> JSON strings
from pathlib import Path                                    # Cross-platform file reading/writing
from urllib.parse import parse_qs, urlparse                 # Split URL paths & query parameters

# --- Config & in-memory seed data ---
HOST = "127.0.0.1"
PORT = 8765
DATA_FILE = Path(__file__).with_name("items_snapshot.json")

ITEMS = [
    {"id": 1, "name": "http.server", "tag": "web"},
    {"id": 2, "name": "json", "tag": "data"},
    {"id": 3, "name": "pathlib", "tag": "files"},
]


class MiniAPIHandler(BaseHTTPRequestHandler):
    """Handles GET and POST routes using only Python's stdlib."""

    def _send_json(self, status_code, payload):
        """Serialize a dict as UTF-8 JSON with proper headers."""
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status_code, html):
        """Send a UTF-8 HTML page for the live browser dashboard."""
        body = html.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """Route GET requests for HTML dashboard and JSON endpoints."""
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/":
            rows = "".join(
                f"<li><b>{i['id']}.</b> {i['name']} <span>[{i['tag']}]</span></li>"
                for i in ITEMS
            )
            html = (
                "<!doctype html><html><body style='font-family:sans-serif;"
                "background:#0d1117;color:#e6edf3;padding:2rem'>"
                "<h1>Pythonarium Mini API</h1>"
                f"<p>Running on {HOST}:{PORT} — {len(ITEMS)} items loaded.</p>"
                f"<ul>{rows}</ul>"
                "<p>JSON: /api/health | /api/items | /api/items?tag=web</p>"
                "</body></html>"
            )
            return self._send_html(200, html)

        if path == "/api/health":
            return self._send_json(200, {"status": "ok", "items": len(ITEMS)})

        if path == "/api/items":
            tag = query.get("tag", [None])[0]
            results = [i for i in ITEMS if tag is None or i["tag"] == tag]
            return self._send_json(200, {"count": len(results), "items": results})

        return self._send_json(404, {"error": "Route not found", "path": path})

    def do_POST(self):
        """Accept JSON at /api/items, validate it, and return 201 or 400."""
        if urlparse(self.path).path != "/api/items":
            return self._send_json(404, {"error": "Route not found"})

        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError:
            return self._send_json(400, {"error": "Invalid Content-Length"})

        raw_body = self.rfile.read(length)
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._send_json(400, {"error": "Invalid JSON body"})

        name = data.get("name") if isinstance(data, dict) else None
        if not isinstance(name, str) or not name.strip():
            return self._send_json(400, {"error": "Field 'name' is required"})

        tag = str(data.get("tag", "general")).strip() or "general"
        new_item = {"id": len(ITEMS) + 1, "name": name.strip(), "tag": tag}
        ITEMS.append(new_item)
        DATA_FILE.write_text(json.dumps(ITEMS, indent=2), encoding="utf-8")
        return self._send_json(201, {"created": new_item, "total": len(ITEMS)})


def run_server():
    """Start the local HTTP server and shut down cleanly on Ctrl+C."""
    server = HTTPServer((HOST, PORT), MiniAPIHandler)
    print(f"Pythonarium API listening on http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server cleanly...")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
