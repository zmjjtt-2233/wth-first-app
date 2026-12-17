"""Photo timetable OCR helpers and text parser.

The OCR itself is performed by Windows' built-in OCR engine through
``ocr_timetable.ps1``.  Everything that turns the recognized text into
courses is pure Python so it can be tested without a Windows session.
"""
from __future__ import annotations

import base64
import binascii
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OCR_SCRIPT = Path(__file__).with_name("ocr_timetable.ps1")
MAX_IMAGE_BYTES = 8 * 1024 * 1024
OCR_TIMEOUT_SECONDS = 45

DATA_URL_RE = re.compile(
    r"^data:(image/(?:png|jpe?g|bmp|gif|webp));base64,(.+)$",
    re.IGNORECASE | re.DOTALL,
)

WEEKDAY_WORDS = {
    "一": 1,
    "二": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "日": 7,
    "天": 7,
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
}
WEEKDAY_RE = re.compile(r"(?:周|星期|礼拜)\s*([一二三四五六日天1-7])")
TIME_RANGE_RE = re.compile(
    r"(?<!\d)([01]?\d|2[0-3])\s*:\s*([0-5]\d)\s*[-–—−~～至到]\s*([01]?\d|2[0-3])\s*:\s*([0-5]\d)"
)
SECTION_RANGE_RE = re.compile(r"第?\s*(\d{1,2})\s*[-–—−~～至到]\s*(\d{1,2})\s*节")
SECTION_SINGLE_RE = re.compile(r"第\s*(\d{1,2})\s*节")
TEACHER_RE = re.compile(r"([\u4e00-\u9fff]{1,4}老师(?:[、,，/][\u4e00-\u9fff]{1,4}老师)*)$")
LOCATION_RE = re.compile(
    r"((?:主楼|教学楼|实验楼|综合楼|图书馆|体育馆|"
    r"[东西南北中主][一二三四五六七八九十\d]{0,3}(?:楼|馆|教)?[A-Za-z]{0,2}\d{2,4}|"
    r"[A-Za-z]?\d{3,4})(?:室)?)$"
)

PERIOD_TIMES = {
    1: ("08:00", "08:45"),
    2: ("08:55", "09:40"),
    3: ("10:00", "10:45"),
    4: ("10:55", "11:40"),
    5: ("14:00", "14:45"),
    6: ("14:55", "15:40"),
    7: ("16:00", "16:45"),
    8: ("16:55", "17:40"),
    9: ("19:00", "19:45"),
    10: ("19:55", "20:40"),
}


class PhotoScheduleError(Exception):
    def __init__(self, message: str, code: str = "PHOTO_ERROR", status: int = 400, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.field = field


# ---------------------------------------------------------------------------
# Image input and OCR
# ---------------------------------------------------------------------------
def decode_image_data_url(data_url) -> tuple[bytes, str]:
    """Decode a browser data URL and return (bytes, extension)."""
    if not isinstance(data_url, str) or not data_url.strip():
        raise PhotoScheduleError("请先选择一张课表照片", "IMAGE_REQUIRED", field="image")
    match = DATA_URL_RE.match(data_url.strip())
    if not match:
        raise PhotoScheduleError("只支持 PNG、JPG、BMP、GIF 或 WebP 图片", "INVALID_IMAGE", field="image")
    mime = match.group(1).lower()
    extension = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/bmp": ".bmp",
        "image/gif": ".gif",
        "image/webp": ".webp",
    }.get(mime, ".img")
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", match.group(2)), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise PhotoScheduleError("图片数据无效，请重新选择照片", "INVALID_IMAGE", field="image") from exc
    if not raw:
        raise PhotoScheduleError("图片内容为空，请重新选择照片", "INVALID_IMAGE", field="image")
    if len(raw) > MAX_IMAGE_BYTES:
        raise PhotoScheduleError("图片过大，请选择 8MB 以内的课表照片", "IMAGE_TOO_LARGE", field="image")
    return raw, extension


def _find_powershell() -> str:
    for name in ("powershell.exe", "powershell", "pwsh.exe", "pwsh"):
        found = shutil.which(name)
        if found:
            return found
    raise PhotoScheduleError("未找到 PowerShell，无法调用 Windows OCR", "OCR_UNAVAILABLE", status=502)


def run_ocr_image(image_bytes: bytes, extension: str = ".png") -> str:
    """Run Windows OCR on image bytes and return recognized lines."""
    if not OCR_SCRIPT.is_file():
        raise PhotoScheduleError("缺少 OCR 脚本 ocr_timetable.ps1", "OCR_UNAVAILABLE", status=500)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = DATA_DIR / f".ocr-{uuid.uuid4().hex}{extension}"
    try:
        temp_path.write_bytes(image_bytes)
    except OSError as exc:
        raise PhotoScheduleError(f"无法保存临时图片：{exc}", "OCR_FAILED", status=500) from exc
    command = [
        _find_powershell(),
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(OCR_SCRIPT),
        "-ImagePath",
        str(temp_path),
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            timeout=OCR_TIMEOUT_SECONDS,
            creationflags=creationflags,
        )
    except subprocess.TimeoutExpired as exc:
        raise PhotoScheduleError("照片识别超时，请换一张更清晰、更小的照片重试", "OCR_TIMEOUT", status=504) from exc
    except OSError as exc:
        raise PhotoScheduleError(f"无法启动 OCR：{exc}", "OCR_FAILED", status=500) from exc
    finally:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
    stdout = completed.stdout.decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode != 0:
        detail = (stderr or stdout).strip().splitlines()
        detail_text = detail[-1] if detail else f"退出码 {completed.returncode}"
        raise PhotoScheduleError(f"照片识别失败：{detail_text}", "OCR_FAILED", status=502)
    text = normalize_ocr_text(stdout)
    if not text.strip():
        raise PhotoScheduleError("照片中没有识别到文字，请换一张更清晰的课表照片", "OCR_EMPTY", status=422)
    return text


def normalize_ocr_text(text: str) -> str:
    """Normalize OCR spaces without destroying useful line structure."""
    lines = []
    for raw_line in str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = _normalize_line(raw_line)
        if line:
            lines.append(line)
    return "\n".join(lines)


def _normalize_line(line: str) -> str:
    value = unicodedata.normalize("NFKC", str(line or ""))
    value = value.replace("：", ":").replace("－", "-")
    value = re.sub(r"[ \t\u3000]+", " ", value).strip()
    # OCR often puts a space between every Chinese character.
    value = re.sub(r"(?<=[\u4e00-\u9fff])\s+", "", value)
    value = re.sub(r"\s+(?=[\u4e00-\u9fff])", "", value)
    value = re.sub(r"(?<=\d)\s+(?=\d)", "", value)
    # ...and between room letters and digits ("A 101").
    value = re.sub(r"(?<=[0-9])\s+(?=[0-9A-Za-z])", "", value)
    value = re.sub(r"(?<=[A-Za-z])\s+(?=[0-9])", "", value)
    value = re.sub(r"\s*:\s*", ":", value)
    # "08:00 一 09:40" is a frequent OCR misread of the time dash.
    value = re.sub(r"(?<=\d)\s*[一—–−~～至到\-]\s*(?=\d)", "-", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value.strip(" |,，;；")


# ---------------------------------------------------------------------------
# Timetable text parser
# ---------------------------------------------------------------------------
def _period_from_section(section: int) -> tuple[str, str] | None:
    return PERIOD_TIMES.get(section)


def _section_range(start: int, end: int) -> tuple[str, str] | None:
    if start > end:
        start, end = end, start
    first = _period_from_section(start)
    last = _period_from_section(end)
    if not first or not last:
        return None
    return first[0], last[1]


def _format_hhmm(hour: str, minute: str) -> str:
    return f"{int(hour):02d}:{int(minute):02d}"


def parse_timetable_text(text: str) -> dict:
    """Parse normalized OCR text into plain course dictionaries."""
    courses: list[dict] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(str(text or "").splitlines(), start=1):
        line = _normalize_line(raw_line)
        if not line:
            continue
        weekday_match = WEEKDAY_RE.search(line)
        if not weekday_match:
            if _looks_like_course_line(line):
                warnings.append(f"第 {line_number} 行未找到星期，已跳过：{line}")
            continue
        weekday = WEEKDAY_WORDS[weekday_match.group(1)]
        rest = (line[: weekday_match.start()] + " " + line[weekday_match.end():]).strip()
        start = end = ""
        time_match = TIME_RANGE_RE.search(rest)
        if time_match:
            start = _format_hhmm(time_match.group(1), time_match.group(2))
            end = _format_hhmm(time_match.group(3), time_match.group(4))
            rest = (rest[: time_match.start()] + " " + rest[time_match.end():]).strip()
        else:
            section_match = SECTION_RANGE_RE.search(rest)
            if section_match:
                pair = _section_range(int(section_match.group(1)), int(section_match.group(2)))
                if pair:
                    start, end = pair
                rest = (rest[: section_match.start()] + " " + rest[section_match.end():]).strip()
            else:
                section_match = SECTION_SINGLE_RE.search(rest)
                if section_match:
                    pair = _section_range(int(section_match.group(1)), int(section_match.group(1)))
                    if pair:
                        start, end = pair
                    rest = (rest[: section_match.start()] + " " + rest[section_match.end():]).strip()
        if not start or not end or start >= end:
            warnings.append(f"第 {line_number} 行缺少有效时间，已跳过：{line}")
            continue

        teacher = ""
        teacher_match = TEACHER_RE.search(rest)
        if teacher_match:
            teacher = teacher_match.group(1)
            rest = rest[: teacher_match.start()].strip()
        location = ""
        location_match = LOCATION_RE.search(rest)
        if location_match:
            location = location_match.group(1)
            rest = rest[: location_match.start()].strip()
        name = re.sub(r"[\s,，;；|]+", " ", rest).strip(" -|,，;；")
        if not name:
            warnings.append(f"第 {line_number} 行缺少课程名，已跳过：{line}")
            continue
        course = {
            "name": name[:60],
            "weekday": weekday,
            "start": start,
            "end": end,
            "location": location[:120],
            "teacher": teacher[:120],
            "note": "",
        }
        key = "|".join(
            [
                str(course["name"]).strip().lower(),
                str(weekday),
                start,
                end,
            ]
        )
        if key in seen:
            warnings.append(f"第 {line_number} 行与前面课程重复，已跳过：{name}")
            continue
        seen.add(key)
        courses.append(course)
    courses.sort(key=lambda item: (item["weekday"], item["start"], item["end"], item["name"]))
    unique_names = {item["name"] for item in courses}
    return {
        "courses": courses,
        "count": len(unique_names),
        "lessonsCount": len(courses),
        "warnings": warnings,
        "text": normalize_ocr_text(text),
    }


def _looks_like_course_line(line: str) -> bool:
    return bool(
        re.search(r"\d{1,2}\s*:\s*\d{2}", line)
        or re.search(r"第?\s*\d{1,2}\s*[-–—−~～至到]\s*\d{1,2}\s*节", line)
    )


def parse_and_validate_text(text: str) -> dict:
    result = parse_timetable_text(text)
    if not result["courses"]:
        detail = "；".join(result["warnings"][:2])
        message = "未能从识别文本中解析出课程。请确认照片中包含“周一 08:00-09:40 课程名 地点 教师”这样的行，或编辑识别文本后重试。"
        if detail:
            message += f"（{detail}）"
        raise PhotoScheduleError(message, "NO_COURSES", field="text")
    return result


# ---------------------------------------------------------------------------
# Combined high-level helper
# ---------------------------------------------------------------------------
def recognize(data_url: str, runner=None) -> dict:
    """Decode an image, OCR it, and return text + parsed courses."""
    image_bytes, extension = decode_image_data_url(data_url)
    if runner is not None:
        text = runner(image_bytes, extension)
    else:
        text = run_ocr_image(image_bytes, extension)
    text = normalize_ocr_text(text)
    result = parse_timetable_text(text)
    return {
        "text": text,
        "lines": [line for line in text.splitlines() if line],
        "courses": result["courses"],
        "count": result["count"],
        "lessonsCount": result["lessonsCount"],
        "warnings": result["warnings"],
    }
