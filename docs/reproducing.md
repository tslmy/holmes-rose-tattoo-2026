# Rebuilding the playable remaster

From a legal copy of the game, this repository and two machines to a playable build.
Checked 2026-11-26. The release's names and choices are tracked in
[`profiles/release/`](../profiles/release/release.toml), which a release refreshes:

| File | Pins |
|---|---|
| `release.toml` | current pack, engine commit and configure flags, texture freeze list, map frame, smoke save |
| `picks.json` | per room: redraw level and seed (or baseline), by-eye acceptance, hashes of the redraw and of the pack's files; shipped props, hero resources and map |
| `briefs.json` | the vision LLM's scene paragraph and per-object query/writing/clue flags |
| `engines.json` | which engine commit and flags made which frozen binary |

Current pack: `generated/playable-overrides-2x-sprites-r1`. Current engine:
`work/engine/p4-tests/frozen/scummvm-phase5-fin` (fork commit `fe2615c73`: `dfc5a9a8f` plus the darts
fix for F59 and the credits fixes for F70, F73 and F74, branch `claude/darts-hires`).

What has been checked (2026-11-26):

- `release_picks.py check --work`: pins, it16, `remaster.toml` and `work/` agree on all 80 rooms.
- `build_release_pack.py` at commit `a4eca5f`, from a snapshot of the inputs it16 was built from:
  40,926 files, none different from it16, and 80/80 rooms rendered. The sprite stage has
  changed since (LMY-60, LMY-120), so today's code gives a pack that differs from it16 on
  purpose; refresh the pins with the next release pack.
- `build_engine.py`: rebuilding `dfc5a9a8f` gave a binary with the same sha256 as
  `scummvm-phase5-smooth`.
- Not checked: a rebuild from game data with fresh redraws.

Two limits today:

- The engine commits are not on the public fork, so the engine builds only from this
  machine's local `scummvm-src` clone (LMY-36).
- The pins fix which level and seed each room takes and what it was prompted with, not the
  image server's output. A rebuild gets the same pixels only where the server repeats itself;
  `tools/release_picks.py check --work` lists the rooms where it did not. Repair and restore
  redraws also depend on the vision model's QA findings, and QA must still run (`status ok`)
  on a pinned redraw and see it differ from the original.

Times come from this project's job records (M2 Max, image server and LLM on a second
laptop). The chain has not been run end to end in one go.

## 0. Prerequisites (once)

- macOS on Apple Silicon; about 30 GB for the outputs, on top of the runner's 15 GB
  free-disk floor.
- The game data (*The Case of the Rose Tattoo*) in `scummvm/` (ignored by git).
- [`uv`](https://github.com/astral-sh/uv), and for the engine
  `brew install sdl2 freetype libpng jpeg-turbo`.
- The second machine: the image server (FLUX.2 klein 4B and 9B) and LM Studio with the
  vision model. Set their addresses in [`remaster.toml`](../remaster.toml) and export
  `REMASTER_IMAGE_API_KEY`. See [`local-models.md`](local-models.md); setting up the server
  itself is not documented (LMY-118). Without the LLM server, a local Ollama model is used.
- For hero poses only, mflux on this Mac: `uv tool install --python 3.13 mflux==0.24.0`.

```bash
git submodule update --init
```
```bash
uv sync --extra esrgan --extra bakeoff --extra contour-audit
```
```bash
mkdir -p models/esrgan && curl -L -o models/esrgan/RealESRGAN_x4plus.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
```

## 1. Pipeline

Run from the repository root, in this order. `uv run remaster` runs are resumable:
repeat a command after an interruption or a failed job, and check `uv run remaster status`.
Do not trust `--dry-run` on stages; it still queues jobs (LMY-76).

| # | Command | Produces | About |
|---|---|---|---|
| 1 | `uv run remaster extract prepare brief baseline --all` | `work/extract`, `prepare`, `brief`, `baseline`: rooms, sprites, plates, prompts, ESRGAN backgrounds | 40 min |
| 2 | `uv run python tools/release_picks.py apply` | the pinned briefs in `work/brief`, and `remaster.pinned.toml` | seconds |
| 3 | the commands in [Sprite baselines](#sprite-baselines-and-map) | `enhanced/sprites-temporal`, cAnim upscales, the redrawn map | not timed |
| 4 | `uv run remaster redraw-bg geometry qa --all` | `work/redraw-bg`, `geometry`, `qa`: candidate redraws and verdicts | 15-20 h |
| 5 | the same command again | repair and restore redraws, which need step 4's verdicts | a few hours |
| 6 | `uv run remaster --config remaster.pinned.toml clean-plates assemble --all` | `work/clean-plates`, `work/assemble`: one 2x background and its overrides per room | 45 min |
| 7 | `uv run remaster sprite-test hero-walks` | cast sheets, `work/hero-walks`: walk cycles | 1 h |
| 8 | `uv run remaster hero-poses` | talk and turn poses (uses this Mac's GPU) | 4 h |
| 9 | `uv run remaster --config remaster.pinned.toml props npcs` | `work/props`: story-state props and room animations | 1 h |
| 10 | `uv run python tools/release_picks.py apply` | moves pose and prop outputs the release does not ship out of the pack's way | seconds |

Use `remaster.pinned.toml` only where the table does: in it every level but the pinned one is
rejected, which would change what the repair redraws start from.

Then build the pack and smoke-test every room. `<name>` must be new; the script writes
`generated/<name>-bg` (backgrounds) and `generated/<name>` (the playable pack).

```bash
uv run python tools/build_release_pack.py release
```

It needs the engine (section 2) for the smoke test (`--no-smoke` skips it) and a Rose Tattoo
save: `[smoke] save` in `release.toml` names one on the build machine; any save works. It is
copied, not changed.

Check the result against the pins:

```bash
uv run python tools/release_picks.py check --pack generated/release --work
```

## 2. Engine

Builds the commit and flags of `[engine]` in `release.toml` in a worktree of the `scummvm-src`
submodule (`work/engine/build/<name>`), freezes the binary to
`work/engine/p4-tests/frozen/<name>` and records it in `engines.json`:

```bash
uv run python tools/build_engine.py
```

The name defaults to the current engine's, and an existing binary is never overwritten: pass
`--name` (and `--commit` for another commit) to build a new one, and commit `engines.json`.

## 3. Play

```bash
mkdir -p work/saves && SCUMMVM_SHERLOCK_TATTOO_ASSET_OVERRIDES="$PWD/generated/release" SCUMMVM_SHERLOCK_TATTOO_HIRES_SCALE=2 SCUMMVM_SHERLOCK_TATTOO_HIRES_FORMAT=rgba32 SCUMMVM_SHERLOCK_TATTOO_SPRITE_FILTER=edge work/engine/p4-tests/frozen/scummvm-phase5-fin --path="$PWD/scummvm" --savepath="$PWD/work/saves" --extrapath="$PWD/work/engine/build/scummvm-phase5-smooth/dists/engine-data" --themepath="$PWD/work/engine/build/scummvm-phase5-smooth/gui/themes" rosetattoo
```

The same settings exist as game options and `scummvm.ini` keys
([`phase4-engine.md`](phase4-engine.md#game-options-lmy-29)).

On the machine that built the binaries by hand, `work/engine/build/` is missing: point
`--extrapath` and `--themepath` at the engine worktree there. Replace `generated/release` with
the current pack to play it.

## Appendix

### Sprite baselines and map

Not yet `remaster` stages (LMY-115). Run in `zsh`. Together these make the three inputs
the pack needs from outside the pipeline.

Shared sprites (cursors, walk sheets, items, map). Which resources get which palette
reproduces what the current pack was built from. `COAT3` takes room 1's palette and `OPIUM`
room 53's (LMY-119); the dart, hand, interface, journal, paper and loading sets get none and
come out black, but no engine code reads their overrides.

```zsh
ex() { uv run python tools/extract_rosetattoo_sprites.py --data-dir scummvm --output-dir extracted/sprites "$@"; }
ex --palette-resource MAP.PAL --resources MAP.VGS MAPICONS.VGS
ex --palette-scene 1 --resources {RMOUSE,OMOUSE,SVGAWALK,WATSON,NOHAT,COATWALK,MYCROFT,TOBY,TUX,WIGGINS,GREEN,COAT3}.VGS \
  {CTDOWNRI,CTRIGHT,CTUPRIGH,HTDOWNRG,HTRIGHT,HTUPRIGH,JTDOWNRG,JTRIGHT,JTUPRIGH,TDOWNRG,TRIGHT,TUPRIGHT}.VGS \
  {3TDOWNRG,3TRIGHT,3TUPRIGH,GTDOWNRG,GTRIGHT,GTSDOWNR,GTSRIGHT,GTSUPRIG,GTUPRIGH}.VGS \
  {ITDOWNRG,ITRIGHT,ITUPRIGH,QTDOWNRG,QTRIGHT,QTUPRIG,TWDOWNRG,TWRIGHT,TWUPRIGH}.VGS \
  ITEM{01..84}.VGS
ex --palette-scene 53 --resources OPIUM.VGS
ex --resources {DARTBD,DARTMAP,DARTS,DARTSLFT,HAND1,HAND2,INTRFACE,JOURNAL,PAPER,LOADING,LOADING0,LOADING1,LOADING2}.VGS
for n in 01 04 06 10 13 16 17 18 19 20 21 22 24 26 27 28 29 31 33 34 36 40 42 44 45 46 47 48 49 50 52 54 56 61 69 73; do ex --palette-scene $((10#$n)) --resources RES$n.VGS; done
for r in 16A 16B 20A 20B 36A 36B; do ex --palette-scene $((10#${r%?})) --resources RES$r.VGS; done
```

Upscale them with ESRGAN, then stabilise detail across frames:

```bash
uv run python tools/upscale_rosetattoo_sprites.py --scale 2
```
```bash
uv run python tools/temporal_upscale_rosetattoo_sprites.py --scale 2
```

Upscaled cutscene animations (about 33,000 frames, 2.8 GB; the directory name is what
`[assemble] canim_upscaled` expects):

```bash
uv run python tools/upscale_rosetattoo_sprites.py --input-dir work/extract/canimations --output-dir enhanced/canimations-remaster-20261031 --scale 2 --alpha-mode soft --skip-existing
```

The London map (12 tiles on the image server):

```bash
uv run python tools/redraw_rosetattoo_map.py --out-dir work/map/it8-s47 --seed 47
```

### Where the choices live

By-eye rejections and acceptances (`[assemble]`), repair and restore boxes
(`[bakeoff.restore.*]`), room prompt notes (`[bakeoff.room_notes]`) and sprite settings
(`[sprites.*]`) are in [`remaster.toml`](../remaster.toml). Review items:
`uv run remaster review`. Results and reasons: [`bakeoff-results.md`](bakeoff-results.md),
[`phase3-sprites.md`](phase3-sprites.md). After a release changes the pack, rewrite the pins
and commit them (set `[pack] reference` in `release.toml` first; `work/` must still hold what
the pack was built from):

```bash
uv run python tools/release_picks.py export
```

A TrueType font at `<pack>/fonts/hires_font.ttf` overrides the engine's default
(Liberation Serif). The repository ships none.

### Details elsewhere

- Commands flag by flag: [`tools/README.md`](../tools/README.md)
- ESRGAN: [`esrgan-setup.md`](esrgan-setup.md); image backends and LLMs: [`local-models.md`](local-models.md)
- Smoke test: [`scene-start-smoke-test.md`](scene-start-smoke-test.md); engine: [`phase4-engine.md`](phase4-engine.md)
- Earlier pipelines (SDXL, FLUX.1, Z-Image): [`pilot-lessons.md`](pilot-lessons.md),
  [`z-image-setup.md`](z-image-setup.md); the FLUX.1 setup page was removed (see [`code-archive.md`](code-archive.md))
- The August version of this page, including the animation-interpolation investigation:
  `git show 9bd0c6b:docs/reproducing.md`
