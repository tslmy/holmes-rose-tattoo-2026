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

- Read `CLAUDE.md` and `docs/story-guide.md` first.
- Plain git on `claude/integration`. Stage only your own files.
  `git diff --no-ext-diff`. No push, no PR.
- Never commit game files or game-derived images. Never upload them to Linear.
  Never read the image API key. Do not open the user's personal folders.
- Do not delete old pilot trees, frozen engine binaries or model caches.
  Delete only scratch output you made.
- Current packs: `generated/playable-overrides-2x-sprites-it14`, a full pack
  of it14 backgrounds plus p3c12 sprites.
- Current engine: `work/engine/p4-tests/frozen/scummvm-phase4-haze2-downup-invmenu`.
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
   checks. — status: in progress (run 1, 2026-11-25; commit "it13 mattes").
   Done in run 1:
   - LMY-105: `sprite_pack` now mattes Phase 3 room animations whose 1996
     frame mostly copies the plate (`matte_to_plate`, delegated as
     `p2-it13-mattes`). Matted folders also get a `frames.json` with
     `alpha: own`. Room 14's patient goes from 84% opaque to 20%; not yet
     seen in the engine.
   - LMY-96: `[sprites.props] descriptions` notes for Body1, Body2 and
     15SHEET1. Props jobs `scene_015/room_017, 018, 031` are queued or ran.
   - LMY-99: room note 7 added; room 7's 11 redraw-bg jobs are queued or ran
     (`work/it13-run.log`).
   Hand-over for the next run:
   1. Check `work/it13-run.log` and `uv run remaster status`. Then run
      geometry and QA for room 7 only. Pending geometry/qa jobs for scenes
      1, 2, 4, 9, 18, 26, 36 and 53 are stale Phase 1 jobs; leave them alone.
      `remaster run --stage geometry` would run them too, so call the stage
      for room 7's job ids only, or cancel nothing and accept the cost.
   2. Room 7: pick a seed by eye with every lamp dark and painted portraits
      (`[assemble] rejected` for lit seeds, as for room 8). If none
      qualifies, keep s47 and record that on LMY-99.
   3. Room 15: judge the new prop frames in `work/props/scene_015/`.
   4. Note: changing props.py changed every props fingerprint. A plain
      `remaster props` queues all 392 jobs, and `--scenes` does not filter
      it. Run 1 cancelled 389 of them in the job database.
   5. Not started: LMY-97 (room 81 sign and card panel), LMY-100 (room 8
      chandelier, table and chain; try `warp_back_rooms = [8]` for the
      chain).
   6. Re-assemble rooms 7 (and 8, 81 if fixed) into the background pack
      it15, then run `python -m remaster.sprite_pack <it15 bg pack>
      generated/playable-overrides-2x-sprites-it15`. Run smoke and the
      occlusion gate, and check room 14 (save
      `work/playtest/story-saves/p9_ward.000`) and room 15 in the engine.
3. **Engine fixes** (1.5 days):
   - TTF hover names (LMY-101);
   - room 46 camera occlusion (LMY-89);
   - engine findings from item 1 (LMY-102, LMY-103, and LMY-104: room 8's
     exit; sweep all exits with and without the pack);
   - the open Phase 4 items in Linear, by priority.
   Freeze a new binary and run smoke. — status: todo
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
