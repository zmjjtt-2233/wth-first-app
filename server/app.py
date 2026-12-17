"""Personal Home App - local HTTP server."""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import threading
import time
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "public"
DATA_FILE = ROOT / "data" / "app-data.json"

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from api import Api  # noqa: E402
from store import Store  # noqa: E402


class AppHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".ico": "image/x-icon",
    }

    def __init__(self, *args, directory: str | None = None, **kwargs):
        super().__init__(*args, directory=directory or str(PUBLIC_DIR), **kwargs)

    def log_message(self, fmt, *args):  # keep console output tidy
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    # ---- API dispatch ------------------------------------------------------
    def _handle_api(self, method: str):
        api: Api | None = getattr(self.server, "api", None)
        if api is None:
            self._send_json(503, {"ok": False, "error": {"code": "NOT_READY", "message": "服务尚未初始化"}})
            return
        parsed = urlparse(self.path)
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._send_json(400, {"ok": False, "error": {"code": "BAD_REQUEST", "message": "Content-Length 无效"}})
            return
        if length < 0 or length > 50 * 1024 * 1024:
            self._send_json(413, {"ok": False, "error": {"code": "PAYLOAD_TOO_LARGE", "message": "请求体过大"}})
            return
        raw = self.rfile.read(length) if length else b""
        resp = api.handle(method, parsed.path, parse_qs(parsed.query), self.headers, raw)
        self.send_response(resp.status)
        for key, value in (resp.headers or {}).items():
            self.send_header(key, value)
        if not any(k.lower() == "content-length" for k in (resp.headers or {})):
            self.send_header("Content-Length", str(len(resp.body)))
        self.end_headers()
        if resp.file_path:
            start, length = resp.range if resp.range else (0, None)
            with open(resp.file_path, "rb") as handle:
                if start:
                    handle.seek(start)
                remaining = length
                while remaining is None or remaining > 0:
                    chunk_size = 64 * 1024 if remaining is None else min(64 * 1024, remaining)
                    chunk = handle.read(chunk_size)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    if remaining is not None:
                        remaining -= len(chunk)
        else:
            self.wfile.write(resp.body)

    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api("GET")
            return
        if parsed.path in ("/", ""):
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):  # noqa: N802
        self._handle_api("POST")

    def do_PUT(self):  # noqa: N802
        self._handle_api("PUT")

    def do_DELETE(self):  # noqa: N802
        self._handle_api("DELETE")

    def end_headers(self):
        # Static assets should refresh during development and after updates.
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()


def create_server(
    port: int = 8765,
    host: str = "127.0.0.1",
    store: Store | None = None,
    api: Api | None = None,
) -> ThreadingHTTPServer:
    """Create a local server bound to 127.0.0.1. port=0 picks a free port."""
    if store is None:
        store = Store(DATA_FILE)
    if api is None:
        api = Api(store)
    server = ThreadingHTTPServer((host, port), AppHandler)
    server.store = store
    server.api = api
    return server


def _open_browser(url: str, delay: float = 0.4):
    def run():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=run, daemon=True).start()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="个人首页 App 本地服务")
    parser.add_argument("--port", type=int, default=8765, help="监听端口（被占用时自动尝试下一个端口）")
    parser.add_argument("--open", action="store_true", help="启动后自动打开默认浏览器")
    parser.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args(argv)

    # Pick the requested port, or the next free one if it is occupied.
    port = args.port
    server = None
    last_error = None
    for candidate in range(port, port + 11):
        try:
            server = create_server(candidate)
            port = candidate
            break
        except OSError as exc:
            last_error = exc
    if server is None:
        print(f"无法启动服务：端口 {args.port} 起 10 个端口均被占用。（{last_error}）")
        return 1

    url = f"http://127.0.0.1:{port}/"
    print(f"个人首页 App 已启动：{url}")
    print("按 Ctrl+C 停止服务。")
    if args.open and not args.no_open:
        _open_browser(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在停止服务...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
