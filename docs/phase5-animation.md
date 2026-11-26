# Phase 5 (animation): renderer interpolation

Unattended queue item 5, 2026-11-26. Smoother motion with no new assets. Linear: LMY-31 (this work), LMY-122
(offline in-betweens, deferred).

Engine branch `claude/sherlock-engine-phase4`, commits `0b4114875` (play-test `dumpframes`) `390081fc3`
(interpolation) and `dfc5a9a8f` (smooth movement on by default). Binary:
`work/engine/p4-tests/frozen/scummvm-phase5-smooth`
(sha256 `7beae1d775d724dca9b8599e26187862a1ecff9c90c7a1e9227502542b628b34`). The earlier `-phase5-anim` binary has
both options off by default.

## What it does

The game animates in steps of about 130 ms (`doBgAnim`, about 8 per second in room 1) while the window is
presented about 30 times per second. The hires compositor keeps the scene sprites of the last two steps and draws
in-between pictures:

* **Position lerp** (`rt_interpolation`): people, room objects and cAnims move from their previous position to the
  current one. Moves over 24 native px in one step are treated as jumps. A pause over 300 ms (menu, load, script)
  or a room change drops the history.
* **Cross-fade** (`rt_crossfade`): a changed animation frame is blended in from the previous one, linearly in
  premultiplied alpha.

Each step ends on exactly the picture the old renderer shows. The picture runs up to one step (about 130 ms)
behind the game state. Code: `engines/sherlock/rose_interpolation.{h,cpp}` and its wiring in `screen.cpp`.

Not interpolated: scrolling, the cursor, UI, text, haze masks, and motion that is baked into a frame's own offset
rather than into the object's position (typical of cAnims, which therefore only cross-fade). It needs a hires
scale above 1 and true colour.

## Options

| Option (`scummvm.ini`) | Engine tab | Env override | Default |
|---|---|---|---|
| `rt_interpolation` | "Smooth movement" | `SCUMMVM_SHERLOCK_TATTOO_INTERPOLATE` | **on** |
| `rt_crossfade` | "Cross-fade animation" | `SCUMMVM_SHERLOCK_TATTOO_CROSSFADE` | off |

**Smooth movement is on by default**: the user's decision (LMY-123, 2026-11-26, relayed by the coordinating
session). It adds up to a step of visual delay and about 2% on step time, and planted feet may slide, since walk
frames still change at the old rate. Cross-fade stays off because faces and scarves visibly double in the middle
of a blend.

**Play-tests and comparisons:** dumps taken while something is moving now depend on timing. For byte-identical
runs, force it off with `--env SCUMMVM_SHERLOCK_TATTOO_INTERPOLATE=0` (both play-test runners accept `--env`).
The smoke test and the suites do not set it, so they run with the default.

Neither option changes game logic, walk paths, hotspots or the play-test input. Both only read positions at draw
time. Steps are timed in real milliseconds, so any rendering cost lengthens them slightly; with both options off
no new code runs.

With the default flipped (`-phase5-smooth`): `inventory_layering.txt` gives the same state, frame counters and
pixels as `-menubg`, both by default and with the override at 0; smoke on it16 80/80
(`work/engine/p4-tests/smoke-smooth-it16.log`). The table below was measured on `-phase5-anim`, where "off" was the
default.

## Checks

Pack `generated/playable-overrides-2x-sprites-it16`, headless. Run folders and sheets: `work/engine/p5-anim/`
(local only).

| Check | Result |
|---|---|
| Smoke, all 80 scenes, options off | 80/80 (`work/engine/p4-tests/smoke-anim-it16.log`) |
| `inventory_layering.txt`: old binary (`-menubg`), new off (twice), lerp, fade, both | same state at all dumps and the same pixels; frame counters equal, except "both" at +1 |
| Room 1 walk (`p5_walk_frames.txt`), 24 presented frames | off: 17 of 23 consecutive pairs identical; lerp, fade, both: none identical |
| Room 1 walk, state at idle dumps | same in all variants; the frame counter at the end varied 207-222 (off: 207-209) |
| Rooms 4 and 8 (haze), lerp off and on, by eye | occlusion by the lamp post, haze and the text window hold; no holes or leftover sprites |

In motion, the state logged right after a capture can differ by one walk step (x 289 against 297 at the same
frame counter), because steps and the frame counter are timed separately. Compare runs at idle points.

Cost in room 1 (temporary timing build, dummy video driver):

| | off | lerp | fade | both |
|---|---|---|---|---|
| Present, mean ms | 11.3-11.6 | 12.1 | 13.0 | 13.1 |
| Animation step, mean ms | 128.6-128.8 | 131.9 | 130.6 | 131.3 |

Not checked: a windowed run watched by a person, 4x output, scrolling rooms and warped rooms while walking.

## Play-test command

`dumpframes <name> <count>` writes `<name>_000.png` onwards, one per presented frame, and encodes the PNG files
after the capture so that writing them does not stretch the frames. The `DUMPFRAMES` event lists each frame's
counter and time. Example: `tools/playtest_scripts/p5_walk_frames.txt`.

## Implementation split

The compositor part was written by Claude (Sonnet). The two options and `dumpframes` went to OpenCode
(qwen3.8-27b, task `p5-anim-options`, first attempt, 390 s); one bug in it (the capture ended without capturing
anything) was fixed on review.
