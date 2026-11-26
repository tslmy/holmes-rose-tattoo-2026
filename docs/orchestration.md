# Unattended run to the finish (2026-11-25 to 2026-12-05)

The user asked for the rest of the project to run unattended, aiming to finish
within 10 days, by **2026-12-05**. Work runs as **one workstream at a time**,
each in a fresh session (Sonnet unless the item says otherwise) with a short
brief. Routine coding is delegated to OpenCode (`uv run remaster delegate`).

## How the chain works

- A scheduled task, `shcrt-orchestrator`, runs every 3 hours. Sessions can't
  start other sessions here, so each run does the work itself:
  - If `work/orchestration.lock` exists and is less than 4 hours old, another
    run is working, so this run exits at once.
  - Otherwise it writes the lock (the time and the item), takes the first item
    that is `in progress` (following its hand-over) or else the first `todo`
    one, and works on it.
  - It touches the lock at least every hour while working, which keeps the
    lock fresh.
  - It stops when the item is done, or when its context nears ~150K. Before
    stopping, it updates the item's line below (status, commit IDs, Linear
    issues, and a hand-over if unfinished), commits this file with its work,
    and deletes the lock.
  The user approved this driver on 2026-11-25.
- If an item is blocked (disk under the 15 GB floor, image server down), mark
  it `blocked: <reason>` and start the next unblocked item. Retry blocked items
  before the final one.
- Decisions go to Linear "Needs approval" issues with a provisional default,
  never blocking.
- Time boxes are firm. When one runs out, record what is left as a Linear
  issue and move on.
- Usage rules from `CLAUDE.md` apply: stay lean. The next run picks up the
  hand-over.

## Standing rules for every item

- Delegating: `delegate` is a stage, not a subcommand, so `remaster delegate --help`
  prints the general usage. Write `tools/remaster/delegate_tasks/<task>.toml`
  (`prompt`, `files`, `test`, optional `root`), then run
  `uv run remaster delegate --resources <task>`. Results go to
  `work/delegate/<task>/` (LMY-110).
- Read `CLAUDE.md` and `docs/story-guide.md` first.
- Plain git on `claude/integration`. Stage only your own files.
  `git diff --no-ext-diff`. No push, no PR.
- Never commit game files or game-derived images. Never upload them to Linear.
  Never read the image API key. Do not open the user's personal folders.
- Do not delete old pilot trees, frozen engine binaries or model caches.
  Delete only scratch output you made.
- Current packs: `generated/playable-overrides-2x-sprites-it15`, a full pack
  of it15 backgrounds plus p3c12 sprites and the it13 room 15 props.
- Current engine: `work/engine/p4-tests/frozen/scummvm-phase4-subtitles` (item 3,
  run 3; smoke 80/80 on it15).
  Update both lines when an item produces a newer one.

## Queue

1. **Play-test pass 8** (LMY-80; 1.5 days). Start from
   `work/playtest/story-saves/lantern_l8.000`:
   - Illuminate `wreckage4` with the lantern. The Stranger's Room must stay
     dark until then.
   - Then Holmes's half as far as the time box allows: Mycroft's flat, Lord
     Lawton's, room 46 (LMY-89).
   - Check it14's cleaned rooms as you reach them.
   - Write an eighth-pass section with findings in `docs/playtest-story.md`
     and file the findings in Linear.
   — status: done (time box closed after pass 9, 2026-11-25; docs commit
   "ninth pass"). Mycroft's flat unlocked by play (`p9_flat.000`). New: LMY-104
   (room 8 exit with the pack), LMY-105 (room 14 rectangle). Not played:
   Mycroft's flat, Lord Lawton's, room 46: LEFTOVER, taken up in item 6.
2. **Phase 2 iteration 13: room fixes from play-tests** (2 days; needs disk
   ≥15 GB and the image server):
   - room 81: keep the police sign and take the card panel out of the plate
     (LMY-97);
   - room 7: dim ruin, candles and lamps out, period portraits (LMY-99);
   - room 8: chandelier and table kept, chain straight (LMY-100);
   - room 15: white sheet (LMY-96);
   - room 14: the traction bed drawn as a rectangle (LMY-105): **done** by a
     side session in commit `8bd9957` (`traction_matte`, it14 updated in place,
     checked in the engine). Only check it again in it15;
   - any new background findings from item 1.
   Build pack it15 plus its sprite pack, then run the smoke and occlusion
   checks. — status: blocked: free disk 13 GB, under the 15 GB floor (rechecked 2026-11-26 09:14;
   retry when disk is back). Was in progress (run 2, 2026-11-26; commits "it13 mattes", "it15 packs").
   Done: LMY-99 room 7 (s47 accepted by eye), LMY-96 room 15 sheets, LMY-97 room 81 on its baseline,
   LMY-100 chain (`warp_back_rooms = [8]`), LMY-105 re-checked. Packs it15 built; smoke 80/80. Provisional
   picks in LMY-108 (Needs approval). Bug found: LMY-109 (stale clean plate). Details in
   `docs/bakeoff-results.md`, iteration 13.
   Hand-over for the next run (time box ends 2026-11-27):
   1. Room 8, LMY-100 part 1: the fallen chandelier and the low round table before the fireplace are
      missing from the redraw (their hotspots remain). Try a repair round from `L2-repair` with a room 8
      note that names them, keeps every lamp dark (LMY-77) and does not say "lamp" or "candle". Run only
      room 8's jobs (`runner.run(cfg, only={...})`; `remaster cancel` was refused to this driver), then
      geometry, QA, `clean-plates --scenes 8` (LMY-109!) and assemble. If nothing qualifies by the time
      box, file the rest on LMY-100 and keep it15.
   2. Run the occlusion gate on it15 (rooms 7, 8, 14, 15), as for it14.
   3. When done, set this item to done; it15 is then the current pack.
3. **Engine fixes** (1.5 days):
   - TTF hover names (LMY-101);
   - room 46 camera occlusion (LMY-89);
   - engine findings from item 1 (LMY-102, LMY-103, and LMY-104: room 8's
     exit; sweep all exits with and without the pack);
   - the open Phase 4 items in Linear, by priority.
   Freeze a new binary and run smoke. — status: in progress (run 3, 2026-11-26; item 2 still blocked: disk
   13 GB). Engine commits `1625ce886`, `32d17e1d2`, `4a93855f8`, `7df22d24b` (branch `claude/sherlock-engine-phase4`);
   binary `scummvm-phase4-subtitles`; smoke on it15 80/80 (`work/engine/p4-tests/smoke-subtitles-it15.log`). Done:
   LMY-101, LMY-102, LMY-104 (runs 1-2); run 3: LMY-89 room 46 checked: the occlusion is correct (camera re-cut and
   applied), and the dithered cloth is the redraw's texture, filed as LMY-111 (Phase 2, needs image generation).
   LMY-88: text windows on by default, and text is shown when a scene has no speech library (not reproducible
   headless; checked for no regression only). LMY-110 (`remaster delegate` missing) still open. Details:
   `docs/phase4-engine.md`, run 3. Time box ends 2026-11-27 evening.
   Hand-over for the next run:
   1. LMY-86 (translucent menus show dark noise blocks over the redraw, Low), then LMY-87 (post-load jump to
      scene 83 asserts, Low; likely a jump artefact like LMY-52, so it may just be documented).
   2. LMY-103 (room 7 cloakroom door) stays with item 2; LMY-111 joins item 2 (room 46 repair round).
   3. When done or at the time box: freeze, smoke, set this item to done. The current engine is already
      `scummvm-phase4-subtitles`.
4. **Phase 3 close-out: sprites** (3 days):
   - Hero poses (LMY-83): one day at most on the 8 remaining poses. Poses
     still failing keep their 1996 frames, upscaled, with the reason recorded.
   - NPCs and cAnims (LMY-60) and props (LMY-67): redraw the recurring and
     on-screen-large NPCs first; the long tail keeps the ESRGAN baseline with
     the reason recorded.
   - Build the final sprite pack and run smoke and occlusion.
   — status: todo
5. **Phase 5: animation, renderer interpolation only** (1 day): position lerp
   and cross-fade in the engine, behind a game option. Offline in-betweens are
   deferred; file a Linear issue. — status: todo
6. **Phase 6: validation and release** (1.5 days):
   - a natural-entry play-test continuation as far as the time box allows;
   - `docs/reproducing.md` reduced to a handful of commands;
   - a final pack and binary named as the release;
   - Linear milestones updated;
   - a short final report in this file: what is done, what is left, and the
     open Needs-approval issues.
   — status: todo

Waiting on the user, not blocking: the docs site (LMY-66), the Needs-approval
issues (LMY-20, 42-48, 54, 71, 92), and free disk when it is under the floor.
