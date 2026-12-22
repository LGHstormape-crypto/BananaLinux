"""Offline checks for the China Edition CFM presentation layer."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "cfm_store", HERE.parent / "system/rootfs/usr/share/banana/filemanager/store.py")
cfm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cfm)


class StoreChinese(unittest.TestCase):
    def test_list(self):
        apps = json.loads((HERE / "catalog.json").read_text(encoding="utf8"))["apps"]
        strings = json.loads((HERE / "catalog.zh-CN.json").read_text(encoding="utf8"))
        rows = [dict(a, have="", new="1.2.3", state="available") for a in apps]
        rows.append(dict(id="untranslated", name="New", summary="New app", genre="Tool"))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True), patch.multiple(
                cfm, CACHE_DIR=tmp, PACKAGED_CATALOG=str(HERE / "catalog.json"),
                CATALOG_CACHE=str(Path(tmp) / "catalog.json"), _find_cli=lambda: "store",
                _cli_list=lambda: (rows, {"untranslated": "Original"}, {}, 0, ""),
                _extras=lambda ids: []):
            def listing():
                return json.loads(cfm.api_list()[2])["apps"]
            result = listing()
            self.assertEqual(len(result), len(rows))
            for app in result[:-1]:
                if app["id"] in strings:
                    for key, field in (("genre", "genre"), ("summary", "summary"), ("desc", "description")):
                        self.assertEqual(app[key], strings[app["id"]][field])
                        self.assertRegex(app[key], "[一-龥]")
                self.assertEqual(app["new"], "1.2.3")
            self.assertEqual(result[-1]["desc"], "Original")
            self.assertEqual(result[-1]["summary"], "New app")
            with patch.object(cfm, "_fetch", return_value=b'{"untranslated":{"summary":"Updated","new":"9"}}'):
                cfm._refresh_zh()
            with patch.object(cfm, "_fetch", return_value=b'bad'):
                cfm._refresh_zh()
            self.assertEqual(listing()[-1]["summary"], "Updated")
            self.assertEqual(listing()[-1]["desc"], "Original")
            self.assertNotIn("new", cfm._store_zh()["untranslated"])


if __name__ == "__main__":
    unittest.main()
