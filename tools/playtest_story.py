#!/usr/bin/env python3
"""Run a scripted headless Rose Tattoo story play-test, optionally from a new game.

Like tools/playtest_rosetattoo.py but --save is optional: without it the game
starts at the prologue (natural entry, no scene jump), and a save made by an
earlier run can be passed with --save to continue from it.
Usage: playtest_story.py SCRIPT OUTDIR [--save FILE] [--pack DIR] [--timeout S]
"""
import argparse, os, subprocess, sys, time, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "work/engine/p4-tests/frozen/scummvm-phase4-haze2"
DATA = ROOT / "scummvm"
PACK = ROOT / "work/playtest/story-setup/pack"

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out")
ap.add_argument("--save"); ap.add_argument("--slot", default="0")
ap.add_argument("--pack", default=str(PACK)); ap.add_argument("--no-pack", action="store_true")
ap.add_argument("--autosave", default="0", help="ScummVM autosave_period seconds (0=off)")
ap.add_argument("--origsave", action="store_true", help="use the engine's own save/load dialogs (scriptable)")
ap.add_argument("--text", action="store_true", help="speech_mute + subtitles so dialogue text is shown")
ap.add_argument("--timeout", type=float, default=300)
ap.add_argument("--engine", help="engine binary (default: the frozen phase-4 build)")
ap.add_argument("--env", action="append", default=[])
a = ap.parse_args()
out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
run = out / "run"; dumps = out / "dumps"
saves = run / "saves"
for d in (saves, dumps): d.mkdir(parents=True, exist_ok=True)
if a.save: shutil.copyfile(a.save, saves / f"rosetattoo.{int(a.slot):03d}")
(run / "scummvm.ini").write_text(
    f"[scummvm]\nautosave_period={a.autosave}\nupdates_check=0\n[rosetattoo]\nengineid=sherlock\ngameid=rosetattoo\n"
    f"path={DATA}\nplatform=pc\nlanguage=en\nextra=CD\nfade_style=false\noriginalsaveload={'true' if a.origsave else 'false'}\n"
    + ("subtitles=true\nspeech_mute=true\n" if a.text else ""))
env = {k: v for k, v in os.environ.items() if not k.startswith(("SCUMMVM_", "SDL_", "XDG_"))}
env.update({"HOME": str(run), "XDG_CONFIG_HOME": str(run/"config"), "XDG_DATA_HOME": str(run/"data"),
  "XDG_CACHE_HOME": str(run/"cache"), "TMPDIR": str(run),
  "SCUMMVM_SHERLOCK_TATTOO_INPUT_SCRIPT": str(Path(a.script).resolve()),
  "SCUMMVM_SHERLOCK_TATTOO_DUMP_DIR": str(dumps),
  "SCUMMVM_SHERLOCK_TATTOO_HIRES_SCALE": "2", "SCUMMVM_SHERLOCK_TATTOO_HIRES_FORMAT": "rgba32",
  "SCUMMVM_SHERLOCK_TATTOO_PALETTE_SAFE_SPRITES": "1", "SCUMMVM_SHERLOCK_TATTOO_SPRITE_FILTER": "edge",
  "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy", "SDL_RENDER_DRIVER": "software",
  "SDL_MAC_BACKGROUND_APP": "1"})
if not a.no_pack: env["SCUMMVM_SHERLOCK_TATTOO_ASSET_OVERRIDES"] = a.pack
for e in a.env:
    k, _, v = e.partition("="); env[k] = v
cmd = [str(Path(a.engine).resolve() if a.engine else ENGINE), f"--config={run/'scummvm.ini'}", f"--path={DATA}", f"--savepath={saves}",
  f"--screenshotpath={run}", f"--logfile={run/'scummvm.log'}", "--gfx-mode=surfacesdl", "--no-fullscreen",
  "--gui-theme=builtin", "--music-driver=null", "--random-seed=1"]
if a.save: cmd.append(f"--save-slot={a.slot}")
cmd.append("rosetattoo")
t = time.monotonic()
for attempt in range(4):
    try:
        p = subprocess.run(cmd, cwd=run, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=a.timeout)
        txt = p.stdout.decode("utf-8", "replace"); rc = p.returncode
    except subprocess.TimeoutExpired as ex:
        txt = (ex.stdout or b"").decode("utf-8", "replace"); rc = None
    if "SDL_BlitSurface failed" in txt and rc: continue
    break
(out / "stdout.log").write_text(txt)
ev = [l for l in txt.splitlines() if l.startswith("SHERLOCK_PLAYTEST_")]
print(f"rc={rc} {time.monotonic()-t:.0f}s events={len(ev)} dumps={len(list(dumps.glob('*.png')))}")
def brief(state):
    c = state.get("canim")
    return (f"scene {state['scene']} holmes {state['holmes']} mode {state['menu_mode']} idle {state['idle']} "
            f"frame {state['frame']} scroll {state['scroll']}" + (f" canim {c['name']}" if c else ""))
for l in ev:
    kind, _, payload = l[len("SHERLOCK_PLAYTEST_"):].partition(" ")
    try: d = json.loads(payload, strict=False)
    except Exception: print(l[:300]); continue
    if kind == "LOG": print("LOG", d["text"], brief(d["state"]))
    elif kind == "ERROR": print("ERROR", d["message"], brief(d["state"]))
    elif kind == "OBJECTS":
        print("OBJECTS scene", d["scene"], "; ".join(f"{o['name']}[{o['type']}]{o['screen_rect']}" for o in d["objects"]))
