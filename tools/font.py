"""The game font: fontlayout_00.flo + three 4-bit texture pages of 28 x 28 cells of 18 px.
FTLO: u32 version, u32 header, u32 count, u32 entry size 12, u32 pages; entry {u32 glyph, u32 0xeeeeeeee, u16 char, u8 left, u8 right}.
The game draws texels [left, 16-right) of the cell, 18 high, and advances by the same width (0xd62fc); a space is 8, an ideographic space 16
(0xd4cdc / 0xd54e4), all plus the window's own spacing."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gim, kpd
ARC = 'work/source/kpd/pkdata/font_00.kpd'; COLS = 28; CELL = 18; SPACE = 5
TTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'NotoSans-Regular.ttf')
SIZE, BASE, WEIGHT, OUTLINE, EDGE = 16, 14, .25, 1.4, .5      # px: em size, baseline row, added stroke, outline, least room beside the ink
LATIN = ''.join(map(chr, range(33, 127))) + '\u201c\u201d\u2026\u00a9\u00d7\u2122\u2015\u03a9\u03b1'      # the symbols (stars, notes, arrows) and Japanese stay as they were
class Font:
    def __init__(s, path=ARC):
        k = kpd.Kpd(path); F = {f[0]: k.read(f) for f in k.files}; s.flo = F['fontlayout_00.flo']; n = struct.unpack_from('<I', s.flo, 12)[0]
        s.g = {}
        for i in range(n): g, _, c, a, b = struct.unpack_from('<IIHBB', s.flo, 24 + 12 * i); s.g[chr(c)] = (g, a, b, 24 + 12 * i)
        s.src = [F['fonttexture%d_00.gim' % i] for i in range(3)]; s.pages = [np.array(gim.decode(g)) for g in s.src]
    def noto(s):
        """Redraw the Latin letters from Noto Sans.  The game draws only texels [left, 16-right) and advances by the same number, so a letter gets its
        own Noto advance, rounded, and one more pixel only where the ink would touch the edge.  White ink over a black outline, in the colours the page has."""
        d = bytearray(s.flo); Z = 16; ft = ImageFont.truetype(TTF, round(SIZE * Z))
        for c in LATIN:
            t = Image.new('L', (CELL * Z * 2, CELL * Z)); ImageDraw.Draw(t).text((CELL * Z // 2, BASE * Z), c, font=ft, fill=255, anchor='ls'); x0, x1 = (v - CELL * Z // 2 for v in t.getbbox()[0::2]); ink = (x1 - x0) / Z; nat = ft.getlength(c) / Z
            adv = min(16, max(int(nat + .5), int(np.ceil(ink + 2 * EDGE)))); lsb = min(max(x0 / Z + (adv - nat) / 2, EDGE), adv - EDGE - ink)
            im = [Image.new('L', (CELL * Z, CELL * Z)) for _ in range(2)]
            for m, r in zip(im, (WEIGHT, WEIGHT + OUTLINE)): ImageDraw.Draw(m).text((round(lsb * Z) - x0, BASE * Z), c, font=ft, fill=255, anchor='ls', stroke_width=round(r * Z))
            k, o = (np.asarray(m, float).reshape(CELL, Z, CELL, Z).mean((1, 3)) for m in im); o[:, adv:] = 0; k[:, adv:] = 0
            q = s.cell(c); q[..., :3] = np.where(o > 0, k / np.maximum(o, 1e-6) * 255, 0).round()[..., None]; q[..., 3] = o.round()
            g, _, _, e = s.g[c]; s.g[c] = (g, 0, 16 - adv, e); d[e + 10], d[e + 11] = 0, 16 - adv
        s.flo = bytes(d); s.gims = [s.indexed(i) for i in range(3)]; s.pages = [np.array(gim.decode(g)) for g in s.gims]; return s
    def indexed(s, i):
        """page i as a GIM with the original palette; cells that were not redrawn keep their exact bytes"""
        g = s.src[i]; B = gim.blocks(g); p = next(p for t, p in B if t == 4); q = next(p for t, p in B if t == 5); pal = gim.raw(g, q)[3].reshape(-1, 4)[:16].astype(float)
        _, w, h, a = gim.raw(g, p); n = np.stack([a & 15, a >> 4], 2).reshape(h, -1)[:, :w].copy(); old = np.array(gim.decode(g)); ch = (old != s.pages[i]).any(2); px = s.pages[i][ch].astype(float)
        f = lambda c: np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], 1); n[ch] = ((f(px)[:, None] - f(pal)[None]) ** 2).sum(2).argmin(1); out = bytearray(g); gim._put(out, p, (n[:, 0::2] | n[:, 1::2] << 4).astype(np.uint8)); return bytes(out)
    def files(s): return dict({'nested/font_00/fontlayout_00.flo': s.flo}, **{'nested/font_00/fonttexture%d_00.gim' % i: g for i, g in enumerate(s.gims)})
    def cell(s, ch):
        g = s.g[ch][0]; p = 0
        while g >= COLS * (s.pages[p].shape[0] // CELL): g -= COLS * (s.pages[p].shape[0] // CELL); p += 1
        y, x = g // COLS * CELL, g % COLS * CELL; return s.pages[p][y:y + CELL, x:x + CELL]
    def width(s, ch): return SPACE if ch == ' ' else 16 if ch == '\u3000' else 16 - s.g[ch][1] - s.g[ch][2] if ch in s.g else 16 - s.g['@'][1] - s.g['@'][2]
if __name__ == '__main__':
    f = Font()
    for c in map(chr, range(33, 127)):
        a = f.cell(c); col = np.where((a[:, :, 3] > 60).any(0))[0]; wh = np.where(((a[:, :, 3] > 100) & (a[:, :, 0] > 110)).any(0))[0]
        print(c, 'left %d right %d width %d | outline %d-%d ink %d-%d' % (f.g[c][1], f.g[c][2], f.width(c), col[0], col[-1], wh[0], wh[-1]), end='   ' if ord(c) % 2 else '\n')
    t = 'The quick brown fox jumps over a lazy'; print(sum(f.width(c) for c in t), len(t))
    print('missing latin/punct:', [c for c in "’‘“”…—–éèüö★♪♡×~•·" if c not in f.g], [c for c in f.g if 0xA0 <= ord(c) < 0x3000])
