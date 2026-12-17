"""P1 API tests: state endpoint and settings validation/persistence."""
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

import app  # noqa: E402
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = make_tempdir()
        cls.store_path = Path(cls.tmp_dir) / "app-data.json"
        cls.store = Store(cls.store_path)
        cls.server = app.create_server(port=0, store=cls.store)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cleanup_tempdir(cls.tmp_dir)

    def request(self, method, path, payload=None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))


class StateAndSettingsTests(ApiTestCase):
    def test_get_state_returns_full_default_state(self):
        status, payload = self.request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        data = payload["data"]
        self.assertEqual(data["schemaVersion"], 1)
        for key in ("meta", "settings", "courses", "tasks", "importantDays", "weatherCache"):
            self.assertIn(key, data)
        self.assertEqual(data["settings"]["theme"], "light")
        self.assertEqual(data["settings"]["weatherRefreshMinutes"], 30)
        self.assertIn("storagePath", data)

    def test_put_settings_persists_and_returns_settings(self):
        status, payload = self.request("PUT", "/api/settings", {"theme": "dark", "city": "武汉"})
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["data"]["settings"]["theme"], "dark")
        self.assertEqual(payload["data"]["settings"]["city"], "武汉")
        # persisted to disk
        self.assertEqual(Store(self.store_path).snapshot()["settings"]["theme"], "dark")
        # state reflects it
        status, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["settings"]["theme"], "dark")

    def test_put_settings_invalid_theme_rejected(self):
        before = self.request("GET", "/api/state")[1]["data"]["settings"]
        status, payload = self.request("PUT", "/api/settings", {"theme": "neon"})
        self.assertEqual(status, 400)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(payload["error"]["field"], "theme")
        after = self.request("GET", "/api/state")[1]["data"]["settings"]
        self.assertEqual(before, after)

    def test_put_settings_invalid_refresh_interval_rejected(self):
        status, payload = self.request("PUT", "/api/settings", {"weatherRefreshMinutes": 10})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "weatherRefreshMinutes")

    def test_put_settings_manual_refresh_interval_allowed(self):
        status, payload = self.request("PUT", "/api/settings", {"weatherRefreshMinutes": 0})
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["settings"]["weatherRefreshMinutes"], 0)
        status, payload = self.request("PUT", "/api/settings", {"weatherRefreshMinutes": 120})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "weatherRefreshMinutes")

    def test_put_settings_nonexistent_library_dir_rejected(self):
        status, payload = self.request(
            "PUT", "/api/settings", {"wallpaperLibraryPath": str(Path(self.tmp_dir) / "nope")}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "wallpaperLibraryPath")

    def test_put_settings_existing_library_dir_accepted(self):
        status, payload = self.request(
            "PUT", "/api/settings", {"wallpaperLibraryPath": self.tmp_dir}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["settings"]["wallpaperLibraryPath"], self.tmp_dir)

    def test_invalid_json_body_returns_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/settings",
            data=b"{not-json",
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)
        payload = json.loads(ctx.exception.read().decode("utf-8"))
        self.assertEqual(payload["error"]["code"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
