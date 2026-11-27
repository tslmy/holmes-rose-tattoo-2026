"""assemble.smooth_overlay keeps no 1996 pixel and bounds the brightness change (LMY-125)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.stages.assemble import smooth_overlay  # noqa: E402


class SmoothOverlay(unittest.TestCase):
    def test_gain_is_bounded_and_alpha_kept(self):
        ref = np.full((20, 30, 3), 100, np.int32)
        fr = ref.copy()
        fr[10, 15] = 0  # a black fleck
        fr[:, :5] = 250  # a strong glow
        alpha = np.full((20, 30), 255, np.uint8)
        alpha[0, 0] = 0
        R = np.full((40, 60, 3), 120, np.uint8)
        out = smooth_overlay(fr, alpha, ref, R)
        self.assertEqual(out.shape, (40, 60, 4))
        self.assertEqual(out[0, 0, 3], 0)
        self.assertEqual(out[20, 40, 0], 120)  # unchanged area is the redraw
        self.assertGreater(out[20, 30, 0], 110)  # the fleck does not punch a hole
        self.assertEqual(out[20, 2, 0], 150)  # glow capped at 1.25x


if __name__ == "__main__":
    unittest.main()
