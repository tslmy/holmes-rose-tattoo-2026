"""Synthetic checks for tools/consistency (no game data): metrics see each kind of drift, locks reduce it.

Run: PYTHONPATH=tools python -m unittest tools.tests.test_consistency
"""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from consistency import locks, metrics
from consistency.assets import load_asset

W, H = 40, 80  # native size; stored frames are 2x with an 8 px native margin (origin -8, -8)
COAT, SCARF, SKIN = (110, 110, 110), (170, 150, 120), (220, 180, 150)


def native_frame(t: int) -> np.ndarray:
    """A 'figure': head, scarf band, coat; it walks right by 1 px per frame (loop of 8)."""
    im = np.zeros((H, W, 4), np.uint8)
    x = 10 + (t % 8)
    im[4:16, x + 4:x + 14] = SKIN + (255,)
    im[16:24, x:x + 18] = SCARF + (255,)
    im[24:76, x:x + 18] = COAT + (255,)
    # 1996-style ordered dither on the coat
    yy, xx = np.mgrid[24:76, x:x + 18]
    im[24:76, x:x + 18, :3] = (im[24:76, x:x + 18, :3].astype(int) + ((yy + xx) % 2)[..., None] * 12).clip(0, 255)
    return im


def stored(nat: np.ndarray, coat=COAT, scarf=SCARF, noise=0.0, seed=0) -> np.ndarray:
    """Remastered stand-in: 2x, margin 8 native px, colours possibly drifted, optional per-frame texture noise."""
    rng = np.random.default_rng(seed)
    big = np.zeros(((H + 16) * 2, (W + 16) * 2, 4), np.uint8)
    up = np.repeat(np.repeat(nat, 2, 0), 2, 1).astype(np.float32)
    rgb = up[..., :3]
    a = up[..., 3] > 0
    is_coat = np.all(np.abs(rgb - COAT) < 20, -1) & a
    is_scarf = np.all(np.abs(rgb - SCARF) < 5, -1) & a
    rgb[is_coat] = coat
    rgb[is_scarf] = scarf
    if noise:
        rgb[a] += rng.normal(0, noise, (a.sum(), 3))
    big[16:16 + 2 * H, 16:16 + 2 * W, :3] = rgb.clip(0, 255).astype(np.uint8)
    big[16:16 + 2 * H, 16:16 + 2 * W, 3] = up[..., 3].astype(np.uint8)
    return big


class ConsistencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        old = cls.tmp / "old"
        old.mkdir()
        for t in range(8):
            Image.fromarray(native_frame(t), "RGBA").save(old / f"frame_{t:03d}.png")
        fj = {"version": 1, "defaults": {"origin": [-8, -8], "alpha": "own"}}
        variants = {
            "faithful": dict(),
            "drifted": dict(coat=(100, 125, 95), scarf=(200, 90, 40)),      # olive coat, orange scarf
            "crawly": dict(noise=14.0),                                     # texture changes every frame
            "faithful2": dict(),                                            # a second asset, same character
        }
        for name, kw in variants.items():
            d = cls.tmp / name
            d.mkdir()
            (d / "frames.json").write_text(json.dumps(fj))
            for t in range(8):
                Image.fromarray(stored(native_frame(t), seed=t, **kw), "RGBA").save(d / f"frame_{t:03d}@2x.png")

    def asset(self, name, char="hero"):
        return load_asset(name, char, "res", self.tmp / "old", self.tmp / name, list(range(8)), loop=True, k_parts=4)

    def test_fidelity_sees_colour_drift(self):
        good = metrics.fidelity(self.asset("faithful"))
        bad = metrics.fidelity(self.asset("drifted"))
        self.assertGreater(good["sil_iou_mean"], 0.95)
        self.assertLess(good["part_dE_max"], 5)
        self.assertGreater(bad["part_dE_max"], 20)

    def test_temporal_sees_crawl(self):
        good = metrics.temporal(self.asset("faithful"))
        bad = metrics.temporal(self.asset("crawly"))
        self.assertGreater(bad["crawl"], good["crawl"] * 2)

    def test_cross_identity_sees_drift(self):
        same = metrics.cross_identity([self.asset("faithful"), self.asset("faithful2")])["hero"]
        diff = metrics.cross_identity([self.asset("faithful"), self.asset("drifted")])["hero"]
        self.assertGreater(diff["body_new"], same["body_new"] + 0.2)

    def test_palette_lock_fixes_colour_drift(self):
        a = self.asset("drifted")
        before = metrics.fidelity(a)["part_dE_max"]
        for f, rgb in zip(a.frames, locks.palette_lock(a)):
            f.new = rgb
        after = metrics.fidelity(a)["part_dE_max"]
        self.assertLess(after, before / 3)

    def test_detail_pin_reduces_crawl(self):
        a = self.asset("crawly")
        before = metrics.temporal(a)["crawl"]
        pinned = locks.detail_pin([f.new for f in a.frames], [f.new_a for f in a.frames], loop=True)
        for f, rgb in zip(a.frames, pinned):
            f.new = rgb
        after = metrics.temporal(a)["crawl"]
        self.assertLess(after, before * 0.8)

    def test_detail_sees_softness(self):
        import cv2
        a = self.asset("crawly")
        crisp = metrics.detail(a)["detail"]
        for f in a.frames:
            f.new = cv2.GaussianBlur(f.new, (0, 0), 2.0)
        self.assertLess(metrics.detail(a)["detail"], crisp * 0.6)


if __name__ == "__main__":
    unittest.main()
