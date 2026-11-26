"""fill_baseline: upscaled room images fill only the folders a sprite pack lacks."""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from remaster.sprite_pack import fill_baseline


class FillBaselineTest(unittest.TestCase):
    def test_copies_missing_rooms_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, native, new = root / "src", root / "native", root / "new"
            sizes = {"room_001": [(8, 6)], "room_002": [(8, 6)], "room_003": [(4, 4)], "room_004": [(8, 6)] }
            for room, made in sizes.items():
                (native / room).mkdir(parents=True)
                count = 2 if room == "room_004" else 1       # room_004 lacks its second source frame
                (native / room / "metadata.json").write_text(
                    json.dumps({"frames": [{"width": 4, "height": 3}] * count}))
                (src / "scene_001" / room).mkdir(parents=True)
                for i, size in enumerate(made):
                    Image.new("RGBA", size).save(src / "scene_001" / room / f"frame_{i:03d}@2x.png")
            (new / "sprites" / "scene_001" / "room_002").mkdir(parents=True)

            report = fill_baseline(new, src, lambda scene, room: native / room)

            out = new / "sprites" / "scene_001"
            self.assertTrue((out / "room_001" / "frame_000@2x.png").is_file())
            self.assertEqual(list((out / "room_002").iterdir()), [])
            self.assertEqual(report, {"rooms": 1, "frames": 1,
                                      "mismatch": ["scene_001/room_003", "scene_001/room_004"]})


if __name__ == "__main__":
    unittest.main()
