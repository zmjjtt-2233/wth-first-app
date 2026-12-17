"""Local JSON data store with atomic persistence."""
from __future__ import annotations

import copy
import json
import os
import threading
import time
from pathlib import Path

SCHEMA_VERSION = 1


class StoreError(Exception):
    """Raised when the data file cannot be loaded or is invalid."""


def default_data() -> dict:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "meta": {"lastImportAt": None, "lastBackupAt": None},
        "settings": {
            "city": "",
            "theme": "light",
            "weatherRefreshMinutes": 30,
            "wallpaper": None,
            "wallpaperLibraryPath": "",
        },
        "courses": [],
        "tasks": [],
        "importantDays": [],
        "weatherCache": None,
    }


def validate_root(data) -> None:
    if not isinstance(data, dict):
        raise StoreError("数据文件顶层必须是 JSON 对象")
    if data.get("schemaVersion") != SCHEMA_VERSION:
        raise StoreError("数据文件 schemaVersion 不受支持")
    meta = data.get("meta")
    if not isinstance(meta, dict):
        raise StoreError("数据文件缺少有效的 meta")
    settings = data.get("settings")
    if not isinstance(settings, dict):
        raise StoreError("数据文件缺少有效的 settings")
    for key in ("courses", "tasks", "importantDays"):
        if not isinstance(data.get(key), list):
            raise StoreError(f"数据文件缺少有效的 {key}")
    if data.get("weatherCache") is not None and not isinstance(data.get("weatherCache"), dict):
        raise StoreError("数据文件 weatherCache 无效")


class Store:
    """Thread-safe wrapper around data/app-data.json."""

    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._data = self._load_or_create()

    # ---- loading / writing -------------------------------------------------
    def _load_or_create(self) -> dict:
        if not self.path.exists():
            data = default_data()
            try:
                self._write(data)
            except Exception as exc:  # pragma: no cover - unusual filesystem failure
                raise StoreError(f"无法创建数据文件：{exc}") from exc
            return data
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except Exception as exc:
            raise StoreError(f"数据文件损坏，无法解析：{exc}") from exc
        try:
            validate_root(data)
        except StoreError:
            raise
        # Fill missing top-level fields added by later versions of the app.
        base = default_data()
        for key, value in base.items():
            data.setdefault(key, copy.deepcopy(value))
        return data

    def _write(self, data: dict) -> None:
        validate_root(data)
        tmp = self.path.with_name(self.path.name + ".tmp")
        text = json.dumps(data, ensure_ascii=False, indent=2)
        last_exc = None
        for attempt in range(3):
            try:
                with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
                    handle.write(text)
                    handle.flush()
                    try:
                        os.fsync(handle.fileno())
                    except OSError:
                        pass
                os.replace(tmp, self.path)
                return
            except PermissionError as exc:  # file may be briefly locked on Windows
                last_exc = exc
                time.sleep(0.05 * (attempt + 1))
            except Exception:
                try:
                    if tmp.exists():
                        tmp.unlink()
                except OSError:
                    pass
                raise
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise StoreError(f"无法写入数据文件：{last_exc}")

    # ---- public API --------------------------------------------------------
    def snapshot(self) -> dict:
        with self._lock:
            return copy.deepcopy(self._data)

    def replace(self, new_data: dict) -> None:
        with self._lock:
            validate_root(new_data)
            self._write(new_data)
            self._data = copy.deepcopy(new_data)

    def update(self, mutator):
        """Apply mutator to a copy; persist only if it returns without error."""
        with self._lock:
            new_data = copy.deepcopy(self._data)
            result = mutator(new_data)
            validate_root(new_data)
            self._write(new_data)
            self._data = new_data
            return result

    def clear(self) -> dict:
        data = default_data()
        with self._lock:
            self._write(data)
            self._data = data
        return copy.deepcopy(data)
