"""tools/build_release_pack.py (LMY-116): the command chain and the pack comparison."""

import json
import tempfile
import unittest
from pathlib import Path

import build_release_pack as brp

RELEASE = {"pack": {"background_dir": "work/assemble/backgrounds", "sprite_dir": "enhanced/s", "map": "work/m.png",
                    "freeze": ["18:A", "53:B"]},
           "smoke": {"data_dir": "scummvm", "save": "work/x.000", "sdl_retries": 5},
           "engine": {"name": "scummvm-x"}}


class ReleasePackTest(unittest.TestCase):
    def chain(self, **kw):
        args = dict(out_root=Path("/out"), background_dir=None, assemble=False, smoke=True, scummvm=None,
                    smoke_dir=Path("/smoke"))
        args.update(kw)
        return brp.commands(RELEASE, "p", **args)

    def test_default_chain(self):
        steps = self.chain()
        self.assertEqual([s[0] for s in steps], ["backgrounds", "sprites", "smoke"])
        bg, sprites, smoke = (s[1] for s in steps)
        self.assertEqual(bg[bg.index("--background-dir") + 1], str(brp.ROOT / "work/assemble/backgrounds"))
        self.assertEqual(bg[bg.index("--output-dir") + 1], "/out/p-bg")
        self.assertEqual(bg[bg.index("--map") + 1], str(brp.ROOT / "work/m.png"))
        self.assertEqual(sprites[1:5], ["-m", "remaster.sprite_pack", "/out/p-bg", "/out/p"])
        self.assertEqual(sprites[-3:], ["--freeze", "18:A", "53:B"])
        self.assertEqual(steps[1][2], brp.ROOT / "tools")
        self.assertEqual(smoke[smoke.index("--scummvm") + 1],
                         str(brp.ROOT / "work/engine/p4-tests/frozen/scummvm-x"))
        self.assertEqual(smoke[smoke.index("--pack") + 1], "/out/p")

    def test_assemble_and_no_smoke(self):
        steps = self.chain(assemble=True, smoke=False, background_dir="/snap")
        self.assertEqual([s[0] for s in steps], ["assemble", "backgrounds", "sprites"])
        self.assertIn(str(brp.ROOT / "remaster.pinned.toml"), steps[0][1])
        self.assertEqual(steps[1][1][steps[1][1].index("--background-dir") + 1], "/snap")

    def test_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "a"), Path(tmp, "b")
            for d, extra in ((a, "1"), (b, "2")):
                (d / "s").mkdir(parents=True)
                (d / "s/same.png").write_bytes(b"x")
                (d / "s/diff.png").write_bytes(extra.encode())
                (d / "manifest.json").write_text(json.dumps({"n": 1, "phase3": {"base_pack": extra}}))
            (a / "s/new.png").write_bytes(b"y")
            r = brp.compare_packs(a, b)
        self.assertEqual((r["only_a"], r["only_b"], r["differ"], r["same"]), (["s/new.png"], [], ["s/diff.png"], 2))


if __name__ == "__main__":
    unittest.main()
