# Debug tools

The emulator is a private copy of PPSSPPHeadless in `work/emulator/headless`: no window, no sound, one memory stick per instance.

| Task | Command |
| --- | --- |
| Start / stop | `python tools/emu.py start game.iso 1`, `python tools/emu.py stop 1` |
| Play and take pictures | `python tools/play.py 1 RUN "circle 1" "~up .3" "=0,-1@60 1"` |
| Jump to a scene | `python tools/testbuild.py work/output/t1.iso "SetNextMission 3 45" "Map_ChangeMap 45 0 0 0 0"`, then New Game |
| The same jump on Japanese data | the same with `JP=1` in the environment |
| Map a shown line to its record | `python tools/review.py A B` (rows), `python tools/luabc.py FILE.lbn` (script) |
| How scripts call the engine | `python tools/luacalls.py Map_SetEncount 40` |
| Program code | `python tools/disasm.py dis 45060 40` |
| Memory, registers, breakpoints | class `Dbg` in `tools/dbg.py` |

Circle confirms, cross goes back, triangle opens the field menu.

## Addresses (module address; add 0x08804000 in the emulator)

| Address | Meaning |
| --- | --- |
| 0xd507c - 0xd56b4 | draw and measure text |
| 0x234540 | pointer to the game progress |
| progress + 0x10 | one byte per main mission; 0xAA = cleared. the two hidden hub entries (Communication, Dance) open at 7 and 10 cleared missions |
| progress + 0x190 | one byte per system flag |

## Limits of the jumps

- A jump skips what earlier missions set up. Jumping to mission 3 stops in the first talk of chapter 2; **the untouched Japanese data stops at the same place**.
- Chapter cards stay on screen until the script releases them, so a jump past chapter 1 shows its card again.
- Test builds must never be released. `make_patch.py` only takes a file named `(English ...)`.
