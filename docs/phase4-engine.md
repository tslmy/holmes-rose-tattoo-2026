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

Smoke test, pack it9, all 80 scenes after each landing: 80/80 rendered (`smoke-lmy52.log`,
`smoke-sidecar.log`, `smoke-haze.log`, `smoke-p4a.log`).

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

## Still open in Phase 4

- LMY-28 room warp (draw + mouse) with debug overlay (reader for `geometry.json`)
- LMY-30 4x output with mixed assets (sprite side done by the mixed-scale reader)
- LMY-29 env vars to game options; system-font option
