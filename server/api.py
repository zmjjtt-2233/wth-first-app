"""JSON API layer for the Personal Home app."""
from __future__ import annotations

import base64
import copy
import datetime as dt
import json
import mimetypes
import re
from urllib.parse import unquote
from dataclasses import dataclass, field
from pathlib import Path

import photo_schedule
import wallpapers
from photo_schedule import PhotoScheduleError, parse_and_validate_text, recognize
from smartcourse import SmartCourseError, SmartCourseService, merge_courses
from store import Store, StoreError
from weather import WeatherError, fetch_weather
from validators import (
    ValidationError,
    now_iso,
    validate_backup,
    validate_course,
    validate_important_day,
    validate_settings,
    validate_task,
)


@dataclass
class ApiResponse:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)
    file_path: str | None = None
    range: tuple | None = None


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.field = field


def json_response(status: int, payload: dict) -> ApiResponse:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return ApiResponse(
        status=status,
        body=body,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Content-Length": str(len(body)),
            "Cache-Control": "no-store",
        },
    )


def error_response(status: int, code: str, message: str, field: str | None = None) -> ApiResponse:
    error = {"code": code, "message": message}
    if field:
        error["field"] = field
    return json_response(status, {"ok": False, "error": error})


class Api:
    def __init__(self, store: Store, **services):
        self.store = store
        self.services = services
        self.smartcourse = services.get("smartcourse") or SmartCourseService()

    # ---- helpers -----------------------------------------------------------
    @staticmethod
    def _parse_json(raw: bytes):
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ApiError(400, "INVALID_JSON", "请求体不是合法的 JSON") from exc

    def _state_payload(self) -> dict:
        data = self.store.snapshot()
        data["storagePath"] = str(self.store.path)
        return data

    # ---- dispatch ----------------------------------------------------------
    def handle(self, method: str, path: str, query: dict, headers, raw_body: bytes):
        try:
            if path == "/api/health" and method == "GET":
                return json_response(200, {"ok": True, "data": {"status": "ok"}})
            if path == "/api/state" and method == "GET":
                return json_response(200, {"ok": True, "data": self._state_payload()})
            if path == "/api/settings" and method == "PUT":
                return self._put_settings(raw_body)
            if path == "/api/settings/wallpaper" and method == "POST":
                return self._set_wallpaper(raw_body)
            if path == "/api/wallpapers" and method == "GET":
                return self._list_wallpapers(query)
            if path in ("/api/wallpaper-file", "/api/wallpaper/media", "/api/wallpaper/preview") and method == "GET":
                return self._get_wallpaper_file(query, headers)
            if path.startswith("/api/wallpaper-web/") and method == "GET":
                return self._get_wallpaper_web(path)
            if path == "/api/system/open-wallpaper-engine" and method == "POST":
                return self._open_wallpaper_engine()

            # ---- backup / restore / clear ----
            if path == "/api/backup" and method == "GET":
                return self._export_backup()
            if path == "/api/backup/restore" and method == "POST":
                return self._restore_backup(raw_body)
            if path == "/api/clear" and method == "POST":
                return self._clear_data()

            # ---- smartcourse import ----
            if path == "/api/smartcourse/captcha" and method in ("GET", "POST"):
                return self._smartcourse_captcha()
            if path == "/api/smartcourse/login" and method == "POST":
                return self._smartcourse_login(raw_body)
            if path == "/api/smartcourse/import" and method == "POST":
                return self._smartcourse_import(raw_body)
            if path == "/api/smartcourse/cancel" and method == "POST":
                return self._smartcourse_cancel(raw_body)

            # ---- photo timetable import ----
            if path == "/api/course-photo/ocr" and method == "POST":
                return self._photo_ocr(raw_body)
            if path == "/api/course-photo/parse" and method == "POST":
                return self._photo_parse(raw_body)
            if path == "/api/course-photo/import" and method == "POST":
                return self._photo_import(raw_body)

            # ---- weather ----
            if path == "/api/weather" and method == "GET":
                data = self.store.snapshot()
                return json_response(200, {"ok": True, "data": {"weather": data.get("weatherCache")}})
            if path == "/api/weather/refresh" and method == "POST":
                return self._refresh_weather()

            # ---- tasks ----
            if path == "/api/tasks" and method == "POST":
                return self._create_task(raw_body)
            if path.startswith("/api/tasks/"):
                rest = path[len("/api/tasks/"):]
                parts = rest.split("/")
                if len(parts) == 1 and method == "PUT":
                    return self._update_task(parts[0], raw_body)
                if len(parts) == 1 and method == "DELETE":
                    return self._delete_task(parts[0])
                if len(parts) == 2 and parts[1] == "complete" and method == "POST":
                    return self._complete_task(parts[0], raw_body)

            # ---- important days ----
            if path == "/api/important-days" and method == "POST":
                return self._create_day(raw_body)
            if path.startswith("/api/important-days/"):
                rest = path[len("/api/important-days/"):]
                parts = rest.split("/")
                if len(parts) == 1 and method == "PUT":
                    return self._update_day(parts[0], raw_body)
                if len(parts) == 1 and method == "DELETE":
                    return self._delete_day(parts[0])

            # ---- courses ----
            if path == "/api/courses" and method == "POST":
                return self._create_course(raw_body)
            if path.startswith("/api/courses/"):
                rest = path[len("/api/courses/"):]
                parts = rest.split("/")
                if len(parts) == 1 and method == "PUT":
                    return self._update_course(parts[0], raw_body)
                if len(parts) == 1 and method == "DELETE":
                    return self._delete_course(parts[0])

            raise ApiError(404, "NOT_FOUND", "接口不存在")
        except ValidationError as exc:
            return error_response(400, "VALIDATION_ERROR", exc.message, exc.field)
        except SmartCourseError as exc:
            return error_response(exc.status, exc.code, exc.message, exc.field)
        except PhotoScheduleError as exc:
            return error_response(exc.status, exc.code, exc.message, exc.field)
        except ApiError as exc:
            return error_response(exc.status, exc.code, exc.message, exc.field)
        except StoreError as exc:
            return error_response(500, "STORAGE_ERROR", str(exc))
        except Exception as exc:  # defensive: never leak tracebacks to the browser
            return error_response(500, "INTERNAL_ERROR", f"服务器内部错误：{exc}")

    # ---- settings ----------------------------------------------------------
    def _validate_library_dir(self, path_value: str) -> None:
        if not path_value:
            return
        expanded = Path(path_value).expanduser()
        if not expanded.exists() or not expanded.is_dir():
            raise ApiError(
                400,
                "INVALID_SETTINGS",
                "壁纸库目录不存在或不可访问",
                "wallpaperLibraryPath",
            )

    def _put_settings(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_SETTINGS", "请求体必须是 JSON 对象")

        def mutate(data):
            old_settings = data.get("settings", {}) or {}
            new_settings = validate_settings(body, old_settings)
            if "wallpaperLibraryPath" in body:
                self._validate_library_dir(new_settings.get("wallpaperLibraryPath", ""))
            data["settings"] = new_settings
            if str(old_settings.get("city") or "") != str(new_settings.get("city") or ""):
                data["weatherCache"] = None
            return new_settings

        new_settings = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"settings": new_settings}})

    # ---- wallpapers ---------------------------------------------------------
    def _list_wallpapers(self, query: dict) -> ApiResponse:
        data = self.store.snapshot()
        settings = data.get("settings") or {}
        explicit = ((query.get("path") or [""])[0] or "").strip()
        if explicit:
            folder = Path(explicit).expanduser()
            if not folder.is_dir():
                raise ApiError(400, "WALLPAPER_PATH", "壁纸库目录不存在或不可访问", "path")
            roots = [folder]
            display = str(folder.resolve())
        else:
            roots = list(wallpapers.DEFAULT_ROOTS)
            library = str(settings.get("wallpaperLibraryPath") or "").strip()
            if library:
                roots.append(Path(library).expanduser())
            roots = [r for r in roots if r.is_dir()]
            if not roots:
                raise ApiError(
                    400,
                    "WALLPAPER_LIBRARY",
                    "未找到壁纸库，请在“数据与设置”中指定壁纸库目录",
                    "wallpaperLibraryPath",
                )
            display = library or ";".join(str(r) for r in roots)
        try:
            items = wallpapers.scan(roots=roots)
        except wallpapers.WallpaperError as exc:
            raise ApiError(400, exc.code, exc.message)
        return json_response(200, {"ok": True, "data": {"path": display, "items": items}})

    def _set_wallpaper(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if body is not None and not isinstance(body, dict):
            raise ApiError(400, "INVALID_WALLPAPER", "壁纸参数必须是 JSON 对象或 null")
        data = self.store.snapshot()
        current_settings = data.get("settings") or {}
        if body is None:
            new_wallpaper = None
        else:
            roots = wallpapers.allowed_roots(current_settings)
            try:
                new_wallpaper = wallpapers.build_wallpaper(body, roots)
            except wallpapers.WallpaperError as exc:
                raise ApiError(400, "INVALID_WALLPAPER", exc.message, "wallpaper") from exc

        def mutate(state):
            old_settings = state.get("settings") or {}
            new_settings = validate_settings({"wallpaper": new_wallpaper}, old_settings)
            state["settings"] = new_settings
            return new_settings

        settings = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"settings": settings}})

    def _get_wallpaper_file(self, query: dict, headers) -> ApiResponse:
        raw_path = ((query.get("path") or [""])[0] or "").strip()
        settings = (self.store.snapshot().get("settings") or {})
        roots = wallpapers.allowed_roots(settings)
        try:
            file_path = wallpapers.resolve_allowed_file(raw_path, roots)
        except wallpapers.WallpaperError as exc:
            status = 403 if exc.code == "FORBIDDEN" else 404
            raise ApiError(status, exc.code, exc.message) from exc
        size = file_path.stat().st_size
        header_value = None
        if headers is not None:
            try:
                header_value = headers.get("Range") or headers.get("range")
            except AttributeError:
                header_value = None
        try:
            byte_range = wallpapers.parse_range(header_value, size)
        except ValueError as exc:
            raise ApiError(
                416,
                "RANGE_NOT_SATISFIABLE",
                "请求的 Range 无效",
            ) from exc
        start, end = byte_range if byte_range else (0, size - 1)
        length = max(0, end - start + 1) if size > 0 else 0
        mime, _ = mimetypes.guess_type(str(file_path))
        if not mime:
            mime = "application/octet-stream"
        response_headers = {
            "Content-Type": mime,
            "Content-Length": str(length),
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-store",
        }
        status = 200
        if byte_range:
            status = 206
            response_headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        return ApiResponse(
            status=status,
            body=b"",
            headers=response_headers,
            file_path=str(file_path),
            range=(start, length),
        )

    def _get_wallpaper_web(self, path: str) -> ApiResponse:
        """Serve a web wallpaper's HTML/CSS/JS/images without leaving its project."""
        prefix = "/api/wallpaper-web/"
        rest = path[len(prefix):]
        token, _, sub_path = rest.partition("/")
        if not token:
            raise ApiError(400, "BAD_WALLPAPER_WEB", "壁纸网页地址无效")
        try:
            padding = "=" * (-len(token) % 4)
            project_raw = base64.urlsafe_b64decode(token + padding).decode("utf-8")
        except Exception as exc:
            raise ApiError(400, "BAD_WALLPAPER_WEB", "壁纸网页地址无效") from exc
        settings = (self.store.snapshot().get("settings") or {})
        roots = wallpapers.allowed_roots(settings)
        try:
            project, entry = wallpapers.web_project(project_raw, roots)
            target = wallpapers.resolve_web_asset(project, unquote(sub_path))
        except wallpapers.WallpaperError as exc:
            status = 403 if exc.code == "FORBIDDEN" else 404 if exc.code == "NOT_FOUND" else 400
            raise ApiError(status, exc.code, exc.message) from exc
        try:
            body = target.read_bytes()
        except OSError as exc:
            raise ApiError(500, "WALLPAPER_WEB_IO", f"无法读取壁纸网页文件：{exc}") from exc
        mime, _ = mimetypes.guess_type(str(target))
        if not mime:
            mime = "application/octet-stream"
        if mime == "text/html":
            body = self._rewrite_wallpaper_html(body.decode("utf-8", errors="replace"), token).encode("utf-8")
        if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
            mime += "; charset=utf-8"
        return ApiResponse(
            status=200,
            body=body,
            headers={
                "Content-Type": mime,
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
            },
        )

    @staticmethod
    def _rewrite_wallpaper_html(text: str, token: str) -> str:
        base_href = f"/api/wallpaper-web/{token}/"
        # Rewrite root-relative asset URLs before inserting the base tag so the
        # base tag itself is not rewritten a second time.
        text = re.sub(
            r"""((?:src|href)\s*=\s*["'])\s*/(?!/)""",
            lambda m: m.group(1) + base_href,
            text,
            flags=re.I,
        )
        if re.search(r"<base\b", text, flags=re.I):
            text = re.sub(
                r"<base\b[^>]*>",
                lambda _m: f'<base href="{base_href}">',
                text,
                count=1,
                flags=re.I,
            )
        elif re.search(r"<head\b[^>]*>", text, flags=re.I):
            text = re.sub(
                r"<head\b[^>]*>",
                lambda m: m.group(0) + f'<base href="{base_href}">',
                text,
                count=1,
                flags=re.I,
            )
        else:
            text = f'<base href="{base_href}">' + text
        return text

    def _open_wallpaper_engine(self) -> ApiResponse:
        opener = self.services.get("open_wallpaper_engine") or wallpapers.open_wallpaper_engine
        try:
            opener()
        except wallpapers.WallpaperError as exc:
            raise ApiError(500, "OPEN_FAILED", exc.message) from exc
        except Exception as exc:
            raise ApiError(500, "OPEN_FAILED", f"无法打开 Wallpaper Engine：{exc}") from exc
        return json_response(200, {"ok": True, "data": {"opened": True}})

    # ---- backup / restore / clear -------------------------------------------
    def _export_backup(self) -> ApiResponse:
        exported_at = now_iso()
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")

        def mutate(state):
            meta = state.setdefault("meta", {})
            meta["lastBackupAt"] = exported_at
            return copy.deepcopy(state)

        data = self.store.update(mutate)
        payload = {
            "schemaVersion": 1,
            "exportedAt": exported_at,
            "meta": data.get("meta") or {},
            "settings": data.get("settings") or {},
            "courses": data.get("courses") or [],
            "tasks": data.get("tasks") or [],
            "importantDays": data.get("importantDays") or [],
        }
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        return ApiResponse(
            status=200,
            body=body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "Content-Disposition": f'attachment; filename="personal-home-backup-{stamp}.json"',
            },
        )

    def _restore_backup(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        try:
            backup = validate_backup(body)
        except ValidationError as exc:
            raise ApiError(400, "INVALID_BACKUP", exc.message, exc.field) from exc
        new_data = {
            "schemaVersion": 1,
            "meta": backup["meta"],
            "settings": backup["settings"],
            "courses": backup["courses"],
            "tasks": backup["tasks"],
            "importantDays": backup["importantDays"],
            "weatherCache": None,
        }
        self.store.replace(new_data)
        return json_response(200, {"ok": True, "data": {"restored": True}})

    def _clear_data(self) -> ApiResponse:
        self.store.clear()
        return json_response(200, {"ok": True, "data": {"cleared": True}})

    # ---- weather ------------------------------------------------------------
    def _refresh_weather(self) -> ApiResponse:
        data = self.store.snapshot()
        city = str(((data.get("settings") or {}).get("city")) or "").strip()
        if not city:
            raise ApiError(400, "CITY_REQUIRED", "请先在“数据与设置”中填写城市", "city")
        fetcher = self.services.get("weather_fetcher") or fetch_weather
        try:
            weather = fetcher(city)
        except WeatherError as exc:
            raise ApiError(502, "WEATHER_ERROR", exc.message) from exc
        if not isinstance(weather, dict):
            raise ApiError(502, "WEATHER_ERROR", "天气服务返回的数据格式异常")

        def mutate(state):
            state["weatherCache"] = weather
            return weather

        weather = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"weather": weather}})

    # ---- tasks -------------------------------------------------------------
    def _find_task(self, data: dict, task_id: str) -> tuple[int, dict]:
        for index, task in enumerate(data["tasks"]):
            if task.get("id") == task_id:
                return index, task
        raise ApiError(404, "NOT_FOUND", "任务不存在")

    def _create_task(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            task = validate_task(body)
            data["tasks"].append(task)
            return task

        task = self.store.update(mutate)
        return json_response(201, {"ok": True, "data": {"task": task}})

    def _update_task(self, task_id: str, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            index, existing = self._find_task(data, task_id)
            updated = validate_task(body, existing)
            data["tasks"][index] = updated
            return updated

        updated = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"task": updated}})

    def _complete_task(self, task_id: str, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body) if raw_body else {}
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        if "done" in body and not isinstance(body["done"], bool):
            raise ApiError(400, "VALIDATION_ERROR", "done 必须是布尔值", "done")

        def mutate(data):
            index, existing = self._find_task(data, task_id)
            done = body["done"] if "done" in body else (not bool(existing.get("done", False)))
            existing["done"] = done
            existing["completedAt"] = now_iso() if done else None
            existing["updatedAt"] = now_iso()
            data["tasks"][index] = existing
            return existing

        task = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"task": task}})

    def _delete_task(self, task_id: str) -> ApiResponse:
        def mutate(data):
            index, existing = self._find_task(data, task_id)
            data["tasks"].pop(index)
            return existing.get("id")

        deleted_id = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"deleted": True, "id": deleted_id}})

    # ---- important days ----------------------------------------------------
    def _find_day(self, data: dict, day_id: str) -> tuple[int, dict]:
        for index, day in enumerate(data["importantDays"]):
            if day.get("id") == day_id:
                return index, day
        raise ApiError(404, "NOT_FOUND", "重要日子不存在")

    def _create_day(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            day = validate_important_day(body)
            data["importantDays"].append(day)
            return day

        day = self.store.update(mutate)
        return json_response(201, {"ok": True, "data": {"importantDay": day}})

    def _update_day(self, day_id: str, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            index, existing = self._find_day(data, day_id)
            updated = validate_important_day(body, existing)
            data["importantDays"][index] = updated
            return updated

        updated = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"importantDay": updated}})

    def _delete_day(self, day_id: str) -> ApiResponse:
        def mutate(data):
            index, existing = self._find_day(data, day_id)
            data["importantDays"].pop(index)
            return existing.get("id")

        deleted_id = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"deleted": True, "id": deleted_id}})

    # ---- courses -----------------------------------------------------------
    def _find_course(self, data: dict, course_id: str) -> tuple[int, dict]:
        for index, course in enumerate(data["courses"]):
            if course.get("id") == course_id:
                return index, course
        raise ApiError(404, "NOT_FOUND", "课程不存在")

    def _create_course(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            course = validate_course(body)
            data["courses"].append(course)
            return course

        course = self.store.update(mutate)
        return json_response(201, {"ok": True, "data": {"course": course}})

    def _update_course(self, course_id: str, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")

        def mutate(data):
            index, existing = self._find_course(data, course_id)
            updated = validate_course(body, existing)
            data["courses"][index] = updated
            return updated

        updated = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"course": updated}})

    def _delete_course(self, course_id: str) -> ApiResponse:
        def mutate(data):
            index, existing = self._find_course(data, course_id)
            data["courses"].pop(index)
            return existing.get("id")

        deleted_id = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": {"deleted": True, "id": deleted_id}})

    # ---- smartcourse import ------------------------------------------------
    def _smartcourse_captcha(self) -> ApiResponse:
        data = self.smartcourse.get_captcha()
        return json_response(200, {"ok": True, "data": data})

    def _smartcourse_login(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        session_id = body.get("sessionId")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ApiError(400, "VALIDATION_ERROR", "缺少登录会话，请先获取验证码", "sessionId")
        result = self.smartcourse.login(
            session_id.strip(),
            body.get("studentId", ""),
            body.get("password", ""),
            body.get("captcha", ""),
        )
        return json_response(200, {"ok": True, "data": result})

    def _smartcourse_import(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        session_id = body.get("sessionId")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ApiError(400, "VALIDATION_ERROR", "缺少登录会话，请重新登录", "sessionId")
        mode = body.get("mode", "merge")
        if mode not in ("merge", "overwrite"):
            raise ApiError(400, "VALIDATION_ERROR", "导入方式只能是 merge 或 overwrite", "mode")
        courses = self.smartcourse.preview_courses(session_id.strip())

        def mutate(data):
            existing = data.get("courses") or []
            if mode == "overwrite":
                added = len(courses)
                skipped = 0
                data["courses"] = courses
            else:
                merged = merge_courses(existing, courses)
                added = len(merged) - len(existing)
                skipped = len(courses) - added
                data["courses"] = merged
            data.setdefault("meta", {})["lastImportAt"] = now_iso()
            return {
                "imported": added,
                "skipped": skipped,
                "total": len(data["courses"]),
                "mode": mode,
            }

        result = self.store.update(mutate)
        self.smartcourse.destroy(session_id.strip())
        return json_response(200, {"ok": True, "data": result})

    def _smartcourse_cancel(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        session_id = body.get("sessionId")
        result = self.smartcourse.cancel(session_id if isinstance(session_id, str) else None)
        return json_response(200, {"ok": True, "data": result})

    # ---- photo timetable import --------------------------------------------
    def _photo_ocr(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        data_url = body.get("imageDataUrl")
        if not isinstance(data_url, str) or not data_url.strip():
            raise ApiError(400, "IMAGE_REQUIRED", "请先选择一张课表照片", "image")
        recognizer = self.services.get("photo_recognizer")
        if recognizer is not None:
            result = recognizer(data_url)
        else:
            result = recognize(data_url)
        if isinstance(result, str):
            text = photo_schedule.normalize_ocr_text(result)
            parsed = photo_schedule.parse_timetable_text(text)
            result = {
                "text": text,
                "lines": [line for line in text.splitlines() if line],
                "courses": parsed["courses"],
                "count": parsed["count"],
                "lessonsCount": parsed["lessonsCount"],
                "warnings": parsed["warnings"],
            }
        return json_response(200, {"ok": True, "data": result})

    def _photo_parse(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ApiError(400, "VALIDATION_ERROR", "请先粘贴或编辑识别文本", "text")
        result = parse_and_validate_text(text)
        return json_response(200, {"ok": True, "data": result})

    def _photo_import(self, raw_body: bytes) -> ApiResponse:
        body = self._parse_json(raw_body)
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_BODY", "请求体必须是 JSON 对象")
        mode = body.get("mode", "merge")
        if mode not in ("merge", "overwrite"):
            raise ApiError(400, "VALIDATION_ERROR", "导入方式只能是 merge 或 overwrite", "mode")
        items = body.get("courses")
        if not isinstance(items, list) or not items:
            raise ApiError(400, "VALIDATION_ERROR", "没有可导入的课程", "courses")
        if len(items) > 200:
            raise ApiError(400, "VALIDATION_ERROR", "一次最多导入 200 条课程", "courses")
        validated = []
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                raise ApiError(400, "VALIDATION_ERROR", f"第 {index + 1} 行课程格式无效", "courses")
            try:
                course = validate_course(item, source="import")
            except ValidationError as exc:
                raise ApiError(
                    400,
                    "VALIDATION_ERROR",
                    f"第 {index + 1} 行：{exc.message}",
                    "courses",
                ) from exc
            validated.append(course)
        unique = merge_courses([], validated)

        def mutate(data):
            existing = data.get("courses") or []
            if mode == "overwrite":
                added = len(unique)
                skipped = len(items) - added
                data["courses"] = unique
            else:
                merged = merge_courses(existing, unique)
                added = len(merged) - len(existing)
                skipped = len(items) - added
                data["courses"] = merged
            data.setdefault("meta", {})["lastImportAt"] = now_iso()
            return {
                "imported": added,
                "skipped": max(0, skipped),
                "total": len(data["courses"]),
                "mode": mode,
            }

        result = self.store.update(mutate)
        return json_response(200, {"ok": True, "data": result})
