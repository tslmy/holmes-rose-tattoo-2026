"""Acceptance test for delegate task `p2-stale-clean` (LMY-109, LMY-103). Do not edit to make it pass.

clean_plates.cleaned(cfg, scene, pick) must refuse a clean.png that no longer matches its inputs, and
clean_plates.room_layers must treat the objects named in [clean_plates] state_objects like gated ones.

  clean_plates.source_path(cfg, scene, pick) -> Path: the picture clean-plates reads: for pick source "redraw"
      geometry.job_dir(cfg, scene, backend, level)/"final.png", else
      baseline.out_root(cfg)/f"scene_{scene:03d}"/"plate_esrgan.png".
  The clean-plates stamp gains `source_sha` = common.sha256_file(source_path(...)).
  cleaned() raises RuntimeError (message contains "clean-plates") when
    - clean.png is missing, or source/backend/level differ (as before);
    - the stamp has source_sha and it differs from the current source file's;
    - the stamp has no source_sha (old runs) and the source file's mtime is newer than clean.png's;
    - target/"record.json" objects != [layer.name for layer in room_layers(cfg, scene)[0]] or its
      extra_boxes != extra_boxes(cfg, scene).
  state_objects(cfg, scene) -> list of object names: settings["state_objects"].get(str(scene), []).
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from remaster import gated, plates  # noqa: E402
from remaster.stages import clean_plates as cp, common, geometry  # noqa: E402

PICK = {"source": "redraw", "backend": "b", "level": "L"}


class Cfg:
    def __init__(self, root, section):
        self.work = Path(root)
        self.root = Path(root)
        self._section = section

    def section(self, name):
        return self._section if name == "clean_plates" else {}


def a_layer(index, name):
    return SimpleNamespace(name=name, object_index=index, image_index=index)


class Stale(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Cfg(self.tmp.name, {"enabled": True})
        self.src = geometry.job_dir(self.cfg, 7, "b", "L") / "final.png"
        self.src.parent.mkdir(parents=True)
        self.src.write_bytes(b"one")
        self.target = cp.out_root(self.cfg) / "scene_007"
        self.target.mkdir(parents=True)
        (self.target / "clean.png").write_bytes(b"c")
        common.write_json(self.target / "record.json", {"objects": ["a"], "extra_boxes": []})
        patcher = mock.patch.object(cp, "room_layers", lambda cfg, scene: ([a_layer(1, "a")], []))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def stamp(self, **extra):
        common.write_stamp(self.target, "fp", **PICK, **extra)

    def test_source_path(self):
        self.assertEqual(cp.source_path(self.cfg, 7, PICK), self.src)

    def test_matching_hash(self):
        self.stamp(source_sha=common.sha256_file(self.src))
        self.assertEqual(cp.cleaned(self.cfg, 7, PICK), self.target / "clean.png")

    def test_changed_redraw(self):
        self.stamp(source_sha=common.sha256_file(self.src))
        self.src.write_bytes(b"redrawn again")
        with self.assertRaisesRegex(RuntimeError, "clean-plates"):
            cp.cleaned(self.cfg, 7, PICK)

    def test_old_stamp_uses_mtime(self):
        self.stamp()
        os.utime(self.src, (1000, 1000))
        self.assertEqual(cp.cleaned(self.cfg, 7, PICK), self.target / "clean.png")
        later = (self.target / "clean.png").stat().st_mtime + 100
        os.utime(self.src, (later, later))
        with self.assertRaises(RuntimeError):
            cp.cleaned(self.cfg, 7, PICK)

    def test_changed_objects(self):
        self.stamp(source_sha=common.sha256_file(self.src))
        common.write_json(self.target / "record.json", {"objects": [], "extra_boxes": []})
        with self.assertRaises(RuntimeError):
            cp.cleaned(self.cfg, 7, PICK)


class StateObjects(unittest.TestCase):
    def test_names(self):
        cfg = Cfg("/nonexistent", {"state_objects": {"7": ["Door"]}})
        self.assertEqual(cp.state_objects(cfg, 7), ["Door"])
        self.assertEqual(cp.state_objects(cfg, 8), [])

    def test_state_object_is_a_candidate(self):
        # a never-gated object that changes the picture is cleaned only when it is named in state_objects
        with tempfile.TemporaryDirectory() as t:
            sprite = Path(t) / "s.png"
            Image.new("RGBA", (6, 4), (255, 255, 255, 255)).save(sprite)
            Image.new("RGB", (20, 10), (0, 0, 0)).save(Path(t) / "background.png")
            layer = plates.Layer(layer=1, object_index=2, name="Door", image_index=6, frame=0, x=2, y=1, width=6,
                                 height=4, z="behind", flipped=False, scale_val=256, source=str(sprite))
            meta = {"objects": [{"index": 2, "name": "Door", "image_index": 6, "sprite_type": "active_bg_shape",
                                 "required_flags": [0, 0]}]}
            with mock.patch.object(cp, "_metadata", lambda c, s: meta), \
                    mock.patch.object(cp.extract, "scene_dir", lambda c, kind, s: Path(t)), \
                    mock.patch.object(cp.plates, "plan_layers", lambda *a, **k: ([layer], [])):
                self.assertEqual(cp.room_layers(Cfg(t, {}), 7)[0], [])
                keep, rest = cp.room_layers(Cfg(t, {"state_objects": {"7": ["Door"]}}), 7)
                self.assertEqual([x.name for x in keep], ["Door"])
                self.assertEqual(rest, [])


if __name__ == "__main__":
    unittest.main()
