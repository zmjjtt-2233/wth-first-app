"""P4 tests: courses CRUD and validation."""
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


class CoursesApiTests(unittest.TestCase):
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
            "/api/courses",
            payload
            or {
                "name": "高等数学",
                "weekday": 1,
                "start": "08:00",
                "end": "09:40",
            },
        )

    def test_create_course_defaults_and_persistence(self):
        status, payload = self.create(
            {
                "name": "高等数学",
                "weekday": 1,
                "start": "08:00",
                "end": "09:40",
                "location": "教三 201",
                "teacher": "王老师",
                "note": "带教材",
            }
        )
        self.assertEqual(status, 201)
        course = payload["data"]["course"]
        self.assertTrue(course["id"])
        self.assertEqual(course["name"], "高等数学")
        self.assertEqual(course["weekday"], 1)
        self.assertEqual(course["start"], "08:00")
        self.assertEqual(course["end"], "09:40")
        self.assertEqual(course["location"], "教三 201")
        self.assertEqual(course["teacher"], "王老师")
        self.assertEqual(course["note"], "带教材")
        self.assertEqual(course["source"], "manual")
        self.assertTrue(course["createdAt"])
        self.assertTrue(course["updatedAt"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(len(state["data"]["courses"]), 1)
        disk = Store(self.store_path).snapshot()
        self.assertEqual(disk["courses"][0]["id"], course["id"])

    def test_create_defaults_optional_fields(self):
        status, payload = self.create()
        self.assertEqual(status, 201)
        course = payload["data"]["course"]
        self.assertEqual(course["location"], "")
        self.assertEqual(course["teacher"], "")
        self.assertEqual(course["note"], "")
        self.assertEqual(course["source"], "manual")

    def test_source_cannot_be_spoofed_on_create(self):
        status, payload = self.create(
            {"name": "英语", "weekday": 2, "start": "10:00", "end": "11:40", "source": "import"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["data"]["course"]["source"], "manual")

    def test_validation_errors(self):
        base = {"name": "高数", "weekday": 1, "start": "08:00", "end": "09:40"}
        cases = [
            ({**base, "name": ""}, "name"),
            ({k: v for k, v in base.items() if k != "name"}, "name"),
            ({**base, "weekday": 0}, "weekday"),
            ({**base, "weekday": 8}, "weekday"),
            ({**base, "weekday": "1"}, "weekday"),
            ({**base, "weekday": True}, "weekday"),
            ({**base, "start": "8:00"}, "start"),
            ({**base, "start": "24:00"}, "start"),
            ({**base, "end": "9:40"}, "end"),
            ({**base, "start": "10:00", "end": "09:40"}, "end"),
            ({**base, "start": "09:40", "end": "09:40"}, "end"),
        ]
        for payload, field in cases:
            with self.subTest(field=field, payload=payload):
                status, res = self.request("POST", "/api/courses", payload)
                self.assertEqual(status, 400)
                self.assertEqual(res["error"]["field"], field)
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["courses"], [])

    def test_update_partial_and_source_preserved(self):
        status, created = self.create()
        course_id = created["data"]["course"]["id"]
        status, payload = self.request(
            "PUT", f"/api/courses/{course_id}", {"name": "线性代数", "location": "教一 105"}
        )
        self.assertEqual(status, 200)
        updated = payload["data"]["course"]
        self.assertEqual(updated["name"], "线性代数")
        self.assertEqual(updated["location"], "教一 105")
        self.assertEqual(updated["start"], "08:00")
        self.assertEqual(updated["end"], "09:40")
        self.assertEqual(updated["weekday"], 1)
        self.assertEqual(updated["source"], "manual")

        status, payload = self.request("PUT", f"/api/courses/{course_id}", {"end": "07:00"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "end")

        status, payload = self.request("PUT", f"/api/courses/{course_id}", {"weekday": 9})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "weekday")

    def test_imported_source_preserved_on_update(self):
        # Simulate a course previously created by the importer.
        data = self.store.snapshot()
        data["courses"].append(
            {
                "id": "imported1",
                "name": "大学英语",
                "weekday": 2,
                "start": "10:00",
                "end": "11:40",
                "location": "教一 105",
                "teacher": "李老师",
                "note": "",
                "source": "import",
                "createdAt": "2026-01-01T00:00:00Z",
                "updatedAt": "2026-01-01T00:00:00Z",
            }
        )
        self.store.replace(data)
        status, payload = self.request("PUT", "/api/courses/imported1", {"location": "教二 101"})
        self.assertEqual(status, 200)
        course = payload["data"]["course"]
        self.assertEqual(course["source"], "import")
        self.assertEqual(course["name"], "大学英语")
        self.assertEqual(course["createdAt"], "2026-01-01T00:00:00Z")

    def test_update_missing_course_returns_404(self):
        status, payload = self.request("PUT", "/api/courses/nope", {"name": "x"})
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "NOT_FOUND")

    def test_delete_course(self):
        _, created = self.create()
        course_id = created["data"]["course"]["id"]
        status, payload = self.request("DELETE", f"/api/courses/{course_id}")
        self.assertEqual(status, 200)
        self.assertTrue(payload["data"]["deleted"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["courses"], [])
        status, _ = self.request("DELETE", f"/api/courses/{course_id}")
        self.assertEqual(status, 404)

    def test_invalid_json_returns_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/courses",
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
