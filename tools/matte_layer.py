"""Build a matte layer (cAnim frames + room objects) onto a cloned pack. Layered by r2c7 (docs/r2c-review.md).

usage: uv run python tools/matte_layer.py [--canims-only] BASE_PACK DEST_PACK [scene ...]   (no scenes = every matted scene)
Only frames that have a matte are replaced; 3D-layer objects and restore/baseline objects are left alone, and so are
the video hero cutscenes and the cAnims kept on r2c6 frames that the dest manifest lists (layers.hero_canims).
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from PIL import Image  # noqa: E402
from remaster.config import load_config  # noqa: E402
from remaster.stages import assemble  # noqa: E402

args = [a for a in sys.argv[1:] if a != "--canims-only"]
canims_only = len(args) < len(sys.argv) - 1
base, dest = Path(args[0]), Path(args[1])
cfg = load_config()
cfg.raw.setdefault("assemble", {})["mattes"] = "work/mattes"
mroot = assemble.mattes_root(cfg)
scenes = [int(s) for s in args[2:]] or sorted(int(p.name[6:]) for p in mroot.glob("scene_*") if p.is_dir())
three_d = {f"{p.parent.name}/{p.name}" for d in ("work/3d-pilot/ship/sprites", "work/r2c3/extra/sprites")
           for p in (ROOT / d).glob("scene_*/room_*")}
if not dest.exists():
    subprocess.run(["cp", "-c", "-R", str(base), str(dest)], check=True)
hero = json.loads((dest / "manifest.json").read_text()).get("layers", {}).get("hero_canims", {})
skip = set(hero.get("canims", {})) | {k for k, why in hero.get("kept_r2c6", {}).items() if "no matte" in why}
log = {"base": str(base), "scenes": {}}
for scene in scenes:
    bgp = dest / f"scene_{scene:03d}" / "background@2x.png"
    pick = assemble._read(assemble.out_root(cfg) / "backgrounds" / f"scene_{scene:03d}" / "pick.json")
    if not bgp.is_file():
        continue
    bg = Image.open(bgp).convert("RGB")
    sdir = dest / "sprites" / f"scene_{scene:03d}"
    rec = {"canim_frames": 0, "rooms": [], "skipped_3d": []}
    with tempfile.TemporaryDirectory(dir=ROOT / "work/r2c7") as tmp:
        tmp = Path(tmp)
        for r in assemble.canim_sprites(cfg, scene, bg, tmp / "c"):
            if not r.get("matted"):
                continue
            name = f"canim_{r['canim']:03d}"
            if f"c{scene:03d}_{r['canim']:03d}" in skip:
                continue
            for f in sorted((tmp / "c" / name).glob("frame_*@2x.png")):
                if (mroot / f"scene_{scene:03d}" / name / f.name).is_file() and (sdir / name / f.name).is_file():
                    shutil.copyfile(f, sdir / name / f.name)
                    rec["canim_frames"] += 1
        for r in ([] if canims_only else assemble.room_sprites(cfg, scene, bg, tmp / "r", redrawn=pick.get("source") == "redraw")):
            if (r.get("recut") or {}).get("source") != "matte":
                continue
            res = f"scene_{scene:03d}/room_{r['image_index']:03d}"
            if res in three_d:
                rec["skipped_3d"].append(res)
                continue
            src = Path(r["path"]).parent
            out = sdir / src.name
            out.mkdir(parents=True, exist_ok=True)
            for f in ("frame_000@2x.png", "frames.json"):
                (out / f).unlink(missing_ok=True)
                shutil.copyfile(src / f, out / f)
            rec["rooms"].append(src.name)
    log["scenes"][scene] = rec
    print(scene, rec["canim_frames"], len(rec["rooms"]), flush=True)
m = json.loads((dest / "manifest.json").read_text())
if canims_only:  # a cAnim refresh keeps the layer's counts and notes the run
    m.setdefault("layers", {}).setdefault("mattes", {})["held_objects"] = "LMY-140: bright held objects kept"
else:
  m.setdefault("layers", {})["mattes"] = {"dir": "work/mattes", "scenes": len(log["scenes"]),
                                          "canim_frames": sum(r["canim_frames"] for r in log["scenes"].values()),
                                          "rooms": sum(len(r["rooms"]) for r in log["scenes"].values())}
m["name"] = dest.name
(dest / "manifest.json").write_text(json.dumps(m, indent=2) + "\n")
(ROOT / "work/r2c7" / f"matte-layer-{dest.name}{'-canims' if canims_only else ''}.json").write_text(json.dumps(log, indent=2) + "\n")
