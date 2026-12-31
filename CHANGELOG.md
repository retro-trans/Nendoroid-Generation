# Changelog

## 0.8.0 - 2026-12-31 (first public release)

- The game is byte for byte the same as test build 0.1.5. Only the version number is new, so saves and test results carry over.
- Everything in the test builds below is included.

## 0.1.5 - 2026-12-30 (not released)

- Yellow info boxes (Characters, Equipment, shop) no longer show a short blue line at each side. The menu picture's erased area had cut one row off the box's side pieces; it had also cut the bottom off the L/R button icon.
- The same kind of nick is repaired in the portrait background, two mood faces, and the minigame and battle result pictures.
- `tools/textures.py` now stops the build if a redraw touches neighbouring art.
- The tools work from a fresh copy of the repository: they fall back to the `*.en.json` files, and the pictures are always built.

## 0.1.4 - 2026-12-30 (not released)

- Shop: the outfit list's button hint is "Skill Info"; "Skill Description" ran over "Back".
- Shop: the price line shows one times sign ("50G x 11", not "50G x x11"), and owned items show a plain number.
- Equipment, first page: the five names on the right are drawn at 0.6 size so long ones no longer cover their icons and the portrait. Nine program instructions; the lists on the left keep their size.
- `tools/tl.py mcheck` reports labels that hold only a run-time value. The game stops for good if such a label has no fixed character before its value is known.

## 0.1.3 - 2026-12-30 (not released)

- The game's English letters, digits and punctuation are now Noto Sans, each at its own width, with 5-pixel spaces. The game's own symbols (stars, notes, arrows) and text painted into images are unchanged.
- Options: "Data Install" is on one line, level with the other labels.
- New tool `tools/font_sim.py` draws text by the game's rules beside real Noto Sans. At full size its picture matches the emulator's.

## 0.1.2 - 2026-12-30 (not released)

- Item descriptions run on as one paragraph, and help texts are broken into lines of even length, so no line holds a single short word.

## 0.1.1 - 2026-12-30 (not released)

Fixes from the first playtest (three missions played from a new game):

- The help bar at the bottom of the menus ran words together ("a little.Restores"). A space now stands where the line break was.
- 24 item, equipment and union skill texts were too long for the help bar and were cut off. They are shorter now.
- Item descriptions no longer run past their window in battle.
- Mission descriptions stay on their ruled lines, and the goal text stays inside its frame. 21 descriptions and 3 goals were shortened.
- Mission names ending in "!" were split onto two lines. 18 long names were shortened, for example "Strange Academy Events" and "Game Tournament Begins!".
- Room names no longer lose their first letter. Rooms use the short place name, for example "Academy: 2F Classroom B" and "Labyrinth: Junction".
- The caution card no longer touches the mascot.
- `tools/tl.py mcheck` now reports help texts, mission names and place names that are too wide.
- Saves made with 0.1.0 load normally. They show the old mission name until they are saved again.

## 0.1.0 - 2026-12-30 (first build, not released)

- English text everywhere: story, sub missions, room talk, choices, menus, battle, shop, items, skills, missions, help, system and save messages, staff roll.
- English versions of the text painted into images: title menu, options, chapter titles, battle and minigame banners, tutorial and rule cards, tags and buttons.
- Letters are drawn and measured at their own width, with narrower spaces.
- Data Install is not supported. If install data exists it is ignored; the DLC folder is still read.
- Fixed while testing this build:
  - An existing data install made the game hang on NOW LOADING.
  - Text ran out of its box in the dance results, the song list, the room menus and the minigame pause menu.
  - The first Data Install message needed scrolling.
