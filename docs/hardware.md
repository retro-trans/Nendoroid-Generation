# Real hardware

Not tested on a PSP. These points could matter there:

1. **Custom firmware is required.** The original program is encrypted and signed; the patched one is a plain ELF. It is 344 bytes smaller and keeps its place on the disc.
2. **Data Install is ignored.** The game always reads the disc image, so loading takes as long as without an install.
3. **Memory.** The archive as a whole is smaller, but some files loaded at once are larger; the biggest growth is 112,512 bytes (`pkdata/first_read_00.kpd`). No problem was seen in the emulator with the normal memory size. On a console, watch for a crash or missing text at boot.
4. **DLC** still loads from its usual folder but was not available for testing. Its text would be Japanese.

Unchanged: ISO size, file positions, movies, voices, music and save format.
