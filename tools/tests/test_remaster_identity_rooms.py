"""Acceptance test for delegate task `p2-stale-clean` (LMY-113). Do not edit to make it pass.

[geometry] identity_warp_rooms = [7, 16]: those rooms ship the identity warp, like a restore room with
identity_warp. geometry.identity_forced(cfg, scene, level) is True for a listed scene at any level; other rooms
behave as before. The geometry plan() fingerprint of a listed room differs from that of the same room unlisted;
the fingerprint of an unlisted room does not depend on the list.
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from remaster.jobs import JobSpec  # noqa: E402
from remaster.stages import geometry  # noqa: E402


class Cfg:
    work = Path("/nonexistent")

    def __init__(self, rooms):
        self.rooms = rooms

    def section(self, name):
        return {"identity_warp_rooms": self.rooms} if name == "geometry" else {}

    def threshold(self, name, default):
        return default


def fingerprints(rooms):
    specs = [JobSpec("redraw-bg", f"scene/{s:03d}/b/L2", {"scene": s, "backend": "b", "level": "L2"}, "x")
             for s in (7, 8)]
    with mock.patch.object(geometry.redraw_bg, "plan", lambda cfg, args: specs):
        return {s.params["scene"]: s.fingerprint for s in geometry.plan(Cfg(rooms), None)}


class Identity(unittest.TestCase):
    def test_forced(self):
        with mock.patch.object(geometry.redraw_bg, "variant", lambda cfg, level: {"restore": False}):
            self.assertTrue(geometry.identity_forced(Cfg([7, 16]), 7, "L2"))
            self.assertFalse(geometry.identity_forced(Cfg([7, 16]), 8, "L2"))
            self.assertFalse(geometry.identity_forced(Cfg([]), 7, "L2"))

    def test_fingerprint(self):
        plain, listed = fingerprints([]), fingerprints([7])
        self.assertNotEqual(plain[7], listed[7])
        self.assertEqual(plain[8], listed[8])


if __name__ == "__main__":
    unittest.main()
