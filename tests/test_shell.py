"""P1 frontend shell tests: static HTML shell, six nav items, JS assets served."""
import sys
import threading
import unittest
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

import app  # noqa: E402
from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402

EXPECTED_NAV = [
    ("home", "首页总览"),
    ("courses", "今日课程"),
    ("weather", "天气与出行"),
    ("tasks", "任务倒计时"),
    ("days", "重要日子"),
    ("settings", "数据与设置"),
]


class ShellParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nav_items = []
        self.ids = set()
        self._current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("class") == "nav-item":
            self._current = {"route": attrs.get("data-route"), "href": attrs.get("href"), "text": ""}
            self.nav_items.append(self._current)

    def handle_data(self, data):
        if self._current is not None:
            self._current["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._current is not None:
            self._current["text"] = self._current["text"].strip()
            self._current = None


class ShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = make_tempdir()
        cls.server = app.create_server(port=0, store=Store(Path(cls.tmp_dir) / "app-data.json"))
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cleanup_tempdir(cls.tmp_dir)

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as resp:
            return resp.status, resp.headers, resp.read()

    def test_nav_has_six_items_in_order(self):
        _, _, body = self.get("/")
        parser = ShellParser()
        parser.feed(body.decode("utf-8"))
        self.assertEqual(len(parser.nav_items), 6)
        for item, (route, label) in zip(parser.nav_items, EXPECTED_NAV):
            self.assertEqual(item["route"], route)
            self.assertEqual(item["href"], f"#/{route}")
            self.assertEqual(item["text"], label)

    def test_shell_roots_exist(self):
        _, _, body = self.get("/")
        parser = ShellParser()
        parser.feed(body.decode("utf-8"))
        for element_id in ("wallpaper-layer", "topbar-clock", "sidebar", "view", "modal-root", "toast-root"):
            self.assertIn(element_id, parser.ids)
        html = body.decode("utf-8")
        self.assertIn('type="module"', html)
        self.assertIn("/js/main.js", html)
        self.assertIn("/css/app.css", html)

    def test_all_frontend_assets_served_with_expected_types(self):
        assets = {
            "/css/app.css": "text/css",
            "/js/main.js": "javascript",
            "/js/api.js": "javascript",
            "/js/router.js": "javascript",
            "/js/date-utils.js": "javascript",
            "/js/ui/modal.js": "javascript",
            "/js/ui/toast.js": "javascript",
            "/js/ui/form.js": "javascript",
            "/js/pages/home.js": "javascript",
            "/js/pages/courses.js": "javascript",
            "/js/pages/weather.js": "javascript",
            "/js/pages/tasks.js": "javascript",
            "/js/pages/importantDays.js": "javascript",
            "/js/pages/settings.js": "javascript",
        }
        for path, expected in assets.items():
            status, headers, body = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn(expected, headers.get("Content-Type", ""), path)
            self.assertGreater(len(body), 0, path)
            self.assertEqual(headers.get("Cache-Control"), "no-store", path)

    def test_placeholder_pages_render_titles(self):
        expected = {
            "home.js": "首页总览",
            "courses.js": "今日课程",
            "weather.js": "天气与出行",
            "tasks.js": "任务倒计时",
            "importantDays.js": "重要日子",
            "settings.js": "数据与设置",
        }
        base = ROOT / "public" / "js" / "pages"
        for filename, title in expected.items():
            text = (base / filename).read_text(encoding="utf-8")
            self.assertIn(title, text)
            self.assertIn("export default", text)

    def test_p7_courses_import_frontend_wiring(self):
        base = ROOT / "public" / "js" / "pages"
        courses = (base / "courses.js").read_text(encoding="utf-8")
        for token in (
            "openImportModal",
            "/api/smartcourse/captcha",
            "/api/smartcourse/login",
            "/api/smartcourse/import",
            "/api/smartcourse/cancel",
            'id="sc-student-id"',
            'id="sc-password"',
            'id="sc-captcha"',
            'id="sc-captcha-img"',
            "登录并识别课表",
            "识别到",
            "条上课时间",
            'name="mode"',
            'value="merge"',
            'value="overwrite"',
            "确认导入",
            "不会保存到数据文件或备份",
        ):
            self.assertIn(token, courses, token)
        self.assertNotIn("smartcourse 导入将在后续阶段接入", courses)

    def test_lunar_birthday_frontend_wiring(self):
        base = ROOT / "public" / "js"
        utils = (base / "date-utils.js").read_text(encoding="utf-8")
        for token in (
            "zh-CN-u-ca-chinese",
            "nextLunarOccurrence",
            "lunarParts",
            "formatLunarDate",
            "isLunarSupported",
        ):
            self.assertIn(token, utils, token)
        page = (base / "pages" / "importantDays.js").read_text(encoding="utf-8")
        for token in (
            'id="day-calendar"',
            'value="lunar"',
            'id="day-lunar-month"',
            'id="day-lunar-day"',
            'name="lunarLeapMonth"',
            "下次公历",
            "农历生日按每年重复计算",
            "calendar: \"lunar\"",
            "lunarMonth",
        ):
            self.assertIn(token, page, token)

    def test_p8_modal_confirm_and_home_wiring(self):
        base = ROOT / "public" / "js"
        modal = (base / "ui" / "modal.js").read_text(encoding="utf-8")
        for token in (
            'event.key !== "Escape"',
            "event.target === overlay",
            "controller.dismissible",
            "onClose",
        ):
            self.assertIn(token, modal, token)
        form = (base / "ui" / "form.js").read_text(encoding="utf-8")
        for token in (
            "confirmDialog",
            "resolve(false)",
            "modal.footerEl.append(cancelBtn, okBtn)",
            "cancelBtn.addEventListener",
        ):
            self.assertIn(token, form, token)
        home = (base / "pages" / "home.js").read_text(encoding="utf-8")
        for token in (
            "主卡 · 今日课程",
            "主卡 · 未完成任务",
            "天气摘要",
            "任务摘要",
            "课程摘要",
            "today-banner",
            "/api/tasks/${task.id}/complete",
            "ctx.onTick",
        ):
            self.assertIn(token, home, token)
        for page in ("courses.js", "tasks.js", "importantDays.js", "settings.js"):
            text = (base / "pages" / page).read_text(encoding="utf-8")
            self.assertIn("confirmDialog", text, page)
        courses = (base / "pages" / "courses.js").read_text(encoding="utf-8")
        for token in ("emptyStateHtml", "这里还没有课程", "从 smartcourse 导入", "手动添加"):
            self.assertIn(token, courses, token)

    def test_p6_settings_frontend_wiring(self):
        base = ROOT / "public" / "js"
        settings = (base / "pages" / "settings.js").read_text(encoding="utf-8")
        for token in (
            'id="theme-select"',
            'id="refresh-select"',
            'id="choose-wallpaper"',
            'id="open-we"',
            'id="export-backup"',
            'id="restore-backup"',
            'id="clear-all"',
            'id="wallpaper-current"',
            'id="wp-search"',
            "浏览器中仅预览",
            "/api/backup",
            "/api/backup/restore",
            "/api/clear",
            "/api/wallpapers",
            "/api/settings/wallpaper",
            "/api/system/open-wallpaper-engine",
            "不使用壁纸",
            "场景壁纸",
            "仅手动刷新",
            "[0, 15, 30, 60]",
        ):
            self.assertIn(token, settings, token)
        main_js = (base / "main.js").read_text(encoding="utf-8")
        self.assertIn("/api/wallpaper-file?path=", main_js)
        self.assertNotIn("/api/wallpaper/media?path=", main_js)
        self.assertNotIn("/api/wallpaper/preview?path=", main_js)

    def test_photo_timetable_frontend_wiring(self):
        base = ROOT / "public" / "js" / "pages"
        courses = (base / "courses.js").read_text(encoding="utf-8")
        for token in (
            "openPhotoImportModal",
            "照片识别导入",
            "js-photo-import-btn",
            "/api/course-photo/ocr",
            "/api/course-photo/parse",
            "/api/course-photo/import",
            'type="file"',
            "image/png,image/jpeg,image/bmp,image/gif,image/webp",
            "8MB",
            "重新解析文本",
            "合并：保留现有课程",
            "覆盖：用本次识别结果替换全部现有课程",
            'name="mode"',
            'value="merge"',
            'value="overwrite"',
        ):
            self.assertIn(token, courses, token)
        css = (ROOT / "public" / "css" / "app.css").read_text(encoding="utf-8")
        for token in (".photo-drop", ".photo-preview", ".photo-course-list", ".photo-course-row"):
            self.assertIn(token, css, token)

    def test_web_wallpaper_frontend_wiring(self):
        base = ROOT / "public" / "js"
        main_js = (base / "main.js").read_text(encoding="utf-8")
        for token in (
            "base64Url",
            "webWallpaperUrl",
            "/api/wallpaper-web/",
            "wallpaper-web-frame",
            'type === "web"',
            "allow-same-origin",
            "autoplay; fullscreen",
            "layer.style.backgroundImage",
            "wallpaper.previewPath",
        ):
            self.assertIn(token, main_js, token)
        settings = (base / "pages" / "settings.js").read_text(encoding="utf-8")
        for token in ("网页壁纸（可嵌入）", "网页壁纸将在页面中嵌入", "scene"):
            self.assertIn(token, settings, token)
        css = (ROOT / "public" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".wallpaper-layer iframe", css)

    def test_home_wallpaper_bar_frontend_wiring(self):
        home = (ROOT / "public" / "js" / "pages" / "home.js").read_text(encoding="utf-8")
        for token in (
            "home-wallpaper-section",
            "home-wallpaper-strip",
            "initWallpaperBar",
            "/api/wallpapers",
            "/api/settings/wallpaper",
            "wallpaperLibraryPath",
            'ctx.api.request("POST", "/api/settings/wallpaper", null)',
            "home-wallpaper-item",
            "默认背景",
            "管理壁纸",
        ):
            self.assertIn(token, home, token)
        css = (ROOT / "public" / "css" / "app.css").read_text(encoding="utf-8")
        for token in (
            ".home-wallpaper-section",
            ".home-wallpaper-strip",
            ".home-wallpaper-item",
            ".home-wallpaper-thumb",
            ".home-wallpaper-arrow",
            "--panel: rgba(255, 255, 255, 0.34);",
            "--panel-solid: rgba(255, 255, 255, 0.54);",
            "backdrop-filter: blur(16px) saturate(115%);",
            'html[data-theme="light"] .wallpaper-layer.has-wallpaper::after',
        ):
            self.assertIn(token, css, token)


if __name__ == "__main__":
    unittest.main()
