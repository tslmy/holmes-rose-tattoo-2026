"""tools/build_engine.py (LMY-117): the build record and the command list."""

import json
import tempfile
import unittest
from pathlib import Path

import build_engine as be


class BuildEngineTest(unittest.TestCase):
    def test_add_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "engines.json")
            be.add_record(path, {"name": "b", "commit": "2"})
            be.add_record(path, {"name": "a", "commit": "1"})
            self.assertEqual([e["name"] for e in json.loads(path.read_text())["binaries"]], ["b", "a"])
            with self.assertRaises(ValueError):
                be.add_record(path, {"name": "a", "commit": "3"})
            self.assertEqual(len(json.loads(path.read_text())["binaries"]), 2)

    def test_add_record_keeps_other_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "engines.json")
            path.write_text(json.dumps({"note": "keep", "binaries": []}))
            be.add_record(path, {"name": "a"})
            self.assertEqual(json.loads(path.read_text())["note"], "keep")

    def test_commands(self):
        steps = be.build_commands(Path("/w"), ["--x", "--y"], 4)
        self.assertEqual(steps, [["./configure", "--x", "--y"], ["make", "-j4"]])


if __name__ == "__main__":
    unittest.main()
