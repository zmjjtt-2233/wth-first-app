"""P2 tests: tasks CRUD, validation, completion toggle and persistence."""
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


class TasksApiTestCase(unittest.TestCase):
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
        # Each test starts from clean persisted data.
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
            "/api/tasks",
            payload or {"title": "概率论作业", "dueAt": "2026-12-31T18:00"},
        )

    def test_create_task_defaults_and_persistence(self):
        status, payload = self.create(
            {"title": "概率论作业", "dueAt": "2026-12-31T18:00", "priority": "urgent", "note": "第三章"}
        )
        self.assertEqual(status, 201)
        task = payload["data"]["task"]
        self.assertTrue(task["id"])
        self.assertEqual(task["title"], "概率论作业")
        self.assertEqual(task["priority"], "urgent")
        self.assertFalse(task["done"])
        self.assertIsNone(task["completedAt"])
        self.assertEqual(task["note"], "第三章")
        self.assertTrue(task["createdAt"])
        self.assertTrue(task["updatedAt"])
        # GET state includes task
        _, state = self.request("GET", "/api/state")
        self.assertEqual(len(state["data"]["tasks"]), 1)
        # persisted to disk
        disk = Store(self.store_path).snapshot()
        self.assertEqual(disk["tasks"][0]["id"], task["id"])

    def test_create_requires_title_and_valid_due(self):
        status, payload = self.request("POST", "/api/tasks", {"dueAt": "2026-12-31T18:00"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "title")

        status, payload = self.request("POST", "/api/tasks", {"title": "x", "dueAt": "2026-12-31"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "dueAt")

        status, payload = self.request("POST", "/api/tasks", {"title": "x", "dueAt": "2026-99-99T18:00"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "dueAt")

    def test_invalid_priority_rejected(self):
        status, payload = self.create({"title": "x", "dueAt": "2026-12-31T18:00", "priority": "high"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "priority")
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["tasks"], [])

    def test_update_partial_fields(self):
        _, created = self.create()
        task_id = created["data"]["task"]["id"]
        status, payload = self.request("PUT", f"/api/tasks/{task_id}", {"title": "改名为复习概率论"})
        self.assertEqual(status, 200)
        updated = payload["data"]["task"]
        self.assertEqual(updated["title"], "改名为复习概率论")
        # untouched fields remain
        self.assertEqual(updated["dueAt"], "2026-12-31T18:00")
        self.assertEqual(updated["priority"], "normal")
        self.assertFalse(updated["done"])

        status, payload = self.request("PUT", f"/api/tasks/{task_id}", {"dueAt": "not-a-date"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "dueAt")

    def test_update_missing_task_returns_404(self):
        status, payload = self.request("PUT", "/api/tasks/nope", {"title": "x"})
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "NOT_FOUND")

    def test_complete_toggle_sets_and_clears_completed_at(self):
        _, created = self.create()
        task_id = created["data"]["task"]["id"]
        status, payload = self.request("POST", f"/api/tasks/{task_id}/complete")
        self.assertEqual(status, 200)
        task = payload["data"]["task"]
        self.assertTrue(task["done"])
        self.assertTrue(task["completedAt"])

        status, payload = self.request("POST", f"/api/tasks/{task_id}/complete")
        task = payload["data"]["task"]
        self.assertFalse(task["done"])
        self.assertIsNone(task["completedAt"])

        status, payload = self.request("POST", f"/api/tasks/{task_id}/complete", {"done": True})
        self.assertTrue(payload["data"]["task"]["done"])

        status, payload = self.request("POST", f"/api/tasks/{task_id}/complete", {"done": "yes"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "done")

    def test_delete_task(self):
        _, created = self.create()
        task_id = created["data"]["task"]["id"]
        status, payload = self.request("DELETE", f"/api/tasks/{task_id}")
        self.assertEqual(status, 200)
        self.assertTrue(payload["data"]["deleted"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["data"]["tasks"], [])
        status, payload = self.request("DELETE", f"/api/tasks/{task_id}")
        self.assertEqual(status, 404)

    def test_invalid_json_returns_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/tasks",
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
