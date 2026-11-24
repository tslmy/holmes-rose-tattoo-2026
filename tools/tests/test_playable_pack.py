"""The remaster pack builder puts per-room overrides where the runtime reads them: sprites/<resource>/."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PlayablePackTest(unittest.TestCase):
    def test_room_objects_and_canims_go_under_sprites(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bg, temporal, out = tmp / "bg", tmp / "temporal", tmp / "pack"
            for rel in ("scene_029/background@2x.png", "scene_029/room_004/frame_000@2x.png",
                        "scene_029/canim_002/frame_001@2x.png", "scene_028/background@2x.png",
                        "scene_029/pick.json", "scene_029/geometry.json",
                        "scene_029/room_004/frames.json"):
                (bg / rel).parent.mkdir(parents=True, exist_ok=True)
                (bg / rel).write_bytes(b"x")
            (temporal / "scene_029" / "room_004").mkdir(parents=True)
            (temporal / "scene_029" / "room_004" / "frame_000@2x.png").write_bytes(b"old")
            (temporal / "map_vgs").mkdir()
            (temporal / "map_vgs" / "frame_000@2x.png").write_bytes(b"oldmap")
            (tmp / "map.png").write_bytes(b"newmap")
            subprocess.run([sys.executable, str(ROOT / "tools/build_remaster_pack.py"),
                            "--background-dir", str(bg), "--sprite-dir", str(temporal), "--output-dir", str(out),
                            "--map", str(tmp / "map.png")],
                           check=True, capture_output=True)
            self.assertEqual((out / "sprites/map_vgs/frame_000@2x.png").read_bytes(), b"newmap")
            self.assertTrue((out / "scene_029/background@2x.png").is_file())
            self.assertTrue((out / "scene_028/background@2x.png").is_file())
            self.assertEqual((out / "sprites/scene_029/room_004/frame_000@2x.png").read_bytes(), b"x")
            self.assertTrue((out / "sprites/scene_029/canim_002/frame_001@2x.png").is_file())
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(manifest["room_override_frames_copied"], 2)
            # picture-space rooms carry their warp to scene_NNN/geometry.json (LMY-72)
            self.assertTrue((out / "scene_029/geometry.json").is_file())
            self.assertFalse((out / "scene_028/geometry.json").exists())
            self.assertEqual(manifest["room_geometry"], [29])
            self.assertEqual(manifest["sidecar_format"], 1)
            # a re-cut room object ships its frames.json next to its frames (LMY-89)
            self.assertTrue((out / "sprites/scene_029/room_004/frames.json").is_file())
            self.assertFalse((out / "sprites/scene_029/canim_002/frames.json").exists())


if __name__ == "__main__":
    unittest.main()
