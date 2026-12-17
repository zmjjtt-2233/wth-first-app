"""smartcourse 课表导入：HUST 统一认证（CAS）+ 超星/学习通课表读取。

凭据只在请求处理期间使用，不写入日志、数据文件或磁盘；内存会话只保留
CookieJar 与解析后的课表预览，并设置过期时间。
"""
from __future__ import annotations

import base64
import copy
import html as html_lib
import json
import re
import secrets
import socket
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from http.cookiejar import CookieJar

from validators import ValidationError, validate_course

CAS_BASE = "https://pass.hust.edu.cn"
SERVICE_URL = "http://smartcourse.hust.edu.cn/fyportal-smartcourse/sso/hust"
DEFAULT_LOGIN_URL = f"{CAS_BASE}/cas/login?service={urllib.parse.quote(SERVICE_URL, safe='')}"
CAS_RSA_URL = f"{CAS_BASE}/cas/rsa"
CAS_CODE_URL = f"{CAS_BASE}/cas/code"
KB_LESSONS_URL = "https://kb.chaoxing.com/pc/curriculum/getMyLessons"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

SESSION_TTL_SECONDS = 600
MAX_RESPONSE_BYTES = 4 * 1024 * 1024

# 学校实际作息优先取 lessonTimeConfigArray；缺失时使用计划中的固定节次表。
FIXED_SLOTS = [
    ("08:00", "09:40"),
    ("10:00", "11:40"),
    ("14:00", "15:40"),
    ("16:00", "17:40"),
    ("19:00", "20:40"),
]

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
RANGE_RE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–—~]\s*(\d{1,2}):(\d{2})")


class SmartCourseError(Exception):
    """可读的导入错误；status 供 API 层映射 HTTP 状态码。"""

    def __init__(self, message: str, code: str = "SMARTCOURSE_ERROR", field: str | None = None, status: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.field = field
        self.status = status


# ---------------------------------------------------------------------------
# 纯工具函数
# ---------------------------------------------------------------------------
def _strip_tags(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html_lib.unescape(text)).strip()


def _clean_text(value, max_len: int = 120) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        value = " ".join(str(v) for v in value if v)
    text = html_lib.unescape(str(value))
    text = unicodedata.normalize("NFKC", text).strip()
    text = re.sub(r"\s+", " ", text)
    return text[:max_len]


def normalize_key_text(value) -> str:
    return _clean_text(value).lower()


def course_key(course: dict) -> str:
    return "|".join(
        [
            normalize_key_text(course.get("name")),
            str(course.get("weekday")),
            normalize_key_text(course.get("start")),
            normalize_key_text(course.get("end")),
        ]
    )


def merge_courses(existing: list[dict], incoming: list[dict]) -> list[dict]:
    """合并：保留现有课程，跳过与现有课程（或本次导入内）重复的项。"""
    seen = {course_key(item) for item in existing}
    merged = list(existing)
    for item in incoming:
        key = course_key(item)
        if key in seen:
            continue
        merged.append(item)
        seen.add(key)
    return merged


def _to_hhmm(value) -> str | None:
    text = str(value or "").strip()
    match = TIME_RE.match(text)
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def _parse_section_times(config) -> list[tuple[str, str]]:
    """lessonTimeConfigArray（["8:00-8:50", ...] 或对象数组）→ 每节 (start, end)。"""
    result: list[tuple[str, str]] = []
    if not isinstance(config, (list, tuple)):
        return result
    for item in config:
        if isinstance(item, str):
            match = RANGE_RE.search(item)
            if match:
                start = _to_hhmm(f"{match.group(1)}:{match.group(2)}")
                end = _to_hhmm(f"{match.group(3)}:{match.group(4)}")
                if start and end and start < end:
                    result.append((start, end))
            continue
        if isinstance(item, dict):
            start_raw = item.get("startTime") or item.get("start_time") or item.get("start") or item.get("beginTime")
            end_raw = item.get("endTime") or item.get("end_time") or item.get("end") or item.get("finishTime")
            if isinstance(start_raw, str) and "-" in start_raw and not end_raw:
                match = RANGE_RE.search(start_raw)
                if match:
                    start_raw = f"{match.group(1)}:{match.group(2)}"
                    end_raw = f"{match.group(3)}:{match.group(4)}"
            start = _to_hhmm(start_raw)
            end = _to_hhmm(end_raw)
            if start and end and start < end:
                result.append((start, end))
    return result


def _period_times(begin: int, length: int, section_times: list[tuple[str, str]]) -> tuple[str, str] | None:
    if begin < 1:
        return None
    length = max(1, int(length or 1))
    if section_times and begin <= len(section_times):
        start = section_times[begin - 1][0]
        end_index = min(begin + length - 1, len(section_times)) - 1
        end = section_times[end_index][1]
        if start < end:
            return start, end
    slot_start = (begin - 1) // 2
    slot_end = (begin + length - 2) // 2
    if slot_start >= len(FIXED_SLOTS):
        return None
    start = FIXED_SLOTS[slot_start][0]
    end = FIXED_SLOTS[min(slot_end, len(FIXED_SLOTS) - 1)][1]
    return (start, end) if start < end else None


def _as_int(value, default=None):
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return default


def parse_timetable(payload: dict) -> dict:
    """解析学习通/超星课表响应 → {count, lessonsCount, courses}。

    兼容两种结构：
      - {"result": 1, "data": {"curriculum": {...}, "lessonArray": [...]}}
      - 直接 {"curriculum": {...}, "lessonArray": [...]}
    """
    if not isinstance(payload, dict):
        raise SmartCourseError("未识别到课表格式", "TIMETABLE_NOT_FOUND", status=422)
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    lessons = data.get("lessonArray")
    if not isinstance(lessons, list):
        lessons = data.get("lessons") if isinstance(data.get("lessons"), list) else None
    if not isinstance(lessons, list):
        raise SmartCourseError("未识别到课表格式", "TIMETABLE_NOT_FOUND", status=422)
    curriculum = data.get("curriculum") if isinstance(data.get("curriculum"), dict) else {}
    section_times = _parse_section_times(
        curriculum.get("lessonTimeConfigArray") or data.get("lessonTimeConfigArray")
    )

    courses: list[dict] = []
    seen: set[str] = set()
    for lesson in lessons:
        if not isinstance(lesson, dict):
            continue
        name = _clean_text(
            lesson.get("name")
            or lesson.get("courseName")
            or lesson.get("displayCourseName")
            or lesson.get("title"),
            60,
        )
        if not name:
            continue
        weekday = _as_int(lesson.get("dayOfWeek") or lesson.get("weekday") or lesson.get("day"))
        if weekday is None or weekday < 1 or weekday > 7:
            continue

        start_raw = lesson.get("startTime") or lesson.get("start_time") or lesson.get("start")
        end_raw = lesson.get("endTime") or lesson.get("end_time") or lesson.get("end")
        start, end = _to_hhmm(start_raw), _to_hhmm(end_raw)
        if not (start and end and start < end):
            begin = _as_int(
                lesson.get("beginNumber")
                or lesson.get("begin")
                or lesson.get("startSection")
                or lesson.get("sectionStart")
            )
            length = _as_int(lesson.get("length") or lesson.get("periodCount") or lesson.get("sectionCount"), 2)
            if begin is None:
                continue
            times = _period_times(begin, length or 2, section_times)
            if not times:
                continue
            start, end = times

        location = _clean_text(
            lesson.get("location") or lesson.get("room") or lesson.get("classroom") or lesson.get("onlineLocation"),
            120,
        )
        teacher = _clean_text(
            lesson.get("teacherName") or lesson.get("teacher") or lesson.get("teacherNames"),
            120,
        )
        course = {
            "name": name,
            "weekday": weekday,
            "start": start,
            "end": end,
            "location": location,
            "teacher": teacher,
            "note": "",
        }
        key = course_key(course)
        if key in seen:
            continue
        seen.add(key)
        courses.append(course)

    if not courses:
        raise SmartCourseError("未识别到课表课程", "TIMETABLE_NOT_FOUND", status=422)
    courses.sort(key=lambda item: (item["weekday"], item["start"], item["end"], normalize_key_text(item["name"])))
    unique_names = {normalize_key_text(item["name"]) for item in courses}
    return {"courses": courses, "count": len(unique_names), "lessonsCount": len(courses)}


# ---------------------------------------------------------------------------
# RSA（CAS 页面使用 JSEncrypt，PKCS#1 v1.5）
# ---------------------------------------------------------------------------
def _der_read(data: bytes, pos: int) -> tuple[int, bytes, int]:
    if pos + 2 > len(data):
        raise ValueError("DER 数据不完整")
    tag = data[pos]
    pos += 1
    first = data[pos]
    pos += 1
    if first & 0x80:
        length_bytes = first & 0x7F
        if length_bytes == 0 or pos + length_bytes > len(data):
            raise ValueError("DER 长度无效")
        length = int.from_bytes(data[pos : pos + length_bytes], "big")
        pos += length_bytes
    else:
        length = first
    if pos + length > len(data):
        raise ValueError("DER 长度越界")
    return tag, data[pos : pos + length], pos + length


def parse_public_key(public_key: str) -> tuple[int, int]:
    """解析 base64/PEM 的 RSA 公钥（SubjectPublicKeyInfo 或 PKCS#1），返回 (n, e)。"""
    if not isinstance(public_key, str) or not public_key.strip():
        raise SmartCourseError("无法获取登录公钥，请稍后重试", "LOGIN_FAILED")
    cleaned = re.sub(r"-----BEGIN [A-Z ]+-----|-----END [A-Z ]+-----|\s+", "", public_key)
    try:
        der = base64.b64decode(cleaned, validate=True)
    except Exception as exc:
        raise SmartCourseError("登录公钥格式无效", "LOGIN_FAILED") from exc
    try:
        tag, content, _ = _der_read(der, 0)
        if tag != 0x30:
            raise ValueError("不是 SEQUENCE")
        pos = 0
        children = []
        while pos < len(content):
            child_tag, child_value, pos = _der_read(content, pos)
            children.append((child_tag, child_value))
        # PKCS#1: SEQUENCE { INTEGER n, INTEGER e }
        if len(children) >= 2 and children[0][0] == 0x02 and children[1][0] == 0x02:
            n = int.from_bytes(children[0][1], "big")
            e = int.from_bytes(children[1][1], "big")
            return n, e
        # SubjectPublicKeyInfo: SEQUENCE { AlgorithmIdentifier, BIT STRING { RSAPublicKey } }
        for child_tag, child_value in children:
            if child_tag != 0x03 or not child_value:
                continue
            inner = child_value[1:]  # 首字节为 unused bits 数
            tag2, content2, _ = _der_read(inner, 0)
            if tag2 != 0x30:
                continue
            first_tag, n_bytes, p2 = _der_read(content2, 0)
            second_tag, e_bytes, _ = _der_read(content2, p2)
            if first_tag == 0x02 and second_tag == 0x02:
                return int.from_bytes(n_bytes, "big"), int.from_bytes(e_bytes, "big")
    except Exception as exc:
        raise SmartCourseError("登录公钥解析失败", "LOGIN_FAILED") from exc
    raise SmartCourseError("登录公钥解析失败", "LOGIN_FAILED")


def rsa_encrypt(text: str, public_key: str) -> str:
    n, e = parse_public_key(public_key)
    message = str(text).encode("utf-8")
    size = (n.bit_length() + 7) // 8
    if len(message) > size - 11:
        raise SmartCourseError("输入内容过长，无法完成加密", "LOGIN_FAILED")
    padding_len = size - len(message) - 3
    padding = bytes(secrets.randbelow(255) + 1 for _ in range(padding_len))
    block = b"\x00\x02" + padding + b"\x00" + message
    encrypted = pow(int.from_bytes(block, "big"), e, n)
    return base64.b64encode(encrypted.to_bytes(size, "big")).decode("ascii")


# ---------------------------------------------------------------------------
# 会话与服务
# ---------------------------------------------------------------------------
@dataclass
class _Session:
    id: str
    opener: object
    created_at: float
    expires_at: float
    login_url: str = DEFAULT_LOGIN_URL
    form_action: str = ""
    hidden: dict = field(default_factory=dict)
    preview: dict | None = None
    logged_in: bool = False


def _new_opener():
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", UA)]
    return opener


def _read_body(response, limit: int = MAX_RESPONSE_BYTES) -> bytes:
    data = response.read(limit + 1)
    if len(data) > limit:
        raise SmartCourseError("smartcourse 返回内容过大", "UPSTREAM_ERROR", status=502)
    return data


def _decode_html(data: bytes) -> str:
    for encoding in ("utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _extract_error_text(html: str) -> str:
    for pattern in (
        r'id=["\']errormsg["\'][^>]*>(.*?)</(?:div|p|span)>',
        r'id=["\']errormsghide["\'][^>]*>(.*?)</(?:div|p|span)>',
    ):
        match = re.search(pattern, html or "", re.S | re.I)
        if match:
            text = _strip_tags(match.group(1))
            if text:
                return text
    text = _strip_tags(html or "")
    for phrase in ("验证码错误", "验证码不正确", "用户名或密码错误", "密码错误", "账号已锁定", "登录失败"):
        if phrase in text:
            return phrase
    return ""


def _classify_login_error(html: str) -> SmartCourseError:
    text = _extract_error_text(html)
    if "验证码" in text:
        return SmartCourseError("验证码错误或已过期，请刷新验证码后重试", "CAPTCHA_INVALID", "captcha")
    if "锁定" in text:
        return SmartCourseError("账号已被锁定，请稍后再试或联系学校信息中心", "ACCOUNT_LOCKED")
    if any(word in text for word in ("密码", "学号", "账号")):
        return SmartCourseError("学号或密码错误，请检查后重试", "INVALID_CREDENTIALS", "password")
    if text:
        return SmartCourseError(f"登录失败：{text}", "LOGIN_FAILED")
    return SmartCourseError("登录失败，请检查学号、密码和验证码后重试", "LOGIN_FAILED")


class SmartCourseService:
    """进程内会话管理。可注入 opener_factory / timetable_fetcher / clock 方便测试。"""

    def __init__(self, opener_factory=None, timetable_fetcher=None, clock=None, ttl_seconds: int = SESSION_TTL_SECONDS):
        self._opener_factory = opener_factory or _new_opener
        self._timetable_fetcher = timetable_fetcher
        self._clock = clock or time.time
        self.ttl_seconds = ttl_seconds
        self._sessions: dict[str, _Session] = {}
        self._lock = threading.RLock()

    # ---- session helpers ---------------------------------------------------
    def _purge_locked(self, now: float) -> None:
        expired = [sid for sid, session in self._sessions.items() if session.expires_at <= now]
        for sid in expired:
            self._sessions.pop(sid, None)

    def _new_session_locked(self, now: float) -> _Session:
        session = _Session(
            id=uuid.uuid4().hex,
            opener=self._opener_factory(),
            created_at=now,
            expires_at=now + self.ttl_seconds,
        )
        self._sessions[session.id] = session
        return session

    def _find_session(self, session_id: str | None) -> _Session | None:
        if not session_id:
            return None
        now = self._clock()
        with self._lock:
            self._purge_locked(now)
            session = self._sessions.get(session_id)
            if session is None:
                return None
            if session.expires_at <= now:
                self._sessions.pop(session_id, None)
                return None
            return session

    def _require_session(self, session_id: str | None) -> _Session:
        session = self._find_session(session_id)
        if session is None:
            raise SmartCourseError("登录会话已过期，请重新获取验证码并登录", "SESSION_EXPIRED", "sessionId")
        return session

    # ---- HTTP helpers ------------------------------------------------------
    def _open(self, opener, request, timeout: int = 15):
        try:
            return opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as exc:
            raise SmartCourseError(f"smartcourse 返回错误（HTTP {exc.code}）", "UPSTREAM_ERROR", status=502) from exc
        except (TimeoutError, socket.timeout) as exc:
            raise SmartCourseError("连接 smartcourse 超时，请稍后重试", "NETWORK_TIMEOUT", status=502) from exc
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (TimeoutError, socket.timeout)):
                raise SmartCourseError("连接 smartcourse 超时，请稍后重试", "NETWORK_TIMEOUT", status=502) from exc
            raise SmartCourseError("无法连接 smartcourse，请检查网络后重试", "NETWORK_ERROR", status=502) from exc
        except OSError as exc:
            raise SmartCourseError("连接 smartcourse 失败，请检查网络后重试", "NETWORK_ERROR", status=502) from exc

    def _load_login_page(self, session: _Session) -> str:
        request = urllib.request.Request(
            session.login_url,
            headers={"Accept": "text/html,application/xhtml+xml", "Referer": CAS_BASE + "/"},
            method="GET",
        )
        response = self._open(session.opener, request)
        try:
            html_text = _decode_html(_read_body(response))
            final_url = response.geturl()
        finally:
            response.close()
        form_match = re.search(r"<form\b[^>]*id=[\"']loginForm[\"'][^>]*>(.*?)</form>", html_text, re.S | re.I)
        form_html = form_match.group(1) if form_match else html_text
        form_tag_match = re.search(r"<form\b[^>]*>", html_text, re.I)
        action = None
        if form_match:
            action_match = re.search(r"action=[\"']([^\"']+)[\"']", form_tag_match.group(0), re.I) if form_tag_match else None
            if action_match:
                action = html_lib.unescape(action_match.group(1))
        hidden: dict[str, str] = {}
        for input_tag in re.findall(r"<input\b[^>]*>", form_html, re.I):
            if not re.search(r"type=[\"']hidden[\"']", input_tag, re.I):
                continue
            name_match = re.search(r"name=[\"']([^\"']+)[\"']", input_tag, re.I)
            if not name_match:
                continue
            value_match = re.search(r"value=[\"']([^\"']*)[\"']", input_tag, re.I)
            hidden[html_lib.unescape(name_match.group(1))] = html_lib.unescape(value_match.group(1) if value_match else "")
        if not hidden.get("lt") and not hidden.get("execution"):
            raise SmartCourseError("smartcourse 登录页格式未识别，无法登录", "LOGIN_PAGE_ERROR", status=502)
        session.login_url = final_url or session.login_url
        session.form_action = urllib.parse.urljoin(session.login_url, action) if action else session.login_url
        session.hidden = hidden
        return html_text

    def get_captcha(self, session_id: str | None = None) -> dict:
        now = self._clock()
        with self._lock:
            self._purge_locked(now)
            session = self._sessions.get(session_id) if session_id else None
            if session is None:
                session = self._new_session_locked(now)
            else:
                session.expires_at = now + self.ttl_seconds
        html_text = self._load_login_page(session)
        # 验证码相对登录页 /cas/login 解析
        captcha_url = urllib.parse.urljoin(session.login_url, "code")
        sep = "&" if "?" in captcha_url else "?"
        captcha_url = f"{captcha_url}{sep}ts={int(now * 1000)}"
        request = urllib.request.Request(
            captcha_url,
            headers={"Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8", "Referer": session.login_url},
            method="GET",
        )
        response = self._open(session.opener, request)
        try:
            image_bytes = _read_body(response, 2 * 1024 * 1024)
            content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        finally:
            response.close()
        if len(image_bytes) < 16 or not content_type.startswith("image/"):
            raise SmartCourseError("获取验证码失败，请重试", "CAPTCHA_FETCH_FAILED", status=502)
        if image_bytes[:6] in (b"GIF87a", b"GIF89a"):
            mime = "image/gif"
        elif image_bytes[:8] == b"\x89PNG\r\n\x1a\n":
            mime = "image/png"
        elif image_bytes[:2] == b"\xff\xd8":
            mime = "image/jpeg"
        else:
            mime = content_type
        image_data_url = f"data:{mime};base64,{base64.b64encode(image_bytes).decode('ascii')}"
        with self._lock:
            session.expires_at = self._clock() + self.ttl_seconds
        return {"sessionId": session.id, "imageDataUrl": image_data_url}

    # ---- login -------------------------------------------------------------
    def _fetch_rsa_key(self, session: _Session) -> str:
        rsa_url = urllib.parse.urljoin(session.form_action or session.login_url, "rsa")
        request = urllib.request.Request(
            rsa_url,
            data=b"",
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": session.login_url,
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            },
            method="POST",
        )
        response = self._open(session.opener, request)
        try:
            body = _read_body(response)
        finally:
            response.close()
        try:
            payload = json.loads(body.decode("utf-8"))
            public_key = payload.get("publicKey")
        except Exception as exc:
            raise SmartCourseError("获取登录公钥失败，请重试", "LOGIN_FAILED", status=502) from exc
        if not isinstance(public_key, str) or not public_key:
            raise SmartCourseError("获取登录公钥失败，请重试", "LOGIN_FAILED", status=502)
        return public_key

    def login(self, session_id: str, student_id: str, password: str, captcha: str) -> dict:
        if not isinstance(student_id, str) or not student_id.strip():
            raise SmartCourseError("请填写学号/工号", "VALIDATION_ERROR", "studentId")
        if not isinstance(password, str) or not password:
            raise SmartCourseError("请填写密码", "VALIDATION_ERROR", "password")
        if not isinstance(captcha, str) or not captcha.strip():
            raise SmartCourseError("请填写验证码", "VALIDATION_ERROR", "captcha")
        session = self._require_session(session_id)
        if not session.hidden:
            # 未获取过验证码时直接登录没有 lt/execution，先取一次登录页
            self._load_login_page(session)

        public_key = self._fetch_rsa_key(session)
        encrypted_user = rsa_encrypt(student_id.strip(), public_key)
        encrypted_password = rsa_encrypt(password, public_key)

        fields = {key: value for key, value in session.hidden.items() if key not in ("un", "pd")}
        fields.update(
            {
                "ul": encrypted_user,
                "pl": encrypted_password,
                "code": captcha.strip(),
                "lt": session.hidden.get("lt") or fields.get("lt", ""),
                "execution": session.hidden.get("execution") or fields.get("execution", "e1s1"),
                "_eventId": "submit",
                "rsa": fields.get("rsa", ""),
            }
        )
        body = urllib.parse.urlencode(fields).encode("utf-8")
        request = urllib.request.Request(
            session.form_action or session.login_url,
            data=body,
            headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": session.login_url,
                "Origin": CAS_BASE,
            },
            method="POST",
        )
        response = self._open(session.opener, request)
        try:
            final_url = response.geturl()
            login_html = _decode_html(_read_body(response))
        finally:
            response.close()

        # 登录失败时 CAS 会停在 /cas/login 并渲染错误信息
        if "/cas/login" in urllib.parse.urlparse(final_url).path or "pass.hust.edu.cn/cas/login" in final_url:
            raise _classify_login_error(login_html)
        error_text = _extract_error_text(login_html)
        if error_text and not (final_url and "smartcourse" in urllib.parse.urlparse(final_url).netloc):
            raise _classify_login_error(login_html)

        if self._timetable_fetcher is not None:
            payload = self._timetable_fetcher(session.opener, final_url, login_html)
        else:
            payload = self._fetch_timetable_payload(session.opener, final_url, login_html)
        preview = parse_timetable(payload)
        with self._lock:
            session.preview = preview
            session.logged_in = True
            session.expires_at = self._clock() + self.ttl_seconds
        return {"sessionId": session.id, "preview": copy.deepcopy(preview)}

    # ---- timetable ---------------------------------------------------------
    def _post_schedule(self, opener, url: str, week: int | None = None):
        data = urllib.parse.urlencode({"week": week}).encode("utf-8") if week else b""
        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": "https://smartcourse.hust.edu.cn/",
            },
            method="POST",
        )
        response = self._open(opener, request)
        try:
            final_url = response.geturl()
            body = _read_body(response)
            content_type = (response.headers.get("Content-Type") or "").lower()
        finally:
            response.close()
        if "passport2.chaoxing.com" in final_url or "login" in final_url and "getMyLessons" not in final_url:
            return None
        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        return payload

    def _fetch_kb_payload(self, opener, url: str) -> dict | None:
        first = self._post_schedule(opener, url)
        if not isinstance(first, dict) or first.get("result") != 1:
            return None
        first_data = first.get("data") if isinstance(first.get("data"), dict) else {}
        curriculum = first_data.get("curriculum") if isinstance(first_data.get("curriculum"), dict) else {}
        max_week = _as_int(curriculum.get("maxWeek"), 25) or 25
        max_week = max(1, min(max_week, 30))
        lessons_all: list = []
        empty_streak = 0
        for week in range(1, max_week + 1):
            payload = self._post_schedule(opener, url, week)
            if not isinstance(payload, dict) or payload.get("result") != 1:
                break
            data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
            week_lessons = data.get("lessonArray") or []
            if not isinstance(week_lessons, list):
                week_lessons = []
            if not week_lessons:
                empty_streak += 1
                if empty_streak >= 4:
                    break
                continue
            empty_streak = 0
            lessons_all.extend(week_lessons)
        if not lessons_all:
            lessons_all = first_data.get("lessonArray") or []
        return {
            "result": 1,
            "data": {"curriculum": curriculum, "lessonArray": lessons_all},
        }

    def _fetch_timetable_payload(self, opener, page_url: str, page_html: str) -> dict:
        candidates: list[str] = []
        base_match = re.search(r"https_i\s*=\s*[\"']([^\"']+)[\"']", page_html or "")
        if base_match:
            base = base_match.group(1).rstrip("/")
            if base:
                candidates.append(base + "/pc/curriculum/getMyLessons")
        if KB_LESSONS_URL not in candidates:
            candidates.append(KB_LESSONS_URL)

        last_network_error: SmartCourseError | None = None
        for url in candidates:
            try:
                payload = self._fetch_kb_payload(opener, url)
            except SmartCourseError as exc:
                last_network_error = exc
                continue
            if payload is not None:
                return payload
        if last_network_error is not None:
            raise SmartCourseError(
                "未识别到课表：当前 smartcourse 门户没有提供课表数据；请确认在校园网内登录，或改用手动添加课程。",
                "TIMETABLE_NOT_FOUND",
                status=422,
            )
        raise SmartCourseError(
            "未识别到课表：当前 smartcourse 门户没有提供课表数据；请确认在校园网内登录，或改用手动添加课程。",
            "TIMETABLE_NOT_FOUND",
            status=422,
        )

    # ---- preview / import / cancel -----------------------------------------
    def get_preview(self, session_id: str) -> dict:
        session = self._require_session(session_id)
        if not session.preview or not session.preview.get("courses"):
            raise SmartCourseError("尚未识别到课表，请先登录并读取课表", "NO_PREVIEW", "sessionId")
        return copy.deepcopy(session.preview)

    def preview_courses(self, session_id: str) -> list[dict]:
        preview = self.get_preview(session_id)
        courses = preview.get("courses") or []
        validated = []
        for index, item in enumerate(courses):
            try:
                validated.append(validate_course(item, source="import"))
            except ValidationError as exc:
                raise SmartCourseError(f"课表第 {index + 1} 条数据无效：{exc.message}", "IMPORT_ERROR", exc.field) from exc
        return validated

    def destroy(self, session_id: str | None) -> bool:
        if not session_id:
            return False
        with self._lock:
            self._purge_locked(self._clock())
            return self._sessions.pop(session_id, None) is not None

    def cancel(self, session_id: str | None) -> dict:
        return {"cancelled": self.destroy(session_id)}
