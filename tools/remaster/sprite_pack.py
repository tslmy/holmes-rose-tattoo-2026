"""Layer Phase 3's sprite work onto a background pack (Phase 3).

    python -m remaster.sprite_pack BASE_PACK NEW_PACK [--freeze 18:18WTR01 ...]

Clones BASE_PACK with APFS clones (cp -c), then adds:
  1. hero walk and pose frames (work/hero-walks/<res>/, re-matted) and their frames.json (sidecar v1: origin [0,0],
     alpha own, graded true) for every resource in [sprites.hero_walks] characters;
  2. redrawn props and room animations, and hero cAnims (work/hero-walks/canims/, own alpha) (work/props/scene_NNN/room_NNN/), except where the base already
     holds sprites/scene_NNN/room_NNN/frames.json (a Phase 2 re-cut frame: never overwritten);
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

from .config import load_config

ROOT = Path(__file__).resolve().parents[2]


def _put(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.unlink(missing_ok=True)          # may be an APFS clone shared with the base pack
    shutil.copy2(src, dst)


def build(base: Path, new: Path, freeze: list[str]) -> dict:
    from . import freeze_objects, grades
    from .stages import hero_poses, hero_walks, sprite_test

    cfg = load_config()
    if new.exists():
        raise FileExistsError(new)
    subprocess.run(["cp", "-cR", str(base), str(new)], check=True)
    report = {"base_pack": str(base), "heroes": {}, "rooms_written": 0, "rooms_skipped_frames_json": [],
              "frozen": [], "freeze_skipped_warped": [], "graded_rooms": 0}
    # 1. heroes
    hero_resources = [sprite_test.settings(cfg)["characters"][c]["resource"]
                      for c in hero_walks.settings(cfg).get("characters", [])]
    hero_resources += [r for rs in hero_poses.settings(cfg)["resources"].values() for r in rs]
    for resource in hero_resources:
        res = resource.lower().replace(".", "_")
        if not (hero_walks.out_root(cfg) / res).is_dir():
            continue   # a pose resource whose redraw has not passed its gates keeps the base frames
        n = 0
        for f in sorted((hero_walks.out_root(cfg) / res).glob("frame_*@2x.png")):
            _put(f, new / "sprites" / res / f.name)
            n += 1
        (new / "sprites" / res / "frames.json").write_text(json.dumps(
            {"version": 1, "resource": res, "defaults": {"origin": [0, 0], "alpha": "own", "graded": True},
             "frames": {}}, indent=2) + "\n")
        report["heroes"][res] = n
    # 2. props and room animations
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
    args = ap.parse_args(argv)
    r = build(args.base.resolve(), args.new.resolve(), args.freeze)
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 8 else f"{len(v)} items") for k, v in r.items()},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
