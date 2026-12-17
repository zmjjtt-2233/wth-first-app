"""Wallpaper Engine library scanner, path whitelist and file range helpers."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

DEFAULT_ROOTS = [
    Path(r"D:\Steam\steamapps\workshop\content\431960"),
    Path(r"D:\Steam\steamapps\common\wallpaper_engine\projects\defaultprojects"),
    Path(r"D:\Steam\steamapps\common\wallpaper_engine\projects\myprojects"),
]

WE_EXES = [
    Path(r"D:\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe"),
    Path(r"D:\Steam\steamapps\common\wallpaper_engine\wallpaper32.exe"),
]

WALLPAPER_TYPES = {"video", "scene", "web"}
VIDEO_EXTS = (".mp4", ".webm")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".gif")
WEB_EXTS = (".html", ".htm")


class WallpaperError(Exception):
    def __init__(self, message: str, code: str = "WALLPAPER_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------
def _norm(path: Path) -> str:
    return os.path.normcase(str(Path(path).resolve()))


def _within(path: Path, root: Path) -> bool:
    try:
        return os.path.commonpath([_norm(path), _norm(root)]) == _norm(root)
    except ValueError:  # different drives on Windows
        return False


def is_within_roots(path: Path, roots) -> bool:
    return any(_within(path, Path(root)) for root in roots)


def allowed_roots(settings: dict | None = None) -> list[Path]:
    """Default WE roots plus the configured library dir and current wallpaper project."""
    roots = list(DEFAULT_ROOTS)
    settings = settings or {}
    extra = str(settings.get("wallpaperLibraryPath") or "").strip()
    if extra:
        roots.append(Path(extra).expanduser())
    wallpaper = settings.get("wallpaper")
    if isinstance(wallpaper, dict):
        project = str(wallpaper.get("projectPath") or "").strip()
        if project:
            roots.append(Path(project).expanduser())
    return roots


def _locate_file(project_dir: Path, raw_value, extensions, root: Path) -> str:
    if isinstance(raw_value, str) and raw_value.strip():
        candidate = Path(raw_value.strip())
        if not candidate.is_absolute():
            candidate = project_dir / candidate
        candidate = candidate.resolve()
        if _within(candidate, root) and candidate.is_file():
            return str(candidate)
    for current, dirs, files in os.walk(project_dir):
        dirs.sort()
        for name in sorted(files):
            if name.lower().endswith(extensions):
                candidate = (Path(current) / name).resolve()
                if _within(candidate, root):
                    return str(candidate)
    return ""


def _read_project(project_dir: Path) -> dict | None:
    meta_path = project_dir / "project.json"
    if not meta_path.is_file():
        return None
    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    return raw if isinstance(raw, dict) else None


def _item_from_project(project_dir: Path, raw: dict, root: Path) -> dict | None:
    wp_type = raw.get("type")
    if wp_type not in WALLPAPER_TYPES:
        return None
    title = str(raw.get("title") or project_dir.name).strip() or project_dir.name
    media_path = ""
    preview_path = _locate_file(project_dir, raw.get("preview"), IMAGE_EXTS, root)
    if wp_type == "video":
        media_path = _locate_file(project_dir, raw.get("file"), VIDEO_EXTS, root)
    elif wp_type == "web":
        media_path = _locate_file(project_dir, raw.get("file"), WEB_EXTS, root)
    return {
        "title": title,
        "type": wp_type,
        "projectName": project_dir.name,
        "projectPath": str(project_dir),
        "mediaPath": media_path,
        "previewPath": preview_path,
    }


def scan(extra_paths=None, roots=None) -> list[dict]:
    """Scan roots for Wallpaper Engine projects containing project.json."""
    candidates: list[Path] = []
    if roots is not None:
        candidates.extend(Path(p).expanduser() for p in roots)
    else:
        candidates.extend(DEFAULT_ROOTS)
    if extra_paths:
        candidates.extend(Path(p).expanduser() for p in extra_paths)

    existing: list[Path] = []
    seen_roots: set[str] = set()
    for root in candidates:
        try:
            resolved = root.resolve()
        except OSError:
            continue
        if not resolved.is_dir():
            continue
        key = _norm(resolved)
        if key in seen_roots:
            continue
        seen_roots.add(key)
        existing.append(resolved)
    if not existing:
        raise WallpaperError("未找到壁纸库，请在“数据与设置”中指定壁纸库目录", "NO_LIBRARY")

    items: list[dict] = []
    seen_projects: set[str] = set()
    seen_titles: set[str] = set()
    for root in existing:
        for current, dirs, files in os.walk(root):
            dirs.sort()
            if "project.json" not in files:
                continue
            project_dir = Path(current).resolve()
            key = _norm(project_dir)
            if key in seen_projects:
                continue
            raw = _read_project(project_dir)
            if raw is None:
                continue
            item = _item_from_project(project_dir, raw, root)
            if item is None:
                continue
            title_key = item["title"].strip().lower()
            if title_key in seen_titles:
                continue
            seen_projects.add(key)
            seen_titles.add(title_key)
            items.append(item)
    items.sort(key=lambda x: x["title"].lower())
    return items


def build_wallpaper(payload: dict, roots) -> dict:
    """Validate a chosen Wallpaper Engine project and return the settings payload."""
    if not isinstance(payload, dict):
        raise WallpaperError("壁纸参数必须是 JSON 对象")
    project_raw = str(payload.get("projectPath") or "").strip()
    if not project_raw:
        raise WallpaperError("缺少壁纸工程路径")
    project_dir = Path(project_raw).expanduser().resolve()
    if not is_within_roots(project_dir, roots):
        raise WallpaperError("壁纸工程不在白名单目录中", "FORBIDDEN")
    if not project_dir.is_dir() or not (project_dir / "project.json").is_file():
        raise WallpaperError("壁纸工程不存在或缺少 project.json")
    raw = _read_project(project_dir)
    if raw is None:
        raise WallpaperError("无法读取壁纸的 project.json")
    wp_type = payload.get("type") or raw.get("type")
    if wp_type not in WALLPAPER_TYPES:
        raise WallpaperError("壁纸类型无效")
    title = str(payload.get("title") or raw.get("title") or project_dir.name).strip()
    root = next((Path(r) for r in roots if _within(project_dir, Path(r))), project_dir)
    media_path = ""
    preview_path = ""
    if wp_type == "video":
        media_path = _locate_file(project_dir, raw.get("file"), VIDEO_EXTS, root)
        preview_path = _locate_file(project_dir, raw.get("preview"), IMAGE_EXTS, root)
        if not media_path:
            raise WallpaperError("该视频壁纸缺少可播放的视频文件")
    elif wp_type == "web":
        media_path = _locate_file(project_dir, raw.get("file"), WEB_EXTS, root)
        preview_path = _locate_file(project_dir, raw.get("preview"), IMAGE_EXTS, root)
        if not media_path:
            raise WallpaperError("该网页壁纸缺少 HTML 入口文件")
    else:
        preview_path = _locate_file(project_dir, raw.get("preview"), IMAGE_EXTS, root)
        if not preview_path:
            raise WallpaperError("该壁纸缺少预览图")
    return {
        "title": title[:200],
        "type": wp_type,
        "projectPath": str(project_dir),
        "mediaPath": media_path,
        "previewPath": preview_path,
    }


def resolve_allowed_file(raw_path: str, roots) -> Path:
    if not raw_path or not str(raw_path).strip():
        raise WallpaperError("缺少文件路径", "BAD_PATH")
    candidate = Path(str(raw_path).strip()).expanduser()
    if not candidate.is_absolute():
        raise WallpaperError("文件路径无效", "BAD_PATH")
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise WallpaperError("文件路径无效", "BAD_PATH") from exc
    if not is_within_roots(resolved, roots):
        raise WallpaperError("不允许访问该路径", "FORBIDDEN")
    if not resolved.is_file():
        raise WallpaperError("文件不存在", "NOT_FOUND")
    return resolved


def web_project(project_path: str, roots) -> tuple[Path, Path]:
    """Validate a web wallpaper project and return (project dir, entry file)."""
    raw_path = str(project_path or "").strip()
    if not raw_path:
        raise WallpaperError("缺少壁纸工程路径", "BAD_PATH")
    project = Path(raw_path).expanduser()
    if not project.is_absolute():
        raise WallpaperError("壁纸工程路径无效", "BAD_PATH")
    try:
        project = project.resolve()
    except OSError as exc:
        raise WallpaperError("壁纸工程路径无效", "BAD_PATH") from exc
    if not is_within_roots(project, roots):
        raise WallpaperError("壁纸工程不在白名单目录中", "FORBIDDEN")
    if not project.is_dir() or not (project / "project.json").is_file():
        raise WallpaperError("壁纸工程不存在或缺少 project.json", "NOT_FOUND")
    raw = _read_project(project)
    if raw is None:
        raise WallpaperError("无法读取壁纸的 project.json", "BAD_PROJECT")
    if raw.get("type") != "web":
        raise WallpaperError("该壁纸工程不是网页类型", "NOT_WEB")
    entry = _locate_file(project, raw.get("file"), WEB_EXTS, project)
    if not entry:
        raise WallpaperError("该网页壁纸缺少 HTML 入口文件", "NO_ENTRY")
    return project, Path(entry)


def resolve_web_asset(project_dir: Path, relative: str | None) -> Path:
    """Resolve a URL sub-path strictly inside a web wallpaper project."""
    project = Path(project_dir).resolve()
    _, entry = web_project(str(project), [project])
    if not relative or not str(relative).strip():
        return entry
    value = str(relative)
    if "\x00" in value:
        raise WallpaperError("壁纸网页路径无效", "BAD_PATH")
    candidate = Path(value)
    if candidate.is_absolute() or candidate.drive or value.startswith(("/", "\\")):
        raise WallpaperError("壁纸网页路径无效", "BAD_PATH")
    target = (project / candidate).resolve()
    if not _within(target, project):
        raise WallpaperError("不允许访问壁纸工程之外的文件", "FORBIDDEN")
    if not target.is_file():
        raise WallpaperError("壁纸网页资源不存在", "NOT_FOUND")
    return target


def parse_range(header: str | None, size: int):
    """Parse a single bytes range. Returns (start, end) inclusive or None."""
    if not header:
        return None
    value = str(header).strip()
    if not value.lower().startswith("bytes="):
        raise ValueError("unsupported range unit")
    spec = value[6:].strip()
    if "," in spec:
        raise ValueError("multiple ranges are not supported")
    if "-" not in spec:
        raise ValueError("invalid range")
    start_text, end_text = spec.split("-", 1)
    start_text = start_text.strip()
    end_text = end_text.strip()
    if size <= 0:
        raise ValueError("empty file has no byte ranges")
    if start_text == "":
        if not end_text.isdigit():
            raise ValueError("invalid suffix range")
        suffix = int(end_text)
        if suffix <= 0:
            raise ValueError("invalid suffix range")
        start = max(0, size - suffix)
        end = size - 1
    else:
        if not start_text.isdigit():
            raise ValueError("invalid range start")
        start = int(start_text)
        if start >= size:
            raise ValueError("range start beyond file size")
        if end_text == "":
            end = size - 1
        else:
            if not end_text.isdigit():
                raise ValueError("invalid range end")
            end = int(end_text)
            if end < start:
                raise ValueError("range end before start")
            end = min(end, size - 1)
    return start, end


def open_wallpaper_engine() -> None:
    """Launch Wallpaper Engine via Steam protocol, falling back to the exe."""
    try:
        subprocess.Popen(
            ["cmd", "/c", "start", "", "steam://rungameid/431960"],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        return
    except Exception as last_exc:
        error = last_exc
    for exe in WE_EXES:
        if exe.is_file():
            try:
                subprocess.Popen(
                    [str(exe)],
                    shell=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                )
                return
            except Exception as exc:
                error = exc
    raise WallpaperError(f"无法打开 Wallpaper Engine：{error}")
