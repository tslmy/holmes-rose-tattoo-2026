#!/usr/bin/env python3
"""Build the release's playable Rose Tattoo override pack, then smoke-test it (LMY-116).

Chains the three stages that turn the release profile into a checked, playable pack:
  1. optional `remaster clean-plates assemble --all` rebuild (only when --assemble), from the pinned config;
  2. tools/build_remaster_pack.py -> the `<name>-bg` stage pack (backgrounds, sprites, map, freeze);
  3. `python -m remaster.sprite_pack` -> the final `<name>` pack;
  4. optional tools/smoke_rosetattoo_scenes.py smoke run against the built pack.

It refuses to clobber an existing output, and can compare a built pack against a reference pack
(--compare), ignoring the manifest's bookkeeping keys so a re-run on the same inputs reads as identical.

  uv run python tools/build_release_pack.py release --compare generated/playable-overrides-2x-sprites-it16
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# manifest.json keys that record "where this came from / which iteration" rather than what the pack
# contains; a re-run on the same inputs must read as identical, so comparison drops them at any depth.
MANIFEST_IGNORE_KEYS = {
    "background_source",
    "temporal_sprite_source",
    "animation_redraw_source",
    "base_pack",
    "name_iteration",
    "map_redraw",
}


def load_release(path: Path = ROOT / "profiles/release/release.toml") -> dict:
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def pack_paths(name: str, out_root: Path) -> tuple[Path, Path]:
    """(background-stage pack, final pack) output directories for a release `name`."""
    return out_root / (name + "-bg"), out_root / name


def _resolve(path) -> str:
    """Path argument for a child process: keep absolute paths, resolve relative ones against ROOT."""
    p = Path(path)
    return str(p if p.is_absolute() else ROOT / p)


def commands(release: dict, name: str, *, out_root: Path, background_dir, assemble: bool,
             smoke: bool, scummvm, smoke_dir: Path) -> list[tuple[str, list[str], Path]]:
    """The (label, argv, cwd) chain that builds and smoke-tests the release pack, in order."""
    bg_dir, pack_dir = pack_paths(name, out_root)
    steps: list[tuple[str, list[str], Path]] = []

    if assemble:
        steps.append((
            "assemble",
            ["uv", "run", "remaster", "--config", str(ROOT / "remaster.pinned.toml"),
             "clean-plates", "assemble", "--all"],
            ROOT,
        ))

    pack_cfg = release["pack"]
    bg_source = background_dir if background_dir is not None else pack_cfg["background_dir"]
    steps.append((
        "backgrounds",
        [sys.executable, str(ROOT / "tools/build_remaster_pack.py"),
         "--background-dir", _resolve(bg_source),
         "--sprite-dir", _resolve(pack_cfg["sprite_dir"]),
         "--output-dir", str(bg_dir),
         "--map", _resolve(pack_cfg["map"])],
        ROOT,
    ))

    sprite_argv = [sys.executable, "-m", "remaster.sprite_pack", str(bg_dir), str(pack_dir)]
    freeze = pack_cfg.get("freeze") or []
    if freeze:
        sprite_argv += ["--freeze", *[str(f) for f in freeze]]
    steps.append(("sprites", sprite_argv, ROOT / "tools"))

    if smoke:
        smoke_cfg = release["smoke"]
        engine = scummvm if scummvm is not None \
            else ROOT / "work/engine/p4-tests/frozen" / release["engine"]["name"]
        steps.append((
            "smoke",
            [sys.executable, str(ROOT / "tools/smoke_rosetattoo_scenes.py"),
             "--scummvm", str(engine),
             "--data-dir", _resolve(smoke_cfg["data_dir"]),
             "--save", _resolve(smoke_cfg["save"]),
             "--pack", str(pack_dir),
             "--output-dir", str(smoke_dir),
             "--all",
             "--sdl-retries", str(smoke_cfg["sdl_retries"])],
            ROOT,
        ))

    return steps


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _drop_ignore_keys(value):
    """Return `value` with MANIFEST_IGNORE_KEYS removed, at every nesting depth."""
    if isinstance(value, dict):
        return {k: _drop_ignore_keys(v) for k, v in value.items() if k not in MANIFEST_IGNORE_KEYS}
    if isinstance(value, list):
        return [_drop_ignore_keys(v) for v in value]
    return value


def compare_packs(a: Path, b: Path) -> dict:
    """Compare two packs by file content.

    Returns {"only_a", "only_b", "differ"} (sorted posix relative paths) and "same" (int count).
    manifest.json files are compared after dropping MANIFEST_IGNORE_KEYS at any depth, so re-run
    bookkeeping does not show as a difference.
    """
    only_a = set()
    only_b = set()
    differ = set()
    same = 0

    rel_a = {p.relative_to(a).as_posix() for p in a.rglob("*") if p.is_file()}
    rel_b = {p.relative_to(b).as_posix() for p in b.rglob("*") if p.is_file()}

    for rel in rel_a & rel_b:
        if rel.endswith("manifest.json"):
            ma = _drop_ignore_keys(json.loads((a / rel).read_text(encoding="utf-8")))
            mb = _drop_ignore_keys(json.loads((b / rel).read_text(encoding="utf-8")))
            if ma == mb:
                same += 1
            else:
                differ.add(rel)
        elif _sha256(a / rel) == _sha256(b / rel):
            same += 1
        else:
            differ.add(rel)
    only_a = rel_a - rel_b
    only_b = rel_b - rel_a

    return {
        "only_a": sorted(only_a),
        "only_b": sorted(only_b),
        "differ": sorted(differ),
        "same": same,
    }


def _print_comparison(result: dict) -> int:
    for key in ("only_a", "only_b", "differ"):
        paths = result[key]
        print(f"{key}: {len(paths)}")
        for p in paths[:40]:
            print(f"  {p}")
        if len(paths) > 40:
            print(f"  ... and {len(paths) - 40} more")
    print(f"same: {result['same']}")
    return 1 if result["only_a"] or result["only_b"] or result["differ"] else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?",
                    help="release name; its packs go to <out-root>/<name> and <out-root>/<name>-bg")
    ap.add_argument("--release", type=Path, default=ROOT / "profiles/release/release.toml",
                    help="release profile TOML (default: %(default)s)")
    ap.add_argument("--out-root", type=Path, default=ROOT / "generated",
                    help="directory the packs are written into (default: %(default)s)")
    ap.add_argument("--background-dir", default=None,
                    help="override the profile's pack.background_dir")
    ap.add_argument("--assemble", action="store_true",
                    help="run `remaster clean-plates assemble --all` (needs remaster.pinned.toml)")
    ap.add_argument("--no-smoke", action="store_true", help="skip the smoke test")
    ap.add_argument("--scummvm", default=None,
                    help="ScummVM binary for the smoke test (default: profile engine name under work/engine/p4-tests/frozen)")
    ap.add_argument("--smoke-dir", type=Path, default=None,
                    help="smoke output directory (default: work/smoke/<name>)")
    ap.add_argument("--dry-run", action="store_true", help="print the command chain, run nothing")
    ap.add_argument("--compare", metavar="REFERENCE", type=Path, default=None,
                    help="after building (or with --compare-only), compare <name> against REFERENCE")
    ap.add_argument("--compare-only", action="store_true",
                    help="skip building; require an existing <name> pack and compare it")
    args = ap.parse_args(argv)

    if not args.name:
        ap.error("a release name is required (or run with --help)")
    release = load_release(args.release)
    smoke_dir = args.smoke_dir or ROOT / "work/smoke" / args.name
    bg_dir, pack_dir = pack_paths(args.name, args.out_root)

    if args.compare_only:
        if not pack_dir.is_dir():
            print(f"refusing: {pack_dir} does not exist; build it first or drop --compare-only", file=sys.stderr)
            return 2
    else:
        if not args.dry_run:
            existing = [d for d in (bg_dir, pack_dir) if d.exists()]
            if existing:
                for d in existing:
                    print(f"refusing: {d} already exists; pass --dry-run to print the chain only", file=sys.stderr)
                return 2
        if args.assemble and not (ROOT / "remaster.pinned.toml").is_file():
            print("refusing: --assemble needs remaster.pinned.toml; run `tools/release_picks.py apply` first",
                  file=sys.stderr)
            return 2

        steps = commands(release, args.name, out_root=args.out_root,
                         background_dir=args.background_dir, assemble=args.assemble,
                         smoke=not args.no_smoke, scummvm=args.scummvm, smoke_dir=smoke_dir)
        if args.dry_run:
            for label, argv, cwd in steps:
                print(f"== {label}  (cwd={cwd})")
                print("  " + " ".join(argv))
        else:
            for label, argv, cwd in steps:
                print(f"== {label}", flush=True)
                subprocess.run(argv, cwd=cwd, check=True)

    if args.compare is not None:
        if not pack_dir.is_dir():
            print(f"refusing: {pack_dir} does not exist; build it first", file=sys.stderr)
            return 2
        if not args.compare.is_dir():
            print(f"refusing: --compare reference {args.compare} is not a directory", file=sys.stderr)
            return 2
        return _print_comparison(compare_packs(pack_dir, args.compare))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
