"""P6 tests: backup export, restore, clear and invalid-backup protection."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

from api import Api  # noqa: E402
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402

FAKE_WEATHER = {
    "fetchedAt": "2026-12-15T12:00:00Z",
    "location": {"name": "武汉", "latitude": 30.59, "longitude": 114.31},
    "current": {
        "temperature": 24,
        "apparentTemperature": 25,
        "condition": "多云",
        "humidity": 68,
        "windSpeed": 12,
        "windLevel": "3级",
        "precipitationProbability": 40,
    },
    "daily": [],
    "advice": ["可能有阵雨，出门带伞", "早晚温差较大，带一件薄外套"],
}


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = make_tempdir()
        self.path = Path(self.tmp) / "app-data.json"
        self.store = Store(self.path)
        self.api = Api(self.store, weather_fetcher=lambda city: FAKE_WEATHER)

    def tearDown(self):
        cleanup_tempdir(self.tmp)

    def call(self, method, path, payload=None, raw_body=None):
        if raw_body is not None:
            body = raw_body
        elif payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        else:
            body = b""
        return self.api.handle(method, path, {}, {}, body)

    def seed(self):
        self.assertEqual(self.call("PUT", "/api/settings", {"city": "武汉", "theme": "dark"}).status, 200)
        self.assertEqual(
            self.call(
                "POST",
                "/api/courses",
                {"name": "高等数学", "weekday": 2, "start": "08:00", "end": "09:40"},
            ).status,
            201,
        )
        self.assertEqual(
            self.call(
                "POST",
                "/api/tasks",
                {"title": "概率论作业", "dueAt": "2026-12-16T18:00", "priority": "urgent"},
            ).status,
            201,
        )
        self.assertEqual(
            self.call(
                "POST",
                "/api/important-days",
                {"title": "妈妈生日", "date": "2026-06-18", "repeatYearly": True},
            ).status,
            201,
        )
        self.assertEqual(self.call("POST", "/api/weather/refresh").status, 200)

    def test_export_contains_required_fields_and_no_sensitive_data(self):
        self.seed()
        resp = self.call("GET", "/api/backup")
        self.assertEqual(resp.status, 200)
        self.assertIn("attachment", resp.headers.get("Content-Disposition", ""))
        self.assertIn("personal-home-backup-", resp.headers.get("Content-Disposition", ""))
        self.assertTrue(resp.headers.get("Content-Disposition", "").endswith('.json"'))
        payload = json.loads(resp.body.decode("utf-8"))
        self.assertEqual(
            set(payload.keys()),
            {"schemaVersion", "exportedAt", "meta", "settings", "courses", "tasks", "importantDays"},
        )
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(len(payload["courses"]), 1)
        self.assertEqual(len(payload["tasks"]), 1)
        self.assertEqual(len(payload["importantDays"]), 1)
        raw = resp.body.decode("utf-8").lower()
        for forbidden in ("password", "captcha", "cookie", "weathercache"):
            self.assertNotIn(forbidden, raw)
        state = self.store.snapshot()
        self.assertEqual(state["meta"]["lastBackupAt"], payload["exportedAt"])
        self.assertEqual(payload["meta"]["lastBackupAt"], payload["exportedAt"])

    def test_restore_replaces_data_and_clears_weather_cache(self):
        backup = {
            "schemaVersion": 1,
            "exportedAt": "2026-12-14T10:00:00Z",
            "meta": {"lastImportAt": "2026-12-13T09:00:00Z", "lastBackupAt": "2026-12-14T10:00:00Z"},
            "settings": {
                "city": "北京",
                "theme": "dark",
                "weatherRefreshMinutes": 60,
                "wallpaper": None,
                "wallpaperLibraryPath": "",
            },
            "courses": [
                {
                    "id": "c1",
                    "name": "大学英语",
                    "weekday": 3,
                    "start": "10:00",
                    "end": "11:40",
                    "location": "教一105",
                    "teacher": "李老师",
                    "note": "",
                    "source": "import",
                    "createdAt": "2026-12-01T00:00:00Z",
                    "updatedAt": "2026-12-01T00:00:00Z",
                }
            ],
            "tasks": [
                {
                    "id": "t1",
                    "title": "英语作文",
                    "dueAt": "2026-12-18T23:59",
                    "priority": "normal",
                    "note": "",
                    "done": True,
                    "completedAt": "2026-12-15T01:00:00Z",
                    "createdAt": "2026-12-01T00:00:00Z",
                    "updatedAt": "2026-12-01T00:00:00Z",
                }
            ],
            "importantDays": [
                {
                    "id": "d1",
                    "title": "元旦",
                    "date": "2026-01-01",
                    "category": "festival",
                    "repeatYearly": True,
                    "pinned": False,
                    "remindDays": 3,
                    "note": "",
                    "createdAt": "2026-12-01T00:00:00Z",
                    "updatedAt": "2026-12-01T00:00:00Z",
                }
            ],
        }
        self.seed()
        self.assertEqual(self.call("POST", "/api/backup/restore", backup).status, 200)
        state = self.store.snapshot()
        self.assertIsNone(state["weatherCache"])
        self.assertEqual(state["settings"]["city"], "北京")
        self.assertEqual(state["settings"]["theme"], "dark")
        self.assertEqual(state["settings"]["weatherRefreshMinutes"], 60)
        self.assertEqual([x["id"] for x in state["courses"]], ["c1"])
        self.assertEqual(state["courses"][0]["source"], "import")
        self.assertEqual([x["id"] for x in state["tasks"]], ["t1"])
        self.assertTrue(state["tasks"][0]["done"])
        self.assertEqual(state["tasks"][0]["completedAt"], "2026-12-15T01:00:00Z")
        self.assertEqual([x["id"] for x in state["importantDays"]], ["d1"])
        self.assertEqual(state["meta"]["lastImportAt"], "2026-12-13T09:00:00Z")

    def test_invalid_restore_does_not_change_existing_data(self):
        self.seed()
        before_state = self.store.snapshot()
        before_file = self.path.read_text(encoding="utf-8")
        bad_backups = [
            {"schemaVersion": 2},
            {"schemaVersion": 1, "settings": {}},
            {
                "schemaVersion": 1,
                "settings": {"theme": "neon"},
                "courses": [],
                "tasks": [],
                "importantDays": [],
            },
            {
                "schemaVersion": 1,
                "settings": {"theme": "light"},
                "courses": [],
                "tasks": [{"title": "坏任务", "dueAt": "bad"}],
                "importantDays": [],
            },
            {
                "schemaVersion": 1,
                "settings": {"theme": "light"},
                "courses": [{"name": "课", "weekday": 1, "start": "10:00", "end": "09:00"}],
                "tasks": [],
                "importantDays": [],
            },
            {
                "schemaVersion": 1,
                "settings": {"theme": "light", "wallpaper": {"type": "video", "title": "x"}},
                "courses": [],
                "tasks": [],
                "importantDays": [],
            },
        ]
        for bad in bad_backups:
            resp = self.call("POST", "/api/backup/restore", bad)
            self.assertEqual(resp.status, 400, bad)
            self.assertEqual(json.loads(resp.body)["error"]["code"], "INVALID_BACKUP", bad)
            self.assertEqual(self.store.snapshot(), before_state)
            self.assertEqual(self.path.read_text(encoding="utf-8"), before_file)

    def test_clear_resets_all_data_and_settings(self):
        self.seed()
        resp = self.call("POST", "/api/clear", {})
        self.assertEqual(resp.status, 200)
        state = self.store.snapshot()
        self.assertEqual(state["courses"], [])
        self.assertEqual(state["tasks"], [])
        self.assertEqual(state["importantDays"], [])
        self.assertIsNone(state["weatherCache"])
        self.assertEqual(state["meta"], {"lastImportAt": None, "lastBackupAt": None})
        self.assertEqual(
            state["settings"],
            {
                "city": "",
                "theme": "light",
                "weatherRefreshMinutes": 30,
                "wallpaper": None,
                "wallpaperLibraryPath": "",
            },
        )


if __name__ == "__main__":
    unittest.main()
