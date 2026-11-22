# High-resolution mod for [_The Lost Files of Sherlock Holmes: The Case of the Rose Tattoo_][crt]

[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)

To celebrate the 30th anniversary of this brilliant DOS game, I decided to
enhance the visuals of it, by replacing the original art assets with AI-
enhanced images. (Love it or hate it, AI does make such a comprehensive
overhaul a one-person job.)

[crt]: https://en.wikipedia.org/wiki/The_Lost_Files_of_Sherlock_Holmes:_The_Case_of_the_Rose_Tattoo

## What

I can't ship the asset pack itself, as it may be considered [derivative work]
[drv] under copyright law. Instead, this git repo ships scripts that
**generate** the mod. Those scripts:

[drv]: https://en.wikipedia.org/wiki/Derivative_work

1. extract its original 1996 backgrounds, sprites, cursors, and fonts,
2. upscale/redraw them into higher resolution, and
3. patch [ScummVM][svm] to render them in-game at full resolution,

without touching walkable geometry, hotspots, or puzzle-relevant object
placement. The gameplay is kept intact.

> [!NOTE]
> Yes, this project is based on **[ScummVM][svm], not the original binaries**.
If you haven't heard, _ScummVM_ is a collection of complete rewrites of old
game engines, so that they can run natively on modern devices. To play a game
like _Rose Tattoo_, just bring your legally-obtained copy of the game assets.
_Consider donating to them this holiday season._

[svm]: https://www.scummvm.org/

### More technically...

The original game renders at 640x480 with 256-color palettized art. The current
remaster work favors **local non-diffusion super-resolution** over a
photorealistic redraw: Real-ESRGAN enlarges existing backgrounds and sprite
frames, while a ScummVM fork composites higher-resolution artwork over the
original game logic. This can still infer or smooth details, so clues and text
must be checked against the originals.

Earlier experiments used a [FLUX.1][flux] image-to-image pipeline, as well as
SDXL/ControlNet and other models. Diffusion can change scene geometry, objects
or signage; low denoise strength alone is not a gameplay guarantee. Their
scripts and calibration history remain available for comparison.

The sprite-remaster work exports room-specific foregrounds and scripted
animation frames as well as shared sprites. See
[`docs/sprite-remaster.md`](docs/sprite-remaster.md) for the pipeline and its
current palette, masking and playtesting limitations.

Besides upscaling/redrawing images, this mod also enhances text. It renders
tooltip/UI text with a real vector TrueType font, instead of the original's
blocky ~10px bitmap glyphs.

Finally, this repo tracks a ScummVM fork (via a Git submodule) that, among
other things, gives it a true-color compositor that overlays the game's
native sprites/UI on top of the high-resolution background, scaled mouse
input, and several hires-specific rendering fixes (journal, map, tooltip,
cursor).

[flux]: https://blackforestlabs.ai/announcing-black-forest-labs/

## Setup

Python tooling is managed with [`uv`](https://github.com/astral-sh/uv). Install
uv (`brew install uv`), then sync the project's virtual environment:

```sh
uv sync
```

Run any tool via `uv run`, e.g.:

```sh
uv run python3 tools/extract_rosetattoo_assets.py --data-dir scummvm --scenes 1 2 18
```

## Usage

For the current non-diffusion work, start with the
**[sprite remaster workflow](docs/sprite-remaster.md)**. The following guides
also document earlier experiments:

1. **[Reproduce the full pipeline from scratch](docs/reproducing.md)** —
   the complete, ordered, end-to-end guide: extract assets, generate
   photoreal backgrounds, upscale sprites, patch and build ScummVM, and
   play. Start here.
2. **[Set up the FLUX.1 + diffusers pipeline](docs/flux-setup.md)** —
   model downloads (GGUF-quantized transformer + text encoders/VAE), one-time
   `uv sync --extra flux` setup, and calibration notes. Needed before step 1's
   neural redraw stage.
3. **[Set up the Z-Image Turbo pipeline](docs/z-image-setup.md)** — native
   Apple-Silicon Python img2img with no WebUI dependency.
4. **[Set up the local ESRGAN pipeline](docs/esrgan-setup.md)** — one-time
   `uv sync --extra esrgan` setup and a single model weight download. Needed
   before step 1's cursor/item/character/map sprite upscaling stage.
5. **[Tools reference](tools/README.md)** — flag-by-flag documentation for
   every script under `tools/`: extraction, upscaling, neural redraw,
   candidate review, sprite/font/map handling, and in-game validation.
6. **[ScummVM Strategy](#scummvm-strategy)** (below) — how the patched
   engine is tracked as a Git submodule and how to build it.

## ScummVM Strategy

This repo treats ScummVM as an external dependency, built from a personal
fork tracked as a Git submodule at `scummvm-src/`:

- Fork: <https://github.com/tslmy/scummvm>
- Branch: `claude/sherlock-playtest-input` (since 2026-11-22; based on upstream ScummVM's `master`; it
  carries every change of the older `rosetattoo-hires-mod` plus the October and November engine work)

Engine development has grown past a handful of one-off changes into a
substantial set of hires-rendering features/fixes (true-color compositor,
scaled mouse input, AI-upscaled sprite/cursor/map overrides, hires
TrueType tooltip text, and various occlusion/ghosting bugfixes) touching a
shared set of core files (`screen.cpp`/`.h` in particular). Keeping those
as real commits on the fork branch - rather than a pile of hand-maintained
`.patch` files - means every change gets normal Git history, is trivially
buildable, and stays rebase/merge-friendly as upstream ScummVM evolves.

Clone this repo with `--recurse-submodules`, or initialize the submodule
afterward:

```sh
git submodule update --init --recursive
```

Then build it:

```sh
cd scummvm-src && ./configure && make -j$(nproc)
```

`tools/run_rosetattoo_validation.py` and friends just point at the built
`scummvm-src/scummvm` binary via `--scummvm`.

## Safety

Do not commit:

- original `RES*.RRM`, `SPEECH*.LIB`, `TALK.LIB`, `WALK.LIB`, or DOS install
  files
- extracted room PNGs or prompt files generated from copyrighted game data
- FLUX-redrawn outputs derived from the game assets
