"""Freeze animated room objects onto the redrawn background (Phase 3, LMY-75).

Some animated room objects are textures rather than things: room 18's water (18WTR01/02) and foam
(18FOAM01-03), room 53's translucent hookah overlay (53HOOKA). Their 1996 frames differ from the plate in
every pixel, so the assemble stage keeps them as old dithered art over the redraw. Freezing writes, for every
frame of such an object, the pack's own redrawn background under the object's drawn box, with the frame's
alpha: the object then shows the redraw (it no longer animates; animating the redraw is later work).

    python -m remaster.freeze_objects --pack PACK --object 18:18WTR01 --object 53:53HOOKA ...

Writes <pack>/sprites/scene_NNN/room_NNN/frame_iii@2x.png (replacing what is there) and prints a line per
object. Only unscaled objects (scale_val 256) inside the room are handled; others are reported and skipped.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Config, load_config
from .stages import extract


def freeze(cfg: Config, pack: Path, scene: int, name: str, scale: int = 2) -> dict:
    meta = json.loads((extract.scene_dir(cfg, "rooms", scene) / "metadata.json").read_text(encoding="utf-8"))
    objs = [o for o in meta.get("objects", []) if o.get("name", "").upper() == name.upper()
            and o.get("sprite_type") == "active_bg_shape"]
    if not objs:
        return {"scene": scene, "name": name, "status": "not found"}
    obj = objs[0]
    if int(obj.get("scale_val", 256) or 256) != 256:
        return {"scene": scene, "name": name, "status": "scaled object: skipped"}
    slot = f"room_{int(obj['image_index']):03d}"
    src = extract.scene_dir(cfg, "room-sprites", scene) / slot
    frames = json.loads((src / "metadata.json").read_text(encoding="utf-8"))["frames"]
    bg = Image.open(pack / f"scene_{scene:03d}" / "background@2x.png").convert("RGB")
    out_dir = pack / "sprites" / f"scene_{scene:03d}" / slot
    out_dir.mkdir(parents=True, exist_ok=True)
    x, y = int(obj["position"]["x"]), int(obj["position"]["y"])
    written = 0
    for i, f in enumerate(frames):
        if f.get("invalid_placeholder"):
            continue
        w, h = int(f["width"]), int(f["height"])
        x0, y0 = x + int(f.get("offset_x", 0)), y + int(f.get("offset_y", 0))
        if x0 < 0 or y0 < 0 or (x0 + w) * scale > bg.width or (y0 + h) * scale > bg.height:
            return {"scene": scene, "name": name, "status": "box leaves the room: skipped"}
        rgb = bg.crop((x0 * scale, y0 * scale, (x0 + w) * scale, (y0 + h) * scale))
        alpha = Image.open(src / f["file"]).convert("RGBA").getchannel("A")
        alpha = alpha.point(lambda a: 255 if a else 0).resize((w * scale, h * scale), Image.NEAREST)
        out = rgb.convert("RGBA")
        out.putalpha(alpha)
        target = out_dir / f"frame_{i:03d}@{scale}x.png"
        target.unlink(missing_ok=True)       # may be an APFS clone shared with another pack
        out.save(target)
        written += 1
    return {"scene": scene, "name": name, "slot": slot, "status": "frozen", "frames": written}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--object", action="append", required=True, help="SCENE:NAME, e.g. 18:18WTR01")
    ap.add_argument("--config", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = load_config(args.config) if args.config else load_config()
    records = []
    for spec in args.object:
        scene, name = spec.split(":", 1)
        rec = freeze(cfg, args.pack, int(scene), name)
        records.append(rec)
        print(json.dumps(rec))
    return 0 if all(r["status"] == "frozen" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
