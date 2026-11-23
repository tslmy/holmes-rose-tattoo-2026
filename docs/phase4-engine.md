# Phase 4 (engine): results

Engine branch: fork `scummvm-src`, branch `claude/sherlock-engine-phase4`, cut from
`claude/sherlock-playtest-input` (`c39feceb8`). Not pushed; `claude/sherlock-playtest-input` is
unchanged. Build: `./configure --disable-all-engines --enable-engine=sherlock --enable-freetype2
--disable-debug --enable-release && make -j8` in the worktree
`~/.gitbutler-worktrees/scummvm-src/claude-sherlock-engine-phase4`.
Tests and run outputs: `work/engine/p4-tests/` (scripts, runs, smoke logs; frozen binaries
`scummvm-haze`, `scummvm-p4a`).

## Landed (2026-11-22)

| Change | Commit | Linear | Check |
|---|---|---|---|
| Post-load jump entered as a normal room change, opt-in `SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SETUP=1` | `wrr` | LMY-52 | room 36 walk: crash without, pass with; room 33 pass; room 18 "To the City" opens the map |
| Sidecar reader: `frames.json` origin / own alpha / graded, mixed `@Nx`, `grade.json` matrix + LUT; graded person frames bypass the palette matcher | `orx` | LMY-68, LMY-69 | synthetic pack `work/engine/p4-tests/pack-sidecar` (8 px margins, own alpha, odd frames @4x only, red grade in room 36) renders as specified |
| True-colour haze in rooms 7, 8, 18, 53, 68 | `kmm` | LMY-27 | captures `work/engine/p4-tests/runs/haze*`: haze drawn in true colour, no blocky native pixels, sprites stay hires |
| Palette fades applied to hires art | `kyw` | LMY-70 | forced palette (temporary, not committed) dims the hires room with it |
| Remaster settings as game options; TTF text by default | `ros` | LMY-29 | options-only run (no env): 2x/RGBA32/pack from `scummvm.ini`, verb menu in Liberation Serif |
| 4x output, mixed-scale backgrounds, faster compositing | `qtx` | LMY-30 | 4x captures from the @2x pack; pacing below; room 26 capture pixel-identical to before |
| Room warp (draw + mouse) with debug overlay | `quy` | LMY-28 | synthetic warp in room 26 (`work/engine/p4-tests/pack-warp`): sprites and hotspot boxes follow the picture; a right-click at the warped Door opens the Door's menu, the same point without the warp hits nothing |

Smoke test, pack it9, all 80 scenes after each landing: 80/80 rendered (`smoke-lmy52.log`,
`smoke-sidecar.log`, `smoke-haze.log`, `smoke-p4a.log`, `smoke-p4b.log`, `smoke-p4c.log`;
4x: `smoke-p4c-x4.log`; warp commit: `smoke-p4d.log`).

## Game options (LMY-29)

| Option (scummvm.ini key) | Engine tab | Env override (tooling) | Default |
|---|---|---|---|
| `rt_hires_scale` 1/2/4 | "Remastered art" | `SCUMMVM_SHERLOCK_TATTOO_HIRES_SCALE` | 1 |
| `rt_sprite_filter` 0/1/2 | "Sprite scaling" | `..._SPRITE_FILTER` (nearest/bilinear/edge) | edge (nearest when the env sets the scale) |
| `rt_font` 0 auto, 1 pack, 2 bundled, 3 bitmap | "Text font" | `..._FONT` (auto/pack/bundled/bitmap) | auto: pack font, else Liberation Serif (fonts.dat), else bitmap |
| `rt_palette_safe_sprites` | checkbox | `..._PALETTE_SAFE_SPRITES` | off |
| `rt_asset_pack` (path) | ini only | `..._ASSET_OVERRIDES` | `<game>/remaster` if it has `manifest.json` |
| `rt_font_file` (path) | ini only | `..._FONT_FILE` | none |
| `rt_hires_format` | ini only | `..._HIRES_FORMAT` | rgba32 when the option sets the scale, else clut8 |

Debug/test hooks stay env-only: input script, dump dir, post-load scene/setup, smoke marker, start
scene, mask trace, hires debug view, haze native fallback, warp overlay
(`SCUMMVM_SHERLOCK_TATTOO_WARP_OVERLAY=1`). The play-test and smoke runners pass `--extrapath` to
`gui/themes`, which has no `fonts.dat`, so their captures keep bitmap text as before. The new
Engine-tab widget compiles and its layout follows darkseed's, but it hasn't been opened in the
launcher GUI (headless tests only).

## 4x pacing (headless, dummy video driver, frames per engine second)

| | room 1 | room 18 (haze) |
|---|---|---|
| 2x before / after | 26.4 / 25.8 | 24.4 / 24.2 |
| 4x before / after | 16.4 / 26.2 | 7.5 / 16.6 |

## Room warp (LMY-28)

Packs today hold backgrounds already warped back to the original layout (`assemble` uses
`warp_back`), so no room ships a `geometry.json` and the warp path is idle. To use it, `assemble`
would write the redraw in picture space plus `geometry.json` (the same grid it now inverts). Check
each room with the overlay first. Limits: world layers are sampled nearest through the
inverse (no extra filtering), native UI pixels and tooltips stay in screen space, and points outside
the warped picture map to the nearest mapped point on the row.

Format spec: `docs/sidecar-format.md` (agreed with Phase 3). Reference validator
`tools/remaster/sidecars.py`, delegated to OpenCode (qwen3.8-27b, task `p4-1-sidecars`, passed on
attempt 1, 840 s).

## Findings

- **LMY-24/25/26 are jump artefacts**, not upstream bugs (see `work/playtest/ui-findings.md`); with
  `POSTLOAD_SETUP=1` rooms 33/36/18 behave like normal entries. Room 68 (and 57) are entered from a
  running script and stay untestable from a save.
- **Haze** is an exact per-channel multiply over mask runs (room 8: x0.8/0.75/0.75; 7, 18, 53, 68:
  x4/3), not a fog colour. The engine now records mask hits and applies the factors to the
  composite, feathered at output resolution. The mask shapes are native resolution, so band edges
  still follow 1-px native steps (softened by the feather). The haze-room backgrounds are still the
  ESRGAN baseline: they can now go back to a background redraw (needs the image server; coordinate
  first).
- **Palette fades** never touch hires art in normal play: room changes and the map set palettes
  instantly (upstream `fadeRead` is a TODO), and the fading animations and darts are native. The
  fade curve is a guard for scripted palette changes.
- With palette-safe sprites on (the play-test and smoke default), it9 draws Holmes and Watson
  **natively**: no `palette.bin` variants are in the pack. Redrawn heroes need `graded: true`.

## Implementation split

The C++ engine changes were written by Opus. They sit inside the hires compositor's draw-order
replay and native-pixel provenance (`screen.cpp`), which is ScummVM C++ design (plan decision 11).
The Python validator went to OpenCode. Small tooling edit by Opus: `delegate` tasks may set
`root` to run in another checkout.

## Still open

- Haze rooms 7, 8, 18, 53, 68 back to a background redraw (image server; coordinator decides).
- Picture-space backgrounds + `geometry.json` from `assemble` (LMY-72), so the warp is used.
- Phase 3 frames with `frames.json` / `grade.json` to be checked in game when they exist.
