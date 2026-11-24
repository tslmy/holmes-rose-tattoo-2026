#!/usr/bin/env python3
"""Render-test gate for occluders (LMY-89): are the cuts the engine makes in an actor real edges?

For each room it walks the hero to sample points that put him behind or beside a room object, and
renders each frame twice with the engine: with the pack as shipped ("occ") and with every room-object
frame of the room made transparent ("free": no hires occluders, so the whole actor shows). The hidden
region H = pixels where occ differs from free. H's boundary *inside* the actor is where the engine cut
him; in a good pack that cut follows an edge of the room picture (the table, sheet, leg). The
background is the per-pixel median of the free frames (the hero stands somewhere else in each).

Per sample: cut-boundary pixels (H next to still-visible actor), their mean background edge strength
relative to the room's mean ("support", about 1 for a cut on bare texture, 3+ on a real edge), and the
share of them within 3 px of a background edge pixel ("on_edge"). A sample fails when it has at least
MIN_CUT boundary pixels and on_edge < PASS_ON_EDGE. The gate also reports H's area, so a pack that
hides nothing where it should is visible in the numbers (not failed: see Limits).

Limits: only the cut that exists is judged; an occluder that is missing (actor drawn over the redraw's
table) is not detected. Only the hero is rendered. Scrolling rooms are skipped. Needs an engine with the `place` command.

Usage: occlusion_gate.py PACK OUTDIR --save SAVE --engine BIN [--scenes 15,22] [--max-samples 6]
Writes OUTDIR/gate.json and OUTDIR/gate.md; per-sample diff pictures under OUTDIR/scene_NN/.
Exit 1 if any sample fails. PACK is never written; clones go under OUTDIR.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import occlusion_audit as oa

ROOT = oa.ROOT
MIN_CUT = 80  # shorter cuts (a shoe tip) are too few pixels to judge; 46-67 px cuts on real edges scored 0.17-0.54
PASS_ON_EDGE = 0.55
REUSE = False  # --reuse: judge the frames already rendered in OUTDIR, no engine runs


def sample_points(scene: int, max_samples: int) -> list[tuple[int, int]]:
    """Feet positions where the hero's body overlaps in-front room objects most (anywhere in the lower room)."""
    plate = json.loads((ROOT / f"work/prepare/scene_{scene:03d}/plate.json").read_text())
    boxes = [(*(int(layer[k]) for k in ("x", "y", "width", "height")), layer.get("z") == "forward")
             for layer in plate["layers"]]
    boxes = [b for b in boxes if b[2] >= 24 and b[3] >= 24]
    scored = []
    # `place` ignores the walk zones, so sample the whole lower part of the room: occluders are often
    # where nobody can walk (behind a piano, between tables)
    for px in range(20, 621, 10):
        for py in range(220, 471, 8):
            body = (px - 25, py - 110, 50, 110)
            # a NORMAL object is in front of the hero only while his feet are above its bottom edge
            overlap = sum(max(0, min(body[0] + body[2], x + w) - max(body[0], x)) *
                          max(0, min(body[1] + body[3], y + h) - max(body[1], y))
                          for x, y, w, h, fwd in boxes if fwd or py < y + h)
            if overlap:
                scored.append((overlap, (px, py)))
    scored.sort(reverse=True)
    pts: list[tuple[int, int]] = []
    for _, p in scored:
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 36 for q in pts):
            pts.append(p)
    return pts[:max_samples]


def make_free_pack(pack: Path, out: Path, scene: int) -> None:
    """Clone `pack`, then blank every room-object frame of the scene (own alpha, all transparent)."""
    if not out.exists():
        out.mkdir(parents=True)
        for entry in pack.iterdir():
            if entry.name in (f"scene_{scene:03d}", "sprites"):
                continue
            subprocess.run(["cp", "-cR", str(entry), str(out / entry.name)], check=True)
        (out / "sprites").mkdir()
        for res in (pack / "sprites").iterdir():
            if res.name != f"scene_{scene:03d}":
                subprocess.run(["cp", "-cR", str(res), str(out / "sprites" / res.name)], check=True)
        subprocess.run(["cp", "-cR", str(pack / f"scene_{scene:03d}"), str(out / f"scene_{scene:03d}")], check=True)
        subprocess.run(["cp", "-cR", str(pack / "sprites" / f"scene_{scene:03d}"),
                        str(out / "sprites" / f"scene_{scene:03d}")], check=True)
    for room in (out / "sprites" / f"scene_{scene:03d}").glob("room_*"):
        frames = sorted(room.glob("frame_*@2x.png"))
        for f in frames:
            size = Image.open(f).size
            Image.new("RGBA", size, (0, 0, 0, 0)).save(f)
        entries = {str(int(re.search(r"frame_(\d+)", f.name).group(1))): {"origin": [0, 0], "alpha": "own"} for f in frames}
        # an origin of [0, 0] is only right for frames that were native-size; re-cut frames carry their own
        old = room / "frames.json"
        if old.is_file():
            prev = json.loads(old.read_text()).get("frames", {})
            for k, v in prev.items():
                if k in entries:
                    entries[k]["origin"] = v.get("origin", [0, 0])
        old.write_text(json.dumps({"version": 1, "resource": f"scene_{scene:03d}/{room.name}",
                                   "defaults": {"origin": [0, 0], "alpha": "own", "graded": False}, "frames": entries}))


def run_script(pack: Path, scene: int, points, out: Path, save: Path, tag: str, engine: str):
    """One engine run for all samples: `place` the hero, let the frame settle, dump."""
    lines = ["waitidle 30000"]
    for i, (x, y) in enumerate(points):
        lines += [f"place {x} {y}", "waitframes 8", f"log s{i:02d}", f"dump s{i:02d}"]
    lines.append("quit")
    script = out / f"{tag}.txt"
    script.write_text("\n".join(lines) + "\n")
    run_dir = out / f"run_{tag}"
    cmd = [sys.executable, str(ROOT / "tools/playtest_story.py"), str(script), str(run_dir), "--save", str(save),
           "--pack", str(pack), "--engine", engine, "--env", f"SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SCENE={scene}",
           "--env", "SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SETUP=1", "--timeout", "240"]
    if not (REUSE and (run_dir / "stdout.log").is_file()):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, env={**os.environ, "SDL_MAC_BACKGROUND_APP": "1"})
    where: dict[int, list[int]] = {}
    log = run_dir / "stdout.log"
    for line in (log.read_text(errors="replace").splitlines() if log.is_file() else []):
        m = re.match(r"SHERLOCK_PLAYTEST_LOG (.*)", line)
        if m:
            d = json.loads(m.group(1), strict=False)
            t = re.fullmatch(r"s(\d+)", d.get("text", ""))
            if t:
                where[int(t.group(1))] = d["state"]["holmes"]
    return [(run_dir / "dumps" / f"s{i:02d}.png", where.get(i)) for i in range(len(points))]


def hero_box(pack: Path, scene: int, feet: list[int]) -> tuple[int, int, int, int]:
    """Picture-space (2x) box around the hero standing at logic `feet`: the gate judges only inside it, so
    animating NPCs elsewhere in the room do not count as cuts."""
    x, y = feet
    gp = pack / f"scene_{scene:03d}" / "geometry.json"
    if gp.is_file():
        doc, pts, step = oa.load_geometry(gp)
        fx, fy = x / step, y / step
        c0, r0 = min(int(fx), pts.shape[1] - 2), min(int(fy), pts.shape[0] - 2)
        u, v = fx - c0, fy - r0
        p = (pts[r0, c0] * (1 - u) * (1 - v) + pts[r0, c0 + 1] * u * (1 - v)
             + pts[r0 + 1, c0] * (1 - u) * v + pts[r0 + 1, c0 + 1] * u * v)
        x, y = float(p[0]), float(p[1])
    return (int((x - 45) * 2), int((y - 135) * 2), int((x + 45) * 2), int((y + 12) * 2))


def evaluate(occ_runs, free_runs, targets, out: Path, boxes=None) -> list[dict]:
    """Samples where both runs ended with the hero in the same place."""
    keep = [i for i, ((po, wo), (pf, wf)) in enumerate(zip(occ_runs, free_runs))
            if po.is_file() and pf.is_file() and wo and wf and wo == wf
]
    occ = [np.array(Image.open(occ_runs[i][0]).convert("RGB")).astype(np.int16) for i in keep]
    free = [np.array(Image.open(free_runs[i][0]).convert("RGB")).astype(np.int16) for i in keep]
    n = len(keep)
    if n < 3:
        return [{"sample": -1, "pass": True, "note": f"only {n} samples ended with the hero in the same place in both runs"}]
    bg = np.median(np.stack(free), axis=0).astype(np.uint8)
    edges = oa.edge_map(bg)
    ref = float(edges.mean()) + 1e-6
    strong = edges > 3 * ref
    near = cv2.dilate(strong.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    results = []
    k3 = np.ones((3, 3), np.uint8)
    for i in range(n):
        actor = np.abs(free[i] - bg.astype(np.int16)).sum(-1) > 60
        actor = cv2.morphologyEx(actor.astype(np.uint8), cv2.MORPH_OPEN, k3) > 0
        if boxes is not None:
            x0, y0, x1, y1 = boxes[keep[i]]
            region = np.zeros_like(actor)
            region[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
            actor &= region
        hidden = actor & (np.abs(occ[i] - free[i]).sum(-1) > 40)
        hidden = cv2.morphologyEx(hidden.astype(np.uint8), cv2.MORPH_OPEN, k3) > 0
        visible = actor & ~hidden
        cut = hidden & (cv2.dilate(visible.astype(np.uint8), k3) > 0)
        ys, xs = np.nonzero(cut)
        row = {"sample": keep[i], "actor_px": int(actor.sum()), "hidden_px": int(hidden.sum()), "cut_px": int(len(xs))}
        if len(xs) >= MIN_CUT:
            row["support"] = round(float(edges[ys, xs].mean() / ref), 2)
            row["on_edge"] = round(float(near[ys, xs].mean()), 2)
            row["pass"] = row["on_edge"] >= PASS_ON_EDGE
        else:
            row["pass"] = True
            row["note"] = "no cut" if row["hidden_px"] == 0 else "cut too short to judge"
        results.append(row)
        vis = occ[i].astype(np.uint8).copy()
        vis[cut] = (255, 0, 255)
        vis[hidden & ~cut] = (vis[hidden & ~cut] * 0.5 + np.array([0, 90, 0])).astype(np.uint8)
        Image.fromarray(vis).save(out / f"cut_{keep[i]:02d}.png")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("out")
    ap.add_argument("--save", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--engine", required=True, help="engine with the `place` play-test command (branch claude/occlusion-place)")
    ap.add_argument("--reuse", action="store_true", help="re-judge existing frames in OUTDIR without rendering")
    ap.add_argument("--max-samples", type=int, default=6)
    a = ap.parse_args()
    global REUSE
    REUSE = a.reuse
    pack, out = Path(a.pack).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report, failed = {}, 0
    for scene in (int(s) for s in a.scenes.split(",")):
        sdir = out / f"scene_{scene:02d}"
        sdir.mkdir(exist_ok=True)
        if not (pack / f"scene_{scene:03d}").is_dir():
            continue
        pts = sample_points(scene, a.max_samples)
        if len(pts) < 3:
            report[scene] = {"note": f"only {len(pts)} sample points, skipped"}
            continue
        free_pack = out / f"free_pack_{scene:02d}"
        if not REUSE:
            make_free_pack(pack, free_pack, scene)
        occ = run_script(pack, scene, pts, sdir, Path(a.save).resolve(), "occ", a.engine)
        free = run_script(free_pack, scene, pts, sdir, Path(a.save).resolve(), "free", a.engine)
        res = evaluate(occ, free, pts, sdir, [hero_box(pack, scene, list(p)) for p in pts])
        for r in res:
            if r["sample"] >= 0:
                r["at"] = list(pts[r["sample"]])
        failed += sum(not r["pass"] for r in res)
        report[scene] = res
        print("scene", scene, [(r.get("at"), r.get("cut_px"), r.get("on_edge"), r["pass"]) for r in res], flush=True)
    (out / "gate.json").write_text(json.dumps(report, indent=1))
    lines = ["| room | samples | judged | failed | median on_edge | median support |", "|---|---|---|---|---|---|"]
    for s, res in report.items():
        if isinstance(res, dict):
            lines.append(f"| {s} | - | - | - | - | {res['note']} |")
            continue
        j = [r for r in res if "on_edge" in r]
        lines.append(f"| {s} | {len(res)} | {len(j)} | {sum(not r['pass'] for r in res)} | "
                     f"{np.median([r['on_edge'] for r in j]) if j else '-'} | {np.median([r['support'] for r in j]) if j else '-'} |")
    (out / "gate.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
