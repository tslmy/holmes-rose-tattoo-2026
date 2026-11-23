#!/usr/bin/env python3
"""Contact sheet: playtest_sheet.py OUT.jpg COLS FRAME.png... (each frame downscaled to 320x240)."""
import sys
from PIL import Image, ImageDraw
out, cols, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
W, H = 320, 240
rows = (len(fs) + cols - 1) // cols
sh = Image.new("RGB", (W * cols, H * rows))
d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((W, H))
    sh.paste(im, ((i % cols) * W, (i // cols) * H))
    d.text(((i % cols) * W + 4, (i // cols) * H + 4), f.rsplit("/", 1)[-1][:-4], fill=(255, 255, 0))
sh.save(out, quality=82)
