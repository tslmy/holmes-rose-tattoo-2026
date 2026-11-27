#!/usr/bin/env python3
"""Build one ScummVM engine (LMY-117) from the release profile.

Pins the engine commit from profiles/release/release.toml ([engine]: commit, branch, name,
configure), checks it out in a detached git worktree under work/engine/build, runs
`./configure` (profile flags) and `make -j<jobs>`, verifies the build enabled FreeType 2
(a `#define USE_FREETYPE2` line in config.h; without it the engine falls back to bitmap
glyphs), freezes the binary into work/engine/p4-tests/frozen/<name>, and appends a build
record (commit, branch, configure flags, sha256, date) to profiles/release/engines.json.

It refuses to clobber an existing frozen binary, build worktree, or record entry, and can
print the resolved name, commit and command chain without touching anything (--dry-run).

  uv run python tools/build_engine.py --name scummvm-mybuild
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scummvm-src"
FROZEN = ROOT / "work/engine/p4-tests/frozen"
BUILD = ROOT / "work/engine/build"
RECORD = ROOT / "profiles/release/engines.json"

FREETYPE_LINE = "#define USE_FREETYPE2"


def build_commands(worktree: Path, flags: list[str], jobs: int) -> list[list[str]]:
    """The two build steps for a checked-out worktree, in order (argv only, cwd is worktree)."""
    return [["./configure", *flags], ["make", f"-j{jobs}"]]


def add_record(path: Path, entry: dict) -> None:
    """Append `entry` to the record file's "binaries" list, preserving other top-level keys.

    Raises ValueError (writing nothing) when an entry with the same "name" already exists.
    """
    data: dict = {}
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a JSON object")
    binaries = data.setdefault("binaries", [])
    if any(isinstance(e, dict) and e.get("name") == entry.get("name") for e in binaries):
        raise ValueError(f"{path} already records an entry named {entry.get('name')!r}")
    binaries.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _run(argv: list[str], *, cwd: Path | None = None, check: bool = True,
         capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, check=check, text=True,
                          stdout=subprocess.PIPE if capture else None)


def _submodule_url() -> str:
    """The scummvm-src submodule's remote URL, from the repository's .gitmodules."""
    r = _run(["git", "config", "-f", str(ROOT / ".gitmodules"), "submodule.scummvm-src.url"], capture=True)
    url = r.stdout.strip()
    if not url:
        raise SystemExit("refusing: .gitmodules has no submodule.scummvm-src.url")
    return url


def _commit_exists(commit: str) -> bool:
    return _run(["git", "-C", str(SOURCE), "cat-file", "-e", commit + "^{commit}"],
                check=False).returncode == 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", type=Path, default=ROOT / "profiles/release/release.toml",
                    help="release profile TOML (default: %(default)s)")
    ap.add_argument("--name", default=None, help="engine name (default: profile engine.name)")
    ap.add_argument("--commit", default=None, help="engine commit to build (default: profile engine.commit)")
    ap.add_argument("--jobs", type=int, default=8, help="make -j<jobs> (default: %(default)s)")
    ap.add_argument("--record", type=Path, default=RECORD,
                    help="build record JSON (default: %(default)s)")
    ap.add_argument("--remove-worktree", action="store_true",
                    help="remove the build worktree after freezing the binary")
    ap.add_argument("--dry-run", action="store_true", help="print the resolved name, commit and commands; change nothing")
    args = ap.parse_args(argv)

    with open(args.release, "rb") as fh:
        release = tomllib.load(fh)
    engine = release["engine"]
    name = args.name or engine["name"]
    commit = args.commit or engine["commit"]
    flags = list(engine["configure"])
    steps = build_commands(BUILD / name, flags, args.jobs)

    if args.dry_run:
        print(f"name: {name}")
        print(f"commit: {commit}")
        print(f"worktree: {BUILD / name}")
        for argv in steps:
            print("  " + " ".join(argv))
        return 0

    frozen = FROZEN / name
    build_dir = BUILD / name
    for existing in (frozen, build_dir):
        if existing.exists():
            print(f"refusing: {existing} already exists", file=sys.stderr)
            return 2
    if args.record.exists():
        data = json.loads(args.record.read_text(encoding="utf-8"))
        if any(isinstance(e, dict) and e.get("name") == name for e in data.get("binaries", [])):
            print(f"refusing: {args.record} already records an entry named {name!r}", file=sys.stderr)
            return 2

    if not _commit_exists(commit):
        print(f"commit {commit} not in {SOURCE}; fetching {engine['branch']}...")
        _run(["git", "-C", str(SOURCE), "fetch", _submodule_url(), engine["branch"]])
    if not _commit_exists(commit):
        print(f"refusing: commit {commit} is not reachable in {SOURCE} "
              f"(fetched {engine['branch']} from {_submodule_url()}); "
              f"update the submodule or point the profile at an existing commit", file=sys.stderr)
        return 2
    full = _run(["git", "-C", str(SOURCE), "rev-parse", commit + "^{commit}"], capture=True).stdout.strip()
    print(f"commit: {full}")

    build_dir.parent.mkdir(parents=True, exist_ok=True)
    _run(["git", "-C", str(SOURCE), "worktree", "add", "--detach", str(build_dir), full])

    for argv in steps:
        print("== " + " ".join(argv), flush=True)
        _run(argv, cwd=build_dir)

    config_h = build_dir / "config.h"
    if not config_h.is_file() or FREETYPE_LINE not in config_h.read_text(encoding="utf-8"):
        print(f"refusing: {config_h} lacks the line {FREETYPE_LINE!r}; without FreeType the engine "
              f"falls back to bitmap glyphs", file=sys.stderr)
        return 2

    src = build_dir / "scummvm"
    if not src.is_file():
        print(f"refusing: build produced no binary at {src}", file=sys.stderr)
        return 2
    FROZEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, frozen)
    print(f"frozen: {frozen}")

    sha256 = hashlib.sha256()
    with open(frozen, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            sha256.update(chunk)
    add_record(args.record, {
        "name": name,
        "commit": full,
        "branch": engine["branch"],
        "configure": flags,
        "sha256": sha256.hexdigest(),
        "built": datetime.date.today().isoformat(),
        "evidence": "built by tools/build_engine.py",
    })
    print(f"record: {args.record}")

    if args.remove_worktree:
        _run(["git", "-C", str(SOURCE), "worktree", "remove", "--force", str(build_dir)])
        print(f"worktree removed: {build_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
