# Coverage of build 0.8.0

0.8.0 is byte for byte the same as test build 0.1.5, so the tests below on earlier builds carry over as described.

## Translation

| Source | Records | Translated |
| --- | --- | --- |
| Dialogue and choices | 3,139 unique, 15,169 places | all |
| Tables: menus, items, skills, missions, room talk, staff roll... | 3,314 unique, 5,415 rows | all |
| Program: system, save, install messages | 152 | 148; the other 4 are line-break fragments the game never uses |
| Images | 6,956 occurrences scanned, every unique one inspected | all interface text except the list below |

`tools/verify.py` reads the finished ISO back and compares every record, and checks that nothing else changed.
All rows were compared with the Japanese once for accuracy, then edited and proofread, by the same translator (Claude). No second person has reviewed them.

### Kept in Japanese on purpose

- The title logo, also in the two movies, the icons and the staff roll. It contains "nendoroid generation" in Latin letters.
- Scenery and costumes: the festival fan, armband, daruma, fire hydrant sign, blackboard, timetables, whiteboard.
- Unreadable parts of names at the edge of screenshots inside the tutorial cards.

### Uncertain

- Staff names have no reading in the source. Many romanisations are guesses.
- Names of the original villains (Negacry, Kokurei, Papkina, Isekotz, Barizogarn, Bisteri) are this project's own.
- Glossary entries marked `"confirmed": false` in `work/glossary/characters.json` were not checked against a page.

## Playtest (PPSSPP, headless)

Seen in English without a CPU exception; screens marked * were reached through test builds or by editing the progress in memory:

- Boot, title menu, options, new game, load, save, field menu, equipment*, shop*, mission list and sheet, accept and leave.
- Opening of the story, Nendoro Manor, Nendoro Temple*, the hub*, chapter cards 0, 1* and 2*.
- Battles with skills, tutorial cards, results, Game Over*.
- Room*: talk, menus, Look That Way!, its rules and pause menu.
- Dance*: menus, a full dance, results, pause.
- Data Install: every step to the end, then a reboot with the data present.
- Staff roll*.

Build 0.1.0 itself: boot, new game and opening, load, manor, hub, room, first Data Install message. The other screens were seen in earlier test builds with the same text and program, apart from the fixes in the changelog.

### Normal playthrough of the first three missions

Played from a new game on 0.1.0 without skipping scenes, then rechecked on 0.1.1 and 0.1.2 from in-game saves. The new font of 0.1.3 was seen in Options, dialogue, field menus, missions and battle. No CPU exception.

- Cleared: the first mission, "Strange Academy Events" and "On the Academy Roof". The start of "Game Tournament Begins!" was played with the second party.
- A lost tutorial battle, which restarts, and a lost event battle: Game Over, return to the manor, mission canceled and accepted again.
- Field menu, closet, Costume Room, 1F rooms, save book, mission board, outing map, battle commands including Run (failed attempts), Focus, Items, Charge and Special.
- Eight display defects found and fixed. Evidence is in the local run folder `work/playtests/nendoroid-20261230-0.1.0`.

### Not tested

- **The rest of the story.** Everything after the start of chapter 2, the ending scene and almost all sub missions were only checked by the tools and by reading, not played.
- Chapter cards 3 to 5, the surprise/preemptive banners, status effect words, the outfit messages and the message for a successful escape: only the finished images or text were inspected.
- The two later minigames, watching a saved replay, the corrected dance result text, and the longest map name.
- Real hardware, DLC, ad hoc play.

Mission 4, "The Game Tournament Begins!", was played from start to clear on 0.1.3 (nearly all story lines looked at, both battles, one defeat), then the shop and the Equipment menu; the shop and Equipment fixes were checked on 0.1.4 from an in-game save.
