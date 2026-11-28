"""Acceptance test for remaster.light_grades (per-room light grades for the photoreal heroes).

Why: the palette-derived grades (remaster.grades, docs/phase3-sprites.md "Sprite iteration 3") barely move the
video-generated heroes, so in a night street they stay studio-bright and look pasted on (docs/r2c-review.md).
This module measures each redrawn room's light where the figures stand and turns it into a gentle per-room
colour gain, composed with the palette grade already in the room's grade.json.

Layout: a pack has scene_NNN/background@2x.png and, optionally, scene_NNN/grade.json:
{"version": 1, "scene": N, "grades": {"<resource>": {"matrix": [[r, g, b, off] x 3], "strength": 1.0}}}
The engine applies matrix rows to sRGB values in 0..1 (offset in the same units).
"""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from remaster import light_grades as lg

IDENTITY = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]


def _bg(path: Path, top: tuple, band: tuple, size=(200, 100)) -> None:
    """Background whose top 45% is `top` and the rest `band` (RGB 0..255)."""
    w, h = size
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = band
    a[: int(h * 0.45)] = top
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a).save(path)


class LightGrades(unittest.TestCase):
    def test_band_stats_ignore_the_top_of_the_room(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bg.png"
            _bg(p, top=(250, 250, 250), band=(40, 60, 80))
            s = lg.band_stats(p)
            # mean sRGB 0..1 over rows from 45% to 95% of the height
            np.testing.assert_allclose(s, [40 / 255, 60 / 255, 80 / 255], atol=1e-3)

    def test_light_matrix_is_identity_at_the_reference(self):
        m = lg.light_matrix([0.3, 0.3, 0.3], [0.3, 0.3, 0.3])
        np.testing.assert_allclose(m, IDENTITY, atol=1e-9)

    def test_light_matrix_darkens_and_tints_within_caps(self):
        # a dark, warm room: gains below 1, red kept more than blue, all within [lo, hi]
        m = np.array(lg.light_matrix([0.20, 0.12, 0.06], [0.40, 0.40, 0.40], strength=0.6, lo=0.45, hi=1.15))
        gains = np.diag(m[:, :3])
        self.assertTrue(np.all(gains <= 1.0))
        self.assertTrue(np.all(gains >= 0.45 - 1e-9))
        self.assertGreater(gains[0], gains[2])
        np.testing.assert_allclose(m[:, 3], 0.0)
        # off-diagonal terms are zero: a pure per-channel gain
        self.assertEqual(np.count_nonzero(m[:, :3] - np.diag(gains)), 0)
        # gain = clip((room / reference) ** strength, lo, hi) per channel
        np.testing.assert_allclose(gains[0], (0.20 / 0.40) ** 0.6, rtol=1e-9)

    def test_light_matrix_caps_brightening(self):
        m = np.array(lg.light_matrix([0.9, 0.9, 0.9], [0.3, 0.3, 0.3], strength=1.0, lo=0.45, hi=1.15))
        np.testing.assert_allclose(np.diag(m[:, :3]), [1.15, 1.15, 1.15])

    def test_compose_applies_palette_first_then_light(self):
        palette = [[1.0, 0.0, 0.0, 0.1], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]
        light = [[0.5, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]
        m = np.array(lg.compose(palette, light))
        x = np.array([0.4, 0.5, 0.6, 1.0])
        p = np.array(palette) @ x
        expected = np.array(light)[:, :3] @ p + np.array(light)[:, 3]
        np.testing.assert_allclose(m @ x, expected, atol=1e-9)

    def test_write_light_grades_composes_with_existing_and_creates_missing(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d)
            _bg(pack / "scene_001/background@2x.png", top=(200, 200, 200), band=(30, 30, 30))   # dark
            _bg(pack / "scene_002/background@2x.png", top=(10, 10, 10), band=(120, 120, 120))  # mid
            _bg(pack / "scene_003/background@2x.png", top=(10, 10, 10), band=(120, 120, 120))  # mid
            existing = {"version": 1, "scene": 2, "grades": {
                "svgawalk_vgs": {"matrix": [[1.0, 0.0, 0.0, 0.05], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]],
                                 "strength": 1.0},
                "other_vgs": {"matrix": IDENTITY, "strength": 1.0}}}
            (pack / "scene_002/grade.json").write_text(json.dumps(existing))
            report = lg.write_light_grades(pack, ["svgawalk_vgs", "watson_vgs"], strength=0.6)

            g1 = json.loads((pack / "scene_001/grade.json").read_text())
            self.assertEqual(g1["version"], 1)
            self.assertEqual(g1["scene"], 1)
            self.assertEqual(set(g1["grades"]), {"svgawalk_vgs", "watson_vgs"})
            d1 = np.diag(np.array(g1["grades"]["watson_vgs"]["matrix"])[:, :3])
            self.assertTrue(np.all(d1 < 1.0))  # the dark room darkens the heroes

            g2 = json.loads((pack / "scene_002/grade.json").read_text())
            # untouched resources stay; the reference is the median band, so a mid room is ~identity
            self.assertEqual(g2["grades"]["other_vgs"]["matrix"], IDENTITY)
            m2 = np.array(g2["grades"]["svgawalk_vgs"]["matrix"])
            np.testing.assert_allclose(m2[:, :3], np.eye(3), atol=1e-6)
            np.testing.assert_allclose(m2[0, 3], 0.05, atol=1e-6)  # the palette offset survives

            self.assertEqual(set(report["scenes"]), {1, 2, 3})
            self.assertIn("gains", report["scenes"][1])
            self.assertEqual(len(report["reference"]), 3)

    def test_write_light_grades_can_skip_scenes(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d)
            _bg(pack / "scene_001/background@2x.png", top=(0, 0, 0), band=(30, 30, 30))
            _bg(pack / "scene_002/background@2x.png", top=(0, 0, 0), band=(120, 120, 120))
            lg.write_light_grades(pack, ["svgawalk_vgs"], skip=[1])
            self.assertFalse((pack / "scene_001/grade.json").exists())
            self.assertTrue((pack / "scene_002/grade.json").exists())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "pack"
            _bg(pack / "scene_001/background@2x.png", top=(0, 0, 0), band=(30, 30, 30))
            _bg(pack / "scene_002/background@2x.png", top=(0, 0, 0), band=(120, 120, 120))
            out = Path(d) / "report.json"
            rc = lg.main([str(pack), "--resources", "svgawalk_vgs", "watson_vgs", "--strength", "0.5",
                          "--report", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue(out.is_file())
            self.assertEqual(json.loads(out.read_text())["strength"], 0.5)


if __name__ == "__main__":
    unittest.main()
