"""P3 tests: important days CRUD and validation."""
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


class ImportantDaysApiTests(unittest.TestCase):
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

    def setUp(self):
        self.store.clear()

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

    def create(self, payload=None):
        return self.request(
            "POST",
            "/api/important-days",
            payload or {"title": "妈妈生日", "date": "2026-06-18"},
        )

    def test_create_day_defaults_and_persistence(self):
        status, payload = self.create(
            {
                "title": "妈妈生日",
                "date": "2026-06-18",
                "category": "birthday",
                "repeatYearly": True,
                "pinned": True,
                "remindDays": 7,
                "note": "提前订蛋糕",
            }
        )
        self.assertEqual(status, 201)
        day = payload["data"]["importantDay"]
        self.assertTrue(day["id"])
        self.assertEqual(day["title"], "妈妈生日")
        self.assertEqual(day["date"], "2026-06-18")
        self.assertEqual(day["category"], "birthday")
        self.assertTrue(day["repeatYearly"])
        self.assertTrue(day["pinned"])
        self.assertEqual(day["remindDays"], 7)
        self.assertEqual(day["note"], "提前订蛋糕")
        self.assertTrue(day["createdAt"])
        self.assertTrue(day["updatedAt"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(len(state["data"]["importantDays"]), 1)
        disk = Store(self.store_path).snapshot()
        self.assertEqual(disk["importantDays"][0]["id"], day["id"])

    def test_create_defaults(self):
        status, payload = self.create()
        self.assertEqual(status, 201)
        day = payload["data"]["importantDay"]
        self.assertEqual(day["category"], "other")
        self.assertEqual(day["calendar"], "solar")
        self.assertFalse(day["repeatYearly"])
        self.assertFalse(day["pinned"])
        self.assertEqual(day["remindDays"], 3)
        self.assertEqual(day["note"], "")
        self.assertIsNone(day["lunarMonth"])
        self.assertIsNone(day["lunarDay"])
        self.assertFalse(day["lunarLeapMonth"])

    def test_lunar_day_create_and_switch_to_solar(self):
        status, payload = self.create(
            {
                "title": "妈妈农历生日",
                "date": "2026-12-16",
                "calendar": "lunar",
                "lunarMonth": 11,
                "lunarDay": 8,
                "lunarLeapMonth": False,
                "category": "birthday",
                # 农历记录会强制每年重复，即使客户端传了 False。
                "repeatYearly": False,
            }
        )
        self.assertEqual(status, 201)
        day = payload["data"]["importantDay"]
        self.assertEqual(day["calendar"], "lunar")
        self.assertEqual(day["lunarMonth"], 11)
        self.assertEqual(day["lunarDay"], 8)
        self.assertFalse(day["lunarLeapMonth"])
        self.assertTrue(day["repeatYearly"])

        status, payload = self.request(
            "PUT", f"/api/important-days/{day['id']}", {"title": "妈妈生日"}
        )
        self.assertEqual(status, 200)
        updated = payload["data"]["importantDay"]
        self.assertEqual(updated["title"], "妈妈生日")
        self.assertEqual(updated["calendar"], "lunar")
        self.assertEqual(updated["lunarMonth"], 11)
        self.assertEqual(updated["lunarDay"], 8)

        status, payload = self.request(
            "PUT",
            f"/api/important-days/{day['id']}",
            {"calendar": "solar", "date": "2026-06-18", "repeatYearly": False},
        )
        self.assertEqual(status, 200)
        updated = payload["data"]["importantDay"]
        self.assertEqual(updated["calendar"], "solar")
        self.assertFalse(updated["repeatYearly"])
        self.assertIsNone(updated["lunarMonth"])
        self.assertIsNone(updated["lunarDay"])
        self.assertFalse(updated["lunarLeapMonth"])

    def test_lunar_validation_errors(self):
        base = {"title": "x", "date": "2026-06-18", "calendar": "lunar"}
        cases = [
            ({"title": "x", "date": "2026-06-18", "calendar": "solarish"}, "calendar"),
            (dict(base), "lunarMonth"),
            ({**base, "calendar": "lunar", "lunarMonth": 0, "lunarDay": 1}, "lunarMonth"),
            ({**base, "lunarMonth": 13, "lunarDay": 1}, "lunarMonth"),
            ({**base, "lunarMonth": 1, "lunarDay": 0}, "lunarDay"),
            ({**base, "lunarMonth": 1, "lunarDay": 31}, "lunarDay"),
            ({**base, "lunarMonth": 1, "lunarDay": 1, "lunarLeapMonth": "yes"}, "lunarLeapMonth"),
        ]
        for payload, field in cases:
            with self.subTest(field=field, payload=payload):
                status, res = self.request("POST", "/api/important-days", payload)
                self.assertEqual(status, 400)
                self.assertEqual(res["error"]["field"], field)
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["importantDays"], [])

    def test_validation_errors(self):
        cases = [
            ({"date": "2026-06-18"}, "title"),
            ({"title": "x"}, "date"),
            ({"title": "x", "date": "2026-02-30"}, "date"),
            ({"title": "x", "date": "2026/06/18"}, "date"),
            ({"title": "x", "date": "2026-06-18", "category": "party"}, "category"),
            ({"title": "x", "date": "2026-06-18", "remindDays": -1}, "remindDays"),
            ({"title": "x", "date": "2026-06-18", "remindDays": 31}, "remindDays"),
            ({"title": "x", "date": "2026-06-18", "remindDays": "3"}, "remindDays"),
            ({"title": "x", "date": "2026-06-18", "repeatYearly": "yes"}, "repeatYearly"),
            ({"title": "x", "date": "2026-06-18", "pinned": 1}, "pinned"),
        ]
        for payload, field in cases:
            with self.subTest(field=field, payload=payload):
                status, res = self.request("POST", "/api/important-days", payload)
                self.assertEqual(status, 400)
                self.assertEqual(res["error"]["field"], field)
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["importantDays"], [])

    def test_all_categories_accepted(self):
        for category in ("birthday", "anniversary", "exam", "festival", "other"):
            status, payload = self.request(
                "POST", "/api/important-days", {"title": category, "date": "2026-06-18", "category": category}
            )
            self.assertEqual(status, 201, category)
            self.assertEqual(payload["data"]["importantDay"]["category"], category)

    def test_update_partial_update(self):
        _, created = self.create()
        day_id = created["data"]["importantDay"]["id"]
        status, payload = self.request("PUT", f"/api/important-days/{day_id}", {"pinned": True, "note": "订蛋糕"})
        self.assertEqual(status, 200)
        updated = payload["data"]["importantDay"]
        self.assertTrue(updated["pinned"])
        self.assertEqual(updated["note"], "订蛋糕")
        self.assertEqual(updated["title"], "妈妈生日")
        self.assertEqual(updated["date"], "2026-06-18")

        status, payload = self.request("PUT", f"/api/important-days/{day_id}", {"date": "bad"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "date")

    def test_update_missing_day_returns_404(self):
        status, payload = self.request("PUT", "/api/important-days/nope", {"title": "x"})
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "NOT_FOUND")

    def test_delete_day(self):
        _, created = self.create()
        day_id = created["data"]["importantDay"]["id"]
        status, payload = self.request("DELETE", f"/api/important-days/{day_id}")
        self.assertEqual(status, 200)
        self.assertTrue(payload["data"]["deleted"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["importantDays"], [])
        status, _ = self.request("DELETE", f"/api/important-days/{day_id}")
        self.assertEqual(status, 404)

    def test_invalid_json_returns_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/important-days",
            data=b"{bad",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)
        payload = json.loads(ctx.exception.read().decode("utf-8"))
        self.assertEqual(payload["error"]["code"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
