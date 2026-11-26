"""Acceptance test for delegate task `p2-stale-clean` (LMY-107). Do not edit to make it pass.

assemble.ambience_sprites(cfg, scene, background, out_dir) reads [assemble] despeckle, a list of
"scene/object name". For a listed object, every opaque frame pixel that would keep the old art takes the
redraw instead, like a `same` pixel: the 1996 dither flecks of the room 14 curtain shadows (14SHDW1/2) must
not show as dark specks on the redraw. Unlisted objects are unchanged.
"""

import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from remaster.config import load_config  # noqa: E402
from remaster.stages import assemble  # noqa: E402
import test_remaster_ambience as base  # noqa: E402


class Despeckle(base.AmbienceTest):
    def run_with(self, names):
        (Path(self.tmp.name) / "remaster.toml").write_text(
            "[golden]\nscenes = [4]\n[assemble]\ndespeckle = [%s]\n" % ", ".join('"%s"' % n for n in names))
        self.cfg = load_config(Path(self.tmp.name) / "remaster.toml")
        self.run_it()
        return np.asarray(Image.open(self.out / "room_003" / "frame_000@2x.png").convert("RGB"))

    def test_listed_object_takes_the_redraw(self):
        got = self.run_with(["12/FAN"])
        np.testing.assert_array_equal(got, self.redraw[20:44, 60:76])

    def test_other_scene_or_name_unchanged(self):
        got = self.run_with(["13/FAN", "12/LAMP"])
        self.assertTrue((got[:, 10:, 0] > 200).all() and (got[:, 10:, 1] < 60).all())


# only the two tests above; the inherited ones already run in test_remaster_ambience
for _name in [n for n in dir(base.AmbienceTest) if n.startswith("test_")]:
    setattr(Despeckle, _name, None)

if __name__ == "__main__":
    unittest.main()
