"""Acceptance test for delegated task p2-it13-mattes (LMY-105, LMY-96). Written by Opus; do not edit."""

import unittest

import numpy as np

from remaster import sprite_pack
from remaster.stages import props


class MatteToPlate(unittest.TestCase):
    def setUp(self):
        # 1x native frame 20x10 (w x h): left half copies the plate, right half is the figure (red).
        self.plate = np.full((10, 20, 3), 100, np.int32)
        self.native = np.zeros((10, 20, 4), np.uint8)
        self.native[..., :3] = 100
        self.native[:, 10:, :3] = (200, 0, 0)
        self.native[..., 3] = 255
        # the redraw at 2x: fully opaque box, its own (different) background on the left
        self.frame2x = np.zeros((20, 40, 4), np.uint8)
        self.frame2x[..., :3] = (30, 160, 30)
        self.frame2x[:, 20:, :3] = (220, 10, 10)
        self.frame2x[..., 3] = 255

    def test_background_copy_becomes_transparent(self):
        out = sprite_pack.matte_to_plate(self.frame2x, self.native, self.plate, grow=2)
        self.assertEqual(out.shape, (20, 40, 4))
        self.assertEqual(out.dtype, np.uint8)
        self.assertTrue((out[:, :16, 3] == 0).all())          # background, beyond the 2 px grow
        self.assertTrue((out[:, 20:, 3] == 255).all())        # figure kept
        self.assertTrue((out[:, 18:20, 3] == 255).all())      # grown by 2 px at 2x
        self.assertTrue((out[..., :3] == self.frame2x[..., :3]).all())   # colour untouched

    def test_never_raises_alpha(self):
        f = self.frame2x.copy()
        f[:, 30:, 3] = 0
        out = sprite_pack.matte_to_plate(f, self.native, self.plate, grow=2)
        self.assertTrue((out[:, 30:, 3] == 0).all())

    def test_speckle_is_not_kept(self):
        nat = self.native.copy()
        nat[3, 3, :3] = (0, 0, 255)                           # one stray differing pixel in the background
        out = sprite_pack.matte_to_plate(self.frame2x, nat, self.plate, grow=2)
        self.assertTrue((out[:, :16, 3] == 0).all())

    def test_background_fraction(self):
        self.assertAlmostEqual(sprite_pack.background_fraction(self.native, self.plate), 0.5, places=3)
        nat = self.native.copy()
        nat[..., 3] = 0
        self.assertEqual(sprite_pack.background_fraction(nat, self.plate), 0.0)


class PropNotes(unittest.TestCase):
    def test_prompts_without_note_are_unchanged(self):
        ps = {"descriptions": {"Body2": "A heavy linen sheet."}}
        self.assertEqual(props.prop_prompts(ps, "Other"), (props.PROP_PROMPT, props.PROP_CHAIN_PROMPT))
        self.assertEqual(props.prop_prompts({}, "Body2"), (props.PROP_PROMPT, props.PROP_CHAIN_PROMPT))

    def test_note_is_appended_to_both(self):
        ps = {"descriptions": {"Body2": "A heavy linen sheet."}}
        p, c = props.prop_prompts(ps, "Body2")
        self.assertEqual(p, props.PROP_PROMPT + " A heavy linen sheet.")
        self.assertEqual(c, props.PROP_CHAIN_PROMPT + " A heavy linen sheet.")

    def test_settings_reads_descriptions(self):
        class Cfg:
            def section(self, name):
                return {"props": {"descriptions": {"Body2": "x"}}} if name == "sprites" else {}
        self.assertEqual(props.settings(Cfg())["descriptions"], {"Body2": "x"})


if __name__ == "__main__":
    unittest.main()
