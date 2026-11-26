"""traction_matte: alpha follows the redraw's figure, not the box (LMY-105)."""

import unittest

import numpy as np

from remaster import sprite_pack, traction_matte


class Matte(unittest.TestCase):
    def setUp(self):
        # 1x: 80x60 box; the plate is brown, the 1996 figure a white bar
        self.plate = np.full((60, 80, 3), (90, 50, 30), np.int32)
        self.native = np.zeros((60, 80, 4), np.uint8)
        self.native[..., :3] = (90, 50, 30)
        self.native[..., 3] = 255
        self.native[25:35, 15:55, :3] = (240, 240, 240)
        # 2x redraw: its own brown background, the bar redrawn 4 px lower, grey backdrop top right
        self.frame = np.zeros((120, 160, 4), np.uint8)
        self.frame[..., :3] = (110, 60, 35)
        self.frame[..., 3] = 255
        self.frame[0:70, 80:, :3] = (170, 172, 174)
        self.frame[54:74, 30:110, :3] = (238, 238, 238)

    def test_figure_follows_the_redraw_and_the_box_goes(self):
        out = traction_matte.matte(self.frame, self.native, self.plate)
        self.assertGreater((out[56:72, 34:106, 3] == 255).mean(), 0.98)
        self.assertTrue((out[100:, :, 3] == 0).all())       # own floor
        self.assertTrue((out[:30, 120:, 3] == 0).all())     # flat grey backdrop
        self.assertTrue((out[..., :3] == self.frame[..., :3]).all())

    def test_room_14_patient_uses_it(self):
        self.assertIs(sprite_pack.REDRAW_MATTES[(14, 10)], traction_matte.matte)


if __name__ == "__main__":
    unittest.main()
