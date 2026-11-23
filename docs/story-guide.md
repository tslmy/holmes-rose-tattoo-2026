# Story and semantic guide

What *The Case of the Rose Tattoo* is about, where it happens, and what a
remastered room or sprite must keep true to the story. Read it before
redrawing, judging or play-testing anything. It is written from public
walkthroughs (sources at the end), in our own words; details marked
*(unverified)* come from second-hand summaries and should be checked in game.
Scene/room numbers are not in the walkthroughs: when you map a location to a
`scene_NNN`/room, add the number here.

## The story in one paragraph

London, 1889-ish. An explosion wrecks the Diogenes Club; Mycroft Holmes is
badly hurt and Sir Hubert Fortescue is killed. The blast was deliberate (a
clock-timed charge of fulminated mercury). Thomas Pratt, a civil servant, is
pulled shot from the Thames. A secret explosive formula by Professor Dewar has
gone missing from the Ministry and turned up again, and a committee of
officials (Lord Lawton, Sir Avery Fanshawe, Silverbridge, Bledsoe) wants the
inquiry stopped. Sherlock and Watson work through London society and its
underworld: a kidnapped boy, a Prussian agent (Colonel Moellendorf), a forged
composite photograph threatening a royal scandal, counterfeit notes, and an
opium den. The trail ends behind the beaded curtain of the Weary Punt with
Vincent Scarrett, the opium-eating mastermind; Misteray of the import/export
front is his associate; the German side reaches up to the Imperial Chancellor.

## Order of play (rough)

0. **Prologue (about 5 minutes of cutscene, no control).** Title, then a
   dream-like run: 221B (Watson reads while Holmes paces, Mrs Hudson brings a
   note), the Diogenes Club before the bomb (Forbes, a member asleep), the street
   outside, the explosion, then Watson waking in 221B. Control starts in
   Baker Street.
1. **Baker Street start, with Watson as the player** (the game's flag 76,
   "player is Holmes", is clear). Look at the scarf and the kiosk, then Wake
   Wiggins (a hidden hotspot in the red lower stall), talk to him; the map opens
   from the right edge. Holmes is injured in spirit and stays in 221B; the map
   icons for Scotland Yard and later places are far off screen (the map scrolls).
2. **The explosion, played by Watson, then Holmes.** Scotland Yard street:
   talk to the constable (his first topics) and to Augie (he only offers Talk
   after the constable chat sends the mark away), pay the half-crown topic,
   then the constable's "explosion in Pall Mall" topic puts the Club and St
   Bart's on the map (flags 6 and 13). St Bart's: Look at the directional signs,
   the balcony patients and the gurney patient, talk to the gurney patient, then
   the matron (topics chain; "Is Dr. McCabe still the staff coroner?" needs those
   looks and talks first) to be let into the morgue. The Club's interior and
   the 221B lab work follow; Watson hands over to Holmes (flag 76 set) after the
   lab. Do the Club before St Bart's if the walkthrough says so; the flags above
   are the game's own gates (decoded with `tools/playtest_talk.py`).
3. **The investigation.** Mycroft's flat (Dorcester Arms), Lord Lawton's
   house, the Billiard Academy, Pratt's loft, Neville's Baths, Dewar's lab,
   the Silverbridge house (kidnapping), St James Park, Old Sherman's animal
   shop, Castle Street / Deveraux Place, Cleopatra's Needle, Needham's
   lodging, Cambridge (Maudlin College), Hemming's studio, the Daily
   Telegraph, Lady Lockridge's town house, Jacob Farthington's chambers,
   Kensington Palace (the Kaiser).
4. **The endgame.** Croydon Aerodrome, Dewar again, the Lloyd-Jones
   bungalow, Rumsey's haberdashery, Burlington jewellers, St James Park again,
   Spitalfields (phrenologist, greengrocer, Mrs Ratchett, disguise), Neville's
   Baths again, the Ministry of Defence, Hargrove Studios, the import/export
   office, the Weary Punt (twice).

Locations appear on the London map as the story unlocks them; many can be
visited in any order. Holmes's verbs: look, talk (numbered topics that grow as
you learn things), pick up, use, give, open/close, plus the 221B lab table
(beakers, tripod, Bunsen burner, chemicals) for analysis.

## Locations and what must stay true

Lighting, damage and people are story facts, not style choices. A redraw that
lights a dark room, repairs a wrecked one, or adds or removes a person can
mislead the player or contradict the script.

| Location | Must keep |
|---|---|
| Baker Street exterior | Street with a newspaper stand and a stall where Wiggins sleeps; a scarf lies near the stand. The 221B door. |
| 221B sitting room | Holmes's lab table (beakers, tripod, Bunsen burner, sulfite bath), a desk with a pistol, billy club and bull's-eye lantern; Watson present. Bedroom with wardrobe (disguises) and a gramophone. |
| Scotland Yard street / Station House | Augie the informer at a stall, a constable at the gate. Inside: Lestrade, desk sergeant Duncan, a shelf of encyclopaedias, a prisoner. |
| Diogenes Club (before the bomb) | Scenes 9 and 59 show the Club intact, before the explosion: keep them as the original's mood and brightness. |
| Diogenes Club exterior | Scenes 6, 7, 8 are the wrecked Club. Aftermath of a bomb: fire wagon, smouldering debris at lower left, a police constable. Must look freshly blasted, not tidy. |
| Club bar room | Portraits (one of Mycroft), a snuff box on the floor. |
| Club lounge | The grandfather clock **lying on its side**, the clock face in sandy residue, Fortescue's leather chair. Wreckage stays. |
| Stranger's Room | Collapsed wreckage with a support beam; **dark** until Holmes uses the lantern. Do not light it. |
| St Bart's | Matron's desk, a patient on a gurney, a coughing patient on a balcony; the morgue (Dr McCabe, Fortescue's body, a cabinet with a charred tweed suit); the ward where Mycroft lies delirious in bed 3 with water and morphine on the nightstand. |
| Mycroft's flat | Glass-fronted bookcase, a Bible, desk with candlestick on foolscap, a roll-top desk. |
| Lord Lawton's house | Butler Jenkins; antechamber with a dusty settee, a locked album, a piano with a red jeweller's box; billiard room with a portrait over the fireplace and a case of fake books. |
| Pratt's loft | Painter's room: canvas, easel, wardrobe, deal table with a hat pin, dustbin; bedroom with a fireplace, a coal box, a photograph, papers, a hookah. |
| Neville's Baths | Steam-bath house: counter, radiator, attendant Adrian Russell, a hookah, a boiler with a valve, a sweat cabinet. Mildew; steam is plausible. |
| Dewar's lab | A chemist's lab with a **cold** stove (a paper copy of the formula is inside). |
| Silverbridge house | Hall with a woman's portrait, a child's blanket, hoop and toy train, a bowl of peppermints; study with smelling salts, a boy's portrait, a chessboard, a scratched table, a secret panel. A household missing its child. |
| St James Park | Birdseed seller Birdy with a barrel organ, Fred the macaque, the lake with Sir Avery's birds and his servant Hodgkins (a Crimean veteran). Daylight park. |
| Old Sherman's Animal Emporium | Pet shop: a birdhouse with a mongoose, Toby the dog. |
| Castle Street / Deveraux Place | Shops (stationer, sweets); a locked door with a mail slot; a woman killed by a lorry (Red Millie). |
| Cleopatra's Needle | Thames embankment in bright fog (not night, per the original art): Constable Roach, stone steps with **blood**, a gaff hook. The walkthroughs say the steps need the lantern; check in game. |
| Needham's lodging | Wherryman's room: sea chest with a wet cravat, fireplace with black shoes, a watch on the mantel. |
| Cambridge, Maudlin College | Porter Fleming with a cup of ale, cricket gear, books of class portraits. |
| Hemming's studio | Artist's room: celluloid, a sink, photographs. |
| Daily Telegraph | Newspaper office with posters and a portrait gallery; Freeman. |
| Lady Lockridge's town house | Violin, piano with photographs, an engagement photo. |
| Kensington Palace | Photographs, a bookcase, a bust of Frederick the Great; the Kaiser enters. |
| Croydon Aerodrome | An airfield of the period (balloons/airships, sheds), Colonel Moellendorf; a shed whose lock Holmes forces to free Wiggins. *(look unverified)* |
| Lloyd-Jones bungalow | A couch and a player piano; Lloyd-Jones ill, his sister present; later asleep on the couch. |
| Rumsey's haberdashery | Shop counter, "Stitch" Rumsey (ex-counterfeiter), a customer (Mrs Rowbottom), buttons on the desk. |
| Burlington jewellers | Clerk, ring cases, a strong-room door, a register. |
| Spitalfields | Phrenologist's studio; a greengrocer with shelves (marmalade on the top shelf), a guard and a copy book; through a door, the Ratchetts' room with a fireplace, kindling, coffee pot and a workbox. Poor East End. |
| Ministry of Defence | Office with shelves, open windows, papers on the floor, clerk Whitney at a desk, a dustbin. |
| Hargrove Studios | Photographer's studio: curtain to a back room, camera, rug, a cabinet, a telephone. |
| Import/export office | Locked door (calendar under the door, key pushed out); desk with ledger, a locked drawer, an **aquarium**; managing director Misteray. |
| The Weary Punt | Riverside pub: barman, matches, a **parrot**, a **beaded curtain** to an opium den in the back where Scarrett waits. Dim, smoky. |

## Things a remaster must not change

- **Darkness that is a puzzle**: the Stranger's Room is dark until the lantern
  is used (Cleopatra's Needle is a bright fog scene in the original). Room 8 (the bombed, dark ruin) stays
  unlit by the user's decision (LMY-77).
- **Damage that is the plot**: after the bomb the Diogenes Club (scenes 6, 7,
  8) is wrecked and keeps its damage; scenes 9 and 59 show it before the bomb.
- **Who is present**: do not add or remove people. Figures that appear or
  vanish with story state are game objects, not background; redrawn
  backgrounds must be people-free plates.
- **Clue objects**: the overturned clock, snuff box, gaff hook and blood on
  the Needle's steps, hat pin, hookah, chessboard, aquarium, parrot, beaded
  curtain, lab glassware, lantern. They must stay recognisable, in place and
  clickable (hotspots must still sit on them).
- **Writing**: signs, posters and labels that the player reads should stay
  legible and say the same thing.
- **Period**: late-Victorian London; no electric light where the original has
  gas or candles, no modern objects.

## Recurring characters

Sherlock Holmes and Dr Watson (Watson: moustache, brown suit, striped orange
and blue scarf outdoors; hatless indoors in some animations, see
`remaster.toml` `descriptions`). Mycroft Holmes (injured, in hospital). Wiggins
(street boy, leader of the Baker Street Irregulars). Inspector Lestrade (and
Gregson). Mrs Hudson (delivers Dewar's note). Check sprite redraws against the
cast sheets in Phase 3; a character must look the same in every room and every
walking direction.

## For play-testers

- Expect locations to open in the order above; a location that never
  appears on the map, or a room you can't leave, is a bug worth reporting.
- After each story event, check that the room changed as it should (a body
  removed, a door opened, a person gone) and that the remastered art shows the
  current state, not a stale one.
- Things known to be fragile: room transitions after loading a save (LMY-52),
  the "To the City" exit in rooms 18 and 68, room 57's exit, NPC walks in rooms
  33 and 36 (all Phase 4).

## Sources

- Dave Timoney's walkthrough (1996), on GameBoomers:
  https://www.gameboomers.com/wtcheats/pcSs/SherlockRT.htm
- Lu Richardson's and Tom Hayes's solutions, mirrored on Just Adventure:
  https://www.justadventure.com/walkthrough/the-lost-files-of-sherlock-holmes-2/
  and https://www.justadventure.com/walkthrough/the-lost-files-of-sherlock-holmes-2-2/
- UHS hints (spoiler-graded): https://www.uhs-hints.com/uhsweb/rosetat.php
