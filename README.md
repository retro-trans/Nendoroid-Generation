# Nendoroid Generation — translation project

An English translation of **Nendoroid Generation** (PSP, 2012), and the tools it is built with.
It supports the Japanese disc release, **ULJS-00441**, version 1.02.

## Contribute

All the text found in the game is translated, but no human has proofread it yet, and only the first four missions have been played
through in English. To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

What most needs a player is listed under [Status](#status).

## Play it

**[Download v0.8.0](https://github.com/retro-trans/Nendoroid-Generation/releases/tag/v0.8.0)**, the first public release.
It translates everything found in the game, but most of the story has not been played through in English yet. Every version is on the
[releases page](https://github.com/retro-trans/Nendoroid-Generation/releases) and in [CHANGELOG.md](CHANGELOG.md).

It covers:

- All dialogue and choices: 3,139 different texts.
- Menus, items, skills, missions, room talk and staff roll: 3,314 different texts.
- System, save and install messages.
- Text in pictures: title menu, tutorial cards, chapter cards, battle and minigame words. The title logo stays Japanese on purpose.
- Proportional English letters in Noto Sans.

### Apply

The easy way: open [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), choose **Automatic**, click
**Refresh catalog**, select your Japanese ISO, choose **Latest** and click **Patch**.

By hand, use Delta Patcher or xdelta3 with checksum verification on:

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| PSP | Japan, ULJS-00441 v1.02 | Unmodified ISO, 816,513,024 bytes | `Nendoroid-Generation-English-v0.8.0.xdelta` |

```sh
xdelta3 -d -s "Nendoroid Generation (Japan).iso" Nendoroid-Generation-English-v0.8.0.xdelta "Nendoroid Generation (English v0.8.0).iso"
```

| ISO | SHA-1 |
| --- | --- |
| Japanese | `bd436139bc9cbf149759f6d7ba99ccebf5802d19` |
| English v0.8.0 | `1aa20ac2677d7f5f0461267d8c5d51ffc69fdc07` |

### Good to know

- If your copy is a CSO, convert it to ISO first.
- Choose "No" when the game offers Data Install. It would only store the original Japanese data, and the patched game ignores it.
- It has only been tested in the PPSSPP emulator. A real PSP needs custom firmware, see [docs/hardware.md](docs/hardware.md).
- Start a new build from a cold boot and load an in-game save. Emulator save states keep the old program in memory.

## Check the translation

With your own disc unpacked (the first command [below](#translate-it)), this prints the Japanese beside our English:

```sh
python tools/review.py 0 60         # dialogue rows 0 to 60, of 3,139 in play order
python tools/review.py mwm 0 60     # menu, item and mission rows
python tools/review.py lint         # punctuation, doubled words, repeated lines
```

The English is stored under short fingerprints of the original lines. The Japanese script is not in this repository.

## Translate it

To fix a line, or to take the game into another language, you need your own copy of the game:

1. Put the image in this folder, with `(Japan)` in its file name, such as `Nendoroid Generation (Japan) [PSP].iso`.
2. Put the decrypted program at `work/source/eboot/EBOOT.dec.bin`. PPSSPP can write it: **Settings > Tools > Developer tools**, dump the
   decrypted EBOOT.BIN on game boot.

```sh
python tools/setup.py               # unpack the game and check that it rebuilds identically
#   write changed lines to fixes.txt, as "row number|new English", with the row numbers review.py shows
python tools/tl.py add fixes.txt    # store them
python tools/tl.py check            # dialogue: width, lines, tags, letters
python tools/tl.py mcheck           # menus and tables: the same
python tools/build.py "work/output/Nendoroid Generation (English 0.8.0) [PSP].iso"
python tools/verify.py              # read the image back and compare everything
```

The marks used inside lines are explained at the top of [tools/tl.py](tools/tl.py). Menu rows start with `m`, as in `m248|text`.

## What is here

| Path | Contents |
| --- | --- |
| [docs/coverage.md](docs/coverage.md) | what is translated and what has been played |
| [docs/formats.md](docs/formats.md) | how the archive, scripts, tables, font and pictures work |
| [docs/debug_tools.md](docs/debug_tools.md) | test tools, and shortcuts for reaching scenes |
| [docs/hardware.md](docs/hardware.md) | what could matter on a real PSP |
| [tools/](tools) | unpacking, text, font, picture, build, checking and test tools |
| [work/translation/en/](work/translation/en) | the English translation; `batches/` holds the worksheets |
| [work/glossary/](work/glossary) | names and terms, with sources |
| [work/ui/](work/ui) | labelled screenshots and coordinates of the interface |
| [BASE_RULES.md](BASE_RULES.md), [debug_tools_guide.md](debug_tools_guide.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every build and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Windows and Python 3.11:

```sh
pip install pillow numpy opencv-python capstone
```

`capstone` is only for `tools/disasm.py`. The pictures are lettered with the Windows and Office fonts Arial Rounded MT Bold, Arial Narrow Bold
and Comic Sans MS, which are not included. The tools read your image and never change it. The patched copy goes to `work/output`.

```sh
python tools/font_sim.py proof.png  # draw text as the game does, beside real Noto Sans
python tools/make_patch.py xdelta3.exe   # make the xdelta patch and test it on the original
python tools/strip_jp.py            # before a commit: write the *.en.json copies
```

The playtest tools (`emu.py`, `play.py`) also need PPSSPPHeadless in `work/emulator/headless`. You do not need them to build.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched discs or images, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by Bandai Namco and the owners of its characters. This repository has no game image and
no Japanese script. You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

The English letters are [Noto Sans](tools/fonts/README.md) by Google, under the SIL Open Font License 1.1.

## Status

| | |
| --- | --- |
| Translation | 3,139 of 3,139 dialogue texts, 3,314 of 3,314 table texts, 148 program messages, all interface text found in pictures |
| Human proofreading | not started. The text has had three machine passes: accuracy, editing, proofreading |
| Playtesting | partial, in PPSSPP only: the first four missions, played to the clear |

Most wanted from players:

- The story after "The Game Tournament Begins!", the ending and nearly all side missions.
- The two later minigames, and the opening of Dance, room talk and Union Skills in normal play.
- Any test on a real PSP. Downloadable content was not available and would still be in Japanese.
- Staff names: the game gives no readings, so many are guesses.

The full list is in [docs/coverage.md](docs/coverage.md).
