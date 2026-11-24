"""`hero-poses`: redraw the heroes' talk/turn resources (Phase 3, F3 / LMY-83).

Besides the 95-frame walk resources (stage `hero-walks`), each hero has three 20-frame pose resources the
engine draws whenever he stands and talks (Holmes TRIGHT, TDOWNRG, TUPRIGHT; Watson TWRIGHT, TWDOWNRG,
TWUPRIGH). Until these are redrawn the hero is photoreal while walking and a 1996 cut-out when idle.

Each resource is one chained-anchor run of sprite_test with the character's walk cast sheet (so the look
matches the walk redraws), re-matted with remaster.rematte's seeded GrabCut, mapped back onto the 2x
sprite canvas, and installed only if it passes the gates:

  twe_ratio     texture crawl vs the SR floor   <= max_twe_ratio (default 3.0)
  colour shift  mean RGB shift vs the input      <= max_colour_shift (default 40: the scarf is meant to change)
  halo          rematte.halo_share per frame     <= 0.04 (the pack gate)

Hero cAnims (scripted animations such as 08WMATC2, Watson striking a match) are listed by name in
`canims = { "08WMATC2" = "watson" }` and go the same way; their 1996 frames carry room pixels inside the
figure's outline, which the re-matte drops. Output: work/hero-walks/canims/scene_NNN/canim_NNN/.

Input frames are the 2x frames the pack carries today (enhanced/sprites-temporal for shared resources,
work/assemble/backgrounds/scene_NNN/canim_NNN for cAnims), with binary alpha, copied to
work/baseline/sprites/<res>/ as sprite_test expects.

Outputs:
  work/hero-walks/<res>/frame_NNN@2x.png                 (same place as the walks: sprite_pack copies them)
  work/hero-walks/jobs/<character>/<res>/record.json     per-resource record + stamp
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import imagegen, rematte
from ..config import Config
from ..jobs import JobSpec
from . import baseline, common, hero_walks, npcs, sprite_test

NAME = "hero-poses"
SUMMARY = "Redraw the heroes' talk/turn pose resources with their walk cast sheets"
# sprite_test's chain prompt says "a moment earlier in the same walk" and the cast sheet comes from the walk, so
# without this the model turns a standing, gesturing pose into a stride (seen on TRIGHT, 2026-11-24).
POSE_NOTE = ("He is not walking: keep his legs and feet exactly as they are in the first image, whether standing "
             "still or kneeling; only his head, arms and hands move. Copy the exact arm and hand position of the "
             "figure in the first image, including anything he holds.")
CODE = [Path(__file__), Path(sprite_test.__file__), Path(rematte.__file__)]


def settings(cfg: Config) -> dict:
    s = dict(cfg.section("sprites").get("hero_poses", {}))
    s.setdefault("backend", hero_walks.settings(cfg).get("backend", "remote-flux2-klein-4b"))
    s.setdefault("resources", {})
    s.setdefault("canims", {})
    s.setdefault("colour_pick", [])
    s.setdefault("descriptions", {})
    s.setdefault("max_twe_ratio", 3.0)
    s.setdefault("max_colour_shift", 40.0)
    s.setdefault("max_halo", 0.04)
    s.setdefault("pose_note", POSE_NOTE)
    return s


def source_dir(cfg: Config, res: str) -> Path:
    return cfg.root / "enhanced" / "sprites-temporal" / res


def res_name(resource: str) -> str:
    return resource.lower().replace(".", "_")


def job_dir(cfg: Config, character: str, res: str) -> Path:
    return hero_walks.out_root(cfg) / "jobs" / character / res


def canim_index(cfg: Config) -> dict[str, tuple[int, int]]:
    """cAnim name (upper) -> (scene, canim index), from the extracted cAnim metadata."""
    out = {}
    for f in sorted((cfg.work / "extract" / "canimations").glob("scene_*/canim_*/metadata.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        out.setdefault(str(m.get("animation", {}).get("name", "")).upper(),
                       (int(m["scene_id"]), int(m["canim_index"])))
    return out


def canim_dirs(cfg: Config, scene: int, canim: int) -> tuple[Path, Path, str]:
    """(2x source frames the pack carries, output folder, baseline name) for one cAnim."""
    rel = Path(f"scene_{scene:03d}") / f"canim_{canim:03d}"
    return (cfg.work / "assemble" / "backgrounds" / rel, canim_out_root(cfg) / rel,
            f"canim_s{scene:03d}_c{canim:03d}")


def canim_out_root(cfg: Config) -> Path:
    return hero_walks.out_root(cfg) / "canims"


def jobs(cfg: Config) -> list[dict]:
    """Every configured run: shared pose resources and named cAnims."""
    s = settings(cfg)
    out = []
    for character, resources in s["resources"].items():
        for resource in resources:
            res = res_name(resource)
            out.append({"character": character, "name": resource.upper(), "res": res,
                        "src": str(source_dir(cfg, res)), "dest": str(hero_walks.out_root(cfg) / res)})
    index = canim_index(cfg) if s["canims"] else {}
    for name, character in s["canims"].items():
        if name.upper() not in index:
            raise KeyError(f"cAnim {name} not found under work/extract/canimations")
        src, dest, res = canim_dirs(cfg, *index[name.upper()])
        out.append({"character": character, "name": name.upper(), "res": res, "src": str(src), "dest": str(dest)})
    return out


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    s = settings(cfg)
    chars = sprite_test.settings(cfg)["characters"]
    seed = int(cfg.section("bakeoff").get("seed", 7))
    try:
        backend_spec = imagegen.backend(cfg, s["backend"])
    except Exception:
        backend_spec = None
    specs = []
    for job in jobs(cfg):
        sources = sorted(Path(job["src"]).glob("frame_*@2x.png"))
        picked = job["name"] in [r.upper() for r in s["colour_pick"]]
        fp = common.fingerprint(chars[job["character"]], s["descriptions"].get(job["name"]), picked,
                                s["backend"], backend_spec, seed, s["max_twe_ratio"], s["max_colour_shift"],
                                s["max_halo"], s["pose_note"], job["dest"], *sources, *CODE)
        specs.append(JobSpec(NAME, f"{job['character']}/{job['res']}", job, fp,
                             after=[f"sprite-test:{job['character']}/{s['backend']}"],
                             tags=["image-backend-provisional"]))
    return specs


def write_baseline(cfg: Config, res: str, src: Path | None = None) -> int:
    """2x frames -> work/baseline/sprites/<res>/frame_NNN.png with binary alpha; returns the count."""
    src = src or source_dir(cfg, res)
    dest = baseline.out_root(cfg) / "sprites" / res
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    n = 0
    for f in sorted(src.glob("frame_*@2x.png")):
        im = Image.open(f).convert("RGBA")
        a = (np.asarray(im.getchannel("A")) > 127).astype(np.uint8) * 255
        im.putalpha(Image.fromarray(a, "L"))
        im.save(dest / f.name.replace("@2x", ""))
        n += 1
    if not n:
        raise FileNotFoundError(f"no frames in {src}")
    return n


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    s = settings(cfg)
    seed = int(cfg.section("bakeoff").get("seed", 7))
    character, name, res = params["character"], params["name"], params["res"]
    target = job_dir(cfg, character, res)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    n = write_baseline(cfg, res, Path(params["src"]))
    spec = dict(sprite_test.settings(cfg)["characters"][character])
    spec.update({"resource": res.upper(), "walk": list(range(n)), "loop": False})
    spec["description"] = " ".join(x for x in (s["descriptions"].get(name, spec.get("description", "")),
                                               s["pose_note"]) if x)
    if name not in [r.upper() for r in s["colour_pick"]]:
        spec.pop("first_frame_seeds", None)
    size = tuple(spec.get("frame_size", [384, 768]))
    tmp = common.scratch_dir(cfg, f"hero-pose-{character}-{res}")
    try:
        record = sprite_test.run_test(cfg, spec, s["backend"], seed, tmp, mode="chained-anchor",
                                      character=character)
        written, shifts, halos = {}, [], []
        for i in range(n):
            base = Image.open(baseline.out_root(cfg) / "sprites" / res / f"frame_{i:03d}.png").convert("RGBA")
            inp, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
            rgb = np.asarray(Image.open(tmp / "frames" / f"{i:03d}.png").convert("RGB").resize(size, Image.LANCZOS))
            seed_a = np.asarray(Image.open(tmp / "frames" / f"{i:03d}_seed_alpha.png")) > 127
            fg = rematte.regrabcut(rgb, seed_a)
            alpha = cv2.GaussianBlur(fg.astype(np.float32) * 255, (0, 0), 0.7).clip(0, 255).astype(np.uint8)
            canvas = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
            out = canvas.crop((x, y, x + fw, y + fh)).resize(base.size, Image.LANCZOS)
            shifts.append(round(npcs.colour_shift(rgb, np.asarray(inp.convert("RGB")), seed_a.astype(np.float32)), 2))
            halos.append(round(rematte.halo_share(np.asarray(out)), 4))
            written[f"frame_{i:03d}@2x.png"] = out
        twe = record["summary"].get("twe_ratio")
        reasons = []
        if twe is not None and twe > s["max_twe_ratio"]:
            reasons.append(f"twe_ratio {twe} > {s['max_twe_ratio']}")
        if max(shifts) > s["max_colour_shift"]:
            reasons.append(f"colour shift {max(shifts)} > {s['max_colour_shift']}")
        if max(halos) > s["max_halo"]:
            reasons.append(f"halo {max(halos)} > {s['max_halo']}")
        status = "rejected" if reasons else "ok"
        if status == "ok":
            dest = Path(params["dest"])
            shutil.rmtree(dest, ignore_errors=True)
            dest.mkdir(parents=True)
            for name, im in written.items():
                im.save(dest / name)
        summary = {"status": status, "reasons": reasons, "frames": n if status == "ok" else 0,
                   "twe_ratio": twe, "colour_shift": shifts, "halo": halos,
                   "extra_figure_max": record["summary"].get("extra_figure_max"),
                   "pose_iou_min": record["summary"].get("pose_iou_min")}
        common.write_json(tmp / "record.json", {"character": character, "name": name, "dest": params["dest"],
                                                 "frames": list(written), "summary": summary})
        common.write_stamp(tmp, fingerprint, character=character, name=name)
        common.install_dir(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return summary
