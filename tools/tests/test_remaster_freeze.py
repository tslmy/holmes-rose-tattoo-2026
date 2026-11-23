"""remaster.freeze_objects: animated texture objects show the redrawn background (LMY-75)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster import freeze_objects  # noqa: E402
from remaster.config import load_config  # noqa: E402
from remaster.stages import extract  # noqa: E402


class FreezeTest(unittest.TestCase):
    def test_freeze_writes_background_crop_with_alpha(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "remaster.toml").write_text('[paths]\nwork = "work"\n')
            cfg = load_config(root / "remaster.toml")
            rooms = extract.scene_dir(cfg, "rooms", 18)
            rooms.mkdir(parents=True)
            rooms.joinpath("metadata.json").write_text(json.dumps({"objects": [
                {"name": "18WTR01", "image_index": 6, "position": {"x": 10, "y": 20},
                 "sprite_type": "active_bg_shape", "scale_val": 256}]}))
            src = extract.scene_dir(cfg, "room-sprites", 18) / "room_006"
            src.mkdir(parents=True)
            frames = []
            for i in range(3):
                a = np.zeros((8, 12, 4), np.uint8)
                a[..., 0] = 30 * i
                a[2:8, :, 3] = 255                     # top two rows transparent
                Image.fromarray(a, "RGBA").save(src / f"frame_{i:03d}.png")
                frames.append({"file": f"frame_{i:03d}.png", "width": 12, "height": 8, "offset_x": 0, "offset_y": 0})
            src.joinpath("metadata.json").write_text(json.dumps({"frames": frames}))
            pack = root / "pack"
            (pack / "scene_018").mkdir(parents=True)
            bg = np.zeros((96, 128, 3), np.uint8)       # 2x room 64x48
            bg[..., 1] = np.arange(128)[None, :]
            Image.fromarray(bg).save(pack / "scene_018" / "background@2x.png")
            rec = freeze_objects.freeze(cfg, pack, 18, "18wtr01")
            self.assertEqual(rec["status"], "frozen")
            self.assertEqual(rec["frames"], 3)
            for i in range(3):
                out = np.asarray(Image.open(pack / "sprites" / "scene_018" / "room_006" / f"frame_{i:03d}@2x.png"))
                self.assertEqual(out.shape, (16, 24, 4))
                np.testing.assert_array_equal(out[..., :3], bg[40:56, 20:44])
                self.assertTrue((out[:4, :, 3] == 0).all())
                self.assertTrue((out[4:, :, 3] == 255).all())
            self.assertEqual(freeze_objects.freeze(cfg, pack, 18, "nope")["status"], "not found")


if __name__ == "__main__":
    unittest.main()
