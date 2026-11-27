"""Layer Phase 3's sprite work onto a background pack (Phase 3).

    python -m remaster.sprite_pack BASE_PACK NEW_PACK [--freeze 18:18WTR01 ...]

Clones BASE_PACK with APFS clones (cp -c), then adds:
  1. hero walk and pose frames (work/hero-walks/<res>/, re-matted) and their frames.json (sidecar v1: origin [0,0],
     alpha own, graded true) for every resource in [sprites.hero_walks] characters;
  2. redrawn props and room animations, and hero cAnims (work/hero-walks/canims/, own alpha) (work/props/scene_NNN/room_NNN/), except where the base already
     holds sprites/scene_NNN/room_NNN/frames.json (a Phase 2 re-cut frame: never overwritten). Room animations
     whose 1996 frame mostly copies the plate are matted to the redrawn plate (matte_to_plate) so the redraw's
     own background does not show as a rectangle over the redrawn room. REDRAW_MATTES lists animations whose
     redraw moved the figure too far for that, and cuts them from the redraw itself;
  2c. upscaled baseline room images (--baseline-rooms) for every sprites/scene_NNN/room_NNN still missing;
  3. frozen texture objects (--freeze SCENE:NAME), only in rooms without geometry.json (a frozen frame is a
     crop of the background in logic space, wrong in a warped room);
  4. per-room grades for the hero resources (remaster.grades, merged into any grade.json the base has).
Writes a `phase3` block into the new pack's manifest.json and prints counts.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import traction_matte
from .config import load_config

ROOT = Path(__file__).resolve().parents[2]
# (scene, room image) -> matte(frame2x, native, plate_under) used instead of matte_to_plate
REDRAW_MATTES = {(14, 10): traction_matte.matte}


def _put(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.unlink(missing_ok=True)          # may be an APFS clone shared with the base pack
    shutil.copy2(src, dst)


def background_fraction(native: np.ndarray, plate_under: np.ndarray, tolerance: int = 8) -> float:
    """Fraction of the frame's opaque pixels that copy the plate under it (assemble._frame_masks `same`)."""
    from .stages import assemble

    alpha = native[..., 3]
    if not (alpha > 0).any():
        return 0.0
    same, _, _ = assemble._frame_masks(native[..., :3], plate_under, alpha, tolerance, 24)
    return float(same.sum()) / int((alpha > 0).sum())


def matte_to_plate(frame2x: np.ndarray, native: np.ndarray, plate_under: np.ndarray, tolerance: int = 8,
                   grow: int = 2) -> np.ndarray:
    """A 2x frame whose alpha is zeroed where the 1x frame copies the plate (its own background, LMY-105).

    `keep` is the opaque pixels that are not background (tint and shift pixels are kept), opened with
    assemble._open3, upscaled NEAREST to the 2x size and dilated by `grow` pixels. RGB is untouched; the
    alpha never rises above the frame's own."""
    from .stages import assemble

    alpha = native[..., 3]
    same, tint, shift = assemble._frame_masks(native[..., :3], plate_under, alpha, tolerance, 24)
    keep = assemble._open3((alpha > 0) & ~same)
    size = (frame2x.shape[1], frame2x.shape[0])
    keep2 = np.asarray(Image.fromarray(keep.astype(np.uint8) * 255).resize(size, Image.NEAREST), dtype=bool)
    keep2 = np.asarray(Image.fromarray(keep2.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * grow + 1))) > 0
    out = frame2x.copy()
    out[..., 3] = np.where(keep2, frame2x[..., 3], 0).astype(np.uint8)
    return out


def keep_original(cfg, res: str) -> set[int]:
    """Frames of a hero resource whose redraw is wrong: [sprites.pack] keep_1996 = {res = [[first, last], ...]}."""
    ranges = cfg.section("sprites").get("pack", {}).get("keep_1996", {}).get(res, [])
    return {i for first, last in ranges for i in range(int(first), int(last) + 1)}


def fill_baseline(new: Path, source: Path, native_dir) -> dict:
    """Copy upscaled baseline room images (source/scene_NNN/room_NNN/) for every folder the pack lacks, so no
    room image draws the 1996 art (LMY-60). No frames.json: the engine clips to the 1996 mask. A folder whose
    frames do not match the extract (native_dir(scene, room)/metadata.json) at 2x is skipped and reported."""
    report = {"rooms": 0, "frames": 0, "mismatch": []}
    for room_dir in sorted(source.glob("scene_*/room_*")):
        rel = f"{room_dir.parent.name}/{room_dir.name}"
        target = new / "sprites" / rel
        if target.exists():
            continue
        meta = native_dir(int(room_dir.parent.name.split("_")[1]), room_dir.name) / "metadata.json"
        natives = json.loads(meta.read_text()).get("frames") or [] if meta.is_file() else []
        frames = [room_dir / f"frame_{i:03d}@2x.png" for i in range(len(natives))]
        ok = bool(natives)
        for f, n in zip(frames, natives):
            if not f.is_file():
                ok = False
                break
            with Image.open(f) as im:
                ok = im.size == (2 * int(n["width"]), 2 * int(n["height"]))
            if not ok:
                break
        if not ok:
            report["mismatch"].append(rel)
            continue
        for f in frames:
            _put(f, target / f.name)
        report["rooms"] += 1
        report["frames"] += len(frames)
    return report


def build(base: Path, new: Path, freeze: list[str], baseline_rooms: Path | None = None) -> dict:
    from . import freeze_objects, grades
    from .stages import hero_poses, hero_walks, sprite_test

    cfg = load_config()
    if new.exists():
        raise FileExistsError(new)
    subprocess.run(["cp", "-cR", str(base), str(new)], check=True)
    report = {"base_pack": str(base), "heroes": {}, "rooms_written": 0, "rooms_skipped_frames_json": [],
              "frozen": [], "freeze_skipped_warped": [], "matted": [], "graded_rooms": 0}
    # 1. heroes
    hero_resources = [sprite_test.settings(cfg)["characters"][c]["resource"]
                      for c in hero_walks.settings(cfg).get("characters", [])]
    hero_resources += [r for rs in hero_poses.settings(cfg)["resources"].values() for r in rs]
    for resource in hero_resources:
        res = resource.lower().replace(".", "_")
        if not (hero_walks.out_root(cfg) / res).is_dir():
            continue   # a pose resource whose redraw has not passed its gates keeps the base frames
        n = 0
        original = keep_original(cfg, res)
        for f in sorted((hero_walks.out_root(cfg) / res).glob("frame_*@2x.png")):
            if int(f.name[len("frame_"):-len("@2x.png")]) in original:
                continue   # the base pack's upscaled 1996 frame stays (LMY-120); a per-frame
                           # "alpha: native, graded: false" entry made the engine show dithered art
            _put(f, new / "sprites" / res / f.name)
            n += 1
        (new / "sprites" / res / "frames.json").write_text(json.dumps(
            {"version": 1, "resource": res, "defaults": {"origin": [0, 0], "alpha": "own", "graded": True},
             "frames": {}}, indent=2) + "\n")
        if original:
            report.setdefault("kept_1996", {})[res] = len(original)
        report["heroes"][res] = n
    # 2. props and room animations
    from .stages import extract, prepare
    props_root = cfg.work / "props"
    for room_dir in sorted(props_root.glob("scene_*/room_*")):
        target = new / "sprites" / room_dir.parent.name / room_dir.name
        if (target / "frames.json").exists():
            report["rooms_skipped_frames_json"].append(f"{room_dir.parent.name}/{room_dir.name}")
            continue
        frames = sorted(room_dir.glob("frame_*@2x.png"))
        for f in frames:
            _put(f, target / f.name)
        report["rooms_written"] += bool(frames)
        try:
            scene, room = int(room_dir.parent.name.split("_")[1]), int(room_dir.name.split("_")[1])
        except (IndexError, ValueError):
            continue
        plate_path = prepare.out_root(cfg) / room_dir.parent.name / "plate.png"
        sprite_dir = extract.scene_dir(cfg, "room-sprites", scene) / room_dir.name
        objects = json.loads((extract.scene_dir(cfg, "rooms", scene) / "metadata.json").read_text()) \
            if (extract.scene_dir(cfg, "rooms", scene) / "metadata.json").is_file() else {}
        obj = next((o for o in objects.get("objects") or [] if o.get("sprite_type") == "active_bg_shape"
                    and o.get("image_index") == room and int(o.get("scale_val") or 256) == 256), None)
        native_frames = json.loads((sprite_dir / "metadata.json").read_text()).get("frames") or [] \
            if (sprite_dir / "metadata.json").is_file() else []
        if obj is None or not plate_path.is_file() or not native_frames:
            continue
        plate = np.asarray(Image.open(plate_path).convert("RGB"), dtype=np.int32)
        plate_h, plate_w = plate.shape[:2]
        pos = obj.get("position") or {}
        fractions = []
        matted_frames = []
        bad_box = False
        for i, meta in enumerate(native_frames):
            try:
                w, h = int(meta.get("width", 0)), int(meta.get("height", 0))
                x = int(pos.get("x", 0)) + int(meta.get("offset_x", 0))
                y = int(pos.get("y", 0)) + int(meta.get("offset_y", 0))
            except (TypeError, ValueError):
                bad_box = True
                break
            if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > plate_w or y + h > plate_h:
                bad_box = True
                break
            frame_path = sprite_dir / (meta.get("file") or f"frame_{i:03d}.png")
            if not frame_path.is_file():
                continue
            native = np.asarray(Image.open(frame_path).convert("RGBA"))
            fractions.append(background_fraction(native, plate[y:y + h, x:x + w]))
            matted_frames.append((i, x, y, w, h, native))
        if bad_box or not fractions or sum(fractions) / len(fractions) < 0.2:
            continue
        for i, x, y, w, h, native in matted_frames:
            frame2x = np.asarray(Image.open(target / f"frame_{i:03d}@2x.png"))
            matted = REDRAW_MATTES.get((scene, room), matte_to_plate)(frame2x, native, plate[y:y + h, x:x + w])
            dst = target / f"frame_{i:03d}@2x.png"
            dst.unlink(missing_ok=True)          # may be an APFS clone shared with the base pack
            Image.fromarray(matted, "RGBA").save(dst)
        # without a sidecar the engine clips the frame to the native (box) mask; "own" makes the matte count
        rel = f"{room_dir.parent.name}/{room_dir.name}"
        (target / "frames.json").write_text(json.dumps(
            {"version": 1, "resource": rel, "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
             "frames": {}}, indent=2) + "\n")
        report["matted"].append(
            f"{room_dir.parent.name}/{room_dir.name} {round(sum(fractions) / len(fractions), 3)}")
    # 2b. hero cAnims (stage hero-poses): re-matted, so they carry their own alpha
    report["hero_canims"] = []
    for c_dir in sorted(hero_poses.canim_out_root(cfg).glob("scene_*/canim_*")):
        target = new / "sprites" / c_dir.parent.name / c_dir.name
        rel = f"{c_dir.parent.name}/{c_dir.name}"
        if (target / "frames.json").exists():
            report["rooms_skipped_frames_json"].append(rel)
            continue
        frames = sorted(c_dir.glob("frame_*@2x.png"))
        for f in frames:
            _put(f, target / f.name)
        if frames:
            (target / "frames.json").write_text(json.dumps(
                {"version": 1, "resource": rel, "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
                 "frames": {}}, indent=2) + "\n")
            report["hero_canims"].append(rel)
    # 2c. upscaled baseline for every room image nothing above provides
    if baseline_rooms is not None:
        report["baseline"] = fill_baseline(new, baseline_rooms,
                                           lambda s, r: extract.scene_dir(cfg, "room-sprites", s) / r)
    # 3. frozen texture objects
    for spec in freeze:
        scene, name = spec.split(":", 1)
        if (new / f"scene_{int(scene):03d}" / "geometry.json").exists():
            report["freeze_skipped_warped"].append(spec)
            continue
        report["frozen"].append(freeze_objects.freeze(cfg, new, int(scene), name))
    # 4. grades
    hero_res = list(report["heroes"])
    g = grades.write_grades(new, ROOT / "extracted" / "palette-walk-all-terra-20261031", ROOT / "extracted" / "sprites",
                            hero_res)
    report["graded_rooms"] = len({s for r in g.values() for grp in r["groups"].values() for s in grp["written"]})
    manifest = new / "manifest.json"
    m = json.loads(manifest.read_text()) if manifest.exists() else {}
    m["phase3"] = report
    manifest.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("--freeze", nargs="*", default=[])
    ap.add_argument("--baseline-rooms", default=str(ROOT / "enhanced" / "room-remaster-20261031"),
                    help='upscaled room images for folders the pack lacks; "none" disables')
    args = ap.parse_args(argv)
    r = build(args.base.resolve(), args.new.resolve(), args.freeze,
              None if args.baseline_rooms == "none" else Path(args.baseline_rooms).resolve())
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 8 else f"{len(v)} items") for k, v in r.items()},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
