# Kept cutscenes: would a viewer notice? (2026-12-02)

The goal allows a hero cutscene to keep its r2c6 sprite (the 2x 1996 render) only when a viewer would not notice.
Sources: r2c7 manifest `layers.hero_canims.kept_r2c6` (49) and `layers.npc_canims.kept_r2c6` (3), and the reasons
in `docs/r2c-review.md`. "Noticed" means a person is on screen long enough to see the older, softer render next to
the video figures.

## A. A viewer would not notice (no person to restyle, or the person barely shows): 9
- 57WINDC: fire and explosion, no figure.
- 82WPIPEC: pipe close-up, no figure matte.
- 14WDOORC: the door moves, and Watson is hidden behind it.
- 42VOPEN (NPC): the man is seen only through the door's glass panes.
- 41HSLOT1, 41HSLOT2, 74WSCARF: the figure is mostly hidden. Check this in the engine.
- 45HLSPIK, 45HREAD: head only, small. Check this in the engine.

## B. A viewer would notice: retry needed, grouped by fault
1. **Turns to face the camera where 1996 shows his back (12):** 02HRUN, 02WMATCH, 03MODEL1, 03DRESS, 08HCLCK3,
   11HCHAIR, 15HCABIN, 15HHAT, 25HPAPER, 31HSTILT, 34HSWEAT, 74HSCARF.
   - **Done 2026-12-02 for 11:** back-view identity pictures per costume (`work/gaming-pc-canims/backcast.py`,
     `refs/cast_back_*.png`, COSTUMES `<costume>_back`). Refs are checked by eye; 02WMATCH and 08HCLCK3 needed
     pose notes (seated, crouching). Video at seed 61.
     - In: 02WMATCH, 03MODEL1, 03DRESS, 08HCLCK3, 11HCHAIR, 15HCABIN, 15HHAT, 31HSTILT and 74HSCARF.
     - 34HSWEAT and 25HPAPER still turn for a few frames at one end, so those frames use the r2c6 frame
       (`patch.py --whole`): 34HSWEAT frames 0-4 and 25HPAPER frames 53-59 (under half a second).
   - Left: 02HRUN. It still faces the camera for the second half of the clip.
2. **Invented text label (5):** 15HOPEN1, 15HOPEN2, 27HDESK, 32HTAKE, 34HROLL.
   - **Done 2026-12-02 for 4:** 15HOPEN1, 27HDESK, 32HTAKE and 34HROLL are video with the r2c6 pixels pasted
     back over the label (`work/gaming-pc-canims/helpers/patch.py`, output in `sprites_patched/`, accepted with
     `accept.py --src=sprites_patched`).
     - `--object` takes r2c6 wood, dark and coloured pixels (32HTAKE's cabinet door, 34HROLL's bolster).
     - `--notcloth [--sign]` replaces video pixels that are not grey cloth or skin (15HOPEN1's drawer, 27HDESK's
       paper).
   - 15HOPEN2: **in** (2026-12-02, regen at seed 113 with a plain-drawer note). No text; the open drawer is a dark
     navy recess.
   - Lever: keep the video figure but paste the r2c6 pixels back in the label area (a per-cAnim box), or blank
     the label in the drive frames before generating.
3. **A held or nearby object breaks (11):**
   - **Done 2026-12-02 for 2:** 02HREAD (the newspaper; sign rule, then box pastes over the dark-book frames
     14-38) and 11HBUSTP (object, then sign rule over the bust).
   - Tried: 11HBUSTM. The wall and bust come back, but a white blob at the bust base and a grey blob beside it
     remain in the late frames.
   - Note for room 2: the brown coat reads as skin, so the sign rule keeps it.
   - **Also done 2026-12-02:**
     - 01WIN and 01WOUT: the r2c6 door is pasted back as a box. The mottled door in two frames is in r2c6 too.
     - 42VCLOSE (NPC): r2c6 door pixels, and the whole r2c6 door from frame 22 once he is behind it.
     - 52SPASS (NPC): sign rule plus small boxes. The grey gaps in the bead curtain are in r2c6 too.
   - 11HBOOKT: **in** (2026-12-02, seed 109, dark-bookcase note). The bookcase stays dark wood full of books as it
     opens.
   - 11HBUSTM: still kept. Regens with a bust note (seed 109) and with the bust in the ref (seed 139) still make a
     white blob, and the patch leaves white fragments. A fourth try (holmes_cape_back, seed 163) keeps his back to
     the camera, but 1996 swaps the cream bust for a silver one in front of a blue wall panel, and the video keeps
     one pale bust and no panel. This is the play-through's LMY-145.
   - 25WBEADS: **in** (2026-12-02). Regen at seed 101 with a dark-brown-suit note, then the grey slab pixels
     right of Watson are replaced with r2c6 bead-curtain pixels. The closed grey curtain at the start and end is as
     in 1996.
   - 14WDOORO: still kept. A third try (seed 101, plain-door note) faces the camera where 1996 shows his back,
     with grey patches and a black door. A fourth try with a watson_street back-view identity (seed 103) does the
     same, so the drive frames likely need a fresh matte.
   - 02HREAD: the newspaper;
   - 02HGASO: the gas fitting;
   - 02HPHOT1: the photo;
   - 11HBUSTM, 11HBUSTP: the silver bust;
   - 11HBOOKT: the bookcase;
   - 14WDOORO: the door, white text;
   - 25WBEADS: the bead curtain;
   - 01WIN, 01WOUT: door patches;
   - 42VCLOSE (NPC): the door panes.
   - Lever: composite. Take the figure from the video and the object pixels from r2c6, using the object region of
     the matte (`work/mattes`).
4. **The figure itself goes wrong (6):**
   - 15WLOOK: pale face;
   - 20HPUP: **in** (2026-12-02, fourth try, holmes_cape_back, seed 97). Costume right; he turns to the camera in
     frames 3-10 as 1996 does.
   - 14WREAD: crawl gate;
   - 24HCLOTH: the figure is lost;
   - 10CSHAKE: coats swap in three tries. On the fourth (2026-12-02), with the bowler man as the identity picture,
     his coat is right, but Holmes vanishes in the doorway mid-clip and grey patches appear. A fifth try (seed 167) does the same. Holmes is
     inside the door's matte area in 1996, so the video draws door there. Next lever: composite Holmes's own video
     (holmes_cape) over the door area.
5. **Structure (9):**
   - 02HCON: **in** (2026-12-02, seed 151). One costume (holmes_gown) with a prompt note describing the change; he
     hangs up the gown and leaves in the grey cape coat as 1996 does.
   - 02HCOFF: still kept. The same approach starts him in the tan gown with a greenish cape, where 1996 opens in
     the grey cape coat. With holmes_cape (seed 157) the start is right and the gown is on by frame 68, but from frame 98
     he wears a grey double-breasted overcoat again; recolouring does not fix it, and splicing in the gown run
     changes his jacket and colour cast. Next: generate frames 90-123 as their own clip with holmes_gown.
   - 15HHUBEX, 15HHUBLA, 15HXPRAB, 15HXPRAR, 15HSHEET, 48HSERCH: a body lies in the cAnim. Fix: video figure
     composited over the r2c6 body.
   - 20WRUN: needs a bareheaded Watson costume in a dark suit.

- 02HPHOT1: **in** (2026-12-02, seed 107, pale-photograph note). The photo is a pale card; in the last frames he
  still holds it where 1996 has put it down.

Batch of 2026-12-02 (seed 71; refs at seed 67):
- In: 48HSERCH (regen at seed 73 with a uniform note: green uniform, red collar), 20WRUN (watson_indoor), 14WREAD, 15WLOOK (natural skin note), and 15HSHEET. 15HSHEET was recoloured to the
  r2c6 frame (`helpers/recolor.py`, Lab mean/std).
- Still kept:
  - Morgue set, regen at seed 127 with a sheet note: 15HHUBEX, 15HHUBLA and 15HXPRAR are **in**. The sheet is a sheet
    and the body lies as in 1996; the gap at the foot of the sheet is in the 1996 matte too.
  - 15HXPRAB: **in** (2026-12-02, seed 137). Its ref now shows the body too (`TWO` entry); the corpse lies on his
    back, head at the left, under the sheet.
  - 24HCLOTH: **in** (2026-12-02). Regen at seed 139 with the cloth in its ref, then the r2c6 clothes rack is
    pasted left of Holmes in frames 22-30; frame 31 repeats frame 30 (its video frame was broken).
  - 02HRUN: still faces the camera from frame 12 on after five tries (seeds 83 and 149 with the back-view identity).
    Next lever: split the clip at the turn and generate the second half from a back-view ref alone.
  - 02HGASO: **in** (2026-12-02, seed 131, clear-glassware note).

Status: see `docs/r2c-review.md` items 26-28 for what is done. The play-through (`docs/playtest-story.md`) should note any of these it sees.

## Status 2026-12-02 (after the last levers, `docs/r2c-review.md` item 35)
- Hero layer: 620 video and 9 kept (r2c6). NPC layer: 40 video and 1 kept (42VOPEN, group A).
- In since the previous status: 02HRUN and 02HCOFF (split clips; 02HRUN's tail has the back-view ref pinned as its
  first frames), 11HBUSTM (video Holmes over the r2c6 frame) and 14WDOORO (new matte from a background difference).
- 8 kept are group A (no person to restyle, or barely visible): 57WINDC, 82WPIPEC, 14WDOORC, 41HSLOT1, 41HSLOT2,
  74WSCARF, 45HLSPIK and 45HREAD. 41HSLOT1/2, 74WSCARF and the 45H pair still want an in-engine look.
- 1 kept a viewer would notice: 10CSHAKE (the Dorchester Arms handshake, 69 frames).
  - The two-person composite (`work/gaming-pc-canims/helpers/two_over.py`, output in `sprites_patched/`) is close.
    Left: a grey hand fragment from the Holmes video in the handshake (about frames 31-35), and the bowler man walking
    back in behind the door (frames 45-55) looks ghosted.
  - Next: drop Holmes-video pixels left of his own hand (per-row leftmost run), and for frames 45-55 use the bowler
    video only where it is dark coat (the door leaf from r2c6 on top).
  - Until then it stays r2c6. LMY-148's provisional default ("keep" room-object people as 2x 1996) also makes this
    one match the hero sprites around it.
