"""P6 tests: Wallpaper Engine scanning, whitelist, Range, apply & open engine."""
import base64
import json
import sys
import threading
import unittest
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

import app  # noqa: E402
import wallpapers  # noqa: E402
from api import Api  # noqa: E402
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402


def write_project(root: Path, name: str, meta: dict, files: dict):
    project = root / name
    project.mkdir(parents=True, exist_ok=True)
    (project / "project.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    for rel, data in files.items():
        target = project / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            target.write_bytes(data)
        else:
            target.write_text(data, encoding="utf-8")
    return project


def build_library(root: Path):
    write_project(
        root,
        "1001",
        {"title": "Cyb", "type": "video", "file": "video.mp4", "preview": "preview.jpg"},
        {"video.mp4": bytes(range(256)) * 4, "preview.jpg": b"jpg"},
    )
    write_project(
        root,
        "1002",
        {"title": "星空", "type": "scene", "preview": "preview.jpg"},
        {"preview.jpg": b"scene-preview"},
    )
    write_project(
        root,
        "1003",
        {"title": "山水", "type": "web", "preview": "preview.png"},
        {
            "index.html": (
                '<html><head><link rel="stylesheet" href="/style.css"></head>'
                '<body><script src="/app.js"></script></body></html>'
            ),
            "style.css": "body { background: #101828; }",
            "app.js": "console.log('wallpaper');",
            "preview.png": b"web-preview",
        },
    )
    # duplicate title should be skipped
    write_project(
        root,
        "1004",
        {"title": "Cyb", "type": "video", "file": "video.mp4"},
        {"video.mp4": b"other"},
    )
    # unsupported type skipped
    write_project(root, "1005", {"title": "App", "type": "application"}, {"x.bin": b"x"})


class WallpaperHelperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = make_tempdir()
        self.root = Path(self.tmp) / "library"
        self.root.mkdir()
        build_library(self.root)
        self.outside = Path(self.tmp) / "outside"
        self.outside.mkdir()
        (self.outside / "secret.txt").write_text("secret", encoding="utf-8")

    def tearDown(self):
        cleanup_tempdir(self.tmp)

    def test_scan_finds_video_scene_web_and_dedupes(self):
        items = wallpapers.scan(roots=[self.root])
        self.assertEqual(len(items), 3)
        by_title = {item["title"]: item for item in items}
        self.assertEqual(by_title["Cyb"]["type"], "video")
        self.assertTrue(Path(by_title["Cyb"]["mediaPath"]).is_file())
        self.assertEqual(by_title["Cyb"]["projectName"], "1001")
        self.assertTrue(by_title["星空"]["previewPath"].endswith("preview.jpg"))
        self.assertEqual(by_title["星空"]["mediaPath"], "")
        self.assertEqual(by_title["山水"]["type"], "web")
        self.assertTrue(by_title["山水"]["mediaPath"].endswith("index.html"))
        self.assertTrue(by_title["山水"]["previewPath"].endswith("preview.png"))
        for item in items:
            self.assertTrue(Path(item["projectPath"]).is_dir())

    def test_scan_missing_library_raises(self):
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.scan(roots=[Path(self.tmp) / "nope"])
        self.assertEqual(ctx.exception.code, "NO_LIBRARY")

    def test_build_wallpaper_and_outside_project_rejected(self):
        item = {x["title"]: x for x in wallpapers.scan(roots=[self.root])}["星空"]
        built = wallpapers.build_wallpaper(
            {"projectPath": item["projectPath"], "type": "scene", "title": "星空"}, [self.root]
        )
        self.assertEqual(built["type"], "scene")
        self.assertTrue(Path(built["previewPath"]).is_file())
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.build_wallpaper(
                {"projectPath": str(self.outside), "type": "scene", "title": "x"}, [self.root]
            )
        self.assertEqual(ctx.exception.code, "FORBIDDEN")

    def test_resolve_allowed_file_rejects_outside_and_traversal(self):
        inside = self.root / "1001" / "video.mp4"
        resolved = wallpapers.resolve_allowed_file(str(inside), [self.root])
        self.assertEqual(resolved, inside.resolve())
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.resolve_allowed_file(str(self.outside / "secret.txt"), [self.root])
        self.assertEqual(ctx.exception.code, "FORBIDDEN")
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.resolve_allowed_file(str(self.root / ".." / "outside" / "secret.txt"), [self.root])
        self.assertEqual(ctx.exception.code, "FORBIDDEN")
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.resolve_allowed_file(str(self.root / "1001" / "missing.mp4"), [self.root])
        self.assertEqual(ctx.exception.code, "NOT_FOUND")

    def test_web_project_entry_and_asset_guard(self):
        item = {x["title"]: x for x in wallpapers.scan(roots=[self.root])}["山水"]
        project, entry = wallpapers.web_project(item["projectPath"], [self.root])
        self.assertEqual(entry, (project / "index.html").resolve())
        self.assertEqual(wallpapers.resolve_web_asset(project, "index.html"), entry)
        self.assertEqual(wallpapers.resolve_web_asset(project, ""), entry)
        self.assertEqual(wallpapers.resolve_web_asset(project, "style.css"), (project / "style.css").resolve())
        for bad, expected_code in (
            ("../1001/video.mp4", "FORBIDDEN"),
            ("..\\1001\\video.mp4", "FORBIDDEN"),
            ("/etc/passwd", "BAD_PATH"),
            (str(self.outside / "secret.txt"), "BAD_PATH"),
        ):
            with self.assertRaises(wallpapers.WallpaperError) as ctx:
                wallpapers.resolve_web_asset(project, bad)
            self.assertEqual(ctx.exception.code, expected_code)
        with self.assertRaises(wallpapers.WallpaperError) as ctx:
            wallpapers.resolve_web_asset(project, "missing.css")
        self.assertEqual(ctx.exception.code, "NOT_FOUND")

    def test_build_web_wallpaper_stores_entry(self):
        item = {x["title"]: x for x in wallpapers.scan(roots=[self.root])}["山水"]
        built = wallpapers.build_wallpaper(
            {"projectPath": item["projectPath"], "type": "web", "title": "山水"}, [self.root]
        )
        self.assertEqual(built["type"], "web")
        self.assertTrue(built["mediaPath"].endswith("index.html"))
        self.assertTrue(built["previewPath"].endswith("preview.png"))

    def test_parse_range_variants(self):
        self.assertIsNone(wallpapers.parse_range(None, 100))
        self.assertEqual(wallpapers.parse_range("bytes=0-3", 100), (0, 3))
        self.assertEqual(wallpapers.parse_range("bytes=90-", 100), (90, 99))
        self.assertEqual(wallpapers.parse_range("bytes=-10", 100), (90, 99))
        self.assertEqual(wallpapers.parse_range("bytes=50-200", 100), (50, 99))
        self.assertEqual(wallpapers.parse_range("bytes=-500", 100), (0, 99))
        for bad in ("items=0-1", "bytes=100-", "bytes=5-2", "bytes=0-1,3-4", "bytes=abc", "bytes=0"):
            with self.assertRaises(ValueError, msg=bad):
                wallpapers.parse_range(bad, 100)


class WallpaperApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = make_tempdir()
        self.root = Path(self.tmp) / "library"
        self.root.mkdir()
        build_library(self.root)
        self.outside = Path(self.tmp) / "outside"
        self.outside.mkdir()
        (self.outside / "secret.txt").write_text("secret", encoding="utf-8")
        self.opened = []
        self.api = Api(
            Store(Path(self.tmp) / "app-data.json"),
            open_wallpaper_engine=lambda: self.opened.append(True),
        )
        resp = self.api.handle(
            "PUT",
            "/api/settings",
            {},
            {},
            json.dumps({"wallpaperLibraryPath": str(self.root)}).encode("utf-8"),
        )
        self.assertEqual(resp.status, 200)

    def tearDown(self):
        cleanup_tempdir(self.tmp)

    def call(self, method, path, payload=None, query=None, headers=None, raw=None):
        if raw is not None:
            body = raw
        elif payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        else:
            body = b""
        resp = self.api.handle(method, path, query or {}, headers or {}, body)
        return resp

    def test_list_apply_and_open_engine(self):
        resp = self.call("GET", "/api/wallpapers", query={"path": [str(self.root)]})
        self.assertEqual(resp.status, 200)
        data = json.loads(resp.body)["data"]
        self.assertEqual(len(data["items"]), 3)
        self.assertTrue(data["path"])
        video = {x["title"]: x for x in data["items"]}["Cyb"]
        resp = self.call(
            "POST",
            "/api/settings/wallpaper",
            payload={"projectPath": video["projectPath"], "type": "video", "title": "Cyb"},
        )
        self.assertEqual(resp.status, 200)
        saved = json.loads(resp.body)["data"]["settings"]["wallpaper"]
        self.assertEqual(saved["type"], "video")
        self.assertTrue(saved["mediaPath"].endswith("video.mp4"))
        resp = self.call("POST", "/api/settings/wallpaper", payload=None, raw=b"null")
        self.assertEqual(resp.status, 200)
        self.assertIsNone(json.loads(resp.body)["data"]["settings"]["wallpaper"])
        resp = self.call("POST", "/api/system/open-wallpaper-engine", payload={})
        self.assertEqual(resp.status, 200)
        self.assertEqual(self.opened, [True])

    def test_wallpaper_file_and_range(self):
        video = {x["title"]: x for x in wallpapers.scan(roots=[self.root])}["Cyb"]
        resp = self.call(
            "GET", "/api/wallpaper-file", query={"path": [video["mediaPath"]]}
        )
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.headers["Content-Range"] if "Content-Range" in resp.headers else None, None)
        self.assertEqual(resp.headers["Accept-Ranges"], "bytes")
        self.assertEqual(resp.range, (0, 1024))
        resp = self.call(
            "GET",
            "/api/wallpaper-file",
            query={"path": [video["mediaPath"]]},
            headers={"Range": "bytes=2-5"},
        )
        self.assertEqual(resp.status, 206)
        self.assertEqual(resp.headers["Content-Range"], "bytes 2-5/1024")
        self.assertEqual(resp.range, (2, 4))
        resp = self.call(
            "GET",
            "/api/wallpaper-file",
            query={"path": [video["mediaPath"]]},
            headers={"Range": "bytes=9999-"},
        )
        self.assertEqual(resp.status, 416)
        resp = self.call(
            "GET", "/api/wallpaper-file", query={"path": [str(self.outside / "secret.txt")]}
        )
        self.assertEqual(resp.status, 403)

    def test_wallpaper_web_route_serves_html_and_assets(self):
        item = {x["title"]: x for x in wallpapers.scan(roots=[self.root])}["山水"]
        token = base64.urlsafe_b64encode(item["projectPath"].encode("utf-8")).decode("ascii").rstrip("=")
        resp = self.call("GET", f"/api/wallpaper-web/{token}/index.html")
        self.assertEqual(resp.status, 200)
        self.assertIn("text/html", resp.headers["Content-Type"])
        html = resp.body.decode("utf-8")
        self.assertIn(f'<base href="/api/wallpaper-web/{token}/">', html)
        self.assertIn(f'href="/api/wallpaper-web/{token}/style.css"', html)
        self.assertIn(f'src="/api/wallpaper-web/{token}/app.js"', html)

        resp = self.call("GET", f"/api/wallpaper-web/{token}/style.css")
        self.assertEqual(resp.status, 200)
        self.assertIn("text/css", resp.headers["Content-Type"])
        self.assertIn("background", resp.body.decode("utf-8"))

        resp = self.call("GET", f"/api/wallpaper-web/{token}/../1001/video.mp4")
        self.assertEqual(resp.status, 403)
        resp = self.call("GET", f"/api/wallpaper-web/{token}/missing.css")
        self.assertEqual(resp.status, 404)
        resp = self.call("GET", "/api/wallpaper-web/not-a-token/index.html")
        self.assertEqual(resp.status, 400)

    def test_missing_library_and_bad_apply(self):
        resp = self.call("GET", "/api/wallpapers", query={"path": [str(Path(self.tmp) / "nope")]})
        self.assertEqual(resp.status, 400)
        self.assertEqual(json.loads(resp.body)["error"]["code"], "WALLPAPER_PATH")
        resp = self.call(
            "POST",
            "/api/settings/wallpaper",
            payload={"projectPath": str(self.outside), "type": "video", "title": "x"},
        )
        self.assertEqual(resp.status, 400)


class WallpaperHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = make_tempdir()
        cls.root = Path(cls.tmp) / "library"
        cls.root.mkdir()
        build_library(cls.root)
        store = Store(Path(cls.tmp) / "app-data.json")
        server = app.create_server(port=0, store=store)
        cls.server = server
        cls.port = server.server_address[1]
        resp = server.api.handle(
            "PUT",
            "/api/settings",
            {},
            {},
            json.dumps({"wallpaperLibraryPath": str(cls.root)}).encode("utf-8"),
        )
        assert resp.status == 200, resp.body
        cls.thread = threading.Thread(target=server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cleanup_tempdir(cls.tmp)

    def request(self, path, headers=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", headers=headers or {})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.headers, resp.read()

    def test_http_video_range_streaming(self):
        videos = [
            x for x in wallpapers.scan(roots=[self.root]) if x["type"] == "video"
        ]
        self.assertEqual(len(videos), 1)
        path = urllib.parse.quote(videos[0]["mediaPath"], safe="")
        status, headers, body = self.request(
            f"/api/wallpaper-file?path={path}", headers={"Range": "bytes=2-5"}
        )
        self.assertEqual(status, 206)
        self.assertEqual(headers.get("Content-Range"), "bytes 2-5/1024")
        self.assertEqual(headers.get("Accept-Ranges"), "bytes")
        self.assertEqual(headers.get("Content-Length"), "4")
        # bytes(range(256))*4 的第 2..5 字节
        self.assertEqual(body, (bytes(range(256)) * 4)[2:6])
        status, headers, body = self.request(f"/api/wallpaper-file?path={path}")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Accept-Ranges"), "bytes")
        self.assertEqual(len(body), 1024)
        self.assertEqual(headers.get("Content-Length"), "1024")

    def test_http_backup_download_headers(self):
        status, headers, body = self.request("/api/backup")
        self.assertEqual(status, 200)
        self.assertIn("attachment", headers.get("Content-Disposition", ""))
        payload = json.loads(body.decode("utf-8"))
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertIn("settings", payload)


if __name__ == "__main__":
    unittest.main()
