# File formats

Details are in the header comment of each tool.

| Data | Where | Tool |
| --- | --- | --- |
| Archive `DPLK`, 4,534 files, with 451 more archives inside | `PSP_GAME/USRDIR/DATAPACK.KPD` | `kpd.py` |
| Dialogue: string constants in Lua 5.1 bytecode, UTF-8 | `*.lbn` | `luabc.py` |
| Message tables `MWMS`, UTF-16LE | `*.mwm` | `mwm.py` |
| System and save messages, UTF-8, one pointer each | the program | `ebootpatch.py`, `ebootlib.py` |
| Images `GIM`, alone or inside `.ana` / `.efa` / `.gmo` | archives | `gim.py`, `ana.py`, `textures.py` |
| Font: 28 x 28 cells of 18 px on three pages, with left/right edges per letter; the Latin letters are drawn from Noto Sans, symbols and Japanese are the original ones | `font_00.kpd` | `font.py`, `font_sim.py` |

## Text tags

- `[TALK name]`, `[TALK_L name]`, `[TALK_R name]`: window and speaker. Names come from `work/glossary/speakers.json`.
- `[COL SYS_CHR]`, `[COL SYS_NAM]`, `[COL SYS_DEF]`: colours. In the worksheets `<name>` stands for the character colour.
- `[STR ...]`, `[NUM ...]`: filled in by the game; never changed.

## Text size

Widths are in `tl.width` units; 1 unit is 1 screen pixel in dialogue and about 0.76 in menus.

| Surface | Width x lines |
| --- | --- |
| `[TALK]`, no tag | 396 x 3 |
| `[TALK_L]`, `[TALK_R]` | 330 x 4 |
| Mission description / goal | 185 x 5 / 245 x 2 |
| Item help / equipment skill / skill | 321 x 3 / 288 x 3 / 272 x 3 |
| Help bar | 610 x 1 |
| Room talk | 272 x 4 |
| Dance result | 215 x 2 |

Labelled screenshots with coordinates: `work/ui/`.

## Program changes

- Text: 148 strings; 16 that did not fit moved into unused space, with their pointers. The file does not grow.
- 19 instructions: a space is 5 px instead of 8, and window modes 1 and 2 measure real letter widths instead of 16 px; the Data Install label of the options menu sits on one line (also one data value); nine of them draw the names on the first Equipment page at 0.6 size. They are listed with addresses in `ebootpatch.py`.
- The file name pattern of the installed archive (`DATAPACK\.KPD`) no longer matches, so installed data in `SAVEDATA/ULJS00441DAT` is not opened.
  The folder `ms0:/PSP/GAME/ULJS00441` is left alone because the DLC packs (`DlcPack_NN.EDAT`) are read from it.
- A label needs at least one fixed character (a space counts) besides its `[STR ...]` or `[NUM ...]` value. The game reserves letters when the label is made; with none it enters an endless loop at the first program address (0x08804000).
