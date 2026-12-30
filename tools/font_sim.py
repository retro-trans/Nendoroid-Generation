"""Draw a text the way the game does, from the font files, without the emulator.
  python tools/font_sim.py OUT.png [-iso BUILD.iso]   a proof sheet: every letter, sample lines at both menu sizes, and real Noto Sans beside them
Game rules (0xd4cdc, 0xd54e4): a letter is a quad of texels [left, 16-right) x 18, drawn width*scale wide; the pen moves by trunc(width*scale).
A space is 5*scale, not truncated.  Texels are filtered linearly; positions are rounded to pixels only at scale 1."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font
def advance(f, s, z=1.): return sum(font.SPACE * z if c == ' ' else int(f.width(c) * z) for c in s)
def draw(im, f, x, y, s, z=1., tint=(255, 255, 255)):
    """im: float array h x w x 3; (x, y) = top left corner of the first cell"""
    for c in s:
        if c == ' ': x += font.SPACE * z; continue
        _, a, b, _ = f.g[c]; w = 16 - a - b; q = f.cell(c).astype(float); X0, X1, Y0, Y1 = x, x + w * z, y, y + font.CELL * z
        px = np.arange(int(np.ceil(X0 - .5)), int(np.ceil(X1 - .5))); py = np.arange(int(np.ceil(Y0 - .5)), int(np.ceil(Y1 - .5)))
        u, v = (px + .5 - X0) / z + a - .5, (py + .5 - Y0) / z - .5
        g = font.CELL * (f.g[c][0] % 1); q = np.pad(q, ((1, 1), (1, 1), (0, 0)), 'edge'); u, v = np.clip(u + 1, 0, font.CELL + .999), np.clip(v + 1, 0, font.CELL + .999)
        i, j = v.astype(int), u.astype(int); fy, fx = (v - i)[:, None, None], (u - j)[None, :, None]; at = lambda m, n: q[m][:, n]
        t = (at(i, j) * (1 - fx) + at(i, j + 1) * fx) * (1 - fy) + (at(i + 1, j) * (1 - fx) + at(i + 1, j + 1) * fx) * fy
        al = t[..., 3:] / 255; ok = np.ix_(py, px); im[ok] = im[ok] * (1 - al) + t[..., :3] * np.array(tint) / 255 * al; x += int(w * z)
    return x
def noto(im, x, y, s, z=1.):
    """the same line set by a normal text renderer, as the reference"""
    Z = 8; ft = ImageFont.truetype(font.TTF, round(font.SIZE * z * Z)); h, w = im.shape[:2]; r = [Image.new('L', (w * Z, 26 * Z)) for _ in range(2)]
    for m, t in zip(r, (font.WEIGHT, font.WEIGHT + font.OUTLINE)): ImageDraw.Draw(m).text((x * Z, font.BASE * z * Z), s, font=ft, fill=255, anchor='ls', stroke_width=round(t * z * Z))
    k, o = (np.asarray(m, float).reshape(26, Z, w, Z).mean((1, 3))[..., None] / 255 for m in r); im[y:y + 26] = im[y:y + 26] * (1 - o) + 255 * k; return x + ft.getlength(s) / Z
LINES = ['The quick brown fox jumps over the lazy dog.', 'BGM Volume  SE Volume  Voice Volume  Data Install', "Return the settings to their defaults?  Yes / No", "AVATAR Type WAVE You're “Black★Rock Shooter”… HP 1,234", '0123456789 +5% (S) [L/R] <OK> #7 & @ * = ~ ^ _ { } | \\', 'fjord fig jig kiwi illicit Millhi minimum gypsy Quartz!?']
def sheet(f):
    im = np.zeros((820, 560, 3)); im[:] = (72, 112, 200); y = 6
    for r in range(0, len(font.LATIN), 26): draw_grid(im, f, y, font.LATIN[r:r + 26]); y += 24
    for z in (1., .8):
        for s in LINES: draw(im, f, 8, y, s, z); y += 20; noto(im, 8, y, s, z); y += 26
    return Image.fromarray(im[:y].round().clip(0, 255).astype(np.uint8))
def draw_grid(im, f, y, s):
    for i, c in enumerate(s): draw(im, f, 8 + i * 21, y, c)
if __name__ == '__main__':
    im = sheet(font.Font().noto()); im.resize((im.width * 2, im.height * 2), 0).save(sys.argv[1]); print(im.size)
