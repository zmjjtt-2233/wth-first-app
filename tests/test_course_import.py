"""P7 tests: smartcourse timetable parsing, merge/dedupe and API import."""
import base64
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
from api import Api  # noqa: E402
from smartcourse import (  # noqa: E402
    SmartCourseError,
    SmartCourseService,
    course_key,
    merge_courses,
    parse_public_key,
    parse_timetable,
    rsa_encrypt,
)
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "smartcourse_timetable.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
GIF_BYTES = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")
LOGIN_HTML = """
<html><body>
<form id="loginForm" action="/cas/login?service=http%3A%2F%2Fsmartcourse.hust.edu.cn%2Ffyportal-smartcourse%2Fsso%2Fhust" method="post">
  <input type="hidden" id="ua" name="ua"/>
  <input type="hidden" id="visitorId" name="visitorId"/>
  <input type="hidden" id="rsa" name="rsa"/>
  <input type="hidden" id="ul" name="ul"/>
  <input type="hidden" id="pl" name="pl"/>
  <input type="hidden" name="code" id="code2">
  <input type="hidden" name="phoneCode" id="phoneCode2">
  <input type="hidden" id="lt" name="lt" value="LT-test-123" />
  <input type="hidden" name="execution" value="e1s1" />
  <input type="hidden" name="_eventId" value="submit" />
</form>
</body></html>
"""


def _der_len(length: int) -> bytes:
    if length < 0x80:
        return bytes([length])
    raw = length.to_bytes((length.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(raw)]) + raw


def _der_int(value: int) -> bytes:
    raw = value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big")
    if raw[0] & 0x80:
        raw = b"\x00" + raw
    return b"\x02" + _der_len(len(raw)) + raw


def make_public_key(n: int, e: int = 65537) -> str:
    body = _der_int(n) + _der_int(e)
    der = b"\x30" + _der_len(len(body)) + body  # PKCS#1 RSAPublicKey
    return base64.b64encode(der).decode("ascii")


class FakeHeaders(dict):
    def get(self, key, default=None):
        for name, value in self.items():
            if name.lower() == str(key).lower():
                return value
        return default


class FakeResponse:
    def __init__(self, body=b"", url="", headers=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self._body = body
        self._url = url
        self.headers = FakeHeaders(headers or {})

    def geturl(self):
        return self._url

    def read(self, amount=-1):
        if amount is None or amount < 0:
            data, self._body = self._body, b""
            return data
        data, self._body = self._body[:amount], self._body[amount:]
        return data

    def close(self):
        pass


class FakeOpener:
    def __init__(self, answers):
        self.answers = list(answers)
        self.requests = []

    def open(self, request, timeout=None):
        self.requests.append(request)
        if not self.answers:
            raise AssertionError(f"unexpected HTTP request: {request.full_url}")
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def _success_answers(public_key: str, login_response_url="https://smartcourse.hust.edu.cn/i-smartcourse/base"):
    return [
        FakeResponse(LOGIN_HTML, url="https://pass.hust.edu.cn/cas/login?service=x"),
        FakeResponse(GIF_BYTES, url="https://pass.hust.edu.cn/cas/code?ts=1", headers={"Content-Type": "image/gif"}),
        FakeResponse(json.dumps({"publicKey": public_key}).encode("utf-8"), url="https://pass.hust.edu.cn/cas/rsa",
                     headers={"Content-Type": "application/json"}),
        FakeResponse("<html><body>智能课程平台首页 https_i='http://i.smartcourse.hust.edu.cn'</body></html>",
                     url=login_response_url, headers={"Content-Type": "text/html; charset=utf-8"}),
    ]


class TimetableParsingTests(unittest.TestCase):
    def test_fixture_counts_unique_names_and_lessons(self):
        preview = parse_timetable(FIXTURE)
        self.assertEqual(preview["count"], 3)
        self.assertEqual(preview["lessonsCount"], 4)
        courses = preview["courses"]
        self.assertEqual(len(courses), 4)
        self.assertEqual(courses[0]["name"], "高等数学A")
        self.assertEqual(courses[0]["weekday"], 1)
        self.assertEqual(courses[0]["start"], "08:00")
        self.assertEqual(courses[0]["end"], "09:40")
        self.assertEqual(courses[0]["location"], "教三 201")
        self.assertEqual(courses[0]["teacher"], "王老师")
        self.assertEqual(courses[1]["name"], "大学英语")
        self.assertEqual(courses[1]["weekday"], 2)
        self.assertEqual(courses[1]["start"], "10:00")
        self.assertEqual(courses[1]["end"], "11:40")
        self.assertEqual(courses[2]["name"], "高等数学A")
        self.assertEqual(courses[2]["weekday"], 3)
        self.assertEqual(courses[2]["start"], "16:00")
        self.assertEqual(courses[2]["end"], "17:40")
        self.assertEqual(courses[3]["name"], "数据结构")
        self.assertEqual(courses[3]["weekday"], 4)
        self.assertEqual(courses[3]["start"], "14:00")
        self.assertEqual(courses[3]["end"], "15:40")

    def test_fixed_period_fallback_without_time_config(self):
        payload = {
            "data": {
                "curriculum": {},
                "lessonArray": [
                    {"name": "课程一", "dayOfWeek": 1, "beginNumber": 1, "length": 2},
                    {"name": "课程二", "dayOfWeek": 2, "beginNumber": 3, "length": 2},
                    {"name": "课程三", "dayOfWeek": 3, "beginNumber": 5, "length": 2},
                    {"name": "课程四", "dayOfWeek": 4, "beginNumber": 7, "length": 2},
                    {"name": "课程五", "dayOfWeek": 5, "beginNumber": 9, "length": 2},
                ],
            }
        }
        courses = parse_timetable(payload)["courses"]
        self.assertEqual(
            [(c["start"], c["end"]) for c in courses],
            [
                ("08:00", "09:40"),
                ("10:00", "11:40"),
                ("14:00", "15:40"),
                ("16:00", "17:40"),
                ("19:00", "20:40"),
            ],
        )

    def test_direct_start_end_fields_supported(self):
        payload = {
            "lessonArray": [
                {
                    "title": "人工智能导论",
                    "weekday": "6",
                    "start": "9:00",
                    "end": "10:30",
                    "room": "东九 101",
                    "teacher": "赵老师",
                }
            ]
        }
        preview = parse_timetable(payload)
        self.assertEqual(preview["count"], 1)
        self.assertEqual(preview["lessonsCount"], 1)
        course = preview["courses"][0]
        self.assertEqual(course["weekday"], 6)
        self.assertEqual(course["start"], "09:00")
        self.assertEqual(course["end"], "10:30")
        self.assertEqual(course["location"], "东九 101")

    def test_invalid_payload_raises_timetable_not_found(self):
        for payload in ({}, {"data": {"lessonArray": []}}, {"data": {"lessonArray": "oops"}}):
            with self.assertRaises(SmartCourseError) as ctx:
                parse_timetable(payload)
            self.assertEqual(ctx.exception.code, "TIMETABLE_NOT_FOUND")
            self.assertEqual(ctx.exception.status, 422)

    def test_merge_skips_duplicate_key_normalized(self):
        existing = [
            {"name": "高等数学", "weekday": 1, "start": "08:00", "end": "09:40",
             "location": "A", "teacher": "王", "note": ""},
        ]
        incoming = [
            {"name": " 高等数学 ", "weekday": 1, "start": "08:00", "end": "09:40",
             "location": "B", "teacher": "李", "note": ""},
            {"name": "大学英语", "weekday": 2, "start": "10:00", "end": "11:40",
             "location": "C", "teacher": "张", "note": ""},
        ]
        merged = merge_courses(existing, incoming)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]["location"], "A")
        self.assertEqual(merged[1]["name"], "大学英语")
        self.assertNotEqual(course_key(existing[0]), course_key(merged[1]))

    def test_rsa_encrypt_uses_pkcs1_v15_block(self):
        n = (1 << 511) + 537  # 512-bit odd modulus, sufficient for a 6-byte message
        key = make_public_key(n)
        self.assertEqual(parse_public_key(key), (n, 65537))
        encrypted = rsa_encrypt("123456", key)
        raw = base64.b64decode(encrypted)
        self.assertEqual(len(raw), (n.bit_length() + 7) // 8)
        value = int.from_bytes(raw, "big")
        self.assertLess(value, n)
        self.assertNotIn(b"123456", raw)
        with self.assertRaises(SmartCourseError):
            rsa_encrypt("x" * 1000, key)
        with self.assertRaises(SmartCourseError):
            parse_public_key("not-a-key")


class SmartCourseServiceTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.public_key = make_public_key((1 << 511) + 537)

    def make_service(self, answers, timetable_fetcher=None):
        opener = FakeOpener(answers)
        service = SmartCourseService(
            opener_factory=lambda: opener,
            timetable_fetcher=timetable_fetcher or (lambda opener, url, html: FIXTURE),
            clock=lambda: self.now,
            ttl_seconds=600,
        )
        return service, opener

    def test_captcha_and_login_return_preview_without_credentials(self):
        service, opener = self.make_service(_success_answers(self.public_key))
        captcha = service.get_captcha()
        self.assertTrue(captcha["sessionId"])
        self.assertTrue(captcha["imageDataUrl"].startswith("data:image/gif;base64,"))
        self.assertEqual(len(opener.requests), 2)
        self.assertIn("/cas/code", opener.requests[1].full_url)

        result = service.login(captcha["sessionId"], "U202612345", "secret-pass", "abcd")
        self.assertEqual(result["sessionId"], captcha["sessionId"])
        self.assertEqual(result["preview"]["count"], 3)
        self.assertEqual(result["preview"]["lessonsCount"], 4)
        # Login request: encrypted ul/pl, captcha code, lt/execution, no plaintext credentials.
        login_request = opener.requests[3]
        self.assertEqual(login_request.get_method(), "POST")
        body = login_request.data.decode("utf-8")
        self.assertIn("ul=", body)
        self.assertIn("pl=", body)
        self.assertIn("code=abcd", body)
        self.assertIn("lt=LT-test-123", body)
        self.assertIn("execution=e1s1", body)
        self.assertNotIn("secret-pass", body)
        self.assertNotIn("U202612345", body)
        # Credentials are not retained in the in-memory session or preview.
        session = service._sessions[captcha["sessionId"]]
        self.assertIsNone(getattr(session, "password", None))
        self.assertNotIn("secret-pass", json.dumps(session.preview, ensure_ascii=False))
        self.assertNotIn("U202612345", json.dumps(session.preview, ensure_ascii=False))
        # Import preview is fully validated with import source.
        courses = service.preview_courses(captcha["sessionId"])
        self.assertEqual(len(courses), 4)
        self.assertTrue(all(item["source"] == "import" for item in courses))
        self.assertTrue(all(item["id"] for item in courses))
        # Import-time destroy clears the session.
        self.assertTrue(service.destroy(captcha["sessionId"]))
        self.assertFalse(service.destroy(captcha["sessionId"]))

    def test_login_captcha_error_and_password_error(self):
        # CAPTCHA error page stays on /cas/login.
        answers = _success_answers(self.public_key)[:3] + [
            FakeResponse(
                '<html><div id="errormsg">验证码错误</div></html>',
                url="https://pass.hust.edu.cn/cas/login?service=x",
            )
        ]
        service, _ = self.make_service(answers)
        captcha = service.get_captcha()
        with self.assertRaises(SmartCourseError) as ctx:
            service.login(captcha["sessionId"], "U202612345", "secret-pass", "bad-code")
        self.assertEqual(ctx.exception.code, "CAPTCHA_INVALID")
        self.assertEqual(ctx.exception.field, "captcha")
        # Session remains usable for a retry after refreshing the captcha.
        self.assertIn(captcha["sessionId"], service._sessions)

        answers = _success_answers(self.public_key)[:3] + [
            FakeResponse(
                '<html><div id="errormsg">用户名或密码错误</div></html>',
                url="https://pass.hust.edu.cn/cas/login?service=x",
            )
        ]
        service, _ = self.make_service(answers)
        captcha = service.get_captcha()
        with self.assertRaises(SmartCourseError) as ctx:
            service.login(captcha["sessionId"], "U202612345", "wrong-pass", "abcd")
        self.assertEqual(ctx.exception.code, "INVALID_CREDENTIALS")
        self.assertEqual(ctx.exception.field, "password")

    def test_session_expiry_and_missing_preview(self):
        service, _ = self.make_service(_success_answers(self.public_key))
        captcha = service.get_captcha()
        service.login(captcha["sessionId"], "U202612345", "secret-pass", "abcd")
        self.now += 601
        with self.assertRaises(SmartCourseError) as ctx:
            service.get_preview(captcha["sessionId"])
        self.assertEqual(ctx.exception.code, "SESSION_EXPIRED")

        answers = _success_answers(self.public_key)[:3] + [
            FakeResponse("<html></html>", url="https://smartcourse.hust.edu.cn/i-smartcourse/base"),
        ]
        service, _ = self.make_service(answers, timetable_fetcher=lambda *a: {"data": {}})
        captcha = service.get_captcha()
        with self.assertRaises(SmartCourseError) as ctx:
            service.login(captcha["sessionId"], "U202612345", "secret-pass", "abcd")
        self.assertEqual(ctx.exception.code, "TIMETABLE_NOT_FOUND")
        with self.assertRaises(SmartCourseError) as ctx:
            service.get_preview(captcha["sessionId"])
        self.assertEqual(ctx.exception.code, "NO_PREVIEW")


class FakeSmartCourse:
    def __init__(self):
        self.active = {"sess-1"}
        self.calls = []
        self.courses = [
            {"name": "高等数学", "weekday": 1, "start": "08:00", "end": "09:40",
             "location": "教三 201", "teacher": "王老师", "note": ""},
            {"name": "大学英语", "weekday": 2, "start": "10:00", "end": "11:40",
             "location": "教一 105", "teacher": "李老师", "note": ""},
        ]

    def get_captcha(self):
        self.calls.append(("captcha",))
        return {
            "sessionId": "sess-1",
            "imageDataUrl": "data:image/gif;base64," + base64.b64encode(GIF_BYTES).decode("ascii"),
        }

    def login(self, session_id, student_id, password, captcha):
        self.calls.append(("login", session_id, student_id, captcha))
        if password == "bad-password":
            raise SmartCourseError("学号或密码错误，请检查后重试", "INVALID_CREDENTIALS", "password")
        self.active.add(session_id)
        return {"sessionId": session_id, "preview": {"count": 2, "lessonsCount": 2, "courses": self.courses}}

    def preview_courses(self, session_id):
        if session_id not in self.active:
            raise SmartCourseError("登录会话已过期，请重新获取验证码并登录", "SESSION_EXPIRED", "sessionId")
        from validators import validate_course

        return [validate_course(item, source="import") for item in self.courses]

    def destroy(self, session_id):
        existed = session_id in self.active
        self.active.discard(session_id)
        return existed

    def cancel(self, session_id):
        return {"cancelled": self.destroy(session_id)}


class SmartCourseApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = make_tempdir()
        cls.store_path = Path(cls.tmp_dir) / "app-data.json"
        cls.store = Store(cls.store_path)
        cls.fake = FakeSmartCourse()
        cls.api = Api(cls.store, smartcourse=cls.fake)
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
        self.fake.active = {"sess-1"}
        self.fake.calls = []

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

    def create_course(self, payload=None):
        return self.request(
            "POST",
            "/api/courses",
            payload or {"name": "高等数学", "weekday": 1, "start": "08:00", "end": "09:40"},
        )

    def test_captcha_and_login_routes(self):
        status, payload = self.request("POST", "/api/smartcourse/captcha", {})
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["sessionId"], "sess-1")
        self.assertTrue(payload["data"]["imageDataUrl"].startswith("data:image/gif;base64,"))
        status, payload = self.request("GET", "/api/smartcourse/captcha")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["sessionId"], "sess-1")

        status, payload = self.request(
            "POST",
            "/api/smartcourse/login",
            {"sessionId": "sess-1", "studentId": "U202612345", "password": "secret-pass", "captcha": "abcd"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["preview"]["count"], 2)
        self.assertNotIn("secret-pass", json.dumps(payload, ensure_ascii=False))

        status, payload = self.request(
            "POST",
            "/api/smartcourse/login",
            {"sessionId": "sess-1", "studentId": "U202612345", "password": "bad-password", "captcha": "abcd"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "INVALID_CREDENTIALS")
        self.assertEqual(payload["error"]["field"], "password")

        status, payload = self.request("POST", "/api/smartcourse/login", {"password": "x"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "sessionId")

    def test_import_merge_skips_duplicates_and_marks_source(self):
        status, _ = self.create_course()
        self.assertEqual(status, 201)
        status, payload = self.request(
            "POST", "/api/smartcourse/import", {"sessionId": "sess-1", "mode": "merge"}
        )
        self.assertEqual(status, 200, payload)
        result = payload["data"]
        self.assertEqual(result["imported"], 1)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["mode"], "merge")
        state = self.store.snapshot()
        self.assertEqual(len(state["courses"]), 2)
        self.assertEqual(state["courses"][0]["source"], "manual")
        self.assertEqual(state["courses"][1]["name"], "大学英语")
        self.assertEqual(state["courses"][1]["source"], "import")
        self.assertTrue(state["meta"]["lastImportAt"])
        self.assertNotIn("sess-1", self.fake.active)
        disk_text = self.store_path.read_text(encoding="utf-8")
        self.assertNotIn("secret-pass", disk_text)
        self.assertNotIn("abcd", disk_text)

    def test_import_overwrite_replaces_all_and_clears_session(self):
        status, _ = self.create_course(
            {"name": "旧课程", "weekday": 5, "start": "08:00", "end": "09:40"}
        )
        self.assertEqual(status, 201)
        status, payload = self.request(
            "POST", "/api/smartcourse/import", {"sessionId": "sess-1", "mode": "overwrite"}
        )
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["imported"], 2)
        self.assertEqual(payload["data"]["total"], 2)
        names = [item["name"] for item in self.store.snapshot()["courses"]]
        self.assertEqual(names, ["高等数学", "大学英语"])
        self.assertTrue(all(item["source"] == "import" for item in self.store.snapshot()["courses"]))
        self.assertNotIn("sess-1", self.fake.active)

    def test_import_rejects_invalid_mode_and_expired_session(self):
        status, payload = self.request(
            "POST", "/api/smartcourse/import", {"sessionId": "sess-1", "mode": "replace"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "mode")
        self.fake.active.clear()
        status, payload = self.request(
            "POST", "/api/smartcourse/import", {"sessionId": "sess-1", "mode": "merge"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "SESSION_EXPIRED")

    def test_cancel_destroys_session(self):
        status, payload = self.request("POST", "/api/smartcourse/cancel", {"sessionId": "sess-1"})
        self.assertEqual(status, 200)
        self.assertTrue(payload["data"]["cancelled"])
        self.assertNotIn("sess-1", self.fake.active)


if __name__ == "__main__":
    unittest.main()
