"""redraw_bg.match_to_surround: an edit that is brighter overall composites without visible boxes (LMY-121)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.stages.redraw_bg import match_to_surround  # noqa: E402


class Match(unittest.TestCase):
    def test_global_relight_is_undone_and_content_change_kept(self):
        picture = np.full((60, 80, 3), 100, np.float32)
        picture[25:35, 35:45] = 220  # the switch
        edit = np.full((60, 80, 3), 150, np.float32)  # switch gone, whole frame brighter
        alpha = np.zeros((60, 80), np.float32)
        alpha[22:38, 32:48] = 1
        out = match_to_surround(edit, picture, alpha, sigma=12)
        np.testing.assert_allclose(out[22:38, 32:48], 100, atol=1.5)


if __name__ == "__main__":
    unittest.main()
