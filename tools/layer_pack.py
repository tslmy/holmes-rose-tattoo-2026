#!/usr/bin/env python3
"""Build a candidate pack from a base pack plus finished layers (r2c):
clone the base, layer walk frames and 3D scene sprites on top, record the
layers in manifest.json, and optionally typeset the result into the destination.

  P=work/gaming-pc-pilot/sprites_vace
  python tools/layer_pack.py --base generated/playable-overrides-2x-sprites-it18 \
    --dest generated/playable-overrides-2x-sprites-r2c \
    --walks ${P}_holmes_{000,012,024,036,048,060,067,081,088} ${P}_watson_* \
    --poses work/gaming-pc-poses/sprites \
    --three-d work/3d-pilot/ship --three-d-ref generated/playable-overrides-2x-sprites-r1 --typeset

Holmes 74-80 is left out on purpose: it fails the video gates and keeps the 1996 frames. The 3D layer refuses
to merge when a scene's background or geometry.json differs from the pack it was cut from (--three-d-ref).
r2c on it19 adds --three-d-extra work/r2c/ship11 (room 11's safe, rebuilt on it19 by
work/r2c/ship11/build_safe_it19.py, a copy of work/3d-pilot/batch/build_safe.py with the base pack changed).
Typeset reads the [typeset] signs in remaster.toml (docs/typeset-signs.md).
"""

from __future__ import annotations

import argparse
import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image


def clone_tree(src: Path, dst: Path) -> None:
    """Copy a directory tree with an APFS clone, falling back to a plain copy."""
    if subprocess.run(["cp", "-cR", str(src), str(dst)], capture_output=True).returncode:
        shutil.copytree(src, dst)


def run_typeset(argv: list[str]) -> int:
    from remaster.typeset import main
    return main(argv)


def build(base: Path, dest: Path, walks=(), three_d=None, three_d_ref=None, typeset=False,
          three_d_extra=None, poses=()) -> dict:
    """poses: hero talk/turn pose frames (same layout and checks as walks), layered after the walks.
    three_d_extra: objects of the 3D layer rebuilt on this base (sprites/scene_NNN/room_NNN/...), copied
    after the layer; their scenes skip the --three-d-ref check, since they were cut from the base itself."""
    base, dest = Path(base), Path(dest)
    if dest.exists():
        raise FileExistsError(dest)
    stage = dest if not typeset else dest.with_name(dest.name + ".stage")
    if typeset and stage.exists():
        raise FileExistsError(stage)
    clone_tree(base, stage)
    try:
        plans = []
        for kind, walk in [("walk", w) for w in walks] + [("pose", p) for p in poses]:
            pairs = [(f, stage / "sprites" / f.parent.name / f.name)
                     for f in sorted(Path(walk).glob("*/frame_*.png"))]
            for src, target in pairs:
                if not target.is_file():
                    raise ValueError(f"{kind} frame not in base pack: {src.parent.name}/{src.name}")
                with Image.open(src) as walk_img, Image.open(target) as base_img:
                    if walk_img.size != base_img.size:
                        raise ValueError(f"{kind} frame size mismatch: {src.parent.name}/{src.name} "
                                        f"{kind} {walk_img.size} base {base_img.size}")
            plans.append((kind, walk, pairs))
        for _kind, _walk, pairs in plans:
            for src, target in pairs:
                shutil.copyfile(src, target)
        # Layered hero frames are neutral masters with their own alpha. A resource folder without a sidecar
        # would be clipped to the 1996 silhouette and left ungraded, so give it the walks' defaults.
        for folder in sorted({target.parent for _kind, _walk, pairs in plans for _src, target in pairs}):
            side = folder / "frames.json"
            if not side.is_file():
                side.write_text(json.dumps({"version": 1, "resource": folder.name,
                                            "defaults": {"origin": [0, 0], "alpha": "own", "graded": True},
                                            "frames": {}}, indent=2) + "\n")

        three_d_record = None
        if three_d is not None:
            three_d = Path(three_d)
            manifest = json.loads((three_d / "manifest-3d.json").read_text())
            objects = manifest["objects"]
            if three_d_ref is not None:
                three_d_ref = Path(three_d_ref)
                rebuilt = set()
                if three_d_extra is not None:
                    rebuilt = {int(d.name[6:]) for d in Path(three_d_extra).glob("sprites/scene_*") if d.is_dir()}
                for scene in sorted({obj["scene"] for obj in objects} - rebuilt):
                    for name in ("background@2x.png", "geometry.json"):
                        a, b = stage / f"scene_{scene:03d}" / name, three_d_ref / f"scene_{scene:03d}" / name
                        if (a.is_file() or b.is_file()) and not (
                                a.is_file() and b.is_file() and filecmp.cmp(a, b, shallow=False)):
                            raise ValueError(f"scene_{scene:03d} differs in {name}")
            copied = 0
            for src in sorted(three_d.glob("sprites/**/*")):
                if src.is_file():
                    target = stage / "sprites" / src.relative_to(three_d / "sprites")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, target)
                    copied += 1
            three_d_record = {"dir": str(three_d), "objects": len(objects), "files": copied}
            if three_d_extra is not None:
                extra = 0
                for src in sorted(Path(three_d_extra).glob("sprites/**/*")):
                    if src.is_file():
                        target = stage / "sprites" / src.relative_to(Path(three_d_extra) / "sprites")
                        if not target.parent.is_dir():
                            raise ValueError(f"3D extra object not in pack: {target.parent.name}")
                        shutil.copyfile(src, target)
                        extra += 1
                three_d_record["extra"] = {"dir": str(three_d_extra), "files": extra}

        layers = {"base": str(base),
                  "walks": [{"dir": str(walk), "frames": len(pairs)} for kind, walk, pairs in plans if kind == "walk"],
                  "poses": [{"dir": str(walk), "frames": len(pairs)} for kind, walk, pairs in plans if kind == "pose"],
                  "three_d": three_d_record, "typeset": bool(typeset)}
        manifest = json.loads((stage / "manifest.json").read_text())
        manifest["layers"] = layers
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

        if typeset:
            if run_typeset([str(stage), str(dest)]) != 0:
                raise RuntimeError("typeset failed")
            shutil.rmtree(stage)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        if dest.exists():
            shutil.rmtree(dest)
        raise
    return layers


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True)
    parser.add_argument("--dest", required=True)
    parser.add_argument("--walks", nargs="*", default=[])
    parser.add_argument("--poses", nargs="*", default=[])
    parser.add_argument("--three-d", dest="three_d", default=None)
    parser.add_argument("--three-d-ref", dest="three_d_ref", default=None)
    parser.add_argument("--three-d-extra", dest="three_d_extra", default=None)
    parser.add_argument("--typeset", action="store_true")
    args = parser.parse_args(argv)
    layers = build(Path(args.base), Path(args.dest), walks=[Path(w) for w in args.walks],
                   poses=[Path(p) for p in args.poses],
                   three_d=Path(args.three_d) if args.three_d else None,
                   three_d_ref=Path(args.three_d_ref) if args.three_d_ref else None,
                   typeset=args.typeset,
                   three_d_extra=Path(args.three_d_extra) if args.three_d_extra else None)
    print(json.dumps(layers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
