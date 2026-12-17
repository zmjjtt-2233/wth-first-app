"""Photo timetable OCR/parser and import API tests."""
import base64
import json
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

import app  # noqa: E402
import photo_schedule  # noqa: E402
from api import Api  # noqa: E402
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402

SAMPLE_TEXT = (
    "周 一 0 8 ： 0 0 一 0 9 ： 4 0 高 等 数 学 东 九 A 1 0 1 李 老 师\n"
    "周 二 1 0 ： 0 0 - 1 1 ： 4 0 大 学 物 理 西 十 二 N 2 0 1 王 老 师\n"
)
PNG_DATA_URL = "data:image/png;base64," + base64.b64encode(b"fake-png-bytes").decode("ascii")


class PhotoParserTests(unittest.TestCase):
    def test_normalize_and_parse_ocr_sample(self):
        text = photo_schedule.normalize_ocr_text(SAMPLE_TEXT)
        self.assertEqual(
            text,
            "周一08:00-09:40高等数学东九A101李老师\n"
            "周二10:00-11:40大学物理西十二N201王老师",
        )
        result = photo_schedule.parse_timetable_text(text)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["lessonsCount"], 2)
        courses = result["courses"]
        self.assertEqual(courses[0]["name"], "高等数学")
        self.assertEqual(courses[0]["weekday"], 1)
        self.assertEqual(courses[0]["start"], "08:00")
        self.assertEqual(courses[0]["end"], "09:40")
        self.assertEqual(courses[0]["location"], "东九A101")
        self.assertEqual(courses[0]["teacher"], "李老师")
        self.assertEqual(courses[1]["name"], "大学物理")
        self.assertEqual(courses[1]["weekday"], 2)
        self.assertEqual(courses[1]["location"], "西十二N201")
        self.assertEqual(courses[1]["teacher"], "王老师")

    def test_section_times_and_warning_for_missing_weekday(self):
        result = photo_schedule.parse_timetable_text(
            "周三 3-4节 程序设计 东九B203 张老师\n08:00-09:40 没有星期的课程"
        )
        self.assertEqual(result["lessonsCount"], 1)
        course = result["courses"][0]
        self.assertEqual(course["name"], "程序设计")
        self.assertEqual(course["weekday"], 3)
        self.assertEqual(course["start"], "10:00")
        self.assertEqual(course["end"], "11:40")
        self.assertEqual(course["location"], "东九B203")
        self.assertEqual(course["teacher"], "张老师")
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("未找到星期", result["warnings"][0])

    def test_duplicate_line_is_skipped(self):
        result = photo_schedule.parse_timetable_text(
            "周一 08:00-09:40 高等数学 东九A101 李老师\n"
            "周一 08:00-09:40 高等数学 东九A101 李老师"
        )
        self.assertEqual(result["lessonsCount"], 1)
        self.assertTrue(any("重复" in item for item in result["warnings"]))

    def test_empty_or_unparseable_text_raises_no_courses(self):
        with self.assertRaises(photo_schedule.PhotoScheduleError) as ctx:
            photo_schedule.parse_and_validate_text("没有可解析的课表内容")
        self.assertEqual(ctx.exception.code, "NO_COURSES")
        self.assertEqual(ctx.exception.field, "text")

    def test_decode_image_data_url_validation(self):
        raw, ext = photo_schedule.decode_image_data_url(PNG_DATA_URL)
        self.assertEqual(raw, b"fake-png-bytes")
        self.assertEqual(ext, ".png")
        for bad, expected_code in (
            ("", "IMAGE_REQUIRED"),
            ("https://example.com/a.png", "INVALID_IMAGE"),
            ("data:text/plain;base64,aGVsbG8=", "INVALID_IMAGE"),
            ("data:image/png;base64,!!!", "INVALID_IMAGE"),
        ):
            with self.assertRaises(photo_schedule.PhotoScheduleError) as ctx:
                photo_schedule.decode_image_data_url(bad)
            self.assertEqual(ctx.exception.code, expected_code)


class PhotoOcrTests(unittest.TestCase):
    def test_run_ocr_image_normalizes_and_cleans_temp_file(self):
        before = set(photo_schedule.DATA_DIR.glob(".ocr-*"))
        completed = subprocess.CompletedProcess(["powershell"], 0, SAMPLE_TEXT.encode("utf-8"), b"")
        with mock.patch.object(photo_schedule, "_find_powershell", return_value="powershell"), \
                mock.patch.object(photo_schedule.subprocess, "run", return_value=completed):
            text = photo_schedule.run_ocr_image(b"image-bytes", ".png")
        self.assertIn("周一08:00-09:40高等数学东九A101李老师", text)
        self.assertEqual(set(photo_schedule.DATA_DIR.glob(".ocr-*")), before)

    def test_run_ocr_image_timeout_and_failure_mapping(self):
        with mock.patch.object(photo_schedule, "_find_powershell", return_value="powershell"), \
                mock.patch.object(
                    photo_schedule.subprocess,
                    "run",
                    side_effect=subprocess.TimeoutExpired(["powershell"], 1),
                ):
            with self.assertRaises(photo_schedule.PhotoScheduleError) as ctx:
                photo_schedule.run_ocr_image(b"image-bytes")
        self.assertEqual(ctx.exception.code, "OCR_TIMEOUT")
        self.assertEqual(ctx.exception.status, 504)

        failed = subprocess.CompletedProcess(["powershell"], 1, b"", b"ocr failed")
        with mock.patch.object(photo_schedule, "_find_powershell", return_value="powershell"), \
                mock.patch.object(photo_schedule.subprocess, "run", return_value=failed):
            with self.assertRaises(photo_schedule.PhotoScheduleError) as ctx:
                photo_schedule.run_ocr_image(b"image-bytes")
        self.assertEqual(ctx.exception.code, "OCR_FAILED")
        self.assertEqual(ctx.exception.status, 502)

    def test_recognize_with_injected_runner(self):
        seen = []

        def runner(image_bytes, extension):
            seen.append((image_bytes, extension))
            return SAMPLE_TEXT

        result = photo_schedule.recognize(PNG_DATA_URL, runner=runner)
        self.assertEqual(seen, [(b"fake-png-bytes", ".png")])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["lessonsCount"], 2)
        self.assertEqual(result["lines"][0], "周一08:00-09:40高等数学东九A101李老师")


class FakePhotoRecognizer:
    def __init__(self):
        self.calls = []
        self.result = SAMPLE_TEXT

    def __call__(self, data_url):
        self.calls.append(data_url)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class PhotoApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = make_tempdir()
        cls.store_path = Path(cls.tmp_dir) / "app-data.json"
        cls.store = Store(cls.store_path)
        cls.fake = FakePhotoRecognizer()
        cls.api = Api(cls.store, photo_recognizer=cls.fake)
        cls.server = app.create_server(port=0, store=cls.store, api=cls.api)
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
        self.fake.calls = []
        self.fake.result = SAMPLE_TEXT

    def request(self, method, path, payload=None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_ocr_parse_routes(self):
        status, payload = self.request("POST", "/api/course-photo/ocr", {"imageDataUrl": PNG_DATA_URL})
        self.assertEqual(status, 200, payload)
        data = payload["data"]
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["lessonsCount"], 2)
        self.assertEqual(data["courses"][0]["name"], "高等数学")
        self.assertEqual(self.fake.calls, [PNG_DATA_URL])

        status, payload = self.request("POST", "/api/course-photo/parse", {"text": SAMPLE_TEXT})
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["count"], 2)

        status, payload = self.request("POST", "/api/course-photo/parse", {"text": ""})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "text")

        status, payload = self.request("POST", "/api/course-photo/ocr", {})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "IMAGE_REQUIRED")
        self.assertEqual(payload["error"]["field"], "image")

    def test_ocr_error_mapping(self):
        self.fake.result = photo_schedule.PhotoScheduleError(
            "照片识别失败：测试错误", "OCR_FAILED", status=502
        )
        status, payload = self.request("POST", "/api/course-photo/ocr", {"imageDataUrl": PNG_DATA_URL})
        self.assertEqual(status, 502)
        self.assertEqual(payload["error"]["code"], "OCR_FAILED")

    def test_import_merge_overwrite_and_validation(self):
        status, _ = self.request(
            "POST",
            "/api/courses",
            {"name": "已有课程", "weekday": 1, "start": "08:00", "end": "09:40"},
        )
        self.assertEqual(status, 201)
        courses = [
            {"name": "高等数学", "weekday": 1, "start": "08:00", "end": "09:40",
             "location": "东九A101", "teacher": "李老师"},
            {"name": "大学英语", "weekday": 3, "start": "10:00", "end": "11:40"},
        ]
        status, payload = self.request(
            "POST", "/api/course-photo/import", {"courses": courses, "mode": "merge"}
        )
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["imported"], 2)
        self.assertEqual(payload["data"]["skipped"], 0)
        self.assertEqual(payload["data"]["total"], 3)
        state = self.store.snapshot()
        self.assertEqual([item["name"] for item in state["courses"]], ["已有课程", "高等数学", "大学英语"])
        self.assertEqual(state["courses"][0]["source"], "manual")
        self.assertTrue(all(item["source"] == "import" for item in state["courses"][1:]))
        self.assertTrue(state["meta"]["lastImportAt"])

        # Duplicate existing keys are skipped in merge mode.
        status, payload = self.request(
            "POST", "/api/course-photo/import", {"courses": courses, "mode": "merge"}
        )
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["imported"], 0)
        self.assertEqual(payload["data"]["skipped"], 2)
        self.assertEqual(payload["data"]["total"], 3)

        # Overwrite replaces all existing courses and de-dupes incoming rows.
        incoming = [
            {"name": "新课程", "weekday": 2, "start": "14:00", "end": "15:40"},
            {"name": "新课程", "weekday": 2, "start": "14:00", "end": "15:40"},
        ]
        status, payload = self.request(
            "POST", "/api/course-photo/import", {"courses": incoming, "mode": "overwrite"}
        )
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["imported"], 1)
        self.assertEqual(payload["data"]["total"], 1)
        state = self.store.snapshot()
        self.assertEqual(len(state["courses"]), 1)
        self.assertEqual(state["courses"][0]["name"], "新课程")
        self.assertEqual(state["courses"][0]["source"], "import")

        bad = [{"name": "坏课程", "weekday": 9, "start": "08:00", "end": "09:40"}]
        status, payload = self.request(
            "POST", "/api/course-photo/import", {"courses": bad, "mode": "merge"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "courses")
        status, payload = self.request(
            "POST", "/api/course-photo/import", {"courses": incoming, "mode": "replace"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "mode")


if __name__ == "__main__":
    unittest.main()
