"""P1 tests: JSON store persistence, isolation, corruption safety and validation."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

from store import SCHEMA_VERSION, Store, StoreError, default_data  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = make_tempdir()
        self.path = Path(self.tmp_dir) / "data" / "app-data.json"
        self.store = Store(self.path)

    def tearDown(self):
        cleanup_tempdir(self.tmp_dir)

    def test_first_run_creates_default_file(self):
        self.assertTrue(self.path.exists())
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["schemaVersion"], SCHEMA_VERSION)
        self.assertEqual(data["settings"]["theme"], "light")
        self.assertEqual(data["tasks"], [])
        self.assertEqual(self.store.snapshot(), default_data())

    def test_snapshot_is_isolated_from_store(self):
        snap = self.store.snapshot()
        snap["tasks"].append({"id": "x"})
        snap["settings"]["theme"] = "dark"
        self.assertEqual(self.store.snapshot()["tasks"], [])
        self.assertEqual(self.store.snapshot()["settings"]["theme"], "light")

    def test_update_persists_to_disk(self):
        def mutate(data):
            data["settings"]["city"] = "武汉"
            data["settings"]["theme"] = "dark"
            return data["settings"]["city"]

        result = self.store.update(mutate)
        self.assertEqual(result, "武汉")
        reloaded = Store(self.path).snapshot()
        self.assertEqual(reloaded["settings"]["city"], "武汉")
        self.assertEqual(reloaded["settings"]["theme"], "dark")

    def test_update_error_leaves_data_and_file_untouched(self):
        before = self.path.read_text(encoding="utf-8")

        def mutate(data):
            data["settings"]["city"] = "北京"
            raise RuntimeError("boom")

        with self.assertRaises(RuntimeError):
            self.store.update(mutate)
        self.assertEqual(self.store.snapshot()["settings"]["city"], "")
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_update_invalid_results_are_not_saved(self):
        before = self.path.read_text(encoding="utf-8")

        def mutate(data):
            data["tasks"] = "not-a-list"

        with self.assertRaises(StoreError):
            self.store.update(mutate)
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_corrupted_file_raises_and_is_not_overwritten(self):
        broken = "{ this is not json"
        self.path.write_text(broken, encoding="utf-8")
        with self.assertRaises(StoreError) as ctx:
            Store(self.path)
        self.assertIn("数据文件损坏", str(ctx.exception))
        self.assertEqual(self.path.read_text(encoding="utf-8"), broken)

    def test_unsupported_schema_raises(self):
        bad = default_data()
        bad["schemaVersion"] = 99
        self.path.write_text(json.dumps(bad), encoding="utf-8")
        with self.assertRaises(StoreError):
            Store(self.path)

    def test_replace_leaves_no_tmp_and_persists(self):
        data = default_data()
        data["settings"]["city"] = "上海"
        self.store.replace(data)
        self.assertFalse((self.path.parent / (self.path.name + ".tmp")).exists())
        self.assertEqual(Store(self.path).snapshot()["settings"]["city"], "上海")

    def test_clear_resets_default(self):
        self.store.update(lambda d: d["settings"].update({"city": "广州"}))
        cleared = self.store.clear()
        self.assertEqual(cleared, default_data())
        self.assertEqual(Store(self.path).snapshot(), default_data())


if __name__ == "__main__":
    unittest.main()
