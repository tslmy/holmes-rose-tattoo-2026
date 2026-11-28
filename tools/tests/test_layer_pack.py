"""tools/layer_pack.py: build a candidate pack from a base pack plus finished layers (r2c)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

import layer_pack as lp


def png(path: Path, size=(4, 6), color=(255, 0, 0, 255)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, color).save(path)


class LayerPackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.base = t / "base"
        png(self.base / "scene_044" / "background@2x.png", (8, 8), (10, 20, 30, 255))
        png(self.base / "sprites" / "svgawalk_vgs" / "frame_000@2x.png")
        png(self.base / "sprites" / "svgawalk_vgs" / "frame_001@2x.png")
        png(self.base / "sprites" / "scene_044" / "room_001" / "frame_000@2x.png")
        (self.base / "manifest.json").write_text(json.dumps({"name": "base"}))
        self.walk = t / "walk_000"
        png(self.walk / "svgawalk_vgs" / "frame_000@2x.png", color=(0, 0, 255, 255))
        (self.walk / "score.json").write_text("{}")
        self.ship = t / "ship"
        png(self.ship / "sprites" / "scene_044" / "room_001" / "frame_000@2x.png", color=(0, 255, 0, 255))
        (self.ship / "sprites" / "scene_044" / "room_001" / "frames.json").write_text("{}")
        (self.ship / "manifest-3d.json").write_text(json.dumps({"objects": [{"scene": 44, "object": "44FAN"}]}))
        self.ref = t / "ref"
        png(self.ref / "scene_044" / "background@2x.png", (8, 8), (10, 20, 30, 255))
        self.dest = t / "dest"

    def tearDown(self):
        self.tmp.cleanup()

    def pixel(self, path):
        return Image.open(path).convert("RGBA").getpixel((0, 0))

    def test_walks_then_3d(self):
        report = lp.build(self.base, self.dest, walks=[self.walk], three_d=self.ship, three_d_ref=self.ref)
        s = self.dest / "sprites"
        self.assertEqual(self.pixel(s / "svgawalk_vgs" / "frame_000@2x.png"), (0, 0, 255, 255))
        self.assertEqual(self.pixel(s / "svgawalk_vgs" / "frame_001@2x.png"), (255, 0, 0, 255))
        self.assertEqual(self.pixel(s / "scene_044" / "room_001" / "frame_000@2x.png"), (0, 255, 0, 255))
        self.assertTrue((s / "scene_044" / "room_001" / "frames.json").is_file())
        self.assertFalse((s / "score.json").exists())  # only <resource>/frame_*.png files are layered
        # the base pack is untouched
        self.assertEqual(self.pixel(self.base / "sprites" / "svgawalk_vgs" / "frame_000@2x.png"), (255, 0, 0, 255))
        manifest = json.loads((self.dest / "manifest.json").read_text())
        self.assertEqual(manifest["name"], "base")
        layers = manifest["layers"]
        self.assertEqual(layers["base"], str(self.base))
        self.assertEqual(layers["walks"], [{"dir": str(self.walk), "frames": 1}])
        self.assertEqual(layers["three_d"], {"dir": str(self.ship), "objects": 1, "files": 2})
        self.assertEqual(report, layers)

    def test_poses_layer_after_walks(self):
        png(self.base / "sprites" / "tright_vgs" / "frame_000@2x.png", size=(3, 5))
        poses = Path(self.tmp.name) / "poses"
        png(poses / "tright_vgs" / "frame_000@2x.png", size=(3, 5), color=(7, 7, 7, 255))
        (poses / "tright_vgs.score.json").write_text("{}")  # beside the resource folders: ignored
        # a pose frame for the same file as a walk frame wins, since poses come second
        png(poses / "svgawalk_vgs" / "frame_000@2x.png", color=(8, 8, 8, 255))
        report = lp.build(self.base, self.dest, walks=[self.walk], poses=[poses])
        s = self.dest / "sprites"
        self.assertEqual(self.pixel(s / "tright_vgs" / "frame_000@2x.png"), (7, 7, 7, 255))
        self.assertEqual(self.pixel(s / "svgawalk_vgs" / "frame_000@2x.png"), (8, 8, 8, 255))
        self.assertEqual(report["poses"], [{"dir": str(poses), "frames": 2}])
        self.assertEqual(report["walks"], [{"dir": str(self.walk), "frames": 1}])
        # layered hero frames are neutral masters with their own alpha: without this sidecar the engine
        # clips them to the 1996 silhouette and skips the room grade
        side = json.loads((s / "tright_vgs" / "frames.json").read_text())
        self.assertEqual(side["defaults"], {"origin": [0, 0], "alpha": "own", "graded": True})
        self.assertEqual(side["resource"], "tright_vgs")

    def test_pose_size_mismatch_refused(self):
        png(self.base / "sprites" / "tright_vgs" / "frame_000@2x.png", size=(3, 5))
        poses = Path(self.tmp.name) / "poses"
        png(poses / "tright_vgs" / "frame_000@2x.png", size=(4, 5))
        with self.assertRaisesRegex(ValueError, "pose frame size mismatch: tright_vgs/frame_000@2x.png"):
            lp.build(self.base, self.dest, poses=[poses])
        self.assertFalse(self.dest.exists())

    def test_walk_size_mismatch_refused_and_nothing_left(self):
        png(self.walk / "svgawalk_vgs" / "frame_000@2x.png", size=(5, 6))
        with self.assertRaisesRegex(ValueError, "frame_000@2x.png"):
            lp.build(self.base, self.dest, walks=[self.walk])
        self.assertFalse(self.dest.exists())

    def test_walk_frame_missing_in_base_refused(self):
        png(self.walk / "svgawalk_vgs" / "frame_099@2x.png")
        with self.assertRaisesRegex(ValueError, "frame_099@2x.png"):
            lp.build(self.base, self.dest, walks=[self.walk])
        self.assertFalse(self.dest.exists())

    def test_3d_background_mismatch_refused(self):
        png(self.ref / "scene_044" / "background@2x.png", (8, 8), (11, 20, 30, 255))
        with self.assertRaisesRegex(ValueError, "scene_044"):
            lp.build(self.base, self.dest, three_d=self.ship, three_d_ref=self.ref)
        self.assertFalse(self.dest.exists())

    def test_3d_extra_replaces_rebuilt_scene_and_skips_its_check(self):
        png(self.ref / "scene_044" / "background@2x.png", (8, 8), (11, 20, 30, 255))  # the base changed scene 44
        extra = Path(self.tmp.name) / "extra"
        png(extra / "sprites" / "scene_044" / "room_001" / "frame_000@2x.png", color=(9, 9, 9, 255))
        report = lp.build(self.base, self.dest, three_d=self.ship, three_d_ref=self.ref, three_d_extra=extra)
        self.assertEqual(self.pixel(self.dest / "sprites" / "scene_044" / "room_001" / "frame_000@2x.png"), (9, 9, 9, 255))
        self.assertEqual(report["three_d"]["extra"], {"dir": str(extra), "files": 1})

    def test_existing_destination_refused(self):
        self.dest.mkdir()
        with self.assertRaises(FileExistsError):
            lp.build(self.base, self.dest, walks=[self.walk])

    def test_typeset_runs_last_into_destination(self):
        calls = []

        def fake_typeset(argv):
            src, dst = Path(argv[0]), Path(argv[1])
            # the walks are already in the stage pack that typeset reads
            calls.append(self.pixel(src / "sprites" / "svgawalk_vgs" / "frame_000@2x.png"))
            lp.clone_tree(src, dst)
            return 0

        with mock.patch.object(lp, "run_typeset", side_effect=fake_typeset):
            lp.build(self.base, self.dest, walks=[self.walk], typeset=True)
        self.assertEqual(calls, [(0, 0, 255, 255)])
        self.assertTrue((self.dest / "sprites" / "svgawalk_vgs" / "frame_000@2x.png").is_file())
        self.assertEqual(json.loads((self.dest / "manifest.json").read_text())["layers"]["typeset"], True)
        # the stage pack is removed
        self.assertEqual(sorted(p.name for p in self.dest.parent.iterdir() if p.name.startswith("dest")), ["dest"])

    def test_typeset_failure_cleans_up(self):
        with mock.patch.object(lp, "run_typeset", return_value=2):
            with self.assertRaises(RuntimeError):
                lp.build(self.base, self.dest, walks=[self.walk], typeset=True)
        self.assertEqual([p.name for p in self.dest.parent.iterdir() if p.name.startswith("dest")], [])


if __name__ == "__main__":
    unittest.main()
