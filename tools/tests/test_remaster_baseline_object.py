"""assemble.baseline_object: a lost room object comes back from the 1996 plate (LMY-124)."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.config import load_config  # noqa: E402
from remaster.stages import assemble, baseline  # noqa: E402


class BaselineObject(unittest.TestCase):
    def test_object_returns_and_takes_the_surrounding_brightness(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "remaster.toml").write_text("[golden]\nscenes = [4]\n")
            cfg = load_config(Path(t) / "remaster.toml")
            old = np.full((200, 200, 3), 80, np.uint8)
            old[80:120, 80:120] = (160, 40, 40)  # the red case
            out = baseline.out_root(cfg) / "scene_012"
            out.mkdir(parents=True)
            Image.fromarray(old).save(out / "plate_esrgan.png")
            redraw = Image.fromarray(np.full((200, 200, 3), 100, np.uint8))  # brighter, case gone
            alpha = Image.new("L", (40, 40), 255)
            cut = np.asarray(assemble.baseline_object(cfg, 12, redraw, alpha, 40, 40, flipped=False), np.float32)
            self.assertEqual(cut.shape, (40, 40, 3))
            np.testing.assert_allclose(cut[20, 20], (200, 50, 50), atol=3)


if __name__ == "__main__":
    unittest.main()
