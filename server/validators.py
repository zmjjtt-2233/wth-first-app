"""Field validation and normalization for all persistent entities."""
from __future__ import annotations

import copy
import datetime as dt
import re
import uuid

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T[0-2]\d:[0-5]\d$")

CATEGORIES = {"birthday", "anniversary", "exam", "festival", "other"}
THEMES = {"light", "dark"}
WALLPAPER_TYPES = {"video", "scene", "web"}


class ValidationError(Exception):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def new_id() -> str:
    return uuid.uuid4().hex


def _dict(data, name="请求"):
    if not isinstance(data, dict):
        raise ValidationError("", f"{name}必须是 JSON 对象")
    return data


def _str(data, field, required=False, max_len=200, default="", allow_missing=True):
    if field not in data:
        if required and allow_missing:
            raise ValidationError(field, "该字段为必填项")
        return default
    value = data[field]
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValidationError(field, "必须是文本")
    value = value.strip()
    if required and not value:
        raise ValidationError(field, "该字段为必填项")
    if len(value) > max_len:
        raise ValidationError(field, f"不能超过 {max_len} 个字符")
    return value


def _bool(data, field, default=False):
    if field not in data:
        return default
    value = data[field]
    if not isinstance(value, bool):
        raise ValidationError(field, "必须是布尔值")
    return value


def _int(data, field, required=False, minimum=None, maximum=None, default=None):
    if field not in data:
        if required:
            raise ValidationError(field, "该字段为必填项")
        return default
    value = data[field]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(field, "必须是整数")
    if minimum is not None and value < minimum:
        raise ValidationError(field, f"不能小于 {minimum}")
    if maximum is not None and value > maximum:
        raise ValidationError(field, f"不能大于 {maximum}")
    return value


def _time(data, field, required=True):
    value = _str(data, field, required=required, max_len=5)
    if value and not TIME_RE.match(value):
        raise ValidationError(field, "时间格式必须为 HH:mm")
    return value


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------
def validate_course(data, existing=None, source: str = "manual") -> dict:
    data = _dict(data, "课程")
    base = copy.deepcopy(existing) if existing else {}
    merged = {}
    merged["name"] = _str(
        {**base, **data}, "name", required=True, max_len=60
    )
    merged["weekday"] = _int({**base, **data}, "weekday", required=True, minimum=1, maximum=7)
    merged["start"] = _time({**base, **data}, "start", required=True)
    merged["end"] = _time({**base, **data}, "end", required=True)
    if merged["start"] >= merged["end"]:
        raise ValidationError("end", "结束时间必须晚于开始时间")
    for field in ("location", "teacher", "note"):
        merged[field] = _str({**base, **data}, field, max_len=120, default="")
    if existing:
        merged["id"] = existing.get("id") or new_id()
        merged["source"] = existing.get("source", source)
        merged["createdAt"] = existing.get("createdAt") or now_iso()
        merged["updatedAt"] = now_iso()
    else:
        merged["id"] = new_id()
        merged["source"] = "manual" if source not in ("manual", "import") else source
        merged["createdAt"] = now_iso()
        merged["updatedAt"] = merged["createdAt"]
    return merged


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------
def validate_task(data, existing=None) -> dict:
    data = _dict(data, "任务")
    base = copy.deepcopy(existing) if existing else {}
    merged_input = {**base, **data}
    merged = {}
    merged["title"] = _str(merged_input, "title", required=True, max_len=100)
    due = merged_input.get("dueAt")
    if not isinstance(due, str) or not DUE_RE.match(due.strip()):
        raise ValidationError("dueAt", "截止时间格式必须为 YYYY-MM-DDTHH:mm")
    try:
        dt.datetime.strptime(due.strip(), "%Y-%m-%dT%H:%M")
    except ValueError as exc:
        raise ValidationError("dueAt", "截止时间不是合法日期") from exc
    merged["dueAt"] = due.strip()
    priority = merged_input.get("priority", "normal")
    if priority not in ("normal", "urgent"):
        raise ValidationError("priority", "优先级只能是 normal 或 urgent")
    merged["priority"] = priority
    merged["note"] = _str(merged_input, "note", max_len=500, default="")
    if existing:
        merged["id"] = existing.get("id") or new_id()
        merged["done"] = bool(existing.get("done", False))
        merged["completedAt"] = existing.get("completedAt")
        merged["createdAt"] = existing.get("createdAt") or now_iso()
        merged["updatedAt"] = now_iso()
    else:
        merged["id"] = new_id()
        merged["done"] = False
        merged["completedAt"] = None
        merged["createdAt"] = now_iso()
        merged["updatedAt"] = merged["createdAt"]
    return merged


# ---------------------------------------------------------------------------
# Important days
# ---------------------------------------------------------------------------
def validate_important_day(data, existing=None) -> dict:
    data = _dict(data, "重要日子")
    base = copy.deepcopy(existing) if existing else {}
    merged_input = {**base, **data}
    merged = {}
    merged["title"] = _str(merged_input, "title", required=True, max_len=60)
    calendar = merged_input.get("calendar", "solar")
    if calendar not in ("solar", "lunar"):
        raise ValidationError("calendar", "日期类型只能是 solar 或 lunar")
    merged["calendar"] = calendar
    date = merged_input.get("date")
    if not isinstance(date, str) or not DATE_RE.match(date.strip()):
        raise ValidationError("date", "日期格式必须为 YYYY-MM-DD")
    try:
        dt.datetime.strptime(date.strip(), "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError("date", "日期不是合法日期") from exc
    merged["date"] = date.strip()
    category = merged_input.get("category", "other")
    if category not in CATEGORIES:
        raise ValidationError("category", "类别无效")
    merged["category"] = category
    merged["pinned"] = _bool(merged_input, "pinned", False)
    remind = merged_input.get("remindDays", 3)
    if isinstance(remind, bool) or not isinstance(remind, int) or not (0 <= remind <= 30):
        raise ValidationError("remindDays", "提前提醒天数必须是 0–30 的整数")
    merged["remindDays"] = remind
    merged["note"] = _str(merged_input, "note", max_len=500, default="")
    if calendar == "lunar":
        merged["lunarMonth"] = _int(merged_input, "lunarMonth", required=True, minimum=1, maximum=12)
        merged["lunarDay"] = _int(merged_input, "lunarDay", required=True, minimum=1, maximum=30)
        merged["lunarLeapMonth"] = _bool(merged_input, "lunarLeapMonth", False)
        # 农历生日只保留月、日，每年自动计算下一次公历日期。
        merged["repeatYearly"] = True
    else:
        merged["repeatYearly"] = _bool(merged_input, "repeatYearly", False)
        merged["lunarMonth"] = None
        merged["lunarDay"] = None
        merged["lunarLeapMonth"] = False
    if existing:
        merged["id"] = existing.get("id") or new_id()
        merged["createdAt"] = existing.get("createdAt") or now_iso()
        merged["updatedAt"] = now_iso()
    else:
        merged["id"] = new_id()
        merged["createdAt"] = now_iso()
        merged["updatedAt"] = merged["createdAt"]
    return merged


# ---------------------------------------------------------------------------
# Settings / backup
# ---------------------------------------------------------------------------
def validate_wallpaper(value) -> dict | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValidationError("wallpaper", "壁纸设置格式无效")
    wp_type = value.get("type")
    if wp_type not in WALLPAPER_TYPES:
        raise ValidationError("wallpaper", "壁纸类型无效")
    title = value.get("title", "")
    if not isinstance(title, str):
        raise ValidationError("wallpaper", "壁纸标题无效")
    result = {"title": title.strip()[:200], "type": wp_type}
    for field in ("projectPath", "mediaPath", "previewPath"):
        field_value = value.get(field) or ""
        if not isinstance(field_value, str):
            raise ValidationError("wallpaper", "壁纸路径无效")
        result[field] = field_value
    if wp_type == "video" and not result["mediaPath"]:
        raise ValidationError("wallpaper", "视频壁纸缺少媒体文件")
    if wp_type in ("scene", "web") and not result["previewPath"]:
        raise ValidationError("wallpaper", "该壁纸缺少预览图")
    return result


def validate_settings(data, existing: dict | None = None) -> dict:
    data = _dict(data, "设置")
    base = copy.deepcopy(existing) if existing else {
        "city": "",
        "theme": "light",
        "weatherRefreshMinutes": 30,
        "wallpaper": None,
        "wallpaperLibraryPath": "",
    }
    merged = {}
    merged_input = {**base, **data}
    merged["city"] = _str(merged_input, "city", max_len=40, default="")
    theme = merged_input.get("theme", "light")
    if theme not in THEMES:
        raise ValidationError("theme", "主题只能是 light 或 dark")
    merged["theme"] = theme
    minutes = merged_input.get("weatherRefreshMinutes", 30)
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes not in (0, 15, 30, 60):
        raise ValidationError("weatherRefreshMinutes", "刷新间隔只能是 15、30、60 分钟或 0（手动）")
    merged["weatherRefreshMinutes"] = minutes
    merged["wallpaper"] = validate_wallpaper(merged_input.get("wallpaper"))
    merged["wallpaperLibraryPath"] = _str(
        merged_input, "wallpaperLibraryPath", max_len=500, default=""
    )
    return merged


def validate_backup(data) -> dict:
    """Validate an uploaded backup object. Raises ValidationError on any issue."""
    data = _dict(data, "备份")
    if data.get("schemaVersion") != 1:
        raise ValidationError("schemaVersion", "备份版本不受支持（需要 schemaVersion=1）")
    for key in ("settings", "courses", "tasks", "importantDays"):
        if key not in data:
            raise ValidationError(key, f"备份缺少 {key}")
    if not isinstance(data["courses"], list):
        raise ValidationError("courses", "courses 必须是数组")
    if not isinstance(data["tasks"], list):
        raise ValidationError("tasks", "tasks 必须是数组")
    if not isinstance(data["importantDays"], list):
        raise ValidationError("importantDays", "importantDays 必须是数组")
    settings = validate_settings(data["settings"])
    courses = []
    for i, item in enumerate(data["courses"]):
        try:
            courses.append(validate_course_for_restore(item, i))
        except ValidationError as exc:
            raise ValidationError(exc.field, f"courses[{i}]：{exc.message}") from exc
    tasks = []
    for i, item in enumerate(data["tasks"]):
        try:
            tasks.append(validate_task_for_restore(item, i))
        except ValidationError as exc:
            raise ValidationError(exc.field, f"tasks[{i}]：{exc.message}") from exc
    days = []
    for i, item in enumerate(data["importantDays"]):
        try:
            days.append(validate_day_for_restore(item, i))
        except ValidationError as exc:
            raise ValidationError(exc.field, f"importantDays[{i}]：{exc.message}") from exc
    meta_in = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    meta = {
        "lastImportAt": meta_in.get("lastImportAt") if isinstance(meta_in.get("lastImportAt"), str) else None,
        "lastBackupAt": meta_in.get("lastBackupAt") if isinstance(meta_in.get("lastBackupAt"), str) else None,
    }
    return {
        "schemaVersion": 1,
        "meta": meta,
        "settings": settings,
        "courses": courses,
        "tasks": tasks,
        "importantDays": days,
    }


def _preserve_meta(item, existing):
    """Keep backup-supplied ids/timestamps instead of generating new ones."""
    if isinstance(item, dict):
        meta = {
            "id": item.get("id") if isinstance(item.get("id"), str) and item.get("id") else new_id(),
            "createdAt": item.get("createdAt") if isinstance(item.get("createdAt"), str) else now_iso(),
            "updatedAt": item.get("updatedAt") if isinstance(item.get("updatedAt"), str) else now_iso(),
        }
        if item.get("source") in ("manual", "import"):
            meta["source"] = item.get("source")
        if "done" in item:
            meta["done"] = bool(item.get("done"))
            meta["completedAt"] = item.get("completedAt") if isinstance(item.get("completedAt"), str) else None
    else:
        meta = {}
    return meta


def validate_course_for_restore(item, index=0) -> dict:
    raw = item if isinstance(item, dict) else {}
    course = validate_course(raw)
    meta = _preserve_meta(raw, None)
    course["id"] = meta["id"]
    course["createdAt"] = meta["createdAt"]
    course["updatedAt"] = meta["updatedAt"]
    course["source"] = meta.get("source", "manual")
    return course


def validate_task_for_restore(item, index=0) -> dict:
    raw = item if isinstance(item, dict) else {}
    task = validate_task(raw)
    meta = _preserve_meta(raw, None)
    task["id"] = meta["id"]
    task["createdAt"] = meta["createdAt"]
    task["updatedAt"] = meta["updatedAt"]
    task["done"] = meta.get("done", False)
    task["completedAt"] = meta.get("completedAt")
    return task


def validate_day_for_restore(item, index=0) -> dict:
    raw = item if isinstance(item, dict) else {}
    day = validate_important_day(raw)
    meta = _preserve_meta(raw, None)
    day["id"] = meta["id"]
    day["createdAt"] = meta["createdAt"]
    day["updatedAt"] = meta["updatedAt"]
    return day
