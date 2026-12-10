"""Build the article's game-derived images from the local work tree.

    python3 site/make_assets.py            # writes site/_build/img/

Every picture in the article is cut from files that already exist on the
working machine (work/, generated/, extracted/), all of them git-ignored.
Nothing here is committed: the output folder site/_build/ is ignored too.
Needs Pillow only.

Three kinds of output:
  * stills   - backgrounds and crops, WEBP, for the comparison sliders;
  * strips   - animation frames side by side on one transparent WEBP, all
               cells the same size and aligned the way the engine aligns them
               (2x native position + the sidecar origin), so the page can
               play several versions in lockstep and diff frame to frame;
  * anims    - existing review GIFs re-encoded as animated WEBP.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "_build" / "img"
PA = "work/pack-archive/"
R1 = "generated/playable-overrides-2x-sprites-r1/"
R6 = "generated/playable-overrides-2x-sprites-r2c6/"
R7 = "generated/playable-overrides-2x-sprites-r2c7/"
IT = PA + "generated__playable-overrides-2x-remaster-"

missing: list[str] = []


def load(rel: str, mode: str = "RGB") -> Image.Image | None:
    p = ROOT / rel
    if not p.exists():
        missing.append(rel)
        return None
    return Image.open(p).convert(mode)


def save(im: Image.Image, name: str, q: int = 80) -> None:
    im.save(OUT / name, "WEBP", quality=q, method=6)


# ------------------------------------------------------------------ stills

def plate_1996(scene: int) -> str:
    return f"work/prepare/scene_{scene:03d}/plate.png"


BG = {
    # name: source (all show the same 640x480 room, natively or at 2x)
    "s26-1996": plate_1996(26),
    "s26-esrgan": PA + "mods__rosetattoo-contour-candidate-20261031/scene_026/background@2x.png",
    "s26-r2c7": R7 + "scene_026/background@2x.png",
    # The how-to guide compares every route on the billiard room.
    "s26-sdxl": PA + "generated__neural-redraws-cinematic-full/scene_026/background@2x.png",
    "s26-flux": PA + "generated__flux-geometry-locked/scene_26/background_flux@2x.png",
    "s26-it1": IT + "it1/scene_026/background@2x.png",
    "s26-it8": IT + "it8/scene_026/background@2x.png",
    "s04-1996": plate_1996(4),
    "s04-sdxl": PA + "generated__neural-redraws-cinematic-full/scene_004/background@2x.png",
    "s04-flux": PA + "generated__flux-geometry-locked/scene_04/background_flux@2x.png",
    "s04-esrgan": PA + "mods__rosetattoo-contour-candidate-20261031/scene_004/background@2x.png",
    "s04-it1": IT + "it1/scene_004/background@2x.png",
    "s04-r2c7": R7 + "scene_004/background@2x.png",
    "s09-1996": plate_1996(9),
    "s09-it1": IT + "it1/scene_009/background@2x.png",
    "s09-it8": IT + "it8/scene_009/background@2x.png",
    "s09-r2c7": R7 + "scene_009/background@2x.png",
    "s06-1996": plate_1996(6),
    "s06-it1": IT + "it1/scene_006/background@2x.png",
    "s06-it8": IT + "it8/scene_006/background@2x.png",
    "s06-r2c7": R7 + "scene_006/background@2x.png",
    "s57-1996": plate_1996(57),
    "s57-it1": IT + "it1/scene_057/background@2x.png",
    "s57-it8": IT + "it8/scene_057/background@2x.png",
    "s57-r2c7": R7 + "scene_057/background@2x.png",
}

# Detail crops in 1280x960 (2x) coordinates: (x0, y0, x1, y1), output scale.
CROPS = {
    "sign": ("s04", (600, 60, 1000, 190), 1.6),
}


def build_stills(width: int = 1200) -> None:
    full: dict[str, Image.Image] = {}
    for name, src in BG.items():
        im = load(src)
        if im is None:
            continue
        im2 = im.resize((1280, 960), Image.LANCZOS) if im.width != 1280 else im
        full[name] = im2
        save(im2.resize((width, round(960 * width / 1280)), Image.LANCZOS), name + ".webp", 78)
    for cname, (scene, box, scale) in CROPS.items():
        for name, im in full.items():
            if not name.startswith(scene + "-"):
                continue
            c = im.crop(box)
            c = c.resize((round(c.width * scale), round(c.height * scale)), Image.LANCZOS)
            save(c, f"{cname}-{name.split('-', 1)[1]}.webp", 85)


# ------------------------------------------------------------------ strips

def origins(folder: str) -> tuple[list[int], dict[str, list[int]]]:
    p = ROOT / folder / "frames.json"
    if not p.exists():
        return [0, 0], {}
    d = json.loads(p.read_text())
    default = d.get("defaults", {}).get("origin", [0, 0])
    per = {k: v["origin"] for k, v in d.get("frames", {}).items() if "origin" in v}
    return default, per


def walk_frames(kind: str, res: str, frames: range) -> list[tuple[Image.Image, tuple[int, int]]]:
    """Frames of a walk resource with their 2x placement relative to the native top-left."""
    out = []
    if kind == "1996":
        for f in frames:
            im = load(f"extracted/sprites/{res}/frame_{f:03d}.png", "RGBA")
            if im:
                out.append((im.resize((im.width * 2, im.height * 2), Image.NEAREST), (0, 0)))
        return out
    folder = {"r1": R1, "r2c7": R7}[kind] + f"sprites/{res}"
    default, per = origins(folder)
    for f in frames:
        im = load(f"{folder}/frame_{f:03d}@2x.png", "RGBA")
        if im:
            o = per.get(str(f), default)
            out.append((im, (o[0], o[1])))
    return out


def write_strip(sets: dict[str, list[tuple[Image.Image, tuple[int, int]]]], prefix: str,
                bg: Image.Image | None = None, pad: int = 6, scale: float = 1.0) -> dict:
    """One strip per set, sharing one cell box (union of every frame's placement)."""
    xs, ys, xe, ye = [], [], [], []
    for frames in sets.values():
        for im, (ox, oy) in frames:
            xs.append(ox); ys.append(oy); xe.append(ox + im.width); ye.append(oy + im.height)
    x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xe) + pad, max(ye) + pad
    cw, ch = x1 - x0, y1 - y0
    meta = {}
    for name, frames in sets.items():
        sw, sh = round(cw * scale), round(ch * scale)
        strip = Image.new("RGBA", (sw * len(frames), sh), (0, 0, 0, 0))
        for i, (im, (ox, oy)) in enumerate(frames):
            cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            if bg is not None:
                cell.paste(bg[name] if isinstance(bg, dict) else bg, (0, 0))
            cell.alpha_composite(im, (ox - x0, oy - y0))
            if scale != 1.0:
                cell = cell.resize((sw, sh), Image.LANCZOS)
            strip.paste(cell, (i * sw, 0))
        save(strip, f"{prefix}-{name}.webp", 82)
        meta[name] = {"file": f"{prefix}-{name}.webp", "n": len(frames), "w": sw, "h": sh}
    return meta


def canim_frames(pack: str | None, scene: int, idx: int):
    """cAnim frames placed in 2x room coordinates. pack None = 1996 (native, nearest 2x)."""
    src = f"extracted/canimations-remaster-20261031/scene_{scene:03d}/canim_{idx:03d}"
    meta_p = next((ROOT / src).glob("*.json"), None)
    if meta_p is None:
        missing.append(src)
        return [], None
    meta = json.loads(meta_p.read_text())
    px, py = meta["animation"]["position"]["x"], meta["animation"]["position"]["y"]
    out = []
    if pack is None:
        for fr in meta["frames"]:
            im = load(f"{src}/{fr['file']}", "RGBA")
            if im:
                out.append((im.resize((im.width * 2, im.height * 2), Image.NEAREST),
                            (2 * (px + fr["offset_x"]), 2 * (py + fr["offset_y"]))))
        return out, meta
    folder = pack + f"sprites/scene_{scene:03d}/canim_{idx:03d}"
    default, per = origins(folder)
    for fr in meta["frames"]:
        i = fr["index"]
        im = load(f"{folder}/frame_{i:03d}@2x.png", "RGBA")
        if im:
            o = per.get(str(i), default)
            out.append((im, (2 * (px + fr["offset_x"]) + o[0], 2 * (py + fr["offset_y"]) + o[1])))
    return out, meta


def build_strips() -> dict:
    meta: dict[str, dict] = {}
    # Walk loop 24-35 (side view, walking right), the loop the project tested most.
    for res, key in (("svgawalk_vgs", "holmes"), ("watson_vgs", "watson")):
        sets = {k: walk_frames(k, res, range(24, 36)) for k in ("1996", "r1", "r2c7")}
        meta[f"walk-{key}"] = write_strip(sets, f"walk-{key}")

    # 01HSCARF (scene 1, cAnim 8): Holmes takes the scarf off the railing.
    sets, bgs = {}, {}
    for name, pack, plate in (("1996", None, None), ("r2c6", R6, R6), ("r2c7", R7, R7)):
        frames, cm = canim_frames(pack, 1, 8)
        if not frames:
            continue
        sets[name] = frames
        bgs[name] = plate
    if sets:
        xs = [o[0] for fr in sets.values() for _, o in fr]
        ys = [o[1] for fr in sets.values() for _, o in fr]
        xe = [o[0] + im.width for fr in sets.values() for im, o in fr]
        ye = [o[1] + im.height for fr in sets.values() for im, o in fr]
        box = (min(xs) - 40, min(ys) - 30, max(xe) + 40, max(ye) + 20)
        cells = {}
        for name in sets:
            if name == "1996":
                bg = load(plate_1996(1))
                bg = bg.resize((bg.width * 2, bg.height * 2), Image.NEAREST) if bg else None
            else:
                bg = load(bgs[name] + "scene_001/background@2x.png")
            cells[name] = bg.convert("RGBA").crop(box) if bg else None
        # Shift frames into the crop box and reuse write_strip with per-set backgrounds.
        shifted = {n: [(im, (o[0] - box[0], o[1] - box[1])) for im, o in fr] for n, fr in sets.items()}
        meta["scarf"] = write_strip_fixed(shifted, "scarf", cells, (box[2] - box[0], box[3] - box[1]))
    return meta


def write_strip_fixed(sets, prefix, bgs, size) -> dict:
    cw, ch = size
    meta = {}
    for name, frames in sets.items():
        strip = Image.new("RGB", (cw * len(frames), ch))
        for i, (im, (ox, oy)) in enumerate(frames):
            cell = bgs[name].copy() if bgs.get(name) is not None else Image.new("RGBA", (cw, ch), (40, 40, 40, 255))
            cell.alpha_composite(im, (ox, oy))
            strip.paste(cell.convert("RGB"), (i * cw, 0))
        save(strip, f"{prefix}-{name}.webp", 80)
        meta[name] = {"file": f"{prefix}-{name}.webp", "n": len(frames), "w": cw, "h": ch}
    return meta


# ------------------------------------------------------------------ identity line-up

def build_lineup() -> None:
    """The same hero from separately generated assets, scaled to one height."""
    picks = {
        "holmes": [
            ("cast sheet, Aug", PA + "generated__character-redraws/references/svgawalk_vgs.png", "cell"),
            ("image edit walk", R1 + "sprites/svgawalk_vgs/frame_030@2x.png", None),
            ("video walk", R7 + "sprites/svgawalk_vgs/frame_030@2x.png", None),
            ("video talk pose", R7 + "sprites/tright_vgs/frame_000@2x.png", None),
        ],
        "watson": [
            ("1996", "extracted/sprites/watson_vgs/frame_030.png", "x2"),
            ("image edit walk", R1 + "sprites/watson_vgs/frame_030@2x.png", None),
            ("video walk", R7 + "sprites/watson_vgs/frame_030@2x.png", None),
            ("video talk pose", R7 + "sprites/twright_vgs/frame_000@2x.png", None),
        ],
    }
    for who, items in picks.items():
        for i, (_, src, how) in enumerate(items):
            im = load(src, "RGBA")
            if im is None:
                continue
            if how == "cell":  # one figure from a 5x2 cast sheet on green
                cw, chh = im.width // 5, im.height // 2
                im = im.crop((3 * cw, 0, 4 * cw, chh))
                px = im.load()
                for y in range(im.height):
                    for x in range(im.width):
                        r, g, b, a = px[x, y]
                        if g > 150 and g > r + 60 and g > b + 60:
                            px[x, y] = (0, 0, 0, 0)
            if how == "x2":
                im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
            bbox = im.getbbox()
            if bbox:
                im = im.crop(bbox)
            h = 360
            im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
            save(im, f"lineup-{who}-{i}.webp", 85)


# ------------------------------------------------------------------ anims

ANIMS = {
    "walk3d": "work/3d-pilot/walk/compare.gif",
    "fan3d": "work/3d-pilot/44FAN_compare.gif",
    # guide: 1996 | pixel-difference cut | SAM 2.1 + ViTMatte (10CGRAB)
    "matte10": "work/mattes/gifs/canim_010_001.gif",
}


def build_anims() -> None:
    for name, src in ANIMS.items():
        p = ROOT / src
        if not p.exists():
            missing.append(src)
            continue
        im = Image.open(p)
        frames, durs = [], []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            fr = im.convert("RGB")
            if fr.width > 900:
                fr = fr.resize((900, round(fr.height * 900 / fr.width)), Image.LANCZOS)
            frames.append(fr)
            durs.append(im.info.get("duration", 100))
        frames[0].save(OUT / f"{name}.webp", "WEBP", save_all=True, append_images=frames[1:],
                       duration=durs, loop=0, quality=78, method=6)


# ------------------------------------------------------------------ guide extras

def build_guide() -> None:
    """Pictures only the how-to guide uses, cut from existing review images."""
    # Morgue occluder re-cut: before | after, side by side with a magenta bar at x 700-707.
    im = load("work/occlusion/ba15.png")
    if im is not None:
        save(im.crop((0, 0, 700, im.height)), "occ15-before.webp", 82)
        save(im.crop((708, 0, 1408, im.height)), "occ15-after.webp", 82)
    for name, src in (("occgate", "work/occlusion/gate_cut05.png"),
                      ("matte46", "work/mattes/rooms_sheets/room_046_007.jpg")):
        im = load(src)
        if im is not None:
            save(im, name + ".webp", 85)
    # One walk frame in six of its 496 palette projections: the most different by mean colour.
    base = ROOT / "extracted/palette-walk-all-terra-20261031/svgawalk_vgs/variants"
    cands = sorted(base.glob("*/palettes/*/frame_030.png")) if base.exists() else []
    if not cands:
        missing.append(str(base.relative_to(ROOT)))
        return
    ims = [(p, Image.open(p).convert("RGBA")) for p in cands]

    def mean(im):
        px = [c for c in im.getdata() if c[3] > 0]
        return tuple(sum(c[i] for c in px) / max(1, len(px)) for i in range(3))

    feats = [(p, im, mean(im)) for p, im in ims]
    picked = [min(feats, key=lambda f: sum(f[2]))]
    while len(picked) < 6 and len(picked) < len(feats):
        picked.append(max((f for f in feats if f not in picked),
                          key=lambda f: min(sum((a - b) ** 2 for a, b in zip(f[2], q[2])) for q in picked)))
    picked.sort(key=lambda f: sum(f[2]))
    for i, (_, im, _) in enumerate(picked):
        bbox = im.getbbox()
        im = im.crop(bbox) if bbox else im
        save(im.resize((im.width * 4, im.height * 4), Image.NEAREST), f"palette-holmes-{i}.webp", 90)
    print(f"palette projections of svgawalk frame 30: {len(cands)}")


# ------------------------------------------------------------------ review round (2026-12-08)

CG = "work/article-scratch/chatgpt/"          # images pulled from ChatGPT-conversation.pdf
SPT = "work/sprite-test/watson/remote-flux2-klein-4b"
BK = "work/bakeoff/thumbs/"


def chatgpt_images() -> None:
    """Extract the August ChatGPT transcript's images once (pdfimages, poppler)."""
    import subprocess
    if (ROOT / CG / "im-000.png").exists():
        return
    pdf = ROOT / "ChatGPT-conversation.pdf"
    if not pdf.exists():
        missing.append("ChatGPT-conversation.pdf")
        return
    (ROOT / CG).mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdfimages", "-png", "-f", "1", "-l", "3", str(pdf), str(ROOT / CG / "im")], check=True)


def cells_strip(frames: list[Image.Image], name: str, w: int, h: int) -> dict:
    strip = Image.new("RGB", (w * len(frames), h))
    for i, im in enumerate(frames):
        strip.paste(im.convert("RGB").resize((w, h), Image.LANCZOS), (i * w, 0))
    save(strip, name, 82)
    return {"file": name, "n": len(frames), "w": w, "h": h}


def build_review() -> dict:
    meta: dict[str, dict] = {}
    # 1. The August idea: game screenshot | ChatGPT "render this as a realistic photo".
    chatgpt_images()
    for i, (a, b) in enumerate(((0, 5), (8, 13), (16, 21)), 1):
        for tag, n in (("1996", a), ("gpt", b)):
            im = load(f"{CG}im-{n:03d}.png")
            if im is not None:
                save(im.resize((1200, 900), Image.LANCZOS), f"cg{i}-{tag}.webp", 80)
    # 2. August character attempts on Holmes walk frame 26.
    picks = [("extracted/sprites/svgawalk_vgs/frame_026.png", "x2")] + [
        (PA + f"enhanced__sprites-{d}/svgawalk_vgs/frame_026@2x.png", None)
        for d in ("lifelike", "lifelike-v4", "lifelike-seeded", "lifelike-seeded-v4")]
    for i, (src, how) in enumerate(picks):
        im = load(src, "RGBA")
        if im is None:
            continue
        if how == "x2":
            im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        im = im.crop(im.getbbox())
        save(im.resize((max(1, round(im.width * 360 / im.height)), 360), Image.LANCZOS), f"aug-holmes-{i}.webp", 85)
    im = load(PA + "generated__character-redraws/references/svgawalk_vgs.png")
    if im is not None:
        save(im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS), "castsheet-holmes.webp", 82)
    # 3. Bake-off, scene 4: the candidates and the gates they failed (thumbnails from the run itself).
    for name, src in (("orig", "s4-orig"), ("4b-L0", "s4-remote-flux2-klein-4b-L0"),
                      ("9b-L1", "s4-remote-flux2-klein-9b-L1"), ("4b-L2", "s4-remote-flux2-klein-4b-L2"),
                      ("9b-L2", "s4-remote-flux2-klein-9b-L2"), ("f3-L2", "s4-remote-flux3-image-klein-L2")):
        im = load(BK + src + ".jpg")
        if im is not None:
            save(im, f"bk4-{name}.webp", 85)
    # 4. Chaining and anchoring, Watson walk 24-35.
    sets = {"1996": (SPT, "{:03d}_input.png"), "indep": (SPT, "{:03d}.png"),
            "chained": (SPT + "-chained", "{:03d}.png"), "anchor": (SPT + "-chained-anchor", "{:03d}.png")}
    chain = {}
    for key, (folder, pat) in sets.items():
        frames = [load(f"{folder}/frames/{pat.format(f)}") for f in range(24, 36)]
        if all(frames):
            chain[key] = cells_strip(frames, f"chain-watson-{key}.webp", 192, 384)
    meta["chain-watson"] = chain
    for name, src in (("input", f"{SPT}/frames/030_input.png"),
                      ("prior", f"{SPT}-chained-anchor/frames/030_prior.png"),
                      ("anchor", f"{SPT}-chained-anchor/frames/030_anchor.png"),
                      ("out", f"{SPT}-chained-anchor/frames/030.png"),
                      ("double", f"{SPT}-chained-anchor4/frames/026.png"),
                      ("single", f"{SPT}-chained-anchor/frames/026.png")):
        im = load(src)
        if im is not None:
            save(im.resize((192, 384), Image.LANCZOS), f"chain-{name}.webp", 85)
    im = load(f"{SPT}/cast.png")
    if im is not None:
        save(im.resize((576, 384), Image.LANCZOS), "chain-cast.webp", 85)
    # 5. Inventory items: 3D against image edit (the 3D pilot's own contact sheets).
    for name, src in (("items-3d", "work/3d-pilot/items/pilot_3x.png"),
                      ("items-edit", "work/3d-pilot/items/redraw/redraw_3x.png")):
        im = load(src)
        if im is not None:
            im = im.crop((0, 0, im.width, im.height // 2))  # first three of six items: key, bottle, revolver
            if im.width > 1100:
                im = im.resize((1100, round(im.height * 1100 / im.width)), Image.LANCZOS)
            save(im, name + ".webp", 85)
    return meta


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    build_stills()
    meta = build_strips()
    build_lineup()
    build_anims()
    build_guide()
    meta.update(build_review())
    from make_round2 import build_round2  # second review round, 2026-12-09
    meta.update(build_round2({"load": load, "save": save, "OUT": OUT, "ROOT": ROOT, "missing": missing, "PA": PA, "strips": meta}))
    (OUT / "strips.json").write_text(json.dumps(meta, indent=1))
    if missing:
        print("missing sources (figures will show a placeholder):", *sorted(set(missing)), sep="\n  ")
    total = sum(p.stat().st_size for p in OUT.iterdir())
    print(f"{len(list(OUT.iterdir()))} files, {total / 1e6:.1f} MB in {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
