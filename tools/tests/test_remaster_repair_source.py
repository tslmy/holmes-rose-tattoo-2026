"""Repair source choices made by eye (LMY-77, room 8).

A redraw rejected by eye ([assemble] rejected) must neither block repairs by "passing" nor be repaired, and
[bakeoff.repair_from] names the redraw a room's repairs start from (room 8: the only seed with every lamp dark,
whatever QA ranks best). Uses the fixtures of test_remaster_repair (L2-a fails 2 gates, L2-b fails 3, too many).
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.stages import qa, redraw_bg  # noqa: E402
from tests.test_remaster_repair import RepairTest, summary  # noqa: E402


class RepairSourceTest(unittest.TestCase):
    setUp = RepairTest.setUp
    write_source = RepairTest.write_source
    tearDown = RepairTest.tearDown

    def with_sections(self, assemble=None, bakeoff=None):
        orig = self.cfg.section

        def section(name):
            extra = {"assemble": assemble, "bakeoff": bakeoff}.get(name) or {}
            return {**orig(name), **extra}
        self.cfg.section = section

    def test_rejected_pass_does_not_block_repair(self):
        (qa.job_dir(self.cfg, 12, "web", "L2-b") / "qa.json").write_text(json.dumps(summary([], 0.5, passed=True)))
        self.assertIsNone(redraw_bg.repair_source(self.cfg, 12, "web"))
        self.with_sections(assemble={"rejected": ["12/web/L2-b"]})
        self.assertEqual(redraw_bg.rejected_levels(self.cfg, 12, "web"), {"L2-b"})
        self.assertEqual(redraw_bg.repair_source(self.cfg, 12, "web"), "L2-a")

    def test_rejected_near_miss_is_not_repaired(self):
        self.with_sections(assemble={"rejected": ["12/web/L2-a", "120/web/L2-a"]})
        self.assertEqual(redraw_bg.rejected_levels(self.cfg, 12, "web"), {"L2-a"})  # other rooms' entries ignored
        self.assertIsNone(redraw_bg.repair_source(self.cfg, 12, "web"))  # L2-b misses by too much

    def test_repair_from_names_the_source(self):
        self.assertEqual(redraw_bg.repair_source(self.cfg, 12, "web"), "L2-a")
        self.with_sections(bakeoff={"repair_from": {"12": "L2-b"}})
        self.assertEqual(redraw_bg.repair_from(self.cfg, 12), "L2-b")
        self.assertIsNone(redraw_bg.repair_from(self.cfg, 13))
        self.assertEqual(redraw_bg.repair_source(self.cfg, 12, "web"), "L2-b")


if __name__ == "__main__":
    unittest.main()
