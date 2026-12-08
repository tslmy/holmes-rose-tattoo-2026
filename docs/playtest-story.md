# Story play-test, first pass (LMY-80)

> **Note (2026-12-08):** some scripts this page runs were removed from the repository; see
> [`code-archive.md`](code-archive.md) for what each did and the commit that still has it.

Headless run of the remastered game by scripted input. Engine
`work/engine/p4-tests/frozen/scummvm-phase4-haze2`; pack = it12 backgrounds plus
the p3c6 sprite layers (built into `work/playtest/story-setup/pack`: it12 clone,
then every file of p3c6 that differs from it10; p3c6 itself sits on it10, so it
has older backgrounds). Evidence is under `work/playtest/story-1/keep/` and
`work/playtest/story-sweep/keep/` (contact sheets `sheet_*.jpg` in the sweep
folder were deleted after review; rerun the sweep to rebuild them).

## What was covered

| Part | How | Result |
|---|---|---|
| New game to Baker Street | natural: title (91), 221B (67), Diogenes Club (9, 59, 57), explosion (57, 80), 221B (80), Baker Street (1) by scripted clicks, no jumps | plays through with no hang or crash; about 7,600 frames (about 5.5 min wall clock) |
| Baker Street interaction | natural, from a save made through the engine's own save dialog | Look on the scarf and stall works (description boxes, Watson walks over); the map opens from the right edge (scene 100) |
| Wiggins (wake, talk, unlock Scotland Yard) | tried | **not reached**: the stall and Wiggins hotspots only offered Look, Inventory, Options in 7 tries, and identically without the pack, so this is game logic I did not solve, not a remaster regression |
| Scotland Yard, Diogenes, St Bart's, lab, investigation | **post-load scene jumps** (LMY-52: skip room setup), static first frame, with and without pack, all 78 loadable scenes | semantic review below; nothing beyond Baker Street was played naturally |
| Hotspot overlay | `SCUMMVM_SHERLOCK_TATTOO_WARP_OVERLAY=1` on 24 clue rooms (1, 4-7, 9, 13-17, 19, 26, 31, 32, 34-39, 53, 59, 61) | boxes sit on the objects (lamp, door, scarf, hookah, clock, beds, gurney); no gross mismatch seen. Not a pixel check |

Scenes 60 and 83 do not load by jump: 60 is a cutscene that never idles (not a
fault); 83 aborts (F9).

Corrections to `docs/story-guide.md`: scene 9 and 59 are the Club rooms
**before** the bomb (the sweep and the prologue show the upright clock and a
seated member in the original too); the wrecked versions are scenes 6 (exterior,
soot and broken glass kept), 7 (bar room, fallen portraits kept) and 8 (dark
ruin, unlit as decided in LMY-77). Cleopatra's Needle (18, 68) is a bright fog
scene in the original as well as in the redraw, not night.

## Findings

Severity: high = blocks play or breaks the story; medium = visible to every
player; low = cosmetic or needs a check.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/...`) | Owner | Linear |
|---|---|---|---|---|---|---|
| F1 | Title, scene 91 (first frame) | Redraw has horizontal tearing in the sky and along roof lines; original is clean | medium | `story-sweep/keep/pack_s91.jpg`, `nopack_s91.jpg` | Phase 2 | LMY-81 |
| F2 | Map, scene 100, after leaving Baker Street | Aerial city with glass towers, road bridges and park layouts that read as modern; story guide requires late-Victorian London | medium | `story-1/keep/map_it12.jpg` | Phase 2 | LMY-82 |
| F3 | Baker Street, hero standing vs walking | Standing hero is the old low-res sprite (bowler, pixel face); walking hero is the redraw (flat cap, photoreal face, striped scarf). Look changes when he moves. NPCs and idle hero are low-res against photoreal rooms | medium | `story-1/keep/baker_pack.jpg`, `watson_foreground.jpg` | Phase 3 | LMY-83 |
| F4 | Baker Street lamp and pavement | Lamp glass shows speckle where the flame animates (original clean); two pairs of boots on the pavement exist in neither original nor baseline plate. Needs owner check | low | `story-1/keep/baker_pack.jpg` vs `baker_nopack.jpg` | Phase 3 (else 2) | LMY-84 |
| F5 | Baker Street stall (Wiggins sleeps inside) | Dark interior is a posterised block pattern | low | `story-1/keep/stall_crop.png` | Phase 2 | LMY-85 |
| F6 | Scenes 9, 59 (Club, prologue) | About 2x brighter than the original (mean luma 54 vs 23 in scene 9); 59's window shows daylight where the original is night. Scene 9 is "dark room" in `remaster.toml` | low | `story-sweep/keep/pack_s9.jpg`, `nopack_s9.jpg`, `*_s59.jpg` | Phase 2 | LMY-85 |
| F7 | Scenes 71, 81 (card close-ups at Scotland Yard) | Old red tint remains (81 known; 71 not on the list) | low | `story-sweep/keep/pack_s71.jpg`, `pack_s81.jpg` | Phase 2 | LMY-85 |
| F8 | Options and Save dialogs | With transparent menus on, the Save Game panel shows scattered black blocks; Options is clean | low | `story-1/keep/save_dialog.jpg`, `options_menu.jpg` | Phase 4 | LMY-86 |
| F9 | Post-load jump to scene 83 | Aborts with `idx < _size` assertion, same without pack; likely a jump artefact (LMY-52) | low | this doc | Phase 4 | LMY-87 |

Counts: high 0, medium 3 (Phase 2: 2, Phase 3: 1), low 6 (Phase 2: 3, Phase 3:
1, Phase 4: 2; F5-F7 share one issue).

Checked and fine: prologue flow and room order; damage kept in 6, 7, 8; Club
rooms intact in 9 and 59 as in the original; no people added or removed in the
rooms checked against the unpatched frames; Stranger's Room (8) unlit as decided;
clue objects visible and under hotspots (scarf, hookah in 34 and 53, bed and
water in 14, gurney in 13, portraits in 7); the Watson walk-cycle redraw loads and
animates in Baker Street; the lab close-ups (92-98) are unchanged original
photographs (the tiny hero in them is shown in the original too).

## Second pass (natural play past Wiggins)

Pack: it12 backgrounds + p3c7 sprite layers (rebuilt `work/playtest/story-setup/pack`; p3c7 differs from p3c6 only in the 20 frames of the scene 67 animation). Same engine.

### The Wiggins block, found

Not a bug and not the pack (same without it). The stuck point was hotspot positions and story order, read from the room file (`work/extract/rooms/scene_01/metadata.json`):

1. **Look at the scarf** (238,310), **then Look at the kiosk** (60,250). Only then does a hidden object `Wigg` (Wiggins, "Wake") become clickable, at native (102,265)-(153,359), i.e. the red lower part of the stall, not where the dark figure seems to be.
2. **Wake** him (`01IWAKE` plays), then he stands by Watson. His verbs are Look and **Talk**, at about (246,280).
3. Talk topics 1 and 2 (the topic box is drawn near the speaker; first line at about y=172). Wiggins ends up holding the scarf and the fence scarf is gone (story state works). The door of 221B then offers **Open** (it needs the Wiggins flag) and leads into scene 2.
4. **The map hides most icons off screen**: it is 1280x960 and scrolls when the mouse touches an edge. After the Wiggins talk the Scotland Yard icon is already unlocked (flags 1 and 4 were set at the start), at map (160,612); scroll to the bottom-left, hover, click.

### Played naturally in pass 2

| Step | Result |
|---|---|
| Baker Street: Look scarf and kiosk, Wake, Talk x2 | works; scarf moves to Wiggins; description and dialogue boxes readable |
| Map to Scotland Yard (scene 4) | works; icon tooltip, old photograph close-up, arrival |
| Scotland Yard: Talk to the constable (Burn04a), Look at Augie | works; the grey-coated man leaves after the talk; signs legible. Augie never offered Talk in 7 probes (Holmes's cards scene is later) |
| Diogenes Club exterior (6) via the map | **flag edited**: the map did not show Diogenes Club or St Bart's (they unlock after story steps I could not find: the constable had only one topic). I set flags 6 and 13 in a copy of the save (flags are the last 3,200 bytes of the gunzipped save) and clicked them on the map. Damage, fire wagon, debris, torches and the constable are all there; Daley's talk topic reads correctly |
| St Bart's entrance hall (13) via the map | matron at her desk, patient on the gurney, two people on the balcony, MORGUE sign legible, dialogue "Matron, might I look in on one of your recent arrivals" and the Watson line display correctly |
| Inventory | opens from the verb menu, items render (coins, card, pipe, photograph, papers), closes on an outside click |

Not reached: morgue and ward, the signet ring, the Club interior, the lab analysis and Holmes's part (the whole chain needs about 40 more scripted puzzle steps at 40-100 s each; each costs a full dialogue replay because saves were slot-limited), and the **journal**, which is only reachable through Watson's verb menu and the hero here *is* Watson.

### Where pass 2 stopped: the St Bart's matron

The matron chain runs (topics in order, text readable): recent arrivals, "My name is John Watson. I once worked here", the Army Medical Department line, then topic 2 (see Mycroft Holmes) and the "entreat you" line. After that the menu offers only the first topics again (greyed) and the doors to the ward and morgue do not open (the hero does not walk; Look describes the hallway only). The walkthrough's next topic, Dr McCabe, never appeared in 14 tries, including after Looking at the register, the patient on the gurney, the balcony and the matron herself. Keys (number, arrow) are ignored by the talk menu under the hook, so a hidden third topic cannot be reached by scrolling or numbering. Likely causes, not checked: the topic is gated by a flag set elsewhere (for example the first visit to the Club, which I skipped by editing the map flags), or the menu has more topics than the two-line box shows. A second pass should read the matron's talk file (`Matr13a.tlk` in `TALK.LIB`) for the flag, or reach St Bart's after a real Club visit.

Tip for talk menus: the box is anchored near the speaker and its bottom row is at native y about 176, so `click 350 176` picks the newest topic.

### Pass 2 findings

| # | Where | What | Sev | Evidence (`work/playtest/story-2/keep/`) | Owner | Linear |
|---|---|---|---|---|---|---|
| F10 | Everywhere, default options | "Voices On" with no voice data: **no dialogue text appears at all**; talk scenes (the Wiggins wake, constable, cutscenes) run silently and nothing says why. With Voices Off (or `speech_mute=true`) text windows appear. A player without speech files sees mute conversations | medium | `dialogue_text.jpg` (voices off); mute case is in the run logs only | Phase 4 / release config | LMY-88 |
| F11 | Idle vs talk/walk poses | confirms F3: in Baker Street the hero is photoreal in talk and walk poses and pixelated when idle, and NPCs (Wiggins, Augie, matron, patient, balcony visitors) are all low-res | (F3) | `wiggins_scarf.jpg`, `bart_matron.jpg` | Phase 3 | LMY-83 |

Counts after pass 2: high 0, medium 4 (Phase 2: 2, Phase 3: 1, Phase 4: 1), low 6 (F4-F9). The Scotland Yard sign lettering looked mangled but is the same ornate font in the unpatched game (`keep/sign_pack_vs_orig.jpg`): not a finding; the redraw keeps it legible and unchanged.

### Notes for later passes

- `map.txt` (in `WALK.LIB`, extract with `strings` or the Python in this pass) is the authority for scene names, so the story guide's room numbers need one more look: 6 Diogenes Club exterior, 7 entrance hall, 8 inside the Club, 9 **Strangers Room**, 10 Mycroft's flat (the Dorchester Arms), 13 St Bart's, 14 patient ward, 15 morgue, 16 Dewar's lab, 17 Old Sherman's, 18 Cleopatra's Needle, 20 Ministry of Defence, 26 St Bernard's Billiard Academy, 29/30 St James Park, 34/35 Neville's Baths, 36 Spitalfields (37 greengrocer, 38 phrenologist, 39 Ratchet house), 48 Croydon, 52/53 Weary Punt and opium den. In the opening state scene 9 (the Strangers Room) is shown intact in the original and in the redraw; the guide says it is wrecked and dark. I could not tell whether that changes with the story (bomb) or comes from objects, so the earlier correction about scene 9 should be treated as unverified.
- `tools/playtest_exits.py N...` prints a room's exit zones; exits covered by objects must be clicked at a free point (Scotland Yard's right-edge exit needs y<238, Diogenes's bottom-left needs y>446).
- Probing a hotspot's verbs: `rclick X Y`, `verb Zzz` fails and prints the menu. The `tools/playtest_story_gen.py` helpers build talk/save macros.
- Saves from this pass (not committed): `work/playtest/story-saves/{woke,talked,yard,yard_flags,club}.000`.

## Third pass: the gates decoded, morgue and ward played

`tools/playtest_talk.py NAME.tlk` decodes any talk file in `TALK.LIB` using the engine's own format (`Statement::load`, `Talk::cmdSetFlag`): each topic's required flags (positive = set, negative = clear), flags it sets, and flags its reply script sets. Flag 76 is "player is Holmes" (clear for Watson). Flags 1..N below 100 are map icons: flag *n* shows the map location of scene *n*.

| Gate | Where it comes from |
|---|---|
| Wiggins hotspot, Wake | Look at the scarf (flag 399), then the kiosk (398); object `Wigg` |
| Augie's Talk verb | only after the constable chat sends the mark away (person `Trim04a` is hidden from the verb pick until then) |
| Diogenes Club and St Bart's on the map (flags 6, 13) | `BURN04A.TLK` #5 (constable, "explosion in Pall Mall"), which needs 1468 (#4, "let me pass") and 1476 (`TRIM04A.TLK` #4, Augie, half-crown). Chain: constable #1 (1466) > Augie #1, #2, #3 (1475), #4 (1476) > constable #3 (1467) "young woman", #4 (1468) > #5 |
| Matron's "Dr. McCabe" topic (`MATR13A.TLK` #6) | needs 326, 1107 and not 1504. 326 is set by `PAT113A.TLK` #2 (gurney patient, "Is the new patient ward far from here?"), which needs 327 (Look at a directional sign, `signs1`) and 1437 (patient #1). The patient is only a person (talkable) after Look at the gurney (`GURN13I.TLK` sets 324). 1107 comes from matron #5 (Mycroft), which needs 1103 (#2) and 1105 (#4) |
| Morgue door | `Out1` "Enter", opens only after McCabe topic |
| McCabe's "circuitous passage" (`MCCA15A.TLK` #5) | needs 1504 (his #1) and not 1574; it removes `Exitcover1` from the morgue's left exit to the ward |

Result of the third pass:

- The matron mystery was **not a UI bug**. The talk menu hides topics whose flags are not set, and when there are more rows than the box holds it scrolls (a small arrow appears at its lower right edge, seen in the runs; I did not click it). The earlier "stuck" menu simply lacked the flag 326 chain above.
- **Played naturally** (from the flag-edited map unlock of flags 6 and 13): St Bart's hall, Look at signs, balcony and gurney, patient talk, the matron chain to "Dr. McCabe", the morgue (scene 15: McCabe, body under a sheet, steel drawers, wooden cabinet, instrument table; all present), McCabe's topics, then the left exit into the **patient ward (scene 14)**, where the entry conversation plays and the sister and patients stand where the guide says.
- **Scotland Yard unlock chain**: Augie's topics #1 to #4 and the constable's #1 to #4 were played naturally. The constable then patrols the archway, so his Talk hotspot moves; the last topic (#5, which sets flags 6 and 13) was not reached by script in 4 tries. Not a bug: it needs a click where he stands at that moment.
- Scripted-click lesson: the talk box is anchored near the speaker; read its row from a dump before clicking (matron about y 168-176, Augie 201, constable 205 at the door and about 200 when he stands back, gurney patient 165, McCabe 135 for the first topic and about 125 for the second).
- Still not reached: the signet ring (Mycroft's ward), the Club interior (needs the ring), the 221B lab and Holmes's half of the story, and the journal.
- New findings: none beyond F1 to F10 (the pixelated NPCs McCabe, the sister and the matron against photoreal rooms are F3 again).

## Fourth pass: signet ring, Club interior, Act 1 partly played

Played naturally from the Scotland Yard chain on: constable topics 1-5 and Augie topics 1-4 (flags 6 and 13 now come from play; the constable patrols, so the click has to land while his hotspot is at the door, about 300 frames after arriving); Daley #1 (flags 77, 289); St Bart's looks and talks, McCabe, the "circuitous passage" topic, ward; Grace #1, Mycroft #1-2, Look at Mycroft (removes the `Hidden` cover), night-table Examine (1893), Grace "fetch water", ring **Remove** gives the signet ring (inventory icon renders). At the Club: Daley **Show** (right-click Daley > Inventory > right-click the ring > Show > click Daley; canim `06WRING`, flag 85) lets Watson into the Club entrance hall (scene 7); Examine of the snuff box (612,436) works; the archway has verb Enter into the lounge (scene 8, dark ruin as decided); Examine then Touch (after about 400 frames) on the overturned clock plays `08WCLCK2` and adds an inventory item; leaving through scene 7's left exit returns to the exterior with a scripted exchange. Forbes did not throw Watson out in this run.

Occlusion (user report, LMY-90): pale halos beside the hero's legs also seen in scenes 6, 7 and 8 (`work/playtest/story-2/keep/`, frames of this pass were not kept); scene list so far 1, 4, 6, 7, 8, 13, 14, 15.

Not reached: the Stranger's Room (lantern), the 221B lab analysis, Holmes's half, the journal. Usage limit hit while walking from the Club to 221B (save `work/playtest/story-saves/club8.000` is in the Club hall, scene 7; saves for each gate are alongside).

## Fifth pass: back to 221B, Holmes's door, the lab close-up (pack p3c10)

Pack: `generated/playable-overrides-2x-sprites-p3c10` used directly (it is a full pack: it13 backgrounds plus the re-matted heroes), same engine. Evidence in `work/playtest/story-3/` (dumps under `*/dumps/`), saves `work/playtest/story-saves/{home221,face221}.000` (not committed). No save was edited.

Played naturally from `club8.000` (Club hall): Club exit to the exterior (scene 6, Daley menu readable), map to Baker Street, 221B door (scene 2). Then:

- Scene 2: bedroom door has Look and **Knock**; Knock gives "What is it, Doctor?" and makes the person hotspot Holmes (`Holm02a`) Talkable; Holmes stays behind the door. Topics shown with the current flags: #1, #3 (and #8); text boxes readable; replies need a click each and the topic box is anchored near the hero, so rows move (a click outside closes it).
- Holmes's later topics are gated by flags I had not set: #4 and #10 need flag 82 and #5 needs 80, both set only by Daley (`DALE06A.TLK` #3 and #5) and only while the signet ring has *not* been shown (flag 85 must be clear). #2 needs 987, which no talk file sets. This is original game logic, not a remaster fault, but it means a player who shows the ring first cannot get these topics; unverified whether the original has another route.
- The **clock face** is a separate pickup in the lounge (scene 8): Look at the debris plays `08WMATC2` (Watson strikes a match, "residue reminds me of some bad business I saw in the army"), after about 1,000 frames the hotspot gains **Pick Up**, which cuts to the exterior and puts a "Clock Face" in the inventory (icon renders). Note the earlier pass's "Touch on the clock" (flag 117) is not that item.
- 221B lab table (`LabW`, Look/Use): item verb **Analyse** (right-click table > Inventory > right-click Clock Face > Analyse > click the table; the harness `verb` command cannot see this item menu, click the entry) opens the lab close-up (scene 92) with Watson's hint line ("warm a sample in a sulfide bath ..."). The close-up is the unchanged original photograph (bars, no remaster).
- The lab is a pick-and-use puzzle (scraper, beakers, bottles, burner). Scripted click pairs (item then target) changed nothing in 4 attempts (menu mode 20); the hand-over trigger (`BOOM92D.TLK`, the only setter of flag 76) was not reached. So **Holmes's half and the Stranger's Room (lantern; the lantern itself lies in scene 8's right-hand wreckage) were not reached**.

Checked and fine in this pass: scene 8 stays a dark ruin with the Stranger's Room part (right of the lounge) dark; the clock, fallen debris and chain are recognisable and under their hotspots; description and dialogue boxes in 6, 8, 2 are legible; Watson walks behind the pillar in scene 8 correctly occluded (`story-3/d5/dumps/after.png`); no heroes cut wrongly in 2, 6, 8 (`b3/dumps/k2.png`, `a2/dumps/c.png`). 221B (scene 2) rooms and the lab table items are in place.

Findings: none new. F3 again: idle and kneeling (`08WMATC2`) Watson is the low-res cut-out against photoreal rooms (`story-3/d5/dumps/look.png`, `e1/dumps/inv2.png`). Open items are the occlusion LMY-89 room-46 camera (not visited) and everything after the lab.

Hand-over for the next pass: start from `face221.000` (221B, Clock Face in inventory). Solve the scene 92 puzzle: read `work/extract/rooms/scene_92/metadata.json` (uses: scraper on `92clock`, bottles Toggle, beakers, matches on burner; `92011G` runs `Cboom92d` then scene 83) and find how the engine takes a Toggle pick-up (likely press and drag, or a different mouse mode), then play Holmes's half; for the Stranger's Room, Pick Up the Bull's Eye Lantern (scene 8, around (985,317)) and use Illuminate on the wreckage (`wreckage4`).

## Sixth pass: lab solved, Holmes takes over (pack p3c11)

Pack `generated/playable-overrides-2x-sprites-p3c11`. Engine: the phase-4 build
`966b5d62a` plus two script commands, `down X Y` and `up X Y`
(`tools/playtest_scripts/engine-down-up.patch`; local binary
`work/engine/p4-tests/frozen/scummvm-phase4-haze2-downup`, pass it with
`--engine`). No save was edited. Disk was under 15 GB throughout, so runs were
kept small and scratch dumps deleted.

**Lab puzzle (scene 92), solved.** The lab is drag and drop: press on an item,
release on its target. A scripted `click` presses and releases in one place, so
it could never work. Drags (screen coordinates): scraper (490,430) to clock face
(168,427); sodium sulphate (39,227) to beaker (355,275); distilled water
(484,350) to beaker; matches (244,380) to burner (357,400). Then the cutscene
(scene 83) runs and Holmes has control in 221B, with Watson seated at the table
(`tools/playtest_scripts/story4_lab_handover.txt`, from `face221.000`).

**Holmes's half, as far as played.** 221B front door to Baker Street (Holmes and
Watson), map (Scotland Yard, St Bart's, Diogenes Club, Baker Street), Diogenes
Club exterior, Scotland Yard street
(`story4_yard_as_holmes.txt`). Saves:
`work/playtest/story-saves/{holmes221,holmes_street,holmes_yard}.000`.

**Not reached: the lantern and the Stranger's Room.** Forbes keeps Holmes out of
the Club until he is shown a `permission` item (`Forb06a`, Show, flag 94). The
item looks to come from scene 5 (hidden object `Permission`), the Yard
interior (unverified). The constable lets Holmes in after Augie's topics
(`TRIM04A.TLK` #6, #7, #8: flags 1477, 1478, then a card trick that should set
305) and then his own (`BURN04A.TLK` #6, #7, #8, #9: 1470, 1471, 1004). Only
Augie's first topic was reached. Mycroft's flat, Lord Lawton's and room 46
(LMY-89) were not visited.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-4/keep/`) | Linear |
|---|---|---|---|---|---|
| F12 | Room 6 as Holmes; also 7, 11, 15, 17, 22, 31, 39, 44, 73 | Plates are built with all story flags off, so flag-gated objects are painted into the background and never go away. Room 6: the fire wagon stays and Watson stands on it. Others (from images, not seen in game): door with axe, book, covered body, papers, sheet music, side-table object, closed cabinet, register item, a person | high | `club6_holmes.png` vs `club6_holmes_nopack.png`; `gated0.jpg`, `gated1.jpg`; script `../gated.py` | LMY-94 |
| F13 | Room 6 | The redraw adds charred beams and glass across the entrance steps that the original and the redraw input lack | low | same pair | LMY-95 |

Counts, new this pass: high 1, low 1.

Known items seen again: low-res idle and NPC figures (F3: Holmes standing in
221B, Forbes, the constable, Augie, the kiosk man); the two pairs of boots and
lamp speckle on Baker Street (F4, LMY-84).

Checked and fine: the hand-over and its cutscene; the lab close-up and its
labels' positions; all lab items answer under their hotspots; 221B front door
and both halves of the room; inventory icons (calling card readable, clock face,
ring); map icons and tooltips; Scotland Yard signs match the original (they are
as hard to read there); Baker Street headline readable.

Hand-over for the next pass: load `holmes_yard.000` with the patched engine.
Talk to Augie (about (32,270), first topic row about (125,205)), finish the
chain above into the Yard, take the permission item, show it to Forbes, then in
scene 8 pick up the Bull's Eye Lantern and use Illuminate on `wreckage4`. Check
LMY-94's other rooms as you reach them (7 first, then 15).

## Seventh pass: the Yard, the permission slip, the Club and the lantern (pack it14)

Pack `generated/playable-overrides-2x-sprites-it14`, engine
`scummvm-phase4-haze2-downup`, `--text`. Started from `holmes_yard.000`. No save
flag was edited. Evidence in `work/playtest/story-5/keep/`, saves in
`work/playtest/story-saves/` (neither committed). This pass ran well past its
context budget, so it stopped at the chain puzzle.

**Reached, all through the game's own gates:**

1. Augie's Holmes topics. The second leads into the three-card game (scene 81):
   click the coin or wait, then **click the dealer's hand** (about (379,175));
   Holmes catches the cheat (flag 305).
2. The constable's four Holmes topics, which let Holmes into the Yard (scene 5).
3. In the Yard: Look at Lestrade, both libraries, the prisoner, the evidence
   chest and Gregson; sergeant (word with Lestrade, then when available); Watson
   (diagnosing from ravings); sergeant (prisoner is ill, then Encyclopaedia);
   Lestrade, two topics. This gives the permission slip.
4. Club exterior: **Show** the slip to Forbes, then his "go in now" topic. Holmes
   is in the hall (scene 7) and the lounge (scene 8).
5. The Bull's Eye Lantern is **not** lying in room 8 at the start. It is in the
   221B roll-top desk (scene 2: Open the desk, then Pick Up). The room 8 object
   at (985,317) is presumably where it sits after Illuminate (unverified).
6. Back in room 8 with the lantern. **Not done:** Illuminate. `wreckage4` stays
   hidden until the beam is dislodged with the chain (`Free` the chain, then
   `Dislodge` on the beam, scene 8 object `Reckage`), and Forbes refuses to let
   Holmes touch the chain.

**Not reached:** Mycroft's flat, Lord Lawton's, room 46 (LMY-89), room 15
(LMY-96), the Stranger's Room lit by the lantern.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-5/keep/`) | Linear |
|---|---|---|---|---|---|
| F14 | Scene 81, card game | The police sign is replaced by invented card-room lettering; the card panel is painted into the background under the live sprites | high | `monte81.png`, `s81_orig_vs_pack.png`, `s81_plate.png` | LMY-97 |
| F15 | Inventory, any room | The item verb popup and hover names are drawn under the hi-res icons, so the verb cannot be read; correct with `--no-pack` | high | `item_menu_under_icon.png`, `item_menu_nopack.png` | LMY-98 |
| F16 | Room 7 | Bright, with chandelier candles and bar lamps lit; the original is a dim ruin with them out. Portraits read as modern photographs | medium | `hall7_pack.png`, `hall7_nopack.png` | LMY-99 |
| F17 | Room 8 | Fallen chandelier and round table missing before the fireplace (hotspots remain); the geometry warp slants the hanging chain, a puzzle object | medium | `lounge8_chain_pack.png`, `lounge8_chain_nopack.png` | LMY-100 |
| (known) | London map | Besides modern buildings, the redraw has motor cars, a double-decker bus and motor boats | high | `map_modern_vehicles.png`, `map_nopack.png` | LMY-82 (comment) |

Counts, new this pass: high 2, medium 2.

Gated plates (LMY-94): room 6 as Holmes no longer shows the fire wagon
(`club6_it14.png`). Room 7's door with the axe matches the original. Rooms 5 and
2 looked right. No other it14 cleaned room was visited.

Seen again: low-res idle and NPC figures (F3; the whole Yard is full of them),
the boot props on Baker Street (F4, LMY-84). Room 8's lounge stays dark; its
right-hand ruin is brighter than the 1996 art (noted in LMY-100 for LMY-77).

Saves, each at a gate: `augie6` (before Augie's second topic), `yard305` (cheat
caught), `burn7`, `station5` (inside the Yard), `y_perm` (slip held), `lantern`
(221B, lantern held), `lantern_h7` (Club hall), `lantern_l8` (lounge, lantern
held).

Hand-over for the next pass: load `lantern_l8.000` with the `-invmenu` engine
(below). Forbes must be distracted before the chain can be freed. The talk gates are in
`FORB07A/FORB08A.TLK` and `WATS07A/WATS08A.TLK` (decode with
`tools/playtest_talk.py`): `WATS07A` #5 asks Watson to distract him and needs
flag 106, from #4, which needs 101 from Forbes's hall topics `FORB07A` #1-#3.
Then `Free` the chain (screen (314,200) after loading), `Dislodge` it on the
beam, and use **Illuminate** from the lantern's item menu with the first
right-click on the wreckage. After the Club: Mycroft's flat, Lord Lawton's,
room 46 (LMY-89), room 15 (LMY-96).

Scripting lessons:

- The Options menu and the save list are placed relative to the right-click.
  Right-click (400,420): Save is at (400,306), slot 1 at (240,291) when the menu
  clamps; right-click (420,345): (420,282) and (270,267). A failed save raises no
  error, so compare the file with the input save.
- Talk advance clicks must land on nothing: a click on a floor hotspot after the
  talk opens a description and `waitidle` times out.
- The lantern is on the inventory's second page (click the down arrow twice).
  Item verbs offered depend on the object first right-clicked.
- Set flags are not shown anywhere, so check progress by reopening the talk menu.

## F15 fixed (LMY-98): use the `-invmenu` engine

Later play-tests use
`work/engine/p4-tests/frozen/scummvm-phase4-haze2-downup-invmenu`
(`--engine`; the tool's default is still the older haze2 build). It is fork
branch `claude/sherlock-engine-phase4` at `a3d0d0386` plus
`tools/playtest_scripts/engine-down-up.patch` (apply with
`patch -p0 engines/sherlock/tattoo/tattoo_playtest.cpp`; not committed in the
fork), built with `--disable-all-engines --enable-engine=sherlock
--enable-freetype2 --disable-debug --enable-release`.

- The hi-res icons were composited last. They are now skipped under the verb
  menu and under bitmap-font hover names, and TTF text is drawn after them.
- Also fixed: in scrolled rooms (room 8, scroll 349) the hi-res icons were drawn
  off to the right of the inventory window, which kept its low-res icons.
- Checked with `tools/playtest_scripts/inventory_layering.txt` on `lantern_l8`
  (and a lantern verb menu on page 2) against `--no-pack`; smoke 80/80 with
  it14. Pass `--pack` as an absolute path: the engine runs from the run folder,
  so a relative path silently loads no pack.
- Still open, older than this fix: with a TTF font the inventory shows no hover
  name at all.

## Eighth pass: Forbes distracted, the chain, the beam and Illuminate (pack it14)

Pack `generated/playable-overrides-2x-sprites-it14`, engine
`scummvm-phase4-haze2-downup-invmenu`, `--text`. Started from `lantern_h7.000`
(Club hall, lantern held), since the distraction starts in the hall. No save
flag was edited. Evidence in `work/playtest/story-6/keep/`, saves in
`work/playtest/story-saves/p8_*.000` (neither committed).

**Played, all through the game's own gates** (flag numbers from the save):

1. Hall (scene 7): **Open** the cloakroom door (565). Forbes, three topics (99,
   100, 101). Watson: "too eager" (106), "will you distract him?" (107).
2. Lounge (scene 8): Forbes, first topic (547). Watson: "Forbes truly is a
   dunce" (557), "feline orbs" (555). **Sift** the wreckage (573). **Shift** the
   beam (574). Watson: "carry on" (559), "might I have a word?" (564),
   "embalmed armadillo" (561). The last is the sign: Forbes and Watson leave.
3. **Free** the chain (it goes to the inventory). **Dislodge** it on the beam,
   then click the beam (2017). `wreckage4` appears.
4. **Illuminate** `wreckage4` with the Bull's Eye Lantern: Holmes reports a
   metallic glint under the impassable pile. Goal reached.

**Not reached:** Mycroft's flat, Lord Lawton's, room 46 (LMY-89), room 15
(LMY-96). The map has only Baker Street, the Yard, St Bart's and the Club.
Mycroft's flat (flag 10) is set by `MATR13A.TLK` #12 (needs 315, "this receipt
is in order") or `WATS14A.TLK` #1 (needs 1457).

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-6/keep/`) | Linear |
|---|---|---|---|---|---|
| F18 | Inventory, using an item verb | The window closes but its hi-res icons stay over the room until the next click, and the "Dislodge Wreckage with Chain" prompt does not show. Clean without the pack | high (engine) | `inv_icons_stuck_pack.png`, `_nopack.png` | LMY-102 |
| F19 | Room 7, cloakroom door | Opening it changes nothing: the closed door and axe are in the plate; the original shows an open doorway | high | `hall7_opened_pack.png`, `_nopack.png` | LMY-103 |
| F20 | Room 8, freeing the chain | The round table is missing from the plate, so Holmes hovers in mid-air in `08HCHAIN` (consequence of F17) | high | `chain_canim_pack.png`, `_nopack.png` | LMY-100 |
| F21 | Room 8, right-hand ruin | The Strangers' Room side is in full evening light; the original is nearly black, so the lantern looks pointless | high | `wreck_before_light_*.png`, `illuminate_*.png` | LMY-100 |
| F22 | Room 8, beside the beam | The dark recess sprite reads as a flat, hard-edged black patch on the brighter redraw | low | `illuminate_pack.png` | LMY-100 |
| F23 | Room 8, left pillar | Holmes at (538,351) is drawn over the pedestal he stands behind (not confirmed: no overlap without the pack) | low | `pillar_samepos_*.png` | LMY-89 |

Counts, new this pass: high 4, low 2.

Gated plates: only rooms 7 and 8 were seen; see F19. The LMY-98 fix holds: the
item verb menu reads above the icons. Seen again: low-res cut-outs (F3), the
slanted chain (F17).

Scripting lessons:

- A run that replays a long talk chain exceeds the 120 s default shell timeout.
  Save after each gate and check the flag in the save (last 3,200 bytes of the
  gunzipped file, one byte per flag). `work/playtest/story-6/{r.sh,s.sh,mk.py}`
  do this (local, not committed).
- Long topic lists scroll: click the lower arrow (about (489,190) in room 8).
- Hotspots with a sprite are hit-tested by pixel: if a box under it answers,
  probe a few points and dump the menu. The beam is at room (1035,308); the
  chain's **Free** is at screen (408,180) after one walk right.
- Item use is two steps: right-click the target, Inventory, right-click the
  item, click the verb, **then click the target again**.
- The inventory window opens where you right-clicked, so page and item
  positions move with it.

Hand-over for the next pass: `p8_lit.000` (lounge, after Illuminate). Earlier
gates: `p8_door`, `p8_107` (hall), `p8_561` (Forbes gone), `p8_free` (chain
held), `p8_2017` (beam down). Next: leave the Club, then find the St Bart's
receipt (flag 315) or the ward topic (1457) to open Mycroft's flat. Decode the
files before clicking. Then Lord Lawton's, room 46, room 15.

## Ninth pass: out of the Club, the matron, Mycroft's flat unlocked (pack it14)

Pack `generated/playable-overrides-2x-sprites-it14`, engine
`scummvm-phase4-haze2-downup-invmenu`, `--text`. Started from `p8_lit.000`. No
save flag was edited. One step used `--no-pack`: leaving the Club (see F24).
Evidence in `work/playtest/story-7/keep/`, saves in
`work/playtest/story-saves/p9_*.000` (neither committed).

**Played, all through the game's own gates:** Club to the map to St Bart's as
Holmes, then:

1. Matron, "see my brother" (313) and "guided by prejudice" (1440); Watson,
   "dessicated old bat" (1111); matron, "visit the Coroner" (1112).
2. **Look** at the balcony patients (293), then **Examine** the gurney patient
   (306); matron, "pestiferous hall" (307).
3. Watson, "epidemic" (1439). **Present** the permission slip to the matron
   (1108); matron, "civil manner" (1109); Watson, "gruesome method" (292).
4. Gurney patient, "if I pushed your gurney" (329), then **Move** him. The
   matron leaves and Holmes ends up in the morgue (311, 1113).
5. McCabe's two topics (he refuses the passage). Back to the hall, matron,
   "we are going inside" (1114), then **Enter** the ward arch.
6. Ward: Mycroft, "keeping well" (1449) and "what do you have for me" (1457);
   Watson, "home is where the heart is". **Flag 10: Mycroft's flat is on the
   map.** Save `p9_flat.000`.

**Not reached:** Mycroft's flat itself, Lord Lawton's, room 46.

| # | Room / story point | What is wrong | Sev | Evidence | Linear |
|---|---|---|---|---|---|
| F24 | Room 8, left exit | With the pack, some clicks walk Holmes off screen without changing room; without it they leave. `click 25 380` from scroll 0 works with the pack | high (engine) | repro in LMY-104 | LMY-104 |
| F25 | Room 14, traction bed | Object `Whit14a2` is drawn as an opaque rectangle with a mismatched background (seen with Mycroft's talk menu open); clean without the pack | high | `ward_traction_*.png` | LMY-105 |
| (known) | Room 15 | The white sheet is a flat hard-edged slab | high | `morgue15_pack.png` | LMY-96 |

Counts, new this pass: high 2.

Scripting lessons:

- An exit only triggers if the room x (screen x + scroll) is inside the exit
  rect and no object is under the pointer.
- `s.sh` advance clicks at (330,30) land on the St Bart's balcony; set
  `ADVPT="330 12"`.
- A failed save leaves the input save in the slot, so check the flags after
  copying it.
- Many gates are not talk topics (Look, Examine, Present, Move). When no talk
  file sets a flag, search the rooms' `metadata.json` for `look_flag` and
  `uses`.
- The St Bart's map icon appears with the map scrolled right and up, at about
  (190,308).

## Tenth pass: St Bart's to the Dorchester Arms; the hero walk frames (pack it16)

Pack `generated/playable-overrides-2x-sprites-it16`, engine
`scummvm-phase4-menubg`, `--text`. Started from `p9_flat.000` (St Bart's ward).
No save flag was edited. Evidence in `work/playtest/story-7/keep/`, saves
`work/playtest/story-saves/p10_*.000` (neither committed).

**Played, all through the game's own gates:**

1. Ward: **Open** the right-hand door; after the animation and talk, Holmes is
   in the hall (scene 13, `p10_hall`).
2. Hall "To the City"; the map has Baker Street, Mycroft's flat, the Club, the
   Yard and St Bart's.
3. Mycroft's flat is scene 10, the Dorchester Arms street (`p10_arms`).
4. Doorman Colleran: "What is your name" (1204, `p10_c1`), "I can be trusted
   upstairs" (1205, `p10_c2`). Talk to the man by the cab (328, `p10_c3`).

**Not reached:** inside Mycroft's flat (bookcase, Bible, desk), Lord Lawton's,
room 46, Pratt's loft, the Billiard Academy, Neville's Baths, St James Park.
The pass went to tracing the walk frames after the user spotted Watson in a
walking pose while standing.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-7/keep/`) | Linear |
|---|---|---|---|---|---|
| F26 | Any room, both heroes | Walk redraws ignore the 1996 pose: walking away shows their faces (`SVGAWALK`/`WATSON` frames 0-11, Holmes also 12-23); stop runs 60-73 front-on; after any walk the legs stay mid-stride (74-94). In every pack since p3c1 | urgent | `walk_away_pack_vs_orig.png`, `watson_idle_pack_vs_orig.png`, `watson_walkset_stop_sheet.png`, `holmes_walk_stops.png`, `watson_walk_loops.png` | LMY-120 |
| F27 | Room 14, ward door | Two modern wall switch plates and a lever handle that the original does not have | medium | `ward_door_pack_vs_orig.png` | LMY-121 |

Counts, new this pass: urgent 1, medium 1.

Re-checked: the room 14 traction bed is now drawn correctly (LMY-105). Rooms 7,
8, 46 and LMY-103 were not visited. The Dorchester Arms redraw keeps the sign;
it is a warmer evening than the 1996 grey night (not filed). Seen again: low-res
nurse and balcony figures (F3), the modern map (LMY-82).

Why earlier passes missed F26: dumps were taken at rest in crowded rooms and
compared for backgrounds. From now on compare hero pose against `--no-pack`
after a walk.

Hand-over for the next pass: load `p10_c3.000`. Watson (screen about (118,330))
"something particular about that driver" (sets 331), then Watson "learned
anything" (1228). Colleran "my brother was injured" needs 1207 and 1228; 1207
comes from "Could we go in now" (`coll10b.TLK` #5), which needs 1203. No talk
file sets 1203, so look for a Look/Examine gate (rooms' object `look_flag` or
`uses`). `TALL10A.TLK` #1 (Constable Tallboy) follows 1208. Then the flat,
Lord Lawton's, room 46. Local helpers: `work/playtest/story-7/s.sh SAVE STEPS`
(steps as in `story-6/mk.py`), `t.sh` (one talk topic and save), `who.py FLAG`
(talk files that set a flag), `obj.py`.

## Eleventh pass: Mycroft's keys, the doorman, the flat and bedroom (pack it16)

Pack `generated/playable-overrides-2x-sprites-it16`, engine
`scummvm-phase5-smooth` with `SCUMMVM_SHERLOCK_TATTOO_INTERPOLATE=0`, `--text`.
Started from `p10_c3.000`. No save flag was edited. Evidence in
`work/playtest/story-8/keep/`, saves `work/playtest/story-saves/p11_*.000`
(neither committed).

**Played, all through the game's own gates:**

1. The doorman needs Mycroft's keys (flag 1203). Map to St Bart's, ward: **Read**
   the wall paperwork (it covers the receipt), **Take** the receipt (118).
2. Hall: **Give** the receipt to the matron (315), then the new topic "this
   receipt is in order" (1110); she hands over the key ring.
3. Dorchester Arms: **Examine** the plant (1219), **Show** the keys to Colleran,
   "Could we go in now" (1207), Watson about the driver (331). Watson walks off
   behind the cab; talking to Colleran again brings him back. "Learned
   anything" (1228), "my brother was injured" (1208), the constable-driver
   Tallboy (1223), "insure we are not disturbed" (1211), **Open** the door.
4. Flat (scene 11): **Thumb** the bookcase (1232), **Read** the Bible (308).
5. Bedroom (scene 12): **Search** the desk (296), **Move** the candlestick.

**Not reached:** examining or treating the foolscap, Lord Lawton's house, room
46, Pratt's loft, the Billiard Academy, Neville's Baths, St James Park, Dewar's
lab.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-8/keep/`) | Linear |
|---|---|---|---|---|---|
| F28 | Room 12, dispatch case | Not drawn with the pack: its layer is bare desk shadow (recut rejected, old matte shipped). Rooms 3 (newspaper), 43 (reticule), 16 and 52 look the same on a layer sheet, not checked in game | urgent | `bed12_dispatchcase.png`, `rejected_recuts_sheet.png` | LMY-124 |
| F29 | Room 12, desk | After **Move**, a candlestick is still drawn in the old place and the foolscap clue does not appear; the 1996 art shows both changes | urgent | `bed12_candle_moved_pack_vs_orig.png` | LMY-127 |
| F30 | Rooms 11 and 12 | Chandelier and oil-lamp shades ringed with black pixel junk baked into their layers; specks on the water jug | high | `flat11_chandelier_pack_vs_orig.png`, `bed12_lamp.png`, `bed12_jug.png` | LMY-125 |
| F31 | Room 10 | The flowering plant (a clue) lost its flowers and changed urn | medium | `arms_plant_pack_vs_orig.png` | LMY-126 |
| F32 | Rooms 10, 11, 12 | Watson (flat, bedroom) and the doorman mid-talk are 1996 pixel frames | medium | `flat11_pack.png`, `bed12_pack.png` | LMY-60 |

Counts, new this pass: urgent 2, high 1, medium 2.

Story-guide checks: the glass-fronted bookcase, Bible and bureau desk are there
and clickable; people present match the 1996 art. Seen but not filed: the
mantel bust is white marble (1996: dark), the foreground flowers in room 11
changed, the bedroom chart is pseudo-writing. Known and seen again: LMY-120
(heroes stop mid-stride), LMY-121 (ward switches).

Scripting lessons:

- A right-click on empty floor, `verb Inventory`, then right-click the item
  opens its Look/Give/Show menu (`verb` does not see it: click it by position),
  then click the target. The window follows the click point; the lower arrow
  scrolls to page two.
- Wanted flag set by no talk file: search `extracted/rosetattoo/scene_*/
  metadata.json` `uses` (`work/playtest/story-8/gate.py FLAG`).

Hand-over for the next pass: load `p11_desk.000` (bedroom, desk searched;
`rclick 133 242`, `verb Move`, then the foolscap; the water glass by Watson
fills for damp paper). `p11_flat.000` and `p11_bed.000` are earlier gates. Then
Lord Lawton's (find which flag puts it on the map), room 46, Holmes's half.
Helpers in `work/playtest/story-8/`: `s.sh SAVE STEPS`, `gate.py`, `room.py N`
(objects and verbs), `req.py FLAG` (topics needing a flag), `who.py FLAG`.

## Twelfth pass: the video hero cutscenes (pack r2c7)

Pack `generated/playable-overrides-2x-sprites-r2c7` (435 video hero cAnims),
engine `scummvm-phase5-smooth`, interpolation off, 2026-11-30. No save flag was
edited. Two methods: cutscenes triggered in the game and captured with
`dumpframes`, and an offline comparison of pack frames with the 1996 frames.
Evidence (local, not committed): `work/playtest/story-9/keep/`; scripts
`work/playtest/story-9/{cap,strips,packs,heads,white}.py`.

**Played in the game** (from earlier passes' saves): `c001_001` (Baker Street),
`c002_000`, `c002_024` (221B), `c011_000`, `c011_005`, `c011_012` (Mycroft's
flat), `c012_002`, `c012_004`, `c012_006` (bedroom). In the sampled frames there
was one Holmes (the walking sprite is hidden while the cutscene runs), Watson was
not doubled, and scale and position matched the walking sprite, including
animations with a scale value other than 256. The motion followed 1996.
**Not played:** the morgue, Lawton's house and the river rooms (the triggers
tried were not on screen, or the scene jump landed in talk mode or without the
verb); those were checked offline only. No docks beat was reached.

**Offline, all 435:** every animation has all its frames from the video run (no
mix with older frames), and all passed the recorded flicker and crawl gates.
Heads were looked at on 3 frames each; held white items were ranked by script and
the top and name-matched ones looked at on 5 frames each. Short faults between
sampled frames could be missed.

| # | Fault | Keys | Severity | Issue |
|---|---|---|---|---|
| F33 | A white paper clue becomes a second hat in his hand | c012_007, c012_014, c043_002, c043_003, c046_007 | urgent | LMY-141 |
| F34 | A held note, card, photo or paper goes dark or brown, or vanishes | c002_012-015, c002_031, c005_000, c011_013, c011_016, c013_002, c015_010, c016_001, c016_005, c016_007, c018_002, c020_007, c020_008, c022_009, c023_003, c023_006, c025_004, c032_002, c032_003, c032_008, c032_009, c032_011, c042_008, c043_005, c047_004, c051_005, c051_010, c055_015, c061_010 | urgent | LMY-141 |
| F35 | Printed pages go blank (in game: the magazine, c011_005) | c002_000, c011_005, c022_007 | urgent | LMY-141 |
| F36 | Mycroft's mantel bust is erased: a wallpaper-shaped patch (in game) | c011_000, c011_001 | urgent | LMY-141 |
| F37 | Dispatch case looks like a hollow bag when closed, blank sheet inside (in game) | c012_006 | medium | LMY-141 |
| F38 | Deerstalker missing (c001_005 is the 221B entrance; he also looks at the camera) | c001_005, c011_000 | high | LMY-142 |
| F39 | A brimmed hat instead of the deerstalker | c020_007, c037_001, c038_006, c054_006, c055_015 | high | LMY-142 |
| F40 | Face turned to the camera; blue trousers; extra hand; extra floating sheet | c025_004, c025_008; c055_013; c055_015; c032_003 | high | LMY-142 |

**Fix to apply (not applied here):** restore the F33-F36 and F38 folders from
r2c6, list them in `kept_r2c6`, run sidecars and smoke. r2c6 keeps the paper,
bust and magazine print in the cases compared (c012_007, c043_003, c011_000,
c011_005, c012_006) and the hat and back view in c001_005. The other keys were
not compared with r2c6.

Seen, not filed: coat colour differs by room (olive, green, brown, blue-grey).
This comes from the room grade the walking sprite also uses; not checked side by
side in those rooms.

**Verdict:** not ready to ship as it stands. As movement the new cutscenes read
well in play (one Holmes, right place and size, no flicker seen), but 49
of the 435 have a fault (object handled, hat, face or figure), and several
of the lost objects are clues. Restore those from r2c6 before the next snapshot.

## Thirteenth pass: foolscap, parchment, directory, Lawton's door, Silverbridge (pack r2c7)

Pack `generated/playable-overrides-2x-sprites-r2c7` as it stood on 2026-12-01
(hero cutscenes in, NPC cutscenes still being added by another session), engine
`scummvm-phase5-smooth`, interpolation off, `--text`; the lab close-up needs the
drag commands, so scene 94 ran on `scummvm-phase4-haze2-downup-invmenu`. Started
from `p11_desk.000`. No save flag was edited, no scene jump. Evidence in
`work/playtest/story-10/keep/`, saves `work/playtest/story-saves/p12_*.000`,
helper `work/playtest/story-10/s.sh` (= story-8's, on r2c7, `ENGINE=` override),
puzzle order from the 1996 walkthrough in `work/playtest/story-10/walkthrough.md`
(neither committed). Linear: LMY-138.

**Played, all through the game's own gates:**

| Location | Reached naturally | What was checked | Fault |
|---|---|---|---|
| Mycroft's bedroom (12) | yes | **Move** candlestick, **Examine** then **Pick up** the foolscap, **Thumb** dictionary, pen **Test** and **Taste** (its hotspot only answers at (195,236); the window hotspot covers the rest), **Fill** the glass; foolscap **Solve** is a typed cipher (APPLY / WATER / HEAT, flag 299), then **Dunk** it in the glass, **Light** the candlestick, **Heat** the damp paper (video cAnim `12HWARM`, flag 119). The paper reads white in his hand, the flame shows; Watson in the chair is the new art | none (F29/LMY-127 and the room 12 part of F32 are fixed) |
| Mycroft's flat (11) | yes | Bible **Peruse Beg.** then **Pickup** the parchment (`11HBIBLC`, flag 1225); bookcase, chandelier, portraits in place; Watson new art | **F41**: the mantel bust is not drawn |
| Dorchester Arms (10) | yes | door, doorman, cab and plant; sign legible; exit is the bottom-right corner below the cab (632,476) | none |
| Map (100) | yes | Baker Street, Mycroft's flat, the Club, St Bart's, then Lawton, Silverbridge and more after the directory; tooltips readable | LMY-82 (modern boats) seen again |
| 221B (2) | yes | entry cAnim `02HCOFF` (Holmes's tan house coat matches the 1996 frame); lab table **Analyse** parchment | none |
| Lab close-up (94) | yes | drag iodine (246,317) and distilled water (484,350) to the beaker (359,278), matches (244,380) to the burner (352,400), parchment (166,428) to the beaker: "Rice water ... gradually appearing" (flag 867). Labels as in 1996 | **F42**: pale rectangular band behind the steaming beaker |
| 221B desk | yes | Kelly's directory **Peruse** (its hotspot answers only at (247,209)): flags 22, 24, 31 put Lawton, Pratt and Silverbridge on the map | none |
| Lord Lawton's drawing room (22) | yes | **Give** card to Jenkins ("always available at 221B"), Jenkins topic 1 ("I am Sherlock Holmes"); he goes for Lawton, the doors are locked ("Jenkins has the key"), on **Exit** he returns: "Lord Lawton regrets that he is not at home". Lawton himself appears only with flag 2020 (set by `PERU44D`, a later room), as the walkthrough says. Red jeweller's box on the piano, portraits, stair; Holmes correctly behind the piano lid | none |
| Silverbridge drawing room (31) | yes | woman's portrait, toy train and track, hoop, blanket on the floor, peppermint bowl, butler (Hepp31a), Watson; **Look** blanket and portrait, **Pick up** lozenges (flags 122, 1417), butler topic 1 (flags 998, 1398, 2086). The blanket offers only Look so far | none |

All figures in these rooms (Holmes, Watson, Jenkins, the butler, the doorman)
were the new art in the frames looked at; no 1996 figure next to new art was
seen. Dialogue and description boxes were legible throughout.

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-10/keep/`) | Linear |
|---|---|---|---|---|---|
| F41 | Room 11, in normal play | The mantel bust (`Bust1`, a pick-up and move object) is missing with the pack; the 1996 frame of the same save has it. Not the c011_000 video case (F36) | high | `flat11_bust_pack_vs_orig.png`, `flat11_parchment_canim.png` | LMY-145 |
| F42 | Lab close-up 94, parchment analysis | A pale yellow-green box with hard edges stands behind the steaming beaker, and a lighter patch behind the parchment; 1996 has neither | medium | `lab94_band_pack_vs_orig.png`, `lab94_parchment_pack.png`, `lab94_parchment_orig.png` | LMY-146 |

Counts, new this pass: high 1, medium 1.

**Not reached (still open for the play-through):** Pratt's loft and everything
after it in `work/playtest/story-10/walkthrough.md`: St Bart's for Dewar, Dewar's
lab, the telegram and corpse chain (Yard station, morgue, Cleopatra's Needle,
Needham), Rumsey's, Cambridge, Neville's Baths, the Billiard Academy, Lady
Lockridge, the Telegraph and Hemming, Fanshawe and St James Park, Silverbridge's
study, Sherman's, Castle Street, Kensington Palace, Burlington, Croydon, Lloyd-Jones,
Spitalfields, the Ministry, Farthington's, Hargrove, the import/export office,
the Weary Punt and the ending. The play-through is therefore **not complete**;
the list of open faults above covers only the part played.

Scripting lessons (new):

- `mk.py` steps take `X,Y` with a comma; a space makes it fail and the previous
  script runs again silently.
- `s.sh` deletes its run folder first; use a new `RUN=` name for anything to keep.
- In-room text boxes need clicks, but clicks during an exit walk can turn
  Holmes back: after **Exit**, wait for the line, advance, then **Exit** again.
- Map icons are hovered in screen coordinates (0-639); the map scrolls with the
  mouse at an edge (Silverbridge at (160,34) after a right scroll).
- Tiny hotspots (pen, directory) answer only on some pixels; probe with
  `rclick X Y` + `verb Zzz`.

Hand-over for the next pass: load `p12_silv3.000` (Silverbridge, after the
butler). Next: Watson "a child" if offered, then the map to Pratt's loft (flag
24; icon not located yet, scroll the map down/left), Mrs Mason, hat pin, the
bedroom clues; then follow `walkthrough.md`.

## Fourteenth pass: out of Silverbridge's, Pratt's loft, St Bart's, Dewar's lab (pack r2c7)

Same pack as pass 13 (`generated/playable-overrides-2x-sprites-r2c7`, played
2026-12-01/02 while NPC cutscenes were still being added), same engine and
helper (`work/playtest/story-10/s.sh`). Started from `p12_silv3.000`; no save
flag edited, no scene jump. Saves `work/playtest/story-saves/p14_*.000`,
evidence `work/playtest/story-14/keep/`. Linear: LMY-138.

| Location | Reached naturally | What was checked | Fault |
|---|---|---|---|
| Silverbridge drawing room (31) | yes | Watson topics ("a child", the painting); the butler comes in, his topic 2 ("Won't he see us?") ends "May I show you to the door?" (flags 1399, 1496, 2002); then **Open** the double doors leaves to the map. The room has no exit zone and no Exit object: before that topic the doors only bring the butler back ("still here?"). Hoop, train, blanket, portrait, lozenge bowl in place; butler and Watson new art | none |
| Map (100) | yes | Pratt's loft is at screen (60,240) after scrolling to (0,480) (mouse at the bottom edge, then the left edge); Scotland Yard at (160,130) there; St Bart's at (190,304) after a right scroll; Dewar's lab at (560,230) at scroll (640,480); Lawton (103,28), Club (194,388), Mycroft's flat (142,375), Baker Street (293,156) at (0,0) | none new |
| Pratt's loft (24) | yes | Mrs Mason (new art) in the painter's room: easel and canvas, wardrobe, deal table with the hat pin, dust bin, chaise, saddle, mobile, statuette; same layout as the 1996 frame. Her topics 1-5; the bedroom archway and the dust bin stay closed ("highly improper") and the hat pin only offers Look: they open after "Mr. Pratt has been murdered" (flag 1132, from Fleming at Cambridge). The 1996 walkthrough's loft order is therefore later in the game. **Exit** plays her goodbye, then the map | none |
| St Bart's hall (13) | yes | matron at the desk, MORGUE and ward signs legible, mural, balcony | none |
| Patient ward (14) | yes | Mycroft in bed, the sister, Watson, cart; Mycroft topic "what about Professor Dewar?" sets 1450 and map flag 16. Leave by **Open** on the door, then the hall's right edge (625,300) | none |
| Dewar's lab (16) | yes | cold iron stove (no fire): **Touch**, **Open**, then **Peruse** the paper (Holmes takes it, `16HNTAKE`, flags 287, 1276); Dewar (new art) topics 1-3, 5-7, 11 (flags 1278-1284, 1288) | **F43**: the drifting window clouds draw brick and stove-pipe patches |

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-14/keep/`) | Linear |
|---|---|---|---|---|---|
| F43 | Dewar's lab 16, all the time | With the pack the moving cloud objects (`16CLOUD1-3`, maybe `16WINDX`) show chunks of brick wall and a black pipe drifting across the panes, and the top pane row is speckled; 1996 shows plain clouds | high | `lab16_clouds_pack_pack_orig.jpg`, `lab16_clouds_pack.png`, `lab16_orig.png` | LMY-147 |

Counts, new this pass: high 1. Still open from earlier passes: LMY-145 (room 11
bust), LMY-146 (lab 94 band).

**Where it stopped: Lord Lawton.** The telegram at 221B (`ENTR02S` #2) needs
flags 575 (Mason, done), 1398 (done), 1275 and 923. 923 is Lawton's own
topic 1 (`LAWT23A`) in the billiard room (23), where he stands unconditionally;
1275 comes from Dewar's spring analysis (`DEWA16A` #15, needs 1285 and 527) or
`DEWA16V`. Room 23 is behind the drawing room's `LockDoors` (Open, shown while
541 is clear). From `p12_card` (card given) Jenkins topic 2 sends him off and
he does not return while you wait (1500 frames), Listen and Knock change
nothing; from `p12_law` topic 1 ("Fetch Lord Lawton") also sends him away.
Not yet tried: Open on the doors after each of those, leaving and coming back
(pass 13 saw "regrets that he is not at home" on Exit), the Watson link
`WPNO22S`, and whether the telegram has another path. The play-through is
**not complete**; open faults are only those listed in passes 13 and 14.

Scripting lessons (new):

- Long talks run in real time: pass `XARGS="--timeout 900"` and a Bash timeout
  above that, or `playtest_story.py` stops at its 300 s default.
- Talk menus grow upward from a fixed bottom line; each text line is 16 px, and a
  topic that wraps takes two. Read the menu from a dump before picking rows.
- After a talk, `key escape`, wait, click the floor, then `save` with
  `SAVEPT="X Y"` on empty floor (`mk.py` now takes it); otherwise the rclick
  can land on a hotspot and the Options verb is missing.
- `work/playtest/story-10/sets.py FLAG` lists talks that set a flag (fields and
  script flags), `grepq.py REGEX` searches talk text, `talkfull.py` prints whole
  replies.

## Fifteenth pass: Lawton, the spring, the telegram, the Yard and the morgue (pack r2c7)

Pack `generated/playable-overrides-2x-sprites-r2c7` as it stood on 2026-12-02
(after the lab 16, room 11 and lab 94 fixes), engine `scummvm-phase5-smooth`;
the inventory step in the morgue ran on `scummvm-phase4-haze2-downup-invmenu`.
Started from `p14_dewdone.000`; no save flag edited, no scene jump. Saves
`work/playtest/story-saves/p15_*.000`, evidence `work/playtest/story-14/keep/`.
Linear: LMY-138.

**The Lawton gate, solved.** Look at Jenkins (flag 159), then his topic "You've
been having a good run at the table?" (sets 2100; he leaves), then **Exit**:
`ENTR22S` #2 plays, Jenkins announces "Mr. Holmes and Dr. Watson" and Holmes is
in the billiard room (23). Lawton's topic 1 there sets 923. Pass 14's saves
also lacked two telegram gates: 575 (Mrs Mason's first topic was never asked)
and 1275 (the clock spring had not been picked up).

| Location | Reached naturally | What was checked | Fault |
|---|---|---|---|
| Dewar's lab (16) | yes | leave by clicking the free top of the exit zone (500,20); window clouds now plain cloud and roofs in motion | none (F43/LMY-147 looks fixed by eye) |
| Lord Lawton's drawing room (22) | yes | Jenkins as above; piano, settee, portraits, stair; Holmes, Watson, Jenkins new art | none |
| Lawton's billiard room (23) | yes | portrait over the fireplace, case of books, phonograph, billiard table with balls and cue, lamp; Lawton topics 1-2 (923, 924). Doors: **Exit** at (460,140) | none |
| Diogenes Club exterior (6) | yes | soot, blown-out windows, debris lower left, Forbes at the door: still wrecked. Forbes topic 3 ("another look inside") lets Holmes in | none |
| Club hall (7) and lounge (8) | yes | archway **Enter** at the hall's right; the lounge keeps the lit state from pass 8. **Sift** `Wreckage3` (540,300 at scroll 503): `08layh`, the spring (527, 921). Round table and chandelier now present (F17/F20 look fixed). Holmes is not drawn after the dive until he walks, the same in 1996 | none new; F21 (lit Strangers' side, LMY-100) still visible |
| Pratt's loft (24) | yes | Mrs Mason topic 1 (575); leave by **Exit** on the door (50,220) | none |
| Dewar's lab (16) | yes | Dewar "cause of an explosion" (1285), then "analyze this spring" (1275, 1579), `Holmsprg`/`Dewasprg` hand-over | none |
| Baker Street (1) and 221B (2) | yes | **Open** the door: `02HCOFF`, then Mrs Hudson with the telegram, `02HTELE1` (18, 116, 896, 2097). Banner legible. Leaving 221B plays `02HCON` | none |
| Scotland Yard street (4) and Station House (5) | yes | constable "in or out" topic (1473) takes Holmes inside; Lestrade (seated at the centre desk, talk at (223,232)) "details of the corpse" (1326); sergeant, Gregson, Watson, a woman on the bench; Holmes hatless indoors as in 1996 | none |
| St Bart's hall (13) | yes | matron "we are going to the Morgue", then **Enter** the MORGUE arch (220,250); signs legible | **F45** |
| Morgue (15) | yes | two bodies, steel drawers, cabinet, McCabe; **Show** Telegram (inventory page 2) to McCabe, his topics 1-2 (1514, 1515, 1539, 1565) | **F44** |

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-14/keep/`) | Linear |
|---|---|---|---|---|---|
| F44 | Morgue 15, all the time | The sheet hanging off the middle table is redrawn as a huge pale face and torso spilling below the table; 1996 has a plain white drape | high | `morgue15_corpse_pack_orig.jpg` | LMY-149 |
| F45 | St Bart's hall 13, all the time | A black dithered speckle strip down the left pillar's edge beside the PATIENT WARD sign; 1996 is clean | medium | `bart13_pillar_speckle_pack_orig.jpg`, `bart13_hall_pack.png` | LMY-150 |

Counts, new this pass: high 1, medium 1. Not re-checked by eye this pass:
F41 (room 11 bust), F42 (lab 94 band).

**Where it stopped:** the morgue after McCabe's first two topics
(`p15_mcc2.000`). Next per `walkthrough.md`: McCabe "victim's effects", "one
bullet", examine the victim and the cabinet (hat); then Cleopatra's Needle
(flag 18 is set): Roach, the steps with the lantern, Needham. The play-through
is **not complete**.

Scripting lessons (new):

- The Options menu opens centred on the right-click x; `mk.py`'s `save` now
  clicks Save Game at the `SAVEPT` x. Pick a `SAVEPT` on bare floor, away
  from exit zones (room 6's lower left is the city exit).
- Exits covered by objects: click a free point (lab 16 (500,20); Club rooms
  (5,460) and (5,400), then (60,450) in room 6; Yard (634,330)).
- Item use: right-click the target, Inventory, page with the arrow (628,352),
  right-click the item, click the menu entry (Show is about 8 px below the
  item centre), then click the target.
- People drawn as `active_bg_shape` only answer on their body pixels (Lestrade
  (223,232), McCabe (545,280), Lawton (382,200)).

## Sixteenth pass: morgue, Needle, Needham, Rumsey, Cambridge, Pratt's loft, Neville's Baths (pack r2c7)

Same pack, engine and helper as pass 15, played 2026-12-02; item use on the
`-invmenu` engine. Started from `p15_mcc2.000`; no save flag edited, no scene
jump. Saves `work/playtest/story-saves/p16_*.000`, evidence
`work/playtest/story-14/keep/`. Linear: LMY-138.

| Location | Reached naturally | What was checked | Fault |
|---|---|---|---|
| Morgue (15) | yes | McCabe: "examine the body", "victim's effects", "one bullet", "inform me" (1503, 1516, 1517, 1519, 1524); **Examine** and **Smell** the Thames corpse (the sheet turns back, tattoo description); the cabinet answers only after **Show** Permission to McCabe (1296): coat inside, **Look** and **Pick up** the hat (1222, "I'll sign for the hat"). After the examine the F44 drape is replaced and looks right | F44 still before the examine |
| Cleopatra's Needle (18) | yes | bright fog as in 1996, obelisk and sphinx, lamp, gaff hook against the wall, Roach (new art). Roach topic 1, **Show** Telegram (190), "examine the scene" (738), "Lestrade would be stupified", "the crime", "the wherryman" (984); **Look** the stairs (736). Leave by the top-left corner (8,80) | none |
| Scotland Yard (5) | yes | Lestrade "Where can I find this worthy?" (needs 984, sets 19: Needham on the map at (544,106) with the map scrolled to (640,480)) | none |
| Club lounge (8) | yes | the Bull's Eye lantern was left lying here after pass 8's Illuminate (`08LIGHT3`, (472,325) at scroll 521): **Pickup** (818) | none |
| Needham's hovel (19) | yes | **Look** oars, Needham, shoes (1176, 1180, 1181); Needham "the corpse", "army", "river", "the fable", "personal effects"; **Open** and **Rummage** the sea chest, **Examine** the tie (1177, 1179, 1183); Watson "hidey-hole" (1175); Needham "the tie", "a thief"; **Give** the watch on the mantel (1178); "return with us to the Embankment" takes everyone to the Needle (1166, 567) | **F46** |
| Cleopatra's Needle again | yes | Roach gone, Needham in his boat. **Light** the stairs with the Bull's Eye (inventory item verb, then the stairs): `18Disk` and `18Button` appear (189); **Examine** disk (fob) and button (`18HBUTT`, 196, 197); **Look** the odd stains (187) and gaff hook (735); Needham's five topics (227-231); **Use** the gaff hook: `18HGGUN`, the pistol; **Pocket** it (199). No visible blood on the steps in either version (the description carries it) | none |
| 221B lab close-up (95) | yes | **Analyse** Watch Fob at the lab table (inventory item menu): drag nitric acid (258,230) and hydrochloric acid (81,228) to the beaker (359,278), the fob (134,427) in, tweezers (437,390) to the beaker, magnifying glass (567,360) to the dish (531,401): "aqua regia removed the gold-fill ... '74" (868). Cambridge was already on the map from examining the tie (`CAMB19Z`, flag 69) | none |
| Rumsey's Haberdashery (49) | yes | Rumsey, Mrs Rowbottom, Watson (all new art), mannequins and costumes; the back shelf is redrawn as a window. Rumsey topic 1; Mrs Rowbottom topic 1; Watson "grow grey", "strategy"; Mrs Rowbottom "the demimonde" (she leaves, 801); Rumsey "get rid of her"; **Look** counter (245), needle (246), **Examine** buttons; Rumsey "this needle" (367), **Pick Up** needle; **Show** hat to Rumsey (his reading). The button was not taken at the Needle, so it was not shown | none |
| Train to Cambridge (69) and porter's lodge (21) | yes | Liverpool St. icon (594,284) at map scroll (640,0); the train compartments scene; the lodge with photos, oars, bicycle, books, Fleming asleep, as in 1996. **Rouse** Fleming (1117), Watson "hair of the dog" (1308; the wall trigger sets 139), Fleming "this ale" (1120), "excavate your memory" (1123), "the Tudor Rose" (1125), **Examine** books (`21HBOOK`, 1126), "a Maudlin man" (1132: Pratt identified). Leave by walking to the right edge | none |
| Pratt's loft (24) and bedroom (25) | yes | Mrs Mason: **Look** archway (601), "examine the premises", "decor" (576, 578) must come before "Pratt has been murdered" (580), else the bathtub topic is lost (it was, once; replayed from `p16_loft`); "bathtub" (585, Neville's on the map), "effects"; Watson "occupy Mrs Mason"; Mrs Mason "his friends", "freshen up" (592, she leaves). **Take** hat pin; bedroom: bookcase, coal box and matchbox, bin and sealing wax, fireplace sift (red cloth), photograph, hookah **Smell** and **Clean** with the hat pin (`25HCLEAN`), papers. Bedroom matches 1996 | none |
| Neville's Baths (34) and steam room (35) | yes | Russell (attendant), patrons, Watson, hookah, statue, radiators as in 1996 (the pack is brighter; 1996 is also clean marble). Russell "last see him", "amenities", "couches"; Watson "Russell"; Russell "found dead", "canvas the patrons"; patrons both topics; **Smell** counter, **Examine** radiator, **Smell** hookah, **Move** pillow, **Smell** hookah (1020-1024); Russell "inspect the baths" (into 35). **Move** towel (Russell into the pool), Whitney (hotspot only at (570,175)) topics 1-3 (1029), then **Employ** the squeegee (1041, 1046), Whitney "observations" (1038), **Turn** the valve (137), Whitney "trifle", "Mrs Ratchet", "last see Pratt", "found dead", "a connection" (1033-1036, 1039). His remaining topics need flag 225 (Mrs Ratchett, later) | none |
| Lord Lawton's (22, 23) again | yes | Jenkins "speak with Lawton again", "tragic news" (664, 157), **Exit**: shown in; Lawton "Pratt found dead" (927), "Sir Avery" (926; Fanshawe on the map, 28), "the connection", "investigation terminated" (928, 929; Ministry on the map, 20). Back in 22, Jenkins "I'll tell you of Mr. Pratt's demise" (666; Billiard Academy on the map, 26) | none |
| St Bernard's Billiard Academy (26) | yes | Jock, barman, the drunk, dart board, tables as in 1996. Jock "remember me", "a game" (533). Jock's Jenkins topic (543, which opens Lawton's doors, 541) needs a won darts match (flag 531 set by the darts minigame) and the barman's chain first: not done yet | none |
| Fanshawe's Pile (28) | yes | Lady Fanshawe "Sir Avery", "painted the architecture and statuary" (she says marble is drab), Watson "sad associations", "Pettigrew", "Lady Fanshawe"; Lady Fanshawe "Pettigrew", "delivery arrangements": Pettigrew appears; his "Sir Avery's time" (St James Park on the map, 29) and "Hodgkins" | **F47** |
| St James Park (29) | yes | Birdy's stall with seed, Fred the monkey, autumn trees, bench, Watson, as in 1996. Its icon sits at map y 450, below the scroll margin (y > 400 scrolls the map): hover y 410 for 30 frames to scroll part way, then click (204,230) | none |
| St James Park (29) and lake (30) | yes | Birdy "business brisk", "Sir Avery" (1830, 1832), **Buy** bird food (1824). The lake is reached only along the far path, click (632,270); back by (25,260) (other points walk Holmes off the edge without a scene change, same in 1996). Lake: Sir Avery and Hodgkins on the bench, pigeons, the memorial, as in 1996. **Feed** the pigeons (1849); **Speak** to Sir Avery: Hodgkins steps in; Hodgkins two topics (1852, 1848); Watson "Hodgkins ... threats" (1863); in the park **Look** at Fred (1828) and Birdy "Does Fred take instruction" (Fred draws Hodgkins off, 142); Sir Avery "my brother is Mycroft" (1854), **Give** bird feed (1850), "Mycroft was injured", "termination", "Pratt murdered", "Mrs. Ratchet" (1855-1859; Spitalfields on the map, 36) | none |
| Spitalfields (36) and greengrocer (37) | yes | Icon at (606,436) with the map at (640,0): hover y 410 for 30 frames, then click (606,204). Street with dosshouse, children, tinker, phrenologist's door, greengrocer; the greengrocer with Sidney, a guard, copy book, apples, the door upstairs. The door and Sidney's useful topics need the "comrade" disguise (flag 239), which comes later | none |
| Ministry of Defence (20) | yes | Icon (290,210) with the map scrolled to (0,220). Reading room with the clerk, chandeliers, card cabinets, as in 1996. Clerk "a word with Mr. Whitney", "examine the premises" (1548, 1550). Leave by walking right twice ((540,440) then (475,350)) | none |
| Baker Street (1) and 221B (2) | yes | **Purchase** a newspaper at the kiosk (hotspot only at (14,285)): `01HPBUY`, Telegraph on the map (45). Watson's long menu, scrolled 8 lines: "Farthington ... Bledsoe" (Farthington's on the map, 27) | none |
| The Daily Telegraph (45) | yes | Icon (536,276). Freeman at his desk, Watson, papers on the floor, typewriter, walls of pinned portraits and posters, as in 1996. **Look**/**Examine** the portrait gallery, **Look**/**Study** the posters (1364-1366); Freeman "not interrupting", "portraits", "small portrait", "posters", "identify a man", "Hemmings' address" (Hemming's digs on the map, 46) | none |
| Hemming's digs (46) | yes | Icon (580,176) at map scroll (0,0) lies past the right scroll margin (x > 533): hover x 548 for 30 frames, then click (348,176). Attic studio with portraits, camera, sink, easel, the cat, as in 1996. Hemming "a mug shot" (691); he needs "my eyes": Needham's "I need your help ... come with us" (1171) brings Needham straight to the studio; Hemming "This is Mr. Needhem", Needham "describe the gentleman" (706), Hemming "Needhem's powers of observation" (694, 695: the mug shot) | none |
| The Daily Telegraph again | yes | Freeman "your advice was inestimable" (1363); **Show** Mug Shot to Freeman: he recognises the man (1493) and Fairfax Carter appears (new art); Carter "Mycroft", "Moellendorf", "access to the Kaiser" (1356, 1357, 1359). Kensington then opens on entering 221B once Wiggins is free (flag 2031, after the kidnapped boy is found) | none |
| Farthington's chambers (27) | yes | Icon at map (80,160) with scroll (640,0) is inside the left margin: hover x 90 for 28 frames, click (292,160). Library, Farthington and his clerk Waters, Watson, as in 1996. Farthington "clerk", "Bledsoe", "tell me about him", "rummage"; **Look** amphorae, bust, photograph; **Peruse** calendar; **Retrieve** cigarettes (1368-1374, 1392-1397); Watson "stymied" (1391); Farthington "trust me with the details", "arrange a meeting" (1375, 1376). The meeting note needs the formula analysis (flag 869), which needs the formula from Mrs Ratchett: later | none |
| Silverbridge's (31, 32) again | yes | **Try** the stilts (1416); butler "newspapers", "the child", "I must see Silverbridge. Immediately" (1891): into the library (32): the boy's portrait, the drum, chessboard, as in 1996. **Look** Silverbridge (1434), butler "is he very ill" (1419), Silverbridge "do not look well": he faints (`32SFAINT`); **Open** and **Use** the jar of smelling salts (1428); "Pratt", "terminate", "son's portrait" (faints again); butler "where is Virgil" (1420); **Look** the table (reveals the inscription), **Examine** and take the lead pencil, **Rub** the inscription (1436), **Use** the chess move on the board: the panel opens; **Read** the ransom note (1432, 1433); revive him, "the note is genuine" (1412), "a picture of the boy" (1413). Leaving puts Sherman's on the map (17) | none |
| Old Sherman's Animal Emporium (17) | yes | Icon (404,214) with the map at (0,480). Shop with cages, birds, birdhouse, Sherman at his table, as in 1996. **Look** Sherman (1805), "compliments", "foul humour", "a cuppa", "your treasure's skill" (Toby lent, 1002); later "reward the boy" (1813), **Take** biscuits, **Use** biscuit on the birdhouse (the mongoose, 125). The door is half hidden by Watson: Open at (580,160) | none |
| St James Park (29) again | yes | Master Harte with Toby on the bench: "pet your dog", "his name is Toby", **Examine** his book (1827), "Kipling", Birdy "the little fellow", boy "borrow Toby" (1841: he wants a companion) | none |
| St James Park, Sherman's, Silverbridge's (Toby) | yes | Mongoose to the boy ("a new companion", 1842): Toby leaves with Holmes. Showing Toby the ransom note instead of the blanket sends him "crestfallen" to Windsor and Toby goes back to Sherman (1002 cleared): fetch the **blanket** from Silverbridge's drawing room (121), Sherman "the lost has been found" (1814), then Toby waits at 221B: "Come along, Toby" | none |
| Windsor Street (42) | yes | Castle Stationery (sign and "CLOSED FOR INVENTORY" notice legible), the stationer in the window, the estate office, the sweet shop and its girl, Toby on the cobbles; as in 1996. **Query At** the stationer (1773), **Show** ransom note ("Castle water mark", 2104). On arrival from 221B: inventory, blanket **show**, then click Toby: he picks up the scent and leads up the street (1090, 2084). Sweet-shop girl "peppermints" (1091) | none |
| 66 Devereaux (41, 43) and Devereaux after the lorry (73) | yes | Sweet-shop girl's peppermint line, then **Use** ransom note with Toby: he leads to number 66 (1092; house numbers legible, as in 1996). **Examine** the mail slot, **Use** the hat pin on the key (it drops through, 123), **Use** the key on the lock: inside, the boy Virgil is found; the escape and the lorry play: Devereaux after the accident (73), Red Millie dead among spilled barrels, the drayman kneeling; matches 1996. **Examine** her ("sticky black residue"), **Examine** and **Pick Up** the ring; **Exit** at the left brings everyone and Virgil to Baker Street (2056) | none |
| Baker Street (1) and 221B (2) with Virgil | yes | Virgil, Watson, Wiggins by the closed kiosk (2025). The arrival dialogue replays when a save made during it is loaded, so play on in one run. Wiggins "I need your assistance" (2031); entering 221B then puts Kensington Palace on the map (47). Lab: **Analyse** the new ring (inventory, last page): close-up 98, drag ferric sulphate (170,228) to the beaker, matches (244,380) to the burner, ring (235,433) in, tweezers (437,390) to the beaker, rag (144,426) to the ring (530,400), magnifier to the ring (532,399): "Burlington Jewellers in the Arcade" (871; Burlington on the map, 44). Close-up looks as in 1996 | none |
| Burlington Jewellery (44) | yes | Icon (148,280) at map (0,0). Clerk George, beadle, strong-room cage, ring cases, register, as in 1996. Case Look/**Examine** (745), strong-room door **Inspect** (747), knick-knacks (748), case **Compare** (746), clerk "Is it yours" (753); register at (402,303) Look (2053), Examine; clerk "more rings" (758): he goes into the strong room, **Close** on him at (420,240) (131, 749), **Peruse** register (153, 2020: Lawton home). Leave by Door (25,330) Open | none |
| Kensington Palace (47) | yes | Icon (28,200) with the map at (0,240) (1996 run: (28,232), scroll differs by timing). Suite with portraits, photographs, bust, helmet, sword, flags, as in 1996. Look photographs (907) and bust (905), Watson "Old Fritz" (900, 243): the Kaiser walks in and sits. Kaiser "Thank you" (351), Frederick (352), "speak frankly" (354), **Show** mug shot (355), "treasonous" (356), "take our leave" (358; clears 2025). Exit at (25,180) | F48 (LMY-153): the German imperial flag redrawn with a US-style star canton. The leaning sword is much fainter than in 1996 |
| Baker Street (1): Wiggins's second mission | yes | Wiggins "up to" and mission (411, 414, 476), Jonas "Have you seen Wiggins" (445). Each wait needs a trip away and back (used Scotland Yard's street, exit (620,120)). "man I described" (415), "likeness" (424), "followed up the Strand" (426, 484). Virgil returns alone: "where is Wiggins" (435); one more trip (895); Jonas "heard from Wiggins" (448); Virgil tea (436); **Give** peppermints (2007); "where has Wiggins got to" (437); peppermints again (2061); "hard bargain" (438, 48: Croydon). Kiosk, Virgil, Wiggins, Jonas as in 1996 | none |
| Croydon Aerodrome (48, close-up 74) | yes | Icon at about (498,455) with the map at (92,480). Balloon, Prussian colonel with sword, club shed, as in 1996; the arrival fight leaves him down. Topics (279, 280), **Extract** the iron spike, "Imperial Chancellor" (281, 1115): flask smashes, shed burns. **Brandish** the dropped sword, then **Break Down**: the formula photo is in it (282; the free-Wiggins step does not need it, but the Kaiser and the lab do). **Smell** flask, **Search** colonel, **Examine** shed (close-up 74), **Examine** lock, **Use** iron spike (inventory, last page) on it: Wiggins freed, map, home (283) | F49 (LMY-154) dark slab over the cut-rope overlay; F50 (LMY-155) smoke overlay is a hard-edged mismatched rectangle; F51 (LMY-156) shed side sign is gibberish |
| Kensington Palace again, then 221B | yes | Kaiser "I bring news" (361; palace leaves the map). Entering 221B plays a telegram (985: Dewar's clock-spring analysis) | none |
| Formula analysis (close-up 97) | yes | At the lab (walk Holmes right so it is on screen) **Analyse** the formula photo, then click the bench. Drag scissors (575,436) to the photo (180,431), ammonium hydroxide (218,228) to the beaker (357,278), the cut piece (215,450) to the beaker, chloroform (145,318), glass rod (421,268); Exit (30,460). Bench as in 1996 apart from the beaker box | F42 family (LMY-146 comment): hard-edged box behind the beaker |
| Dewar's lab again (16) | yes | Leave 221B (Door **Open**), map scrolled to (640,480), icon (560,230). Dewar "clock spring" (1287, 50: Lloyd-Jones on the map). His coat is a flat white shape in both versions (as in 1996). Leave by clicking (500,20) | none |
| Lloyd-Jones drawing room (50) | yes | Icon (245,445) with the map at (0,480). David in a blanket, his sister dusting, player piano, canary, clocks. David "poorly" (378), "former speciality" (379), "Dewar" (381); sister "bungalow" (375), "visitors" (374); Watson "without a lever" (397); **Exit** (545,190) | **F52** (LMY-157, urgent): the pack background has an extra man standing at the window; 1996 has nobody there |
| Lloyd-Jones at night (61) | yes | After Exit the room returns as 61 (flags -50, 61), same map icon. No standing man here. **Look** piano (394), **Wake** David (2050), "acquire the piano" (388), "May I play" (389), pedals **Play**, piano **Open** (863), cigar box **Remove** (395), banknotes **Examine** (864) | F53 (LMY-158, low): white haze on the opened piano's key cover |
| Lloyd-Jones at night (61), banknotes | yes | "money in the piano" (390), "packet of fivers" (391), "recipe" (392), "Vincent" (393), banknotes **Confiscate** (865, 651), "expert" (647), **Exit** (545,190) | none new |
| Spitalfields (36) | yes | Map icon (609,330) with the map at about (640,110). Market street: hotel arch, bills, grinder, sweeps, mudlarks, grocer, phrenologist; Holmes walks right with clicks at (635,400). Same layout, people and writing as 1996 | F54 (LMY-159): the phrenologist sign's small lines are unreadable |
| Phrenologist's studio (38) | yes | Spitalfields door (385,280) **Enter** with the room walked right. Dr Totman behind the counter, charts, skeleton, skulls, torn wallpaper. Totman "Ratchet" (805) | **F55** (LMY-160, high): bodiless legs and shoes in the background under the front table; the back door is solid wood, glazed in 1996 |
| Spitalfields greengrocer (37) | yes | Shop door at (540,240) after walking to the far right. Proprietor, security guard, produce, barrels, price cards, copy book, stairs; matches 1996 | none |
| Greengrocer clues and Rose Hinchem | yes | Shop: proprietor "Agnes Ratchet" (771), guard "Mrs. Ratchet" (787), **Look** stock, shelves, copy book (797-799), copy book **Open** (804; the proprietor warns Holmes off). Leave by clicking (85,220). Studio again: Watson "obstacles" (809): Rose Hinchem appears behind the counter; "Hello" (488). Rose looks as drawn consistently | none new |
| The copy book | yes | Rose "Ratchet family" (490, 2046); shop: proprietor "Mrs. Ratchet lives hereabouts" (772), Watson "she shops here" (791), "occupy his attention" (793), proprietor "marmelade from the top shelf" (777), then copy book **Read** while he is on the shelf and one click on Holmes's line (240) | none |
| Wiggins, bedroom (3) and the disguise | yes | Baker Street: Wiggins "find a Mrs. Ratchet" (420), one trip away and back, "what news" (421). 221B, walk right twice, bedroom door **Open** (570,280); wardrobe **Open** (242,225), labourer's costume (224,190) **Change** (239): straight to the greengrocer in disguise. Bedroom as in 1996 by eye; the disguised Holmes sprite holds up | none |
| Agnes Ratchet's house (39) | yes | Disguised: proprietor "pop up and see your mum" (783), shop door (560,250) **Enter**. Room, Agnes, Mr. Ratchet, cupboard, bust, coffee pot, kindling, work box, pictures: same as 1996 (this background is the ESRGAN baseline, so it keeps the 1996 look beside redrawn rooms). "My brother has been incapacitated" (200; Agnes needs a 700-frame wait after Talk). Stopped here (`p16_ratch2.000`) | none new |
| Mycroft's snuff box (Club 6, 7) | yes | Agnes needs both the signet ring and the snuff box shown (226), and the box had not been picked up. Map, Club exterior, Forbes "another look inside", hall: box on the floor right of the bar **Pick Up** (109; Forbes objects, Holmes overrules). Leave by walking left; at the exterior click the lower left corner (40,466) for the map. Damage, debris, portraits and Forbes consistent with the earlier passes | none new |
| Back to Ratchet: disguise again | yes | Leaving Spitalfields takes Holmes to the bedroom and drops the costume; wardrobe **Open**, labourer's costume **Change** again, then the shop door **Enter** | none |
| Agnes Ratchet, search and coffee | yes | **Reveal** ring (185), **Show** snuff box (184, 226), "send out Mr. Ratchet" (201), "look around" (180); coffee pot **Look** (217), kindling **Use** (183), work box **Examine** and **Dump** (219), wax seal **Look** (522), inventory sealing wax **Compare** (222), "coffee or strong tea" (2049); shop: shelves **Look**, "the real thing" (899); inventory coffee **Fill** on the pot (181), pot **Use** (182). Mr. Ratchet sits and eats once calmed, as in 1996 | **F56** (LMY-162, high): the burning fire draws as a pale framed box in the hearth |
| The formula's return | yes | "difficult to find" (203), the wax (211), "what you know of Pratt" (213), "how did you return the formula" (225), Whitney (216), Pratt's leisure (212) | none new |

| # | Room / story point | What is wrong | Sev | Evidence (`work/playtest/story-14/keep/`) | Linear |
|---|---|---|---|---|---|
| F46 | Needham's hovel 19 | The shoes clue on the hearth is not drawn (the hotspot still answers); the room is a bright daylit space while 1996 and the game's own text ("tar paper ... admit little light") make it a dim hovel; Needham's shirt speckled | high | `needham19_shoes_pack_orig.jpg`, `needham19_room_pack_orig.jpg` | LMY-151 |
| F47 | Fanshawe's hall 28 | The statue group, garishly painted in 1996 and discussed as painted in Lady Fanshawe's topic 2, is white marble with the pack | medium | `fanshawe28_statue_pack_orig.jpg`, `fanshawe28_hall_pack.png` | LMY-152 |

Counts, new this pass: high 1, medium 1.

Scripting lessons (new):

- Map icon positions: `MAP.TXT` in `scummvm/WALK.LIB` (scene, name, map x/y); screen = map minus scroll, and hovering shows the name.
- Never advance dialogue (click (330,30)) while the map is open: it scrolls the map and picks whatever icon passes under the pointer.
- The Options menu and the save-slot list are placed relative to the
  right-click: `mk.py` now clicks Save Game at `(x, min(306, y-53))` and the
  slot 15 px above. Keep `SAVEPT` x between about 130 and 510.
- The inventory window opens where the right-click was; its scroll arrow
  moves one row per click. Hover names and item menus read fine on `-invmenu`.
- A description box left open makes the next right-click only close it
  ("menu: closed"): send `key escape` twice with waits before a verb.
- The room scroll after loading a save can differ from the live run (room 8:
  503 live, 521 loaded); recompute screen x from the object list.

### Pass 16, 2026-12-04: Ratchet finished, Neville's steam room, the Ministry

| Room / story point | Reached naturally | What was played and checked | New faults |
|---|---|---|---|
| Neville's Baths (34, 35) again | yes | After the formula's return: map, Baths, doorway above the statue (632,60) into the steam room; Whitney in the cabinet (hotspot (570,175)): "not completely forthcoming" (1040), "Pratt's murder and the return of the formula" (1037, 134). Leaving: arch back (403,215), then the exit just right of Watson (168,150) | **F57** (LMY-163, urgent): the reclining bather is shredded in the pack's frames |
| Ministry of Defence (20) | yes | Map Ministry icon (scroll the map down about 160). Whitney back at the desk: "condition of the Dewar document" (1011), desk document **Examine** (135), "examine Dewar's formula" (1012) | none new |
| The Ministry diversion | yes | Whitney **Show** summons (1544), "may I examine the premises" (1013, 2126), document boxes **Examine** (1542), dustbin **Look** (1543), Whitney "what box" (1014), "who cleans this room" (1015); Watson "won't let me see the document" (1563), "lesson in humility" (1562); left end of the room (walk left, then hold the pointer at the left edge): dustbin **Fill**, **Ignite**. The fire cutscene (`20HFIRE`, `20WRUN`) runs without clicks and ends on the map (133, 140). Reading room, patrons and desks keep the 1996 look (baseline background) | none new |

### Re-walk of earlier scenes with the pack of 2026-12-04

The room people and several backgrounds changed during pass 16. Method: every
saved position in `work/playtest/story-saves/` (435 saves) was loaded with the
current pack, newest first; one view per scene and scroll position was kept (82
views, 49 scenes) beside the same save rendered with `--no-pack`
(`work/playtest/story-15/rewalk/`, script `story-15/rewalk.py`). I compared the
pairs by eye on contact sheets and zoomed on the earlier fault spots. This
checks standing views, not every animation frame or line of dialogue; the
prologue rooms 9, 57, 59 and 80 and the close-ups with no save were not
re-walked.

| Fault | Room | Status 2026-12-04 |
|---|---|---|
| F41 (LMY-145) bust | 11 | fixed / no longer reproduces: bust drawn |
| F42 (LMY-146) beaker box | 94 | fixed by background cut (`r2c-review.md` item 37); not re-checked here |
| F43 (LMY-147) clouds | 16 | no longer reproduces in the standing view |
| F44 (LMY-149) face on the sheet | 15 | fixed |
| F45 (LMY-150) speckle strip | 13 | fixed |
| F46 (LMY-151) missing shoes, bright room | 19 | fixed: shoes drawn, room dim |
| F47 (LMY-152) white statue group | 28 | fixed: painted |
| F48 (LMY-153) flag | 47 | fixed |
| F49, F50 (LMY-154, LMY-155) Croydon overlays | 48 | fixed |
| F51 (LMY-156) shed gibberish | 74 | gibberish gone, but no side-wall lettering is visible at all where 1996 shows it |
| F52 (LMY-157) invented man | 50 | fixed |
| F53 (LMY-158) piano haze | 50 | no longer reproduces |
| F54 (LMY-159) phrenologist sign | 36 | fixed: lines readable |
| F55 (LMY-160) bodiless legs | 38 | fixed |
| F56 (LMY-162) fire box, new, high | 39 | fixed: 39FIRE1-3 cut to flames and grate; checked from `p16_ratch19.000` |
| F57 (LMY-163) shredded bather, new, urgent | 34 | fixed: 34BATH1 restyled whole; checked from `p16_nev.000`; faint couch end at the bench's left (minor) |

One thing not filed: in the greengrocer's (37) the proprietor's sleeve, partly
behind Holmes, looks smeared grey in the one view compared.

## Seventeenth pass: lab document to Hargrove (pack r2c7 after commit 0b5aacd)

Same rules: scripted input only, no scene jumps or flag edits.

| Room / story point | Reached naturally | What was played and checked | New faults |
|---|---|---|---|
| 221B lab, the Ministry document | yes | Lab bench: inventory document **Examine**, then on the bench **Taste**, **Smell**, **Analyze** (close-up 96); scissors on the formula, piece, ferric sulphate, distilled water, then iron nitrate into the beaker (869), **Exit** | none |
| 221B delivery | yes | Leaving and re-entering 221B brings Farthington's note (986, 126). The wall dots seen on entry are Holmes's bullet marks, same in 1996 | none |
| Farthington's, Bledsoe (27) | yes | Map icon after nudging the map left from (640,0); Bledsoe's topics (1379-1384, 288) | none |
| The Weary Punt, first visit (52) | yes | Curtain, barman, parrot **Look** (1150, 1156, 1158), matches (1143), Watson on the macaw and a drink (1153). Leave by the back door (248,172). Room, patrons, parrot as in 1996 (pack brighter) | none |
| Lawton's drawing room (22) | yes | "the ring" (951), "nothing further to tell me" (955; shown out). Return: Jenkins | **F58** (LMY-166, medium): bright green pixels beside the sofa |
| Billiard Academy, the darts (26) | yes, one step without the pack | Looks (593, 741, 743, 742), Jock and the barman's chain to the darts (533, 535, 716-720, 529, 537, 538), "a game of 301". With the pack the dartboard is not shown, so the match was played with `--no-pack`, by timed key presses (16 frames per bar for a single 20; a single 1 finished it), and won (531). Back with the pack: "another match" (539), Jenkins (532, 543), "special tips" (541) | **F59** (LMY-167, urgent): the room background covers the dartboard |
| Billiard room (23) | yes | Doors open now; Jenkins "ready for our chat" (667), "cut to the chase" (936), "something you want" (937, 154). Room as in 1996 | none |
| Drawing room: music and album | yes | Sheet music **Study** (152), piano **Look** (948); Jenkins "music aficionado" (672), "who accompanies" (680), "Lady Lockridge" (676, 33), "these selections" (681); album **Unlock** with the needle (171), **Browse** (2021), "all of Lawton's photographs" (674), "missing photo" (678) | none new |
| Lady Lockridge's town house (33) | yes | Walk up while she practises to stop her; piano **Look**, violin **Look**, her topics (508-516), **Accompany** (2045); sheet music **Pick Up** from beside the piano (879). Room keeps the 1996 look | none |
| 221B bedroom, practice | yes | Cylinder 3 **Play**, phonograph **Crank** (1007), violin **Practice** (1008). Cranking must be redone after leaving the room | none |
| Lockridge again, Hargrove unlocked | yes | "where Paganini went wrong" (516), violin **Play** (518), photographs **Look** (178), engagement portrait **Examine**, then **Inspect** (519, 40: Hargrove Studios on the map) | none |
| Hargrove Studios (40) | yes | Map icon (80,227). Appointments book **Examine** (1735), portrait cards (1738), Hargrove: introduction, "Lawton portrait" (1752), "business is thriving" (1744, 1746), telephone, daguerreotypes, duplicate negatives, "collodion" (2081), "sample of your work" (1754); inventory photograph **Show** (1739) | **F60** (LMY-168, high): cine camera; **F61** (LMY-169, medium): green pixels at his feet |
| Hargrove's private studio (51) | yes | Curtain **Draw** (278); camera, screen, chemicals, telephone looks; Hargrove "lucrative" (1713), "printing-out paper" (1714), "who hired you" (1716), daguerreotype (1718), "inform Scarrett" (1719), "negative library" (1715); rug **Examine** (2119), camera and rug **Move** (1705), cabinet **Open** (1708), inventory business card **Use** on it (1709), **Peruse** (1706), folder **Confiscate**, folder **Use** on the telephone, **Call** (54, 1710) | **F62** (LMY-170, low): added red lamp; **F63** (LMY-171, high): two cameras; **F64** (LMY-172, high): moved rug rectangle |
| Import/export office (54) | yes | Map after the call (a click at the studio icon's old spot lands at Stitch's, 49; exit and use (192,296) with the map scrolled to about 470). Walk Holmes down first; calendar **Rip**, door **Slide** calendar (2127), lock **Use** needle (621), calendar **Retrieve** (brass key), lock **Unlock** with the key. Dim as in 1996 | **F65** (LMY-173, urgent): the required calendar is invisible |
| Manager's office (55) | yes | "Major Mystery" (829), "confess" (830), looks (848-850, 858, 498, 852), "fish" (836), "aquarium" (838), drawer **Open** (846), "key" (833), "not slovenly" (837), trident **Pick Up** (2054), Watson "Neptune's badge" (843), trident **Look** (2111), tank **Break** (857), inventory pistol **Shoot** (2039), trident **Pick Up** from the floor (856), drawer **Unlock** with the trident (851), the three drawer items **Pick Up**, "composite" (840) | **F66** (LMY-174, high): Watson's revolver missing; **F67** (LMY-175, urgent): grey slab for the spilled water |

| # | Room | What is wrong | Sev | Evidence (`work/playtest/story-15/keep/`) | Linear |
|---|---|---|---|---|---|
| F58 | 22 | fixed 2026-12-05 (22FIRE frames cleaned). Was: pure green pixels by the sofa | medium | `lawton22_green_pack_orig.png` | LMY-166 |
| F59 | 26 | fixed 2026-12-05 (engine `scummvm-phase5-darts`). Was: the darts minigame showed the room instead of the dartboard and scoreboard | urgent | `darts_board_pack_orig.jpg` | LMY-167 |
| F60 | 40 | fixed 2026-12-05 (gaming PC; re-checked from `p16_harg.000`, a plate camera). Was: Victorian plate camera redrawn as a cine camera | high | `hargrove40_camera_pack_orig.jpg`; after: `story-16/keep60_camera.png` | LMY-168 |
| F61 | 40 | fixed 2026-12-05 (40SHADW5 rebuilt; re-checked from `p16_harg.000`). Was: bright green pixels at Hargrove's feet | medium | `hargrove40_green_pack_orig.png` | LMY-169 |
| F62 | 51 | accepted 2026-12-05 (lamp stands where 1996 hangs a safelight; no story use) | low | `studio51_lamp_pack_orig.jpg` | LMY-170 |
| F63 | 51 | fixed 2026-12-05 (gaming PC; re-checked from `p16_studio.000` and `p16_cab2.000`, one camera before and after the move). Was: a second camera in the background | high | `studio51_two_cameras_rug_box_pack_orig.jpg` | LMY-171 |
| F64 | 51 | fixed 2026-12-05 (commit 2beb42f; re-checked from `r2_empty.000` and a replayed **Confiscate**: one lid). Was: a floor rectangle, then two lids in the empty safe | high | `story-16/keep3_safe_states_pack_orig.png`; before: `keep64_floor_safe_rectangle.png` | LMY-172 |
| F65 | 54 | fixed 2026-12-05 (1996 calendar upscaled; re-checked from `p16_imp3.000`). Was: the calendar needed for the door was invisible | urgent | `import54_calendar_pack_orig.png` | LMY-173 |
| F66 | 55 | fixed 2026-12-05 (commit 7456d1d reverts `wats55a`'s frames; re-checked from `p16_mgr.000`, revolver shows). Was: Watson held Misteray at gunpoint with an empty hand | high | `office55_watson_gun_pack_orig.png` | LMY-174 |
| F67 | 55 | fixed 2026-12-05 (`55FTANK2` replaced; re-checked from `p16_shot.000`). Was: spilled water drew as a grey slab | urgent | `office55_shot_slab_pack_orig.png` | LMY-175 |

## Eighteenth pass: import/export to the ending (pack r2c7 up to commit 7456d1d, engine `scummvm-phase5-darts`)

| Room / story point | Reached naturally | What was played and checked | New faults |
|---|---|---|---|
| Leaving the office, Watson | yes | Watson "connection between Scarrett and Pratt" (845), "you stay here" (2055): Holmes goes on alone; the map shows only Baker Street, Rumsey's, the Needle and the Weary Punt | none |
| Rumsey's (49), the sailor | yes | Rumsey "enter an establishment unrecognised" (370), costume mannequin **Look** (920), "nautical ensemble" (371, 145) | **F68** (LMY-176, high): the sailor sprite is raw 1996 pixels |
| The Weary Punt, second visit (52) | yes | "a place in the back" (1147), inventory money **Give** (1152), matches **Show** (1151), "bona fides" (1148), "the words you're looking for", password typed as "going east" (149), curtain **Enter** | none |
| Opium den (53) | yes | Scarrett **Look** starts the confrontation | **F69** (LMY-177, high): bright, clear room with daylight windows |
| Finale: Weary Punt, Mycroft's sickroom (77), the audience (56), 221B epilogue (82) | yes | Advanced through all dialogue; frames compared with `--no-pack` | **F71** (LMY-179, medium): the bullet-hole pattern is missing in 82 |
| End credits | yes, after two engine fixes | Aborted at the start (F70) and after "FIN" (F73); with `scummvm-phase5-fin` they play through and the game stays on 221B | none open |

| # | Room | What is wrong | Sev | Evidence (`work/playtest/story-15/keep/`) | Linear |
|---|---|---|---|---|---|
| F68 | player | fixed 2026-12-05 (commit 0f13a6f; the redrawn sailor stands and walks at Rumsey's and in the Weary Punt). Was: 1996 pixels, no `opium_vgs/frames.json` | high | `story-16/keep68_sailor_walk_rumsey.png`, `keep68_sailor_walk_punt.png` | LMY-176 |
| F75 | player | fixed 2026-12-05 (commit 2beb42f; frames 57-63 clean, sailor stops checked at Rumsey's). Was: grey backdrop in gaps of the sailor frames | medium | `story-16/keep3_frames57_63.png`, `keep3_live_stops.png` | LMY-183 |
| F76 | 51 | fixed 2026-12-05 (commit 2beb42f; re-checked from `r2_perused.000` and a replayed **Peruse**: a buff folder in the open safe). Was: an opaque rectangle over the safe | high | `story-16/keep3_safe_states_pack_orig.png`, `keep3_live_safe.png` | LMY-184 |
| F69 | 53 | fixed 2026-12-05 (commit 439093e; re-checked from `p16_den.000`, den dim again). Was: redrawn bright with daylight windows | high | `den53_light_pack_orig.jpg` | LMY-177 |
| F70 | 82 | fixed 2026-12-05 (engine `scummvm-phase5-credits`; credits scroll to "FIN"). Was: assert as the credits started | urgent | `credits_crash_bt.txt` | LMY-178 |
| F71 | 82 | fixed 2026-12-05 (re-checked in the finale replay). Was: bullet-hole pattern missing | medium | `epilogue82_wall_pack_orig.jpg` | LMY-179 |
| F72 | 53 | fixed 2026-12-05 (commit 54f06f3; re-checked from `p16_den.000`, no white fringe). Was: white outline round the brazier | medium | `den53_brazier_halo_pack_orig.png` | LMY-180 |
| F73 | 82 | fixed 2026-12-05 (engine `scummvm-phase5-fin`; finale replayed past "FIN", game stays on 221B). Was: assert after the credits | urgent | `story-10/fin4/stdout.log` | LMY-181 |
| F74 | 52 to 77 | fixed 2026-12-05 by code change (the stale flag now warns instead of aborting); one replay passed with no abort, but the fault was intermittent and was not triggered again | medium | none kept | LMY-182 |

## Result of the natural play-through (2026-12-05)

The story has been played from a new game to the 221B epilogue by scripted
input, with no scene jumps or save-flag edits. Since the fix for F70 (engine
`scummvm-phase5-credits`) the credits play; with `scummvm-phase5-fin` they run
past the closing "FIN" screen and the game stays on the final 221B scene without
an abort (F73, F74 fixed). Earlier "not complete" statements in this file are
superseded by this section.

One step was not played with the pack: the darts match was won with
`--no-pack` before F59 was fixed. Typing the password and timing the darts were
done by scripted key presses. Not every optional dialogue, animation or room
object was tried, and side stops on the walkthrough that the game never required
(Telegraph, Hemming, some of Fanshawe's circle) rest on the earlier passes.

Open play-through faults from passes 16-18 (third re-check, 2026-12-05, after
commit 2beb42f with `scummvm-phase5-fin`): none from those passes; F58-F61 and
F63-F76 are fixed, F62 is accepted. The older-issue audit below found F77, and
its rechecks F78-F93. After the ninth check the open-fault table was empty; the
redraw of the right-hand morgue body then added **F94** and **F95**, both fixed
in the "Twelfth check", which leaves the low **F96**. The items listed as accepted in the
"Eighth recheck" and "Ninth check" sections are accepted provisionally (the user
has not yet confirmed them). F74 was intermittent: its fix passed one replay but
the fault was not triggered again.

Older art issues from passes 1-15 are audited below; the rest of those passes'
fault tables was not re-audited beyond the 2026-12-04 re-walk above.

The second re-check played the floor safe from `p16_cab2.000` (business card
**Use**, with the `-invmenu` engine for that one step; **Peruse**;
**Confiscate**) into new saves `r2_safe0`, `r2_open`, `r2_perused` and
`r2_empty`, and walked the sailor at Rumsey's and in the Weary Punt, comparing
stills and mid-walk dumps. A faint straight seam in the floor boards at the left
edge of the rug overlay shows only when zoomed; not filed. The `coat3_vgs` gown
walk (no play-through save uses it) was not seen.

The third re-check dumped the four `r2_*` safe saves again, replayed **Peruse**
and **Confiscate** from `r2_open`, and walked and stopped the sailor at
Rumsey's.

## Audit of older art issues (2026-12-05, pack at commit 2beb42f, engine `scummvm-phase5-fin`)

Each spot was loaded from a play-through save and compared with `--no-pack`.
Scenes 9, 59, 71, 81 and 91 have no save, so they were reached with the
post-load scene jump (as the original evidence was); that is for viewing only,
not play. Evidence is in `work/playtest/story-17/keep/`.

| Issue | What was checked | Result | Evidence | Final recheck (eacd47c) |
|---|---|---|---|---|
| LMY-75 | Room 18 water and foam (`p16_gun`), room 53 hookah (`p16_den`) | **fixed in current pack**: no dithered 1996 water or foam, no box round the hookah (room 18 has a separate new fault, F77) | `s18_water_rope.png`, `s53_hookah.png` | fixed (not re-run) |
| LMY-81 | Title, scene 91 | **still visible**: horizontal torn bars along the roof lines and a doubled "Walters & Co" sign | `s91_title_sky.png` | **still visible in part**: the sky plate is smooth, but scene objects still draw 1996 sky strips and a partial copy of the sign left of "Walters & Co" |
| LMY-82 | London map (from `p16_bak5`; whole map image) | **still visible**: modern motor boats, a blue steel bridge, bus-like vehicles | `s100_map_full.png` | **mostly fixed**: Victorian river boats and iron bridge; left over: one red and white modern launch and a light blue bridge on the eastern reach, small modern cars, a white railcar |
| LMY-83 | Baker Street, Holmes standing, walking, stopping (`p16_bak5`) | **fixed in current pack** for Holmes and Watson (same costume and detail in all poses). The boy by the railings is still low-resolution | `s01_hero_stand_walk.png` | Holmes and Watson fixed (not re-run); the boy is **still low-resolution** (F78) |
| LMY-85 (a) | Baker Street stall interior | **fixed in current pack** | `s01_stall.png` | fixed (not re-run) |
| LMY-85 (b) | Scenes 9 and 59 | **still visible**: mean luma 54 vs 25 (scene 9) and 88 vs 48 (59); 59's window shows daylight | `s91_s09_s59.png` | **fixed**: mean luma 25 vs 25 (scene 9) and 51 vs 48 (59) |
| LMY-85 (c) | Card close-ups 71 and 81 | **still visible**: the surround is tinted red, as it also is without the pack | `s71_s81late_s53.png` (71), `s81_card.png` (81) | kept: it is the 1996 art |
| LMY-89 | Room objects cutting actors, scenes 15, 14, 53 | **still visible** in part: actors and table legs are no longer cut wrongly, but the morgue sheets and the cot in room 53 (`53COT2`) keep jagged 1996 outlines. Other rooms named in that issue were not re-checked | `s15_sheets.png`, `s14_s15.png`; cot: `s53_cot.png` | **still visible**: the morgue sheet and room 53 cot overlay files are changed, but their outlines on screen are practically the same as before and still jagged |
| LMY-90 | Pale halos and clipping, scenes 1, 4, 13, 14, 15 | **fixed in current pack**: no pale halo beside any actor in these stills | `s01_hero_stand_walk.png`, `s04_s13.png`, `s14_s15.png` | fixed (not re-run) |
| LMY-130, room 31 | Blanket after **Pick up** (`p16_blank`) | **still visible**: the blanket stays painted into the background; gone without the pack. The hoop is only examined in play (it is painted into the plate too) | `s31_blanket_hoop.png` | **fixed**: the blanket shows before the pickup (`p16_silv5`) and is gone after (`p16_blank`) |
| LMY-130, room 39 | **Move** on the bust (`p16_ratch19`) | not visible: the bust stands in the same place before and after, with and without the pack. The bust and cupboard are painted into the plate; no step reached removes them | `s39_bust.png` | unchanged (not re-run) |
| LMY-132, room 53 | Wall lever during the finale (`p16_den`) | **still visible**: a dark box of 1996 wall with the thin lever over the redrawn lamp | `s53_lever_pack_orig.png` | **fixed**: the finale replay shows the lever with no box |
| LMY-132, room 61 | Player-piano pedals while pumping (`p16_s61k`, **Load**, **Play**) | **still visible**: a dark 1996 box round the pedals during `50HPUMP` | `s61_pedals_pack_orig.png` | **fixed**: no box during `50HPUMP`; the redrawn pedals stay |
| LMY-134, room 11 | **Move** on the bust (`p12_parch`) | **fixed in current pack**: one bust before and after | `s11_bust_move.png` | fixed (not re-run) |
| LMY-134, room 23 | Table at rest and after **Move** (`p16_bill`); background image | **fixed in current pack**: the plate has no balls, and one set shows. The moving-ball animation `23BALLSH` was not triggered | `s23_table_move.png` | fixed (background not changed since) |
| LMY-137 | Room 23 table (`p16_bill`) | **still visible**: small dark-green squares above the left ball and on the far cushion | `s23_green_squares.png` | **still visible**: the same dark green squares above the left ball and on the far cushion (`p16_bill`) |

New in this audit:

| # | Room | What is wrong | Sev | Evidence (`work/playtest/story-17/keep/`) | Linear |
|---|---|---|---|---|---|
| F77 | 18 | The tied rope (`18ROPET`) draws as an opaque rectangle beside the boatman | high; **fixed** (rechecked, eacd47c) | `s18_water_rope.png` | LMY-185 |

Seen but not confirmed, not filed: the constable at Scotland Yard (scene 4) has
a helmet that reads like headphones in some frames
(`s04_constable.png`), and the jumped card close-up 81 shows a small box
round the coin (`s81_card.png`).

## Final recheck of the audit fixes (2026-12-05, pack after commit eacd47c, engine `scummvm-phase5-fin`)

Results for the older issues are in the last column of the table above.
Evidence is in `work/playtest/story-18/keep/`. Scenes 9, 59, 77 (second look),
91 and the walk behind Holmes in the morgue used the post-load scene jump
(viewing only).

**LMY-186 (walk and turn sets) is not in the r2c7 pack.** `walkset.py` takes
`PACK` from `work/gaming-pc-canims/lib.py`, which is
`playable-overrides-2x-sprites-r2c6`. All 29 redrawn sets and their
`frames.json` went to r2c6; in r2c7 their frames still equal the old ones and
have no sidecar (Toby's sidecar is there). Backups of the replaced frames are in
`work/r2c7-walkset-backup/`.

To judge the redraws anyway, they were played from a scratch pack (r2c7 by
symlink with the 29 sets taken from r2c6; builder `keep/mkpk.py`; the walk tests
wrote nothing to the real packs, but see "Pack damage from this recheck" below): the boy standing in Baker Street (`p16_bak12b`) and behind
Holmes in the morgue; the capman walked and stopped at the greengrocer
(`p16_disg`); Holmes's gown walked and stopped in his bedroom (`p16_221j`); a
finale replay from `p16_den` for evening dress in room 56 and the 221B
epilogue. The frames dumped there draw cleanly at playing size. All the redrawn sets were also
compared frame by frame (a sample of each) with the old frames, which gave
F79-F82. The walks of Mycroft, the NPC sailor and Watson bare-headed were not
exercised or positively identified in play; F81 is from the frames.

Open faults after this recheck (state after commit 6cb8fdf is in the next section):

| # | Where | What is wrong | Sev | Evidence (`work/playtest/story-18/keep/`) |
|---|---|---|---|---|
| F78 | all rooms | LMY-186 redraws applied to r2c6, not r2c7: Wiggins/the boy, the capman, the NPC sailor, Watson bare-headed, evening dress, gown turns and Mycroft still draw 1996 pixels | high | `f78_boy_pack_scratch.png` (left r2c7, right scratch), `f78_capman_scratch_pack.png` (left scratch, right r2c7), `f78_walks_scratch.png`, `f78_walks_scratch_zoom.png`, `f78_finale_scratch_pack.png` |
| F79 | `wiggins_vgs`, `ituprigh_vgs` (redraw in r2c6) | The boy's shins are partly or wholly missing: feet float below the breeches in back views (grey socks apparently removed with the grey gaps) | high | `f79_f80_f81_frames.png` |
| F80 | `tux_vgs`, `qt*` (redraw in r2c6) | Evening dress changed: white straps across the back, white patches at the hip, a stand-up collar flap, white waistcoat; 1996 has a plain black back and black waistcoat | medium | `f79_f80_f81_frames.png` |
| F81 | `mycroft_vgs` (redraw in r2c6) | A red pocket handkerchief on the back of the coat in back views | medium | `f79_f80_f81_frames.png` |
| F82 | `green_vgs`, `gt*` (redraw in r2c6) | A small red patch at the hip below the jacket in side views | low | `f79_f80_f81_frames.png` |
| F83 | 77 | Mycroft sitting up in bed shows 1996 pixels in the redrawn sickroom (not part of the walk sets) | medium | `f83_mycroft_bed77_pack_orig.png` |
| LMY-81 | 91 | 1996 sky strips and partial sign copy drawn by scene objects (`91CITY*`, `91CLD*` area) | medium | `lmy81_title_sign_pack_orig.png` |
| LMY-82 | map | One modern launch, a light blue bridge, modern cars and a railcar remain | low | `lmy82_map_before_after.png` (left old, right now) |
| LMY-89 | 15, 53 | Jagged sheet and cot outlines | medium | `lmy89_sheets_before_after.png`, `lmy89_cot_before_after.png` (top before, bottom now) |
| LMY-137 | 23 | Dark green squares by the billiard balls | medium | `lmy137_balls_pack_orig.png` |

Fixed and confirmed: F77 (`f77_rope_pack_orig.png`), LMY-85 (b)
(`sheet_s09_s59_s91_s15.png`), LMY-130 room 31 (`lmy130_before_pickup_pack_orig.png`,
`lmy130_after_pickup_pack_orig.png`), LMY-132 (`lmy132_lever_before_after.png`,
`lmy132_pedals.png`).

## Second recheck of the audit fixes (2026-12-05, pack after commit 6cb8fdf, engine `scummvm-phase5-fin`)

All 29 walk sets in r2c7 equal the redraws and have `frames.json`; r2c6 has
none. Walked and stopped from saves on the real pack: Holmes's gown
(`p16_221j`), the capman at the greengrocer (`p16_disg`), the boy in Baker
Street (`p16_bak12b`, standing) and behind Holmes in the morgue (scene jump),
and evening dress in the finale replay from `p16_den` (cut after the first 221B
epilogue frame). Mycroft, the NPC sailor and Watson bare-headed walks were not
positively identified in play; they were compared as frames. Evidence is in
`work/playtest/story-19/keep/`.

| # | Result | Evidence |
|---|---|---|
| F78 | **fixed**: the redrawn sets draw in play | `walks_r2c7.png`, `finale_r2c7.png` |
| F79 | **fixed**: the boy has his grey socks | `f79_f82_frames.png` |
| F80 | **fixed**: black waistcoat, plain black back (see F86 for the tie) | `f79_f82_frames.png` |
| F81 | **fixed**: no red square on Mycroft's back | `f79_f82_frames.png` |
| F82 | **fixed**: no red patch at the capman's hip | `f79_f82_frames.png` |
| F83 | **fixed** for the man: redrawn with bandage and papers (new patches round him, F84) | `f83_mycroft_before_after.png` |
| LMY-81 | **fixed**: no sky strips or partial sign | `lmy81_title_before_after.png` |
| LMY-82 | **partly**: the eastern bridge, the launch and the road cars are redrawn; the white railcar is unchanged, and white and red motor boats remain in the small canal below the eastern reach | `lmy82_map_original_vs_now.png`, `lmy82_leftovers.png` |
| LMY-89 | **still visible**: the cot's lower edge in 53 is still scalloped and the sheet edges in 15 still stair-stepped; the crops differ from the last recheck by under 1% (cot) and about 0.1% or less (sheets) of pixels | `lmy89_cot_before_after.png`, `lmy89_sheets_before_after.png` (left before, right now) |
| LMY-137 | **fixed**: no green squares | `lmy137_before_after.png` |

New:

| # | Room | What is wrong | Sev | Evidence |
|---|---|---|---|---|
| F84 | 77 | Round the redrawn Mycroft: pale blue-grey patches on the headboard and beside the pillow, a brown hole in the papers and a ragged white and red edge below them | medium | `f83_bed_pack_orig.png`, `f83_mycroft_before_after.png` |
| F85 | 56 | In one finale dump Holmes, turned to the front, has a grey face and a grey hand; the next-earlier dumps are normal. Seen once, resource not identified | medium | `f85_holmes56_grey_left_vs_ok.png` (left the grey one) |
| F86 | evening dress (`tux_vgs`, `qt*`) | White bow tie in front views where 1996 has a black one, and small see-through holes at the breast pocket (`qtdownrg`) and under the collar (`qtright`) | low | `f86_tux_collar_pocket_holes.png` (magenta is transparent) |

**Pack damage from this recheck (mine, repaired).** The scratch-pack builder used
in the previous recheck (`mkpk.py --alpha`) wrote through a symlink and
overwrote `sprites/scene_053/room_003/frames.json` in the real r2c7 pack at
2026-12-05 15:13, dropping the frame's origin `[0, -2]`. Until it was restored
during this recheck, the foreground bed in room 53 drew brown and blocky; that
includes the previous lever replay and whatever was run on the pack in between,
smoke runs among them. It is restored from
`work/r2c7-overlay-cut-backup/scene_053/room_003/frames.json` (same content as
`work/mattes/`), and checked in game (`s53_bed_sidecar.png`); the bad file is
kept as `room_003_frames.json.damaged`. The builder now unlinks before writing.

## Third recheck of the audit fixes (2026-12-05, pack after commit ba039e9, engine `scummvm-phase5-fin`)

Rooms 53 (`p16_den`), 15 and 77 (scene jumps, viewing only), and a finale replay
from `p16_den` with a dump every 10 frames through the end of the audience in
room 56. The map and the evening dress were checked in the pack frames; the room
53 sidecar repaired in the last recheck is still intact. Evidence is in
`work/playtest/story-20/keep/`.

| # | Result | Evidence |
|---|---|---|
| F84 | **partly**: the black patches and the cabinet-like block left of Mycroft are gone; pale blue-grey patches remain beside the shoulder and right of the pillow, and the papers carry dotted outline lines | `f84_bed_before_after.png`, `f84_bed_pack_orig.png` |
| F85 | **still visible**: the resource is 56HBOW (`scene_056/room_024`), as suspected, but frames about 15-20 still have a grey face, grey hands and a grey shirt front; 20 has a hole at the collar and 20-22 a blurred blob at the hand. In play Holmes holds the grey pose after the bow | `f85_turn_after_bow.png` (d093-f09 grey), `f85_room024_frames13_22.png` (top before the fix, bottom now) |
| F86 | **fixed**: black bow tie, no holes at pocket or collar (but see F88) | `f86_evening_dress_now.png` |
| LMY-82 | **fixed**: steam train and narrowboats | `lmy82_leftovers_now.png` |
| LMY-89 | **still visible**: on screen the cot and sheet outlines are almost unchanged. The scalloped lower edge under the room 53 cot is drawn into the `53DRUG2` override itself (`room_008`; the plate behind has a straight floor there), and the two morgue sheet overrides now carry the 1996 stair-step outline with a grey rim | `lmy89_cot_before_after.png`, `lmy89_sheets_before_after.png`, `lmy89_cot_screen_plate_1996.png` (screen, plate, 1996), `lmy89_override_alpha.png` (magenta is transparent) |

New:

| # | Room | What is wrong | Sev | Evidence |
|---|---|---|---|---|
| F87 | 53 | A tan stair-step strip along the far edge of the foreground cot, not there before this fix | low | `f87_foreground_cot_before_after.png` |
| F88 | evening dress (`tux_vgs`) | Light grey backdrop left between arm and body in several back views, and between the legs in frame 88 (the grey-gap cleanup is now off) | medium | `f88_tux_grey_slivers.png` |
| F89 | 56 | During the knighting Holmes is drawn as a different man (dark, bearded, white buttonhole) with grey fringes round head and shoulders; all 40 frames of `scene_056/canim_007`. The kneeling frames before and after show Holmes. Older art, missed in earlier passes | high | `f89_kneeling_face.png` (d012, d019 wrong), `f89_canim007.png`, `f85_dense.png` |

## Fourth recheck of the audit fixes (2026-12-05, pack after commit 92dfe93, engine `scummvm-phase5-fin`)

Same method as the third recheck (rooms 53, 15 and 77; finale replay from
`p16_den` with dense dumps in room 56; frames for the bow, the knighting and the
evening dress). Evidence is in `work/playtest/story-21/keep/`.

| # | Result | Evidence |
|---|---|---|
| F85 | **fixed**: Holmes bows, turns and stands with a normal face, hands and shirt | `f85_after_bow_now.png`, `f85_f89_dense.png` (d087-d095), `f85_room024_now.png` |
| F87 | **fixed**: no tan strip on the foreground cot | `f87_cot_strip_before_after.png` |
| F88 | **mostly fixed**: most slivers gone; a light grey sliver remains between arm and body in `tux_vgs` 88 and a thinner one in 36 | `f88_tux_zoom.png`, `f88_tux_now.png` |
| F89 | **partly**: the kneeling head is Holmes, but it is bleached cream-white next to the kneeling frames before and after, with a white patch on the lapel, a pale strip under the chin and black fragments near the head in some dumps | `f89_kneeling_now.png` (d012, d019 against d007, d023), `f89_canim007_now.png`, `f89_head_and_fill_zoom.png` (left) |
| F84 | **still visible, and a new cut**: most of the slate patch at the left is gone, but the cut left a square-edged notch in Mycroft's left shoulder and a hole in the paper he holds; smaller slate pieces remain above the shoulder and right of the pillow, and dotted lines on the lower paper | `f84_bed_before_after.png` (left before, right now) |
| LMY-89 | **still visible**, practically unchanged on screen (under 1% of pixels differ in each crop). The scalloped edge with a pale fringe under the room 53 cot is in the `53DRUG2` redraw's own pixels, and the stair steps of the morgue sheets are in their redraws, so filling around them with plate cannot remove either; the edges themselves need repainting or trimming along a smooth line | `lmy89_cot_before_after.png`, `lmy89_sheets_before_after.png`, `lmy89_drug2_override.png` (magenta is transparent), `lmy89_cot_screen_vs_plate.png` |

New:

| # | Room | What is wrong | Sev | Evidence |
|---|---|---|---|---|
| F90 | 56 | Behind the standing Holmes the window bars have small notches and jogs where the plate fill of `56HBOW` ends | low | `f89_head_and_fill_zoom.png` (right), `f85_after_bow_now.png` |

## Fifth recheck of the audit fixes (2026-12-05, pack after commit 74aa06a, engine `scummvm-phase5-fin`)

Same method as the fourth recheck. Scene 93's blit error in the smoke run was not
looked at. Evidence is in `work/playtest/story-22/keep/`.

| # | Result | Sev now | Evidence |
|---|---|---|---|
| F90 | **fixed**: the window bars behind Holmes are straight through the bow and turn | | `f90_after_bow_now.png`, `f89_f90_zoom.png` (right) |
| F88 | **fixed** apart from a few light pixels at the elbow in `tux_vgs` 88 and 36 | | `f88_tux_zoom.png` |
| F89 | **mostly fixed**: the head is no longer bleached and matches the neighbouring kneeling frames closely. Left over: a pale patch on the lapel, a pale strip under the chin, a pinkish shirt front, and black fragments above the head in some dumps | low | `f89_kneeling_now.png` (d010-d019 against d007, d023), `f89_f90_dense.png` |
| F84 | **still visible**: the notch and the paper hole are undone, but a rectangular blue-grey block remains beside the left shoulder and another right of the pillow, and the lower paper keeps its dotted lines | medium | `f84_bed_before_after.png` (left before, right now) |
| LMY-89, cot | **better, still visible**: the scalloped band is gone; the new lower line is ragged, with a few light blocks hanging from it and dark spikes beside the hanging arm and the right leg | low | `lmy89_cot_before_after.png`, `lmy89_cot_zoom.png`, `lmy89_drug2_override.png` |
| LMY-89, sheets | **still visible**, practically unchanged on screen. The grey stair-step rim along the top of the left body is in `scene_015/room_017` (object `Body2`/`Body1`), which this fix did not touch; the lower edge of `15SHEET1` (`room_031`) also still steps | medium | `lmy89_sheets_before_after.png`, `lmy89_sheet_screen_plate_1996.png` (screen, plate, 1996), `lmy89_body_sheet_room017.png`, `lmy89_room_031_override.png` |

## Sixth recheck of the audit fixes (2026-12-05, pack after commit e294e7a, engine `scummvm-phase5-fin`)

Rooms 77, 15 and 53 (scene jumps, viewing only), and the finale replayed from
`p16_den` up to the sickroom talk in 77. The knighting was not replayed: its
files (`canim_007`) and the cot (`room_008`) have not changed since the fifth
recheck, so its dumps were reused. "Play size" means the 1280x960 frame viewed
without enlargement. Evidence is in `work/playtest/story-23/keep/`.

| # | Result | Sev | Evidence |
|---|---|---|---|
| F84 | **fixed**: no blue-grey blocks, no notch, no dotted paper lines (new faults F91, F92 from the regeneration) | | `f84_bed_before_after.png` |
| LMY-89, sheets | **mostly fixed**: the stair rim along the top of the left body is gone. The lower edge of the front sheet still steps and the right body's sheet is still ragged; at play size both show if looked for | low | `lmy89_sheets_before_after.png`, `lmy89_body_sheet_zoom.png`, `s15_playsize.png` |
| LMY-89, cot | **unchanged**. At play size: a thin broken row of pale ticks and two short dark points under the left cot, in a dim corner; barely noticeable unless looked for | low | `remains_playsize_1to1.png` (first panel), `s53_playsize.png` |
| F89 remains | **unchanged**. At play size: the black fragments above the head (a short dark bar, and a broken piece beside the sword in some frames) are noticeable because the eye is on the kneeling head; the lapel patch reads like a white buttonhole and the chin strip is barely visible | low | `remains_playsize_1to1.png` (second and third panels) |

New (both in the regenerated `77MTALK`, `scene_077/room_024`):

| # | Room | What is wrong | Sev | Evidence |
|---|---|---|---|---|
| F91 | 77 | Brown holes through the papers Mycroft holds (the headboard shows through, with a red spot on the lower sheet) in many frames, among them the finale talk; plain at play size | medium | `f91_finale_sickroom.png`, `f91_f92_frames_brightened.png` (25, 45, 60, 105), `f84_bed_zoom.png` |
| F92 | 77 | Mycroft sits on a chair on top of the bed: chair seat and legs and a hanging red cloth are in the frames. The footboard hides most of it, but a dark chair leg shows below the pillow. He also looks dimmer than before the regeneration | medium | `f91_frame000.png` (the override: magenta is transparent), `m77_playsize.png` |

## Seventh recheck of the audit fixes (2026-12-05, pack after commit 00809ed, engine `scummvm-phase5-fin`)

Rooms 77, 15 and 53 (scene jumps, viewing only) and the finale replayed from
`p16_den` through the audience. "Play size" is the 1280x960 frame viewed without
enlargement. Evidence is in `work/playtest/story-24/keep/`.

| # | Result | At play size | Sev | Evidence |
|---|---|---|---|---|
| F93 (new) | A black stair-step line now runs along the top edge of the front morgue sheet, across the sheet of the body behind it. It came with this fix: the trimmed strip inside the 1996 outline is filled with room plate (dark wall) although another sheet lies behind there | **plain to see** | medium | `lmy89_left_sheet_zoom.png` (left before, right now), `s15_playsize.png` |
| LMY-89, sheets | The stair steps on the lower edge of the front sheet and the ragged right-hand sheet are smoothed. Apart from F93 nothing stands out | only when looked for (slightly soft edges) | low | `lmy89_sheets_before_after.png` |
| LMY-89, cot | Unchanged since the fifth recheck (pale ticks under the left cot) | only when looked for | low | `../story-23/keep/remains_playsize_1to1.png` |
| F91 | The brown holes are filled. The fill left a soft smear round Mycroft's left hand and the papers, and dotted lines on the sheets | the smear shows when looking at the papers; the dotted lines only when looked for | low | `f92_finale_sickroom.png`, `f91_all_papers.png` |
| F92 | The chair is gone and he is a little brighter, still dim. The cut left ragged strands along the trouser legs and at the blanket | only when looked for; the footboard hides most of it | low | `f92_bed_before_after.png`, `f91_f92_frames.png`, `m77_playsize.png` |
| F89, black fragments | **Unchanged on screen**: the dumps d010-d019 are pixel-identical to the fifth recheck round the head. The override frames themselves are clean there, so the fragments are probably 1996 pixels showing where the override is transparent (inferred, not proved) | noticeable but minor: a short dark bar above the kneeling head | low | `f89_kneeling_now.png`, `f89_playsize_1to1.png`, `f89_canim007_frame012_head.png` (magenta is transparent) |
| F89, lapel patch and chin strip | Unchanged | the patch reads as a white buttonhole; the strip only when looked for | low | `f89_playsize_1to1.png` |

## Eighth recheck of the audit fixes (2026-12-05, pack at HEAD db16d3f, engine `scummvm-phase5-fin`)

The commit was named as b7a5b35; the repository's head is `db16d3f` ("F93 sheet
fill over the bodies, F89 bar covered with plate"). Rooms 77, 15 and 53 by scene
jump (viewing only) and the finale replayed from `p16_den` through the audience.
"Play size" is the 1280x960 frame without enlargement. Evidence is in
`work/playtest/story-25/keep/`.

**Open (plainly visible at play size):**

| # | Result | Sev | Evidence |
|---|---|---|---|
| F89, dark bar | **Not fixed**: the knighting dumps d010-d019 differ from the last round by about 100 of 14400 pixels in the head area. The short black bar above the kneeling head and, in some frames, a stepped line running from it toward the Queen are still there and easy to see while the head is on screen | medium | `f89_kneeling_now.png`, `f89_playsize_1to1.png` |

**Fixed:** F93, the black seam between the morgue sheets is gone and the front
sheet shows a smooth edge over the body behind (`f93_sheet_before_after.png`,
`s15_playsize.png`).

**Accepted (provisionally).** Unchanged since the last rechecks and only visible
when looked for at play size; the reason recorded in `docs/r2c-review.md` is that
removing them would mean repainting frames by hand. This is the main thread's
decision recorded at its request, not yet confirmed by the user (it lists them in
LMY-161 for the user's look at the build):

| Item | What remains | Evidence |
|---|---|---|
| LMY-89, sheets | slightly soft edges on the morgue sheets | `lmy89_sheets_before_after.png` |
| LMY-89, cot | a thin row of pale ticks under the left cot in room 53, in a dim corner | `../story-23/keep/remains_playsize_1to1.png` |
| F91 | soft smear round Mycroft's left hand and the papers, and dotted lines on the sheets; the smear shows if you look at the papers | `../story-24/keep/f92_finale_sickroom.png` |
| F92 | ragged strands along the trouser legs and the blanket, mostly behind the footboard | `../story-24/keep/f91_f92_frames.png` |
| F89, lapel patch and chin strip | a pale patch that reads as a buttonhole, and a pale strip under the chin | `../story-24/keep/f89_kneeling_now.png` |

## Ninth check: knighting reverted, F89 accepted (2026-12-05, pack after commit b2a8cab)

The knighting frames (`scene_056/canim_007`) were restored to the `db16d3f` state.
The dark bar above the kneeling head is the old blocky blade of the Queen's
sword, which the redraw keeps; automatic redraws damaged the head, so the sword
is left as it is (`docs/r2c-review.md`, LMY-161). **F89 is accepted
(provisional)**: the bar is a small dark piece over the kneeling head that shows
plainly while that head is on screen, but removing it needs hand repainting. This
is the main thread's decision recorded at its request, not yet confirmed by the
user. The open-fault table is empty.

Check that nothing else changed in room 56: the finale was replayed from
`p16_den` with the same dense dumps and compared with the eighth recheck's
(`work/playtest/story-25` against `story-26`). In the head area of d010-d019 the
frames equal the earlier ones and the bar is still there
(`d012_before_after.png`: left eighth recheck, right now). The only other
differences are the Queen's outline from a one-frame timing shift in her
animation and a thin sliver of about 300 pixels at a door seam of the wardrobe at
the left, constant from d000 on. The room 56 plate was rewritten at 20:15, after
the eighth recheck's replay, so the sliver comes from the plate; it is not
visible without a side-by-side. Evidence: `work/playtest/story-26/`.

## Tenth check: morgue right-hand body, and Holmes in the sickroom (2026-12-05, working pack, not yet committed; engine `scummvm-phase5-fin`)

Evidence is in `work/playtest/story-27/keep/`. Play size is the 1280x960 frame.

**1. Morgue (15), the right-hand body `15PBUTT` (room_033), redrawn.** Seen from
`p16_bak5.000` with the post-load scene jump to 15 (viewing only), at play size
and enlarged (`s15_playsize.png`, `f94_right_body_zoom.png`).

| Point | Result |
|---|---|
| Rose tattoo | **reads**: a small red rose with a green leaf on the right shoulder blade, clearly a red spot at play size |
| Sheet texture and shading | much better than before: folds and shading read as cloth |
| F94 (new): grey patch to the right | **plainly visible** at play size: a flat blue-grey wedge to the right of the back, between the body and the Holmes figure's cape, with no sheet or table behind it |
| F94: lower edge | **off**: the lower edge is shredded into torn strips with dark gaps that show the table legs, ends in a hard straight horizontal cut across the sheet, and a ragged diagonal on the right. Orange and blue specks run along the right edge of the sheet. The back's skin is softer than the sheet (low resolution) |

Sev: medium. Open until redone.

**2. Sickroom (77): is Holmes floating above Mycroft?** No: that was an artefact of
my scene jump, not the game's placement.

- The m77 still came from `p16_den.000` with `SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SCENE=77`
  (the same still without `--pack` is the right-hand panel). A post-load jump
  keeps the hero's coordinates from the previous room; the save is in room 53
  with Holmes at (308, 285), which in room 77 is the top of the bed head, and the
  save has him still in the sailor disguise. Both the pack and the 1996 data
  draw him at that same spot (`f95_sickroom_jump_pack_vs_1996.png`), so the
  redraw did not move him.
- Played naturally (the finale from `p16_den.000`: look at Scarrett, then
  click through the dialogue, `story-10/fin4.txt` cut after its `f05` dump,
  frames `story-25/fin` and `story-27/fin_orig`), scene 77 starts with Holmes
  at (182, 347) on the floor at the left, in his cape, in both the pack and
  1996 (`f95_sickroom_natural_pack_vs_1996.png`). He is not in disguise there
  and does not float.
- Bed and wall: in both versions the headboard stands against the wall with no
  floor visible behind it. The pack's bed is placed where the 1996 bed is; the
  redraw does not push it closer to the wall.

## Eleventh check: morgue right-hand body rebuilt (2026-12-05, pack after commit a07244d, engine `scummvm-phase5-fin`)

`p16_bak5.000` with the scene jump to 15 (viewing only), at play size and
enlarged. Evidence is in `work/playtest/story-28/keep/`.

| Point | Result |
|---|---|
| F94, grey wedge to the right of the back | **gone** |
| F94, shredded lower edge and hard horizontal cut | **gone**: the sheet drapes to a soft, faded hem |
| Rose tattoo | **still reads**: a small red rose with a green leaf on the right shoulder blade |
| Sheet | textured, shaded and in line with the left-hand sheets (`s15_playsize.png`, `f94_right_body_zoom.png`) |
| Small remains | a few orange, pink and blue pixels along the right edge of the sheet; they are in the 1996 sheet too (`f94_right_edge_specks_pack_vs_1996.png`); and a small dark notch at the left where the sheet meets the table top. Both show only when looked for at play size |

**F95 (new, low to medium):** a short black stair-stepped diagonal line to the
right of the table leg, just under the sheet's hem (about x 755-810, y 785-850
in the 1280x960 frame). It is plain at play size, is not in the 1996 frame
(`f94_bottom_right_pack_vs_1996.png`: pack left, 1996 right) and was already
there in the tenth check ("ragged diagonal on the right"). Which object draws it
is not identified; it is not part of the new body.

## Twelfth check: morgue shadow shape (2026-12-05, pack after commit 3ca86aa, engine `scummvm-phase5-fin`)

`p16_bak5.000` with the scene jump to 15 (viewing only), at play size and
enlarged. Evidence is in `work/playtest/story-29/keep/`.

| # | Result | Evidence |
|---|---|---|
| F95 | **fixed**: the black diagonal beside the right table leg (x 755-810, y 785-850) is gone; the plate's light and shadow run through there cleanly | `f95_before_now_1996.png` (before, now, 1996) |
| Shadows under the tables | **fine**: the soft floor shadows under both tables follow the plate and have no hard edges | `shadows_pack_vs_1996.png` (pack above, 1996 below), `s15_playsize.png` |

**F96 (new, low):** beside the right leg of the left table (about x 345-360,
y 800-880) the floor-tile joint now steps in a light staircase right of the leg;
it was a smooth line before this change (`leftleg_before_now_1996.png`: before,
now, 1996). Faintly visible at play size; it shows when looked for.

Seen, not filed: a dark caster or bracket shape under the right-hand table at
about x 735-770, y 845-900 is in the pack before and after this change and not
in the 1996 frame (`wheel_before_now_1996.png`); its source was not looked at.

**Open list after this check:** F96 (low). F95 and F94 are fixed. The accepted
items remain those of the "Eighth recheck" and "Ninth check".

## Not covered (needs a second pass)

Dialogue text and the journal (dumps taken during the prologue talk were not
kept); inventory; Wiggins, Scotland Yard, Diogenes interior, St Bart's and the lab
as natural entries; story-state changes (body removed, door opened);
writing legibility beyond the Baker Street banner; NPC walks in 33 and 36 under
natural entry.

## Tooling

- `tools/playtest_story.py SCRIPT OUTDIR [--save F] [--origsave] [--no-pack] [--env K=V]`:
  like `playtest_rosetattoo.py` but a new game is the default (no save), it prints
  decoded LOG/OBJECTS lines, and it defaults to the engine and combined pack above.
- `tools/playtest_sheet.py OUT.jpg COLS frame.png...`: contact sheet (needs Pillow, `uv run --with pillow`).
- Scripts in `tools/playtest_scripts/`: `story_boot.txt` (new game to Baker
  Street, about 5.5 min), `story_save_baker.txt` (boot, then save to slot 1 through
  the Options menu), `story_room_sweep.txt` (jump sweep).
- Lessons: (1) the cutscenes need many frames: `waitframes 6700` after the
  title, then a click every 45 frames to advance talk, until scene 1 is idle.
  (2) A save from the ScummVM dialog hangs under the dummy driver (the scripted
  hook is not polled inside it); run with `--origsave` so the engine's own dialog
  is used, then rclick on empty floor, `verb Options`, click Save (500,306), click
  a slot row (260,290), type a name, `key return`. A save restores in 2 s with
  `--save F --origsave` (the saved slot is `rosetattoo.000`; saves are in
  `work/playtest/story-saves/`, not committed). (3) `verb Zzz` fails and lists
  the open menu, a cheap way to read a hotspot's verbs. (4) `autosave_period`
  produced nothing. (5) Dismiss description boxes by clicking floor; each click
  also walks the hero.
