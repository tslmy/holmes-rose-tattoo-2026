"""Pictures and data for the article's second review round (2026-12-09).

Called from make_assets.main() as build_round2(ctx), where ctx carries the helpers
(load, save, OUT, ROOT, missing). Returns strips/figure data merged into strips.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

W = "work/"
GEO = W + "geometry/"
QA = W + "qa/"


def build_round2(ctx: dict) -> dict:
    load, save, OUT, ROOT, missing = ctx["load"], ctx["save"], ctx["OUT"], ctx["ROOT"], ctx["missing"]
    meta: dict = {}

    def path(rel):
        return ROOT / rel

    def cvread(rel, flags=cv2.IMREAD_COLOR):
        p = path(rel)
        if not p.exists():
            missing.append(rel)
            return None
        return cv2.imread(str(p), flags)

    def save_rgba(im: Image.Image, name: str, q: int = 82):
        im.save(OUT / name, "WEBP", quality=q, method=6)

    def strip_sets(sets: dict, name: str, scale: float = 1.0) -> dict:
        """sets: {set: [(RGBA image, (ox, oy)), ...]} -> one aligned RGBA strip per set."""
        boxes = [(ox, oy, ox + im.width, oy + im.height) for fr in sets.values() for im, (ox, oy) in fr]
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        w, h = x1 - x0, y1 - y0
        cw, ch = round(w * scale), round(h * scale)
        out = {}
        for key, frames in sets.items():
            strip = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
            for i, (im, (ox, oy)) in enumerate(frames):
                cell = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                cell.alpha_composite(im.convert("RGBA"), (ox - x0, oy - y0))
                if scale != 1.0:
                    cell = cell.resize((cw, ch), Image.LANCZOS)
                strip.alpha_composite(cell, (i * cw, 0))
            fn = f"{name}-{key}.webp"
            save_rgba(strip, fn, 84)
            out[key] = {"file": fn, "n": len(frames), "w": cw, "h": ch}
        return out

    def x2(im):
        return im.resize((im.width * 2, im.height * 2), Image.NEAREST)

    def origins(folder: str):
        p = path(folder) / "frames.json"
        if not p.exists():
            return [0, 0], {}
        d = json.loads(p.read_text())
        default = d.get("defaults", {}).get("origin", [0, 0])
        return default, {k: v["origin"] for k, v in d.get("frames", {}).items() if "origin" in v}

    def redraw_frames(folder: str, frames) -> list | None:
        default, per = origins(folder)
        out = []
        for f in frames:
            im = load(f"{folder}/frame_{f:03d}@2x.png", "RGBA")
            if im is None:
                return None
            o = per.get(str(f), default)
            out.append((im, (o[0], o[1])))
        return out

    def native_frames(res: str, frames) -> list | None:
        out = []
        for f in frames:
            im = load(f"extracted/sprites/{res}/frame_{f:03d}.png", "RGBA")
            if im is None:
                return None
            out.append((x2(im), (0, 0)))
        return out

    # ---------------------------------------------------------------- 1. a room's layers (scene 26)
    bg = load(W + "prepare/scene_026/background.png")
    plate = load(W + "prepare/scene_026/plate.png")
    lay = load(W + "prepare/scene_026/plate_layers.png", "L")
    walk = load("extracted/rosetattoo/scene_26/walk_zones_mask.png", "L")
    hot = load("extracted/rosetattoo/scene_26/hotspots_mask.png", "L")
    holmes = load("extracted/sprites/svgawalk_vgs/frame_030.png", "RGBA")
    if all(x is not None for x in (bg, plate, lay, walk, hot, holmes)):
        S = (960, 720)
        save(bg.resize(S, Image.LANCZOS), "layer-bg.webp", 82)
        a = np.array(lay) > 0
        obj = np.dstack([np.array(plate), (a * 255).astype(np.uint8)])
        save_rgba(Image.fromarray(obj, "RGBA").resize(S, Image.LANCZOS), "layer-obj.webp")
        # Holmes on the floor: the walkable pixel nearest a point left of the table
        wz = np.array(walk) > 0
        ys, xs = np.nonzero(wz)
        k = np.argmin((xs - 120) ** 2 + (ys - 440) ** 2) if len(xs) else None
        fx, fy = (int(xs[k]), int(ys[k])) if k is not None else (120, 440)
        spr = Image.new("RGBA", (640, 480), (0, 0, 0, 0))
        spr.alpha_composite(holmes, (max(0, fx - holmes.width // 2), max(0, fy - holmes.height)))
        save_rgba(spr.resize(S, Image.NEAREST), "layer-sprite.webp")
        logic = np.zeros((480, 640, 4), np.uint8)
        logic[wz] = (60, 200, 230, 120)
        hm = np.array(hot)
        for v in np.unique(hm):
            if v == 0:
                continue
            m = (hm == v).astype(np.uint8)
            logic[m > 0] = np.maximum(logic[m > 0], (255, 205, 80, 70))
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(logic, cs, -1, (255, 190, 40, 255), 1)
        save_rgba(Image.fromarray(logic, "RGBA").resize(S, Image.NEAREST), "layer-logic.webp")
        meta["layers"] = {"holmes_feet": [fx, fy], "objects": int(len(np.unique(np.array(lay))) - 1)}

    # ---------------------------------------------------------------- 2. palettes
    PW = ROOT / "extracted/palette-walk-all-terra-20261031"
    man = PW / "manifest.json"
    if man.exists():
        projs = [p for p in json.loads(man.read_text())["projections"] if p["resource"] == "SVGAWALK.VGS"]

        def holmes_in(scene):
            for p in projs:
                if scene in p["scenes"]:
                    f = PW / p["path"] / "frame_030.png"
                    return Image.open(f).convert("RGBA") if f.exists() else None
            return None

        def meanc(im):
            a = np.array(im)
            return a[a[..., 3] > 0][:, :3].mean(0)

        h26 = holmes_in(26)
        firsts = [p["scenes"][0] for p in projs if 26 not in p["scenes"]]
        # scene 57 (a street Holmes walks in, also in the iteration figure) when it has its own palette
        best = 57 if holmes_in(57) is not None and 57 in firsts + [s for p in projs for s in p['scenes'] if 26 not in p['scenes']] else max(firsts, key=lambda s: np.linalg.norm(meanc(holmes_in(s)) - meanc(h26)) if holmes_in(s) else -1)
        pal_meta = {}
        for tag, sc in (("a", 26), ("b", best)):
            room = load(f"extracted/rosetattoo/scene_{sc:02d}/background.png")
            hs = holmes_in(sc)
            if room is None or hs is None:
                continue
            cols, counts = np.unique(np.array(room).reshape(-1, 3), axis=0, return_counts=True)
            ha = np.array(hs)
            used = {tuple(c) for c in ha[ha[..., 3] > 0][:, :3]}
            allc = {tuple(c) for c in cols} | used
            cl = sorted(allc, key=lambda c: (round(_hue(c) * 8) if _sat(c) > 0.15 else -1, sum(int(v) for v in c)))
            cl = cl[:256]
            n, cell = 16, 18
            rows = math.ceil(len(cl) / n)
            g = Image.new("RGB", (n * (cell + 2) + 2, rows * (cell + 2) + 2), (30, 24, 20))
            d = ImageDraw.Draw(g)
            for i, c in enumerate(cl):
                x, y = 2 + (i % n) * (cell + 2), 2 + (i // n) * (cell + 2)
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=tuple(int(v) for v in c))
                if c in used:
                    d.rectangle([x - 1, y - 1, x + cell, y + cell], outline=(255, 255, 255), width=2)
            save(g, f"pal-grid-{tag}.webp", 90)
            save(room.resize((480, 360), Image.LANCZOS), f"pal-room-{tag}.webp", 82)
            bb = hs.getbbox()
            hc = hs.crop(bb) if bb else hs
            save_rgba(hc.resize((hc.width * 3, hc.height * 3), Image.NEAREST), f"pal-holmes-{tag}.webp", 90)
            pal_meta[tag] = {"scene": sc, "colours": len(cl), "holmes_colours": len(used)}
        meta["palettes"] = pal_meta

    # ---------------------------------------------------------------- 3. how the mapping is found (scene 26)
    cand = GEO + "scene_026/remote-flux2-klein-9b/L2-clean-s41/"
    A0, B = cvread(W + "prepare/scene_026/plate.png"), cvread(cand + "final.png")
    gj = path(cand + "geometry.json")
    if A0 is not None and B is not None and gj.exists():
        geo = json.loads(gj.read_text())
        h, w = B.shape[:2]
        A = cv2.resize(A0, (w, h), interpolation=cv2.INTER_LANCZOS4)
        ga, gb = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY), cv2.cvtColor(B, cv2.COLOR_BGR2GRAY)
        sift = cv2.SIFT_create(4000)
        ka, da = sift.detectAndCompute(ga, None)
        kb, db = sift.detectAndCompute(gb, None)
        mm = cv2.BFMatcher().knnMatch(da, db, k=2)
        good = [m for m, n2 in mm if m.distance < 0.75 * n2.distance]
        pa = np.float32([ka[m.queryIdx].pt for m in good])
        pb = np.float32([kb[m.trainIdx].pt for m in good])
        H, inl = cv2.findHomography(pa, pb, cv2.USAC_MAGSAC, 5.0)
        inl = inl.ravel().astype(bool)
        # a spread-out sample of inliers, plus a few rejected matches to show what MAGSAC throws away
        pick = {}
        for (xa, ya), (xb, yb), m in zip(pa[inl], pb[inl], np.array(good)[inl]):
            cellk = (int(xa / w * 14), int(ya / h * 10))
            if cellk not in pick or m.distance < pick[cellk][2]:
                pick[cellk] = ((xa, ya), (xb, yb), m.distance)
        bad = [(tuple(a), tuple(b)) for a, b in zip(pa[~inl], pb[~inl]) if np.hypot(*(a - b)) > 120][:8]
        nm = lambda p: [round(float(p[0]) / w, 4), round(float(p[1]) / h, 4)]
        matches = [[nm(a), nm(b)] for a, b, _ in pick.values()]
        rejected = [[nm(a), nm(b)] for a, b in bad]
        # dense flow after the rigid fit, kept where forward and backward agree
        Ah = cv2.warpPerspective(A, H, (w, h))
        gah = cv2.cvtColor(Ah, cv2.COLOR_BGR2GRAY)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        f = dis.calc(gah, gb, None)
        bk = dis.calc(gb, gah, None)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        bx = cv2.remap(bk[..., 0], xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR)
        by = cv2.remap(bk[..., 1], xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR)
        err = np.hypot(f[..., 0] + bx, f[..., 1] + by)
        ok = cv2.medianBlur(((err < 2.5) & (mag_ok := np.hypot(f[..., 0], f[..., 1]) < 60)).astype(np.uint8), 5) > 0
        mag, ang = cv2.cartToPolar(f[..., 0], f[..., 1])
        hsv = np.zeros((h, w, 3), np.uint8)
        hsv[..., 0] = (ang * 90 / np.pi).astype(np.uint8)
        hsv[..., 1] = 255
        hsv[..., 2] = np.clip(mag / max(1e-3, np.percentile(mag[ok], 98)) * 255, 0, 255).astype(np.uint8)
        vis = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        grey = (0.25 * gb).astype(np.uint8)
        vis[~ok] = np.dstack([grey] * 3)[~ok]
        cv2.imwrite(str(OUT / "map-flow.webp"), cv2.resize(vis, (960, 720), interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_WEBP_QUALITY, 82])
        arrows = []
        for y in range(36, h, 54):
            for x in range(36, w, 54):
                if ok[y, x] and mag[y, x] > 0.6:
                    arrows.append([round(x / w, 4), round(y / h, 4), round(float(f[y, x, 0]) / w, 5), round(float(f[y, x, 1]) / h, 5)])
        for name, im in (("map-a.webp", A), ("map-b.webp", B)):
            cv2.imwrite(str(OUT / name), cv2.resize(im, (960, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 80])
        ow, oh = geo["original_size"] if "original_size" in geo else (640, 480)
        anchors = []
        for a in geo.get("anchors", []):
            if a.get("orig_det") and a.get("redraw_det"):
                o, r = a["orig_det"], a["redraw_det"]
                anchors.append({"label": a["label"], "a": [round(o[0] / ow, 4), round(o[1] / oh, 4), round(o[2] / ow, 4), round(o[3] / oh, 4)],
                                "b": [round(r[0] / ow, 4), round(r[1] / oh, 4), round(r[2] / ow, 4), round(r[3] / oh, 4)]})
        wp = geo["warp"]
        dx, dy = np.array(wp["dx"]), np.array(wp["dy"])
        sp = wp.get("meta", {}).get("spacing", 40.0)
        ny, nx = dx.shape
        grid = [[[round(min(j * sp, wp["width"]) / wp["width"], 4), round(min(i * sp, wp["height"]) / wp["height"], 4),
                  round(float(dx[i, j]) / wp["width"], 5), round(float(dy[i, j]) / wp["height"], 5)] for j in range(nx)] for i in range(ny)]
        meta["mapping"] = {"matches": matches, "rejected": rejected, "inliers": int(inl.sum()), "candidates": len(good),
                           "flow_kept": round(float(ok.mean()), 3), "arrows": arrows, "anchors": anchors, "grid": grid,
                           "summary": geo.get("summary", {})}

    # ---------------------------------------------------------------- 4. gate examples
    def qa(scene, cand):
        p = path(f"{QA}scene_{scene:03d}/{cand}/qa.json")
        return json.loads(p.read_text())["summary"] if p.exists() else None

    def find_pass(scene, gate, prefer=None):
        best = None
        for p in sorted(path(f"{QA}scene_{scene:03d}").glob("*/*/qa.json")):
            s = json.loads(p.read_text())["summary"]
            if s.get("status") != "ok" or s["gates"].get(gate) is not True:
                continue
            c = "/".join(p.parts[-3:-1])
            key = (0 if s.get("pass") else 1, 0 if prefer and prefer in c else 1)
            if best is None or key < best[0]:
                best = (key, c)
        return best[1] if best else None

    def thumb(img, box, name, tw=320):
        if img is None:
            return
        if box:
            x, y, bw, bh = box
            half = max(bw, bh) * 0.5 + max(bw, bh) * 0.6 + 30
            cx, cy = x + bw / 2, y + bh / 2
            x0, y0 = int(max(0, cx - half * 1.33)), int(max(0, cy - half))
            x1, y1 = int(min(img.shape[1], cx + half * 1.33)), int(min(img.shape[0], cy + half))
            img = img[y0:y1, x0:x1]
        th = round(img.shape[0] * tw / img.shape[1])
        cv2.imwrite(str(OUT / name), cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 84])

    def final(scene, cand):
        return cvread(f"{GEO}scene_{scene:03d}/{cand}/final.png")

    def walkjpg(scene, cand):
        return cvread(f"{QA}scene_{scene:03d}/{cand}/walk.jpg")

    def writing_box(scene, cand, words=("castle", "station", "sign")):
        p = path(f"{GEO}scene_{scene:03d}/{cand}/geometry.json")
        if not p.exists():
            return None
        g = json.loads(p.read_text())
        sc = g["warp"]["scale"]
        regs = [r for r in g.get("protected_regions", []) if r.get("writing")]
        if not regs:
            return None
        r = next((r for r in regs if any(wd in r["label"].lower() for wd in words)), max(regs, key=lambda r: r["box"][2] * r["box"][3]))
        x, y, bw, bh = r["box"]
        return [x * sc[0], y * sc[1], bw * sc[0], bh * sc[1]]

    gates = {}
    plan = {
        "objects": (4, "remote-flux2-klein-9b/L2-fix-s13", "remote-flux3-image-klein/L2", [194.4, 531.0, 50.4, 172.8], "final"),
        "obstacles": (26, "remote-flux2-klein-9b/L2-clean-s31", "remote-flux2-klein-9b/L2-clean-s41", [269.5, 448.6, 311.4, 161.7], "final"),
        "fire": (6, "remote-flux2-klein-9b/L2-clean-s19", "remote-flux2-klein-9b/L2-clean-s47", None, "final"),
        "vlm": (9, "remote-flux2-klein-9b/L2-fix-s37", None, None, "final"),
        "floor": (14, "remote-flux2-klein-9b/L2-fix-s19", None, None, "walk"),
        "text": (42, "remote-flux2-klein-9b/L2-clean-s41", None, "writing", "final"),
        "warp": (1, "remote-flux2-klein-9b/L2-fix-s43", "remote-flux2-klein-9b/L2-restore", None, "grid"),
    }
    for g, (scene, fc, pc, box, kind) in plan.items():
        pc = pc or find_pass(scene, g, prefer="L2-clean")
        if pc is None:
            missing.append(f"gate {g}: no passing candidate in scene {scene}")
            continue
        if box == "writing":
            box = writing_box(scene, fc)
        for tag, c in (("fail", fc), ("pass", pc)):
            if kind == "walk":
                thumb(walkjpg(scene, c), None, f"gate-{g}-{tag}.webp")
            elif kind == "grid":
                thumb(warp_grid(final(scene, c), path(f"{GEO}scene_{scene:03d}/{c}/geometry.json")), None, f"gate-{g}-{tag}.webp")
            elif g == "text_disabled":
                im = final(scene, c)
                thumb(im[: int(im.shape[0] * 0.3), int(im.shape[1] * 0.1): int(im.shape[1] * 0.7)] if im is not None else None, None, f"gate-{g}-{tag}.webp")
            else:
                thumb(final(scene, c), box, f"gate-{g}-{tag}.webp")
        sf, sp_ = qa(scene, fc), qa(scene, pc)
        gates[g] = {"scene": scene, "fail": fc, "pass": pc,
                    "fail_gates": [k for k, v in (sf or {}).get("gates", {}).items() if v is False],
                    "added": (sf or {}).get("added"), "missing": (sf or {}).get("missing"),
                    "text_missing": (sf or {}).get("text_missing"), "pass_all": (sp_ or {}).get("pass")}
    meta["gates"] = gates

    # ---------------------------------------------------------------- 5. August walk vs 1996 (Holmes 24-27)
    fr = range(24, 28)
    sets = {"1996": native_frames("svgawalk_vgs", fr)}
    for key, d in (("aug1", "lifelike"), ("aug4", "lifelike-seeded-v4")):
        folder = ctx["PA"] + f"enhanced__sprites-{d}/svgawalk_vgs"
        lst = []
        for f in fr:
            im = load(f"{folder}/frame_{f:03d}@2x.png", "RGBA")
            lst.append((im, (0, 0)) if im is not None else None)
        sets[key] = lst if all(lst) else None
    if all(sets.values()):
        meta["aug-walk"] = strip_sets(sets, "aug-walk")

    # ---------------------------------------------------------------- 6. Watson walking away (12-23): colour pick on back views
    fr = range(12, 24)
    sets = {"1996": native_frames("watson_vgs", fr),
            "iter1": redraw_frames(W + "hero-walks/watson_vgs-iter1", fr) or redraw_frames(W + "hero-walks/watson_vgs", fr),
            "pick": redraw_frames(W + "hero-walks/watson_vgs-iter2all", fr)}
    if all(sets.values()):
        meta["walkaway-watson"] = strip_sets(sets, "walkaway-watson")
    else:
        missing.append("walkaway-watson: " + ", ".join(k for k, v in sets.items() if not v))

    # ---------------------------------------------------------------- 7. crawl close-ups, cut from the walk strips
    strips = json.loads((OUT / "strips.json").read_text()) if (OUT / "strips.json").exists() else {}
    zoom = {}
    for key, grp, s, box, sc in (("w1996", "walk-watson", "1996", (60, 40, 160, 190), 2.4),
                                 ("wr1", "walk-watson", "r1", (60, 40, 160, 190), 2.4),
                                 ("h1996", "walk-holmes", "1996", (40, 110, 150, 280), 2.2),
                                 ("hr1", "walk-holmes", "r1", (40, 110, 150, 280), 2.2)):
        m = strips.get(grp, {}).get(s) or ctx.get("strips", {}).get(grp, {}).get(s)
        if not m or not (OUT / m["file"]).exists():
            missing.append(f"crawl zoom: {grp}/{s}")
            continue
        im = Image.open(OUT / m["file"]).convert("RGBA")
        cw, chh = round((box[2] - box[0]) * sc), round((box[3] - box[1]) * sc)
        out = Image.new("RGBA", (cw * m["n"], chh), (0, 0, 0, 0))
        for i in range(m["n"]):
            c = im.crop((i * m["w"] + box[0], box[1], i * m["w"] + box[2], box[3])).resize((cw, chh), Image.LANCZOS)
            out.alpha_composite(c, (i * cw, 0))
        fn = f"crawl-{key}.webp"
        save_rgba(out, fn, 88)
        zoom[key] = {"file": fn, "n": m["n"], "w": cw, "h": chh}
    if zoom:
        meta["crawl-zoom"] = zoom

    # ---------------------------------------------------------------- 8. the fan, magnified (from the 3D pilot's comparison GIF)
    gif = path(W + "3d-pilot/44FAN_compare.gif")
    if gif.exists():
        g = Image.open(gif)
        panels = {"up1996": 0, "r1": 430, "r3d": 860}
        frames = {k: [] for k in panels}
        for i in range(getattr(g, "n_frames", 1)):
            g.seek(i)
            f = g.convert("RGB")
            for k, x0 in panels.items():
                c = f.crop((x0 + 70, 22, x0 + 380, 170)).resize((496, 237), Image.LANCZOS)
                frames[k].append(c)
        fan = {}
        for k, lst in frames.items():
            strip = Image.new("RGB", (496 * len(lst), 237))
            for i, c in enumerate(lst):
                strip.paste(c, (i * 496, 0))
            fn = f"fan-{k}.webp"
            save(strip, fn, 86)
            fan[k] = {"file": fn, "n": len(lst), "w": 496, "h": 237}
        meta["fan"] = fan
    else:
        missing.append(str(gif))
    return meta


def warp_grid(img, gj: Path):
    """The fitted grid drawn over a redraw; cells stretched past the 1.6 limit tinted red."""
    if img is None or not gj.exists():
        return img
    g = json.loads(gj.read_text())
    wp = g["warp"]
    dx, dy = np.array(wp["dx"]), np.array(wp["dy"])
    sp = wp.get("meta", {}).get("spacing", 40.0)
    sx, sy = wp["scale"]
    ny, nx = dx.shape
    P = np.zeros((ny, nx, 2))
    for i in range(ny):
        for j in range(nx):
            x, y = min(j * sp, wp["width"]), min(i * sp, wp["height"])
            P[i, j] = ((x + dx[i, j]) * sx, (y + dy[i, j]) * sy)
    out = img.copy()
    tint = img.copy()
    for i in range(ny - 1):
        for j in range(nx - 1):
            ax = np.linalg.norm(P[i, j + 1] - P[i, j]) / (sp * sx)
            ay = np.linalg.norm(P[i + 1, j] - P[i, j]) / (sp * sy)
            st = max(ax, ay, 1 / max(ax, 1e-3), 1 / max(ay, 1e-3))
            if st > 1.6:
                quad = np.int32([P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]])
                cv2.fillPoly(tint, [quad], (40, 40, 230))
    out = cv2.addWeighted(tint, 0.45, out, 0.55, 0)
    for i in range(ny):
        cv2.polylines(out, [np.int32(P[i])], False, (255, 255, 255), 2, cv2.LINE_AA)
    for j in range(nx):
        cv2.polylines(out, [np.int32(P[:, j])], False, (255, 255, 255), 2, cv2.LINE_AA)
    return out


def _hue(c):
    import colorsys
    return colorsys.rgb_to_hsv(*(v / 255 for v in c))[0]


def _sat(c):
    import colorsys
    return colorsys.rgb_to_hsv(*(v / 255 for v in c))[1]
