# Typeset signs (LMY-44)

Image models garble lettering on signs and plaques. The user approved re-setting
the 1996 wording in period type (walk-through, 2026-11-26). This is the survey,
the step that does it, and a first candidate pack.

## Survey

Background pack `generated/playable-overrides-2x-remaster-it17` against the 1996
plates (`work/prepare/scene_NNN/plate.png`), all 80 rooms by eye, then zoomed
crops of every sign. Wording comes from the 1996 pixels, checked against the
game's own Look text where that names the sign. Boxes are
`[x0, y0, x1, y1]` in the 1996 room's logic pixels (640x480; wider for scrolling
rooms). The redraw may sit a few pixels away from them.

### Garbled or missing in the redraw: wording is known

| Room | Sign | 1996 text | Box | State | Typeset |
|---|---|---|---|---|---|
| 4 | gold sign over the arch | METROPOLITAN / POLICE | 332,56,468,92 | garbled in 1996 art too (room ships the upscaled baseline) | yes |
| 4 | wall plaque (lettering is game object `caution1`) | NO / LOITERING | 154,236,194,262 | garbled | yes |
| 4 | street sign (overlay `04SSIGN`) | Great / Scotland Yard | 222,198,258,212 | garbled | yes |
| 13 | directional sign, left | PATIENT / WARD, left end behind the pillar | 52,121,102,148 | garbled and doubled | yes |
| 13 | directional sign, centre | MORGUE | 182,127,265,148 | reads "MORCUE" | yes |
| 13 | desk plate | St. Bartholomew's / Hospital | 363,297,456,325 | broken letters | yes |
| 13 | matron's desk card | Silence | 513,267,543,280 | garbled | yes |
| 42 | shop fascia | CASTLE STATIONERY Ltd | 80,52,272,76 | reads "CASTEE" | yes |
| 71, 81 | police sign (card-trick rooms, red tint) | METROPOLITAN / POLICE | 332,52,468,90 | garbled, as room 4 | not yet |
| 91 | rooftop advertisement | 270 / WALTERS & CO | 515,18,600,48 | W reads as H | not yet |
| 1 | newspaper placards | EXTRA (twice) | 0,295,95,320 | reads "EXTDA" | not yet |
| 58 | newspaper rack | EXTRA | 362,285,400,340 | slightly broken | not yet |

### Garbled or missing: wording not established

These need the wording settled (a closer look in game, or a decision) before
they can be set. Nothing is invented for them.

| Room | Sign | What can be read | Box | State |
|---|---|---|---|---|
| 49 | shop window lettering, seen mirrored from inside | two lines; "...other..." (perhaps "Clothier") | 310,175,430,235 | **missing**: the redraw replaced the window with a plain street view |
| 36 | phrenologist's sign, two subtitle lines | "Brains evaluated and / Handwriting Analyzed", **with deliberate spelling errors** (Look text) | 628,188,698,228 | smeared; setting it with correct spelling would break the clue |
| 57 | Diogenes Club brass plaque | two short lines, probably "Diogenes / Club" | 342,235,388,272 | smudged |
| 29, 30 | bench plaques | unreadable (Look text gives the dedication, not the inscription) | 458,263,523,280 and 489,333,552,359 | gibberish |
| 26 | Albert Hall handbill | "... / ALBERT HALL / MARCH ..." | 430,131,457,184 | blurred |
| 37 | two handwritten price cards | second one "... Bread ..." | 278,178,320,215 and 340,295,395,355 | scrawl, much as 1996 |
| 38 | door lettering | unreadable | 373,171,433,201 | as 1996 |
| 54 | brass door plate | unreadable | 25,222,60,240 | as 1996 |

### Checked and left alone

- Readable and faithful: 1 "Queen Kisses Kaiser" and "221B"; 10 "DORCHESTER
  ARMS"; 36 "...ineHouse", "Phrenologist" (headline), "Genera...", "PAWN"; 41
  and 73 house numbers; 42 "CLOSED FOR INVENTORY", the confectioner's script;
  48 and 74 "LIGHTER THAN AIR CLUB" (stencil); 69 "125".
- Print too small to read in 1996, so nothing to restore: charts (2, 12, 67, 77,
  80, 83), medical chart (14), diplomas and certificates (27, 38), estate agent's
  window (42), the lettering on the shed's side (74), book spines and bottle
  labels (92-98), Needle plaque (18, 68), posters and magazines (40, 52).

## The step

`tools/remaster/typeset.py`, a post-pass on a built pack, driven by the
`[typeset]` table in `remaster.toml` (one entry per sign: room, lines, four
corners for perspective, ink colour, shadow, how to remove the old lettering).

```bash
cd tools && ../.venv/bin/python -m remaster.typeset ../generated/playable-overrides-2x-sprites-it17 ../generated/playable-overrides-2x-typeset-c1
```

It copies the pack (APFS clone), then per sign: removes the old lettering (a
smooth fill fitted to the sign's rim, or inpainting where the face has texture,
as on the marble fascia), sets the text at four times size, warps it onto the
four corners, multiplies the ink by the face's own light, and adds a little
grain. Nothing outside the sign face changes.

**Engine-drawn objects.** The game draws many objects over the background, and
their frames carry a copy of the old lettering: the "No Loitering" text is its
own object, the room 13 desk, balcony and seated matron cover signs, and the
room 4 street sign is an object too. A sign lists those objects in `overlays`,
and every frame of them gets the new pixels (through the room's
`geometry.json` warp). The run prints every object that covers a sign and is
*not* listed. Read that list: it is either a missed copy, or something that
really stands in front. The three left in this run are the second kind (a
pillar edge at "PATIENT WARD", the matron standing in front of the desk).

Limits:

- The corners are measured by hand in the pack's `background@2x.png`. A room
  that is redrawn needs them measured again.
- Cutscene animations (`canim_NNN`) are neither patched nor checked.
- The faces of the desk plate and the marble fascia come out smoother than
  before: the wood grain and some veins under the old letters are lost.

Font: EB Garamond (SIL Open Font License), copied from `assets/fonts/` into
`tools/fonts/eb-garamond/` with its licence. Nothing was downloaded. It is a
book face; a heavier sign-writer's face would be closer to the 1996 plaques,
but needs a download and the user's yes.

The module and its tests were first written by the local model (delegate task
`lmy44-typeset`). Its tests passed but the output did not work (ink was added
to the face instead of painted over it, wide signs were only partly set, the
shadow and the condensing were wrong, animated objects were missed), so the
reviewer fixed those and added tests for them.

## Candidate pack

`generated/playable-overrides-2x-typeset-c1`: `...-sprites-it17` plus the signs
of rooms 4, 13 and 42. It is a candidate only; `r1` and "Current packs" are
unchanged. Rooms 4, 13 and 42 pass the scene smoke test on
`scummvm-phase5-smooth`, and a scripted frame dump of each shows the new
lettering. The seated-matron state of room 13 was not reached in game.

## Before and after

Local images (not in git). In each pair, left is it17 and right is the candidate.

### Room 4: Scotland Yard

![room 4 signs, before and after](../work/typeset/room04.png)

![room 4 in the engine](../work/typeset/engine/room04.png)

### Room 13: St Bartholomew's

![room 13 signs, before and after](../work/typeset/room13.png)

![room 13 in the engine](../work/typeset/engine/room13.png)

### Room 42: Castle Stationery

![room 42 sign, before and after](../work/typeset/room42.png)

![room 42 in the engine](../work/typeset/engine/room42.png)

The comparison sheets are made by `work/typeset/compare.py` (local).
