"""tools/release_picks.py (LMY-114): the pins, the pinned config and the checks."""

import tomllib
import unittest

import release_picks as rp
from remaster.config import DEFAULT_CONFIG


class ReleasePicksTest(unittest.TestCase):
    def test_set_array_skips_brackets_in_comments_and_strings(self):
        text = '\n[a]\nx = ["]",\n # see [b.c]\n "2"]   # tail ]\ny = 1\n'
        out = rp.set_array(text, "a", "x", ["z"])
        self.assertEqual(tomllib.loads(out)["a"], {"x": ["z"], "y": 1})
        self.assertIn("# tail ]", out)

    def test_pinned_config_leaves_only_the_pick_eligible(self):
        text = DEFAULT_CONFIG.read_text(encoding="utf-8")
        raw = tomllib.loads(text)
        backend, levels = raw["bakeoff"]["backends"][0], raw["bakeoff"]["levels"]
        picks = {"rooms": {"1": {"source": "redraw", "backend": backend, "level": levels[0]},
                           "4": {"source": "baseline", "backend": None, "level": None}}}
        out = tomllib.loads(rp.pinned_config(text, picks, ["scene_014/room_010"]))
        rejected = set(out["assemble"]["rejected"])
        self.assertEqual([lv for lv in levels if f"1/{backend}/{lv}" not in rejected], [levels[0]])
        self.assertTrue(all(f"4/{backend}/{lv}" in rejected for lv in levels))
        self.assertIn(f"1/{backend}/{levels[0]}", out["assemble"]["accepted"])
        self.assertEqual(out["sprites"]["npcs"]["only"], ["scene_014/room_010"])
        for key in ("bakeoff", "clean_plates"):
            self.assertEqual(out[key], raw[key])

    def test_compare_state(self):
        pins = {"rooms": {"1": {"background_sha256": "a", "level": "L2"}, "2": {"background_sha256": "b"}},
                "resources": {"x": "1"}}
        state = {"rooms": {"1": {"background_sha256": "z"}}, "resources": {"x": "1", "y": "2"}}
        self.assertEqual(rp.compare_state(pins, state),
                         ["room 1: differs in background", "room 2: missing from the pack", "sprites/y: differs"])


if __name__ == "__main__":
    unittest.main()
