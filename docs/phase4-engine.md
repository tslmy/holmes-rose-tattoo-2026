# Phase 4 (engine): results

> **Note (2026-12-08):** some scripts this page runs were removed from the repository; see
> [`code-archive.md`](code-archive.md) for what each did and the commit that still has it.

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

## Engine fixes from the play-tests (orchestration item 3, run 1, 2026-11-26)

Engine branch `claude/sherlock-engine-phase4`, commits `1625ce886` and `32d17e1d2`. Frozen binary:
`work/engine/p4-tests/frozen/scummvm-phase4-exits-ttfinv-invclear`.

| Change | Linear | Check |
|---|---|---|
| Exit (arrow) zones also accept the unwarped mouse point | LMY-104 | see below; the issue's own repro no longer fails on either engine |
| Inventory tooltip shares the scene tooltip's hires-text refresh, so item names show with a TTF font | LMY-101 | `lantern_l8`, Times New Roman via `SCUMMVM_SHERLOCK_TATTOO_FONT_FILE`, hover the clock face: old binary shows no name, new shows "Clock Face" in TTF |
| Clear the hires icon layer when a use-verb closes the inventory without `banishWindow()` | LMY-102 | by code reading; the scripted play check did not reach the item's use-verb (see hand-over) |

**Exit sweep (LMY-104).** `tools/warp_exit_sweep.py PACK` measures, for every exit zone of a warped
room, the share of the original exit rectangle whose warped mouse point still lands in the exit
(`raw`). Pack it14, 34 exit zones: 5 under 0.9: room 46 to the map 0.06, room 8 to room 7 0.65,
room 59 to room 9 0.70, room 51 to room 40 0.82, room 6 to the map 0.83. Room 8 has no warp in
it15 (`warp_back_rooms = [8]`). In room 8 Holmes's walk usually crosses the exit zone anyway, so
the click still leaves: the reported repro (`p8_561`, `click 20 420`) leaves room 8 on the old and
the new binary with it14, with and without `--text`. With the fix, a click inside an original
exit rectangle always counts as an exit click. Room 46 could not be checked: from `p9_flat` with
`--scene 46` and post-load setup, the map exit does not fire even without the pack (harness or
scene-jump state; not followed up).

Smoke, pack it15, all 80 scenes: 80/80 rendered (`work/engine/p4-tests/smoke-invclear-it15.log`). A first run
of the intermediate binary gave 15 `sdl_blit_error`s while play-tests ran in parallel; all 15
rendered on retry with both the previous and the new binary.

**Run 2 (2026-11-26).** Engine commit `4a93855f8`, binary `work/engine/p4-tests/frozen/scummvm-phase4-exitobj`;
smoke on it15 80/80 (`work/engine/p4-tests/smoke-exitobj-it15.log`).

- LMY-102 play check: from `p8_free`, Inventory, scroll, right-click the chain, Dislodge. With pack it15 the
  window and its icons go at once and "Dislodge Lounge with Chain" shows, as with `--no-pack`. Done.
- LMY-104, room 46: the `--scene 46` failure was the entry talk (`Startroom`); click through it first. The map
  exit is an object (`Realexit`, verb Exit), not a zone, so run 1's fix missed it: with the pack a click on the
  stairs (190,450) stayed in the room on every binary. Now, when the warped point hits no object, the unwarped
  point is taken for exit objects only (description "Exit" or an Exit use verb). Room 46 leaves to the map with
  the pack. Spot checks (pack it15): room 51 (20,210) now leaves (old binary: no); room 6 (4,476) leaves on both;
  room 6 (158,381) and room 51 (61,350) stay on both and also without the pack, so this matches the original.
- Room 46 occlusion (LMY-89): the camera's hood cloth is a hard 1996 dithered rectangle over Holmes. That is a
  pack-side fix (re-cut fallback or a redrawn prop), not an engine one.


**Run 3 (2026-11-26).** Engine commit `7df22d24b`, binary `work/engine/p4-tests/frozen/scummvm-phase4-subtitles`;
smoke on it15 80/80 (`work/engine/p4-tests/smoke-subtitles-it15.log`).

- Room 46 (LMY-89) correction: the camera is not kept native. `Camera2` (46CAM) is re-cut and applied
  (`work/assemble/backgrounds/scene_046/pick.json`). With Holmes behind it (y 377 against the camera's 402), the hood
  and the tripod legs cover him correctly; a dump with him beside the camera, compared with one with him away, shows
  the legs drawn over him. The dithered look is the redraw's own texture: img2img copied the cloth's 1996 dither
  blotches. That is a background repair (LMY-111, needs image generation), not occlusion.
- LMY-88 (text hidden with Voices On): ScummVM registers `subtitles` false, and Rose Tattoo hides the text window
  when Voices are on and Text Windows off. Rose Tattoo now registers `subtitles` true by default, and a line whose
  scene has no `SPEECHnn.LIB` shows its text window even with Text Windows off (`Sound::hasSpeechLibrary`).
  Headless runs did not reproduce F10: room 46's entry talk shows text on the old and new binaries, with and without
  the speech libraries (the dummy audio setup appears to leave text on). So the fix is checked for no regression,
  not against the failing case. That case needs a windowed run with real audio and a fresh profile.

**Run 4 (2026-11-26).** Engine commit `844b26089`, binary `work/engine/p4-tests/frozen/scummvm-phase4-menubg`;
smoke on it15 80/80 (`work/engine/p4-tests/smoke-menubg-it15.log`).

- LMY-86 (dark blocks in the Save panel): translucent panels remap palette indices, and some map to themselves,
  so the compositor still drew the hires sprite there, undarkened. Only with the pack. `makeBGArea` now marks its
  pixels (`markRoseTattooHiresDarkened`), which show the native value until the next scene draw. Checked at Baker
  Street (Save panel, then closed) and with the inventory over room 8.
- LMY-87 (scene 83 jump asserts): no longer reproduces from `baker.000`, with it15 or no pack. Closed.
- Play-test note: the original Save widget needs `originalsaveload=true`. `tools/playtest_rosetattoo.py` writes
  `false`, where ScummVM's modal save dialog stalls the script until the timeout.

