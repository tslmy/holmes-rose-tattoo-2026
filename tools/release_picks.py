#!/usr/bin/env python3
"""Pin the release's by-eye and LLM choices, check them against a pack, apply them to a rebuild (LMY-114).

Tracked in profiles/release/: picks.json (per room: level, seed, hashes of the redraw and of what the pack
holds; the props, hero resources and map that ship) and briefs.json (the vision LLM's scene paragraph and
per-object query/writing/clue flags; no in-game text or object names).

  uv run python tools/release_picks.py check                # pins against the current pack, room by room
  uv run python tools/release_picks.py check --work         # also against work/ (redraws, prompts, picks)
  uv run python tools/release_picks.py apply                # rebuild: after `remaster brief --all`
  uv run python tools/release_picks.py export               # release: rewrite the pins from the current pack

`apply` writes the pinned briefs into work/brief/, writes remaster.pinned.toml (remaster.toml in which only
the pinned level of each room is eligible, and [sprites.npcs] lists every shipped animation), and moves hero
pose and prop directories that the release does not ship out of the pack's way (never deletes). Use the
pinned config for the stages after redraw-bg: `uv run remaster --config remaster.pinned.toml clean-plates
assemble --all`. Redraw with the plain remaster.toml: repairs choose their source among non-rejected levels.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tomllib
from pathlib import Path

from remaster.config import Config, load_config
from remaster.stages import assemble, brief, extract, hero_poses, hero_walks, props, redraw_bg

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = ROOT / "profiles" / "release"
PINNED = ROOT / "remaster.pinned.toml"


def sha(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_sha(path: Path, skip: tuple[str, ...] = ()) -> str | None:
    """One hash over every file below `path` (relative name and content)."""
    if not path.is_dir():
        return None
    h = hashlib.sha256()
    for f in sorted(p for p in path.rglob("*") if p.is_file() and p.name not in (".DS_Store", *skip)):
        h.update(f"{f.relative_to(path).as_posix()}\0{sha(f)}\n".encode())
    return h.hexdigest()


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pack_state(pack: Path) -> dict:
    """What the pack holds: hashes per room and per shared sprite resource."""
    rooms = {}
    for d in sorted(pack.glob("scene_*")):
        n = int(d.name[6:])
        rooms[str(n)] = {"background_sha256": sha(d / "background@2x.png"),
                         "geometry_sha256": sha(d / "geometry.json"),
                         "scene_files_sha256": tree_sha(d),
                         "scene_sprites_sha256": tree_sha(pack / "sprites" / d.name)}
    resources = {d.name: tree_sha(d) for d in sorted((pack / "sprites").iterdir())
                 if d.is_dir() and not d.name.startswith("scene_")}
    return {"rooms": rooms, "resources": resources}


def compare_state(pins: dict, state: dict) -> list[str]:
    """Mismatches between the pinned hashes and a pack_state(), one line each."""
    out = []
    for room in sorted(set(pins["rooms"]) | set(state["rooms"]), key=int):
        want, got = pins["rooms"].get(room), state["rooms"].get(room)
        if want is None or got is None:
            out.append(f"room {room}: {'not pinned' if want is None else 'missing from the pack'}")
            continue
        bad = [k[:-7] for k in got if want.get(k) != got[k]]
        if bad:
            out.append(f"room {room}: differs in {', '.join(bad)}")
    for res in sorted(set(pins["resources"]) | set(state["resources"])):
        if pins["resources"].get(res) != state["resources"].get(res):
            out.append(f"sprites/{res}: differs")
    return out


# --- config -----------------------------------------------------------------

def _array_end(text: str, start: int) -> int:
    """The index after the `]` closing the TOML array whose `[` is at `start` (strings and comments skipped)."""
    depth, i, quote = 0, start, ""
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = ""
        elif c in "\"'":
            quote = c
        elif c == "#":
            i = text.index("\n", i)
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if not depth:
                return i + 1
        i += 1
    raise ValueError("unterminated array")


def set_array(text: str, table: str, key: str, values: list[str]) -> str:
    """Replace `key = [...]` inside [table] of a TOML document, leaving everything else as it is."""
    head = text.index(f"\n[{table}]\n") + 1
    at = text.index(f"\n{key} = [", head) + 1
    start = text.index("[", at)
    return text[:start] + json.dumps(values) + text[_array_end(text, start):]


def pinned_config(text: str, picks: dict, npcs_only: list[str]) -> str:
    """remaster.toml with only each room's pinned level eligible in `assemble`."""
    raw = tomllib.loads(text)
    levels = raw["bakeoff"]["levels"]
    backends = raw["bakeoff"]["backends"]
    rejected = set(raw["assemble"].get("rejected") or [])
    accepted = set(raw["assemble"].get("accepted") or [])
    for room, pick in picks["rooms"].items():
        mine = f"{room}/{pick['backend']}/{pick['level']}" if pick["source"] == "redraw" else None
        rejected |= {f"{room}/{b}/{lv}" for b in backends for lv in levels} - {mine}
        if mine:
            rejected.discard(mine)
            accepted.add(mine)
    text = set_array(text, "assemble", "rejected", sorted(rejected))
    text = set_array(text, "assemble", "accepted", sorted(accepted))
    text = set_array(text, "sprites.npcs", "only", npcs_only)
    tomllib.loads(text)
    return "# Written by tools/release_picks.py apply from profiles/release/. Do not edit or commit.\n" + text


def npcs_only(cfg: Config, shipped_props: list[str]) -> list[str]:
    """The shipped animations that the npcs stage (not props) draws: longer than 8 frames."""
    out = []
    for key in shipped_props:
        scene, room = int(key[6:9]), int(key.split("room_")[1])
        entry = props._room_entries(cfg, scene).get(room) or {}
        if int(entry.get("frame_count") or 0) > 8:
            out.append(key)
    return out


# --- briefs -----------------------------------------------------------------

def export_briefs(cfg: Config, rooms: list[str]) -> dict:
    out = {"style": brief.STYLE, "rooms": {}}
    for room in rooms:
        d = brief.out_dir(cfg, int(room))
        text = (d / "visual_brief.txt").read_text(encoding="utf-8").strip()
        entry = {"objects": {o["id"]: [o["query"], o["writing"], o["clue"]]
                             for o in read(d / "objects.json")["objects"]}}
        if text.startswith(brief.STYLE):
            entry["brief"] = text[len(brief.STYLE):].strip()
        else:
            entry["text"] = text   # drawn with an older style line: keep it whole
        out["rooms"][room] = entry
    return out


def brief_text(briefs: dict, room: str) -> str:
    entry = briefs["rooms"][room]
    return entry.get("text") or f"{briefs['style']}\n\n{entry['brief']}"


def apply_briefs(cfg: Config, briefs: dict, dry_run: bool = False) -> list[str]:
    problems = []
    for room, entry in briefs["rooms"].items():
        d = brief.out_dir(cfg, int(room))
        if not (d / "objects.json").is_file():
            problems.append(f"room {room}: no work/brief output; run `uv run remaster brief --all` first")
            continue
        doc = read(d / "objects.json")
        if {o["id"] for o in doc["objects"]} != set(entry["objects"]):
            problems.append(f"room {room}: object list differs from the pinned brief")
        for obj in doc["objects"]:
            if obj["id"] in entry["objects"]:
                obj["query"], obj["writing"], obj["clue"] = entry["objects"][obj["id"]]
        if not dry_run:
            (d / "visual_brief.txt").write_text(brief_text(briefs, room) + "\n", encoding="utf-8")
            (d / "objects.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return problems


# --- export, check, apply ---------------------------------------------------

def export(cfg: Config, pack: Path, assemble_dir: Path, props_dir: Path) -> tuple[dict, dict]:
    state = pack_state(pack)
    manifest = read(pack / "manifest.json")
    for room, held in state["rooms"].items():
        d = assemble_dir / f"scene_{int(room):03d}"
        if sha(d / "background@2x.png") != held["background_sha256"]:
            raise SystemExit(f"room {room}: {d} is not what the pack holds; pass --assemble-dir")
        pick = read(d / "pick.json")
        held.update(source=pick["source"], backend=pick["backend"], level=pick["level"])
        if pick["source"] != "redraw":
            continue
        var = redraw_bg.variant(cfg, pick["level"])
        redraw = redraw_bg.job_dir(cfg, int(room), pick["backend"], pick["level"])
        held.update(seed=var["seed"], accepted_by_eye=bool(pick.get("accepted_by_eye")),
                    picture_space=bool(pick.get("picture_space")), redraw_sha256=sha(redraw / "redraw.png"))
    shipped = []
    for d in sorted(props_dir.glob("scene_*/room_*")):
        key = f"{d.parent.name}/{d.name}"
        if any((pack / "sprites" / key / f.name).is_file() for f in d.glob("frame_*@2x.png")):
            shipped.append(key)
    picks = {"pack": pack.name, "map_sha256": sha(pack / "sprites" / "map_vgs" / "frame_000@2x.png"),
             "heroes": sorted(manifest["phase3"]["heroes"]), "hero_canims": manifest["phase3"]["hero_canims"],
             "props": shipped, "rooms": state["rooms"], "resources": state["resources"]}
    return picks, export_briefs(cfg, sorted(state["rooms"], key=int))


def check_config(cfg: Config, picks: dict) -> list[str]:
    """The pins must agree with remaster.toml's by-eye lists."""
    section = cfg.section("assemble")
    rejected, accepted = set(section.get("rejected") or []), set(section.get("accepted") or [])
    out = []
    for room, p in picks["rooms"].items():
        if p["source"] != "redraw":
            continue
        key = f"{room}/{p['backend']}/{p['level']}"
        if key in rejected:
            out.append(f"room {room}: the pinned {p['level']} is in [assemble] rejected")
        if p.get("accepted_by_eye") and key not in accepted:
            out.append(f"room {room}: pinned as accepted by eye, not in [assemble] accepted")
        if p["level"] not in redraw_bg.levels(cfg):
            out.append(f"room {room}: pinned level {p['level']} is not in [bakeoff] levels")
        elif redraw_bg.variant(cfg, p["level"])["seed"] != p["seed"]:
            out.append(f"room {room}: [bakeoff.variants.{p['level']}] seed changed")
    return out


def check_work(cfg: Config, picks: dict, briefs: dict) -> list[str]:
    """work/ against the pins: the redraws, the prompts they were drawn with, and what assemble would pick."""
    pinned = Config(path=cfg.path, raw=tomllib.loads(
        pinned_config(cfg.path.read_text(encoding="utf-8"), picks, npcs_only(cfg, picks["props"]))))
    out = []
    for room, p in sorted(picks["rooms"].items(), key=lambda kv: int(kv[0])):
        got = assemble.pick_room(pinned, int(room))
        if (got["source"], got["level"]) != (p["source"], p["level"]):
            out.append(f"room {room}: assemble would pick {got['level'] or 'baseline'}, "
                       f"pinned {p['level'] or 'baseline'}")
        if p["source"] != "redraw":
            continue
        d = redraw_bg.job_dir(cfg, int(room), p["backend"], p["level"])
        if sha(d / "redraw.png") != p["redraw_sha256"]:
            out.append(f"room {room}: the {p['level']} redraw differs from the pinned one")
        var = redraw_bg.variant(cfg, p["level"])
        if var["restore"] or var["repair"] or not (d / "record.json").is_file():
            continue
        # the prompt on record must come out of the pinned brief
        paragraph = brief_text(briefs, room)[len(briefs["style"]):].strip()
        if paragraph[:200] not in read(d / "record.json").get("prompt", ""):
            out.append(f"room {room}: the {p['level']} redraw was not drawn from the pinned brief")
    return out


def stray_dirs(cfg: Config, picks: dict) -> list[tuple[Path, Path]]:
    """(directory, where to move it) for hero pose and prop outputs that the release does not ship."""
    moves = []
    pose = {r.lower().replace(".", "_") for rs in hero_poses.settings(cfg)["resources"].values() for r in rs}
    walks = hero_walks.out_root(cfg)
    for res in sorted(pose - set(picks["heroes"])):
        if (walks / res).is_dir():
            moves.append((walks / res, walks / "rejected-by-eye" / "not-in-release" / res))
    for d in sorted(props.out_root(cfg).glob("scene_*/room_*")):
        if f"{d.parent.name}/{d.name}" not in picks["props"]:
            moves.append((d, props.out_root(cfg) / "not-in-release" / d.parent.name / d.name))
    return moves


def report(title: str, lines: list[str]) -> int:
    print(f"{title}: {len(lines)} mismatch(es)")
    for line in lines:
        print("  " + line)
    return len(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["export", "check", "apply"])
    ap.add_argument("--pack", type=Path, help="default: [pack] reference of profiles/release/release.toml")
    ap.add_argument("--work", action="store_true", help="check: also compare work/ with the pins")
    ap.add_argument("--assemble-dir", type=Path, help="export: assemble output the pack was built from")
    ap.add_argument("--props-dir", type=Path, help="export: props output the pack was built from")
    ap.add_argument("--dry-run", action="store_true", help="apply: only say what would change")
    args = ap.parse_args(argv)
    cfg = load_config()
    release = tomllib.loads((RELEASE_DIR / "release.toml").read_text(encoding="utf-8"))
    pack = args.pack or ROOT / release["pack"]["reference"]
    picks_path, briefs_path = RELEASE_DIR / "picks.json", RELEASE_DIR / "briefs.json"
    if args.command == "export":
        picks, briefs = export(cfg, pack, args.assemble_dir or assemble.out_root(cfg) / "backgrounds",
                               args.props_dir or props.out_root(cfg))
        for path, doc in ((picks_path, picks), (briefs_path, briefs)):
            path.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{len(picks['rooms'])} rooms, {len(picks['props'])} props, heroes {picks['heroes']}")
        return 0
    picks, briefs = read(picks_path), read(briefs_path)
    if args.command == "check":
        bad = report(f"{pack.name} against the pins", compare_state(picks, pack_state(pack)))
        bad += report("remaster.toml against the pins", check_config(cfg, picks))
        if args.work:
            bad += report("work/ against the pins", check_work(cfg, picks, briefs))
        return 1 if bad else 0
    problems = apply_briefs(cfg, briefs, args.dry_run)
    text = pinned_config(cfg.path.read_text(encoding="utf-8"), picks, npcs_only(cfg, picks["props"]))
    moves = stray_dirs(cfg, picks)
    for src, dst in moves:
        print(f"move {src.relative_to(cfg.work)} -> {dst.relative_to(cfg.work)}")
        if not args.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                problems.append(f"{dst} exists; {src} left in place")
            else:
                src.rename(dst)
    if not args.dry_run:
        PINNED.write_text(text, encoding="utf-8")
        print(f"wrote {PINNED.name}")
    return 1 if report("apply problems", problems) else 0


if __name__ == "__main__":
    sys.exit(main())
