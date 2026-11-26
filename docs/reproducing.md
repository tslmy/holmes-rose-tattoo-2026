# Rebuilding the playable remaster

From a legal copy of the game, this repository and two machines to a playable build.
Checked 2026-11-26. **Release refreshes these two names:**

- current pack: `generated/playable-overrides-2x-sprites-it16`
- current engine: `work/engine/p4-tests/frozen/scummvm-phase4-menubg` (fork commit `844b26089`)

Two limits today:

- The engine commits are not on the public fork, so the engine builds only from this
  machine's local `scummvm-src` clone (LMY-36).
- A rebuild gives a pack of the same kind, not the same pixels as the current pack: LLM
  briefs, by-eye picks and some hand steps are not pinned (LMY-114).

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
| 2 | the commands in [Sprite baselines](#sprite-baselines-and-map) | `enhanced/sprites-temporal`, cAnim upscales, the redrawn map | not timed |
| 3 | `uv run remaster redraw-bg geometry qa --all` | `work/redraw-bg`, `geometry`, `qa`: candidate redraws and verdicts | 15-20 h |
| 4 | the same command again | repair and restore redraws, which need step 3's verdicts | a few hours |
| 5 | `uv run remaster clean-plates assemble --all` | `work/clean-plates`, `work/assemble`: one 2x background and its overrides per room | 45 min |
| 6 | `uv run remaster sprite-test hero-walks` | cast sheets, `work/hero-walks`: walk cycles | 1 h |
| 7 | `uv run remaster hero-poses` | talk and turn poses (uses this Mac's GPU) | 4 h |
| 8 | `uv run remaster props npcs` | `work/props`: story-state props and room animations | 1 h |

Then build the pack (no single command yet, LMY-116). Both output directories must be new.
The second command clones its base (APFS), so only the files it changes take new disk.

```bash
uv run python tools/build_remaster_pack.py --output-dir generated/release-bg --map work/map/it8-s47/frame_000@2x.png
```
```bash
uv run python -m remaster.sprite_pack generated/release-bg generated/release --freeze 18:18WTR01 18:18WTR02 18:18FOAM01 18:18FOAM02 18:18FOAM03 53:53HOOKA
```

`generated/release` is the playable pack.

## 2. Engine

Builds the engine commit named above in its own worktree (LMY-117). Configure takes
seconds; the compile was not timed.

```bash
git -C scummvm-src worktree add --detach ../work/engine/release 844b26089
```
```bash
cd work/engine/release && ./configure --disable-all-engines --enable-engine=sherlock --enable-freetype2 --disable-debug --enable-release && make -j8
```

Check that `configure` reports FreeType2: without it, text falls back to bitmap glyphs.

## 3. Check and play

Smoke test, every room (give it any Rose Tattoo save; it is copied, not changed):

```bash
uv run python tools/smoke_rosetattoo_scenes.py --scummvm work/engine/release/scummvm --data-dir scummvm --save /path/to/rosetattoo.000 --pack generated/release --output-dir work/smoke/release --all
```

Play:

```bash
mkdir -p work/saves && SCUMMVM_SHERLOCK_TATTOO_ASSET_OVERRIDES="$PWD/generated/release" SCUMMVM_SHERLOCK_TATTOO_HIRES_SCALE=2 SCUMMVM_SHERLOCK_TATTOO_HIRES_FORMAT=rgba32 SCUMMVM_SHERLOCK_TATTOO_SPRITE_FILTER=edge work/engine/release/scummvm --path="$PWD/scummvm" --savepath="$PWD/work/saves" --extrapath="$PWD/work/engine/release/dists/engine-data" --themepath="$PWD/work/engine/release/gui/themes" rosetattoo
```

The same settings exist as game options and `scummvm.ini` keys
([`phase4-engine.md`](phase4-engine.md#game-options-lmy-29)).

On the machine that already has the build, replace `work/engine/release/scummvm` and
`generated/release` with the current engine and pack named at the top.

## Appendix

### Sprite baselines and map

Not yet `remaster` stages (LMY-115). Run in `zsh`. Together these make the three inputs
the pack needs from outside the pipeline.

Shared sprites (cursors, walk sheets, items, map). Which resources get which palette
reproduces what the current pack was built from; some sets get none and come out black
(LMY-119).

```zsh
ex() { uv run python tools/extract_rosetattoo_sprites.py --data-dir scummvm --output-dir extracted/sprites "$@"; }
ex --palette-resource MAP.PAL --resources MAP.VGS MAPICONS.VGS
ex --palette-scene 1 --resources {RMOUSE,OMOUSE,SVGAWALK,WATSON,NOHAT,COATWALK,MYCROFT,TOBY,TUX,WIGGINS,GREEN}.VGS \
  {CTDOWNRI,CTRIGHT,CTUPRIGH,HTDOWNRG,HTRIGHT,HTUPRIGH,JTDOWNRG,JTRIGHT,JTUPRIGH,TDOWNRG,TRIGHT,TUPRIGHT}.VGS \
  {3TDOWNRG,3TRIGHT,3TUPRIGH,GTDOWNRG,GTRIGHT,GTSDOWNR,GTSRIGHT,GTSUPRIG,GTUPRIGH}.VGS \
  {ITDOWNRG,ITRIGHT,ITUPRIGH,QTDOWNRG,QTRIGHT,QTUPRIG,TWDOWNRG,TWRIGHT,TWUPRIGH}.VGS \
  ITEM{01..84}.VGS
ex --resources {COAT3,OPIUM,DARTBD,DARTMAP,DARTS,DARTSLFT,HAND1,HAND2,INTRFACE,JOURNAL,PAPER,LOADING,LOADING0,LOADING1,LOADING2}.VGS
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

### Choices that live in `remaster.toml`

By-eye rejections and acceptances (`[assemble]`), repair and restore boxes
(`[bakeoff.restore.*]`), room prompt notes (`[bakeoff.room_notes]`) and sprite settings
(`[sprites.*]`). Review items: `uv run remaster review`. Results and reasons:
[`bakeoff-results.md`](bakeoff-results.md), [`phase3-sprites.md`](phase3-sprites.md).

A TrueType font at `<pack>/fonts/hires_font.ttf` overrides the engine's default
(Liberation Serif). The repository ships none.

### Details elsewhere

- Commands flag by flag: [`tools/README.md`](../tools/README.md)
- ESRGAN: [`esrgan-setup.md`](esrgan-setup.md); image backends and LLMs: [`local-models.md`](local-models.md)
- Smoke test: [`scene-start-smoke-test.md`](scene-start-smoke-test.md); engine: [`phase4-engine.md`](phase4-engine.md)
- Earlier pipelines (SDXL, FLUX.1, Z-Image): [`pilot-lessons.md`](pilot-lessons.md),
  [`flux-setup.md`](flux-setup.md), [`z-image-setup.md`](z-image-setup.md)
- The August version of this page, including the animation-interpolation investigation:
  `git show 9bd0c6b:docs/reproducing.md`
