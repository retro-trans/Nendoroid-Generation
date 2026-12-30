"""English redraws of the text that is painted into images.
  python tools/textures.py [name ...]   -> previews in work/translation/en/textures/*.png
build() -> {'kpd/...' or 'nested/...': new file bytes} for tools/build.py
Every redraw starts from the untouched source image: erase the Japanese, draw English, then (if needed) edit the sprite
records (source rectangle, position, rotation) with Ana.piece()."""
import sys, os, struct, json, multiprocessing
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gim, ana
SRC = 'work/source/'; OUT = 'work/translation/en/textures/'; F = 'C:/Windows/Fonts/'
R, N, BI = F + 'ARLRDBD.TTF', F + 'ARIALNB.TTF', F + 'comicz.ttf'     # rounded bold, narrow bold, comic bold italic
S = 8                                                                 # supersampling
W, K = (255, 255, 255), (0, 0, 0)
def font(f, z): return ImageFont.truetype(f, int(round(z * S)))
def width(s, f, z): return font(f, z).getlength(s) / S
def lerp(c, t):
    c = [np.array(x, float) for x in c]; t = min(max(t, 0), 1) * (len(c) - 1); i = min(int(t), len(c) - 2); return c[i] + (c[i + 1] - c[i]) * (t - i)
def text(im, box, s, z=13, f=R, fill=W, strokes=(), shadow=None, al='c', va='c', slant=0, pitch=None, soft=0, rot=0, minw=.6):
    """draw s (lines split by \\n) inside box (x0,y0,x1,y1).  fill: colour or list of colours (vertical gradient over the letters).
    strokes: [(radius, colour)...] widest first.  shadow: (dx, dy, colour, alpha, blur).  Too wide text is condensed, never cut."""
    x0, y0, x1, y1 = (int(round(v)) for v in box); w, h = int(round((x1 - x0) * S)), int(round((y1 - y0) * S)); ft = font(f, z); L = s.split('\n'); m = max([r for r, _ in strokes] + [0])
    asc = -ft.getbbox('H', anchor='ls')[1]; pitch = (pitch or z * 1.25) * S; tw = max(ft.getlength(l) for l in L); lim = w - 2 * m * S - abs(slant) * asc
    q = min(1, lim / tw); assert q >= minw, ('too wide', s, round(q, 2)); W0 = int(max(w, w / q)) + 1; H = asc + pitch * (len(L) - 1); by = (h - H) / 2 + asc if va == 'c' else m * S + asc
    def mask(r):
        a = Image.new('L', (W0, h)); d = ImageDraw.Draw(a)
        for i, l in enumerate(L):
            lw = ft.getlength(l); x = m * S / q if al == 'l' else (W0 - lw) / 2 if al == 'c' else W0 - lw - m * S / q
            d.text((x, by + pitch * i), l, font=ft, fill=255, anchor='ls', stroke_width=int(round(r * S)))
        if slant: a = a.transform(a.size, Image.AFFINE, (1, slant, -slant * (by - asc / 2), 0, 1, 0), Image.BILINEAR)
        a = a.resize((w, h), Image.BOX) if W0 != w else a
        return a.rotate(rot, Image.BICUBIC) if rot else a
    def lay(a, c):
        o = Image.new('RGBA', (w, h), tuple(c) + (0,)); o.putalpha(a); return o
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); st = [(mask(r), c) for r, c in strokes]; body = mask(0)
    if shadow:
        dx, dy, c, al_, bl = shadow; a = (st[0][0] if st else body); b = Image.new('L', (w, h)); b.paste(a, (int(dx * S), int(dy * S)))
        if bl: b = b.filter(ImageFilter.GaussianBlur(bl * S))
        out = lay(b.point(lambda v: int(v * al_)), c)
    for a, c in st: out = Image.alpha_composite(out, lay(a, c))
    if isinstance(fill, list):
        g = np.zeros((h, w, 4), np.uint8)
        for y in range(h):
            j = min(max(int((y - by + asc) // pitch), 0), len(L) - 1); g[y, :, :3] = lerp(fill, (y - (by + pitch * j - asc)) / asc)
        g = Image.fromarray(g, 'RGBA'); g.putalpha(body); out = Image.alpha_composite(out, g)
    else: out = Image.alpha_composite(out, lay(body, fill))
    if soft: out = out.filter(ImageFilter.GaussianBlur(soft * S))
    a = np.asarray(out).astype(float).reshape(h // S, S, w // S, S, 4); al4 = a[..., 3:].sum((1, 3)); rgb = (a[..., :3] * a[..., 3:]).sum((1, 3)) / np.maximum(al4, 1e-6)
    o = Image.fromarray(np.concatenate([np.round(rgb), np.round(al4 / S / S)], 2).astype(np.uint8), 'RGBA')
    p = (int(round(x0)), int(round(y0))); base = im.crop(p + (p[0] + o.width, p[1] + o.height)); im.paste(Image.alpha_composite(base, o), p)
def clear(im, *boxes):
    for b in boxes: im.paste((0, 0, 0, 0), tuple(int(v) for v in b))
def hfill(im, x0, y0, x1, y1, n=2):
    """replace the box by a row-by-row blend of its left and right neighbours"""
    a = np.asarray(im).astype(float).copy(); l, r = a[y0:y1, x0 - n:x0].mean(1), a[y0:y1, x1:x1 + n].mean(1); t = np.linspace(0, 1, x1 - x0)[None, :, None]
    a[y0:y1, x0:x1] = l[:, None] * (1 - t) + r[:, None] * t; im.paste(Image.fromarray(np.round(a).astype(np.uint8), 'RGBA'))
def cfill(im, x0, y0, x1, y1, xr, n=3):
    """replace the box by the clean column xr of the same rows"""
    a = np.asarray(im).copy(); a[y0:y1, x0:x1] = np.round(a[y0:y1, xr:xr + n].astype(float).mean(1)).astype(np.uint8)[:, None]; im.paste(Image.fromarray(a, 'RGBA'))
def vfill(im, x0, y0, x1, y1):
    """replace the box by a column-by-column blend of the clean rows above and below"""
    a = np.asarray(im).astype(float).copy(); t = np.linspace(0, 1, y1 - y0)[:, None, None]; a[y0:y1, x0:x1] = a[y0 - 1, x0:x1][None] * (1 - t) + a[y1, x0:x1][None] * t
    im.paste(Image.fromarray(np.round(a).astype(np.uint8), 'RGBA'))
class Ana:
    """a .ana or .gim file whose pictures and sprite records can be edited"""
    def __init__(s, path):
        s.path, _, at = path.partition('@'); s.d = bytearray(open(SRC + s.path, 'rb').read()); s.ims = {}; s.T = ana.textures(s.d) if s.d[:4] == b'@ANA' else [(int(at or 0), len(s.d), '')]; s.R = ana.records(bytes(s.d)) if s.d[:4] == b'@ANA' else []
    def im(s, i=0):
        if i not in s.ims: o, z, _ = s.T[i]; s.ims[i] = gim.decode(gim_bytes(s.d, o, z))
        return s.ims[i]
    def recs(s, t, uv, pos=None): return [r for r in s.R if r[3] == t and all(abs(a - b) < .6 for a, b in zip(r[4], uv)) and (pos is None or (round(r[5][0]), round(r[5][1])) == pos)]
    def piece(s, t, uv, new=None, dx=0, dy=0, hide=False, pos=None, rot=None, tex=None):
        """edit every record that draws rectangle uv of texture t: new rectangle, shift on screen (sprite and pivot), or hide it"""
        L = s.recs(t, uv, pos); assert L, (s.path, t, uv)
        for r in L: s.edit(r, new, dx * (1 if r[7][0] > 0 else -1), dy, hide, tex)
        return L
    def edit(s, r, new=None, dx=0, dy=0, hide=False, tex=None):
        q = r[0]
        if tex is not None: struct.pack_into('<I', s.d, q, tex)
        if new: struct.pack_into('<4f', s.d, q + 0x10, *new); struct.pack_into('<2f', s.d, q + 0x30, (new[2] - new[0]) / 2, (new[3] - new[1]) / 2)
        if dx or dy:
            for o in (0x20, 0x38): x, y = struct.unpack_from('<2f', s.d, q + o); struct.pack_into('<2f', s.d, q + o, x + dx, y + dy)
        if hide: struct.pack_into('<2f', s.d, q + 0x30, 0, 0)
    def done(s):
        for i, im in s.ims.items(): o, z, _ = s.T[i]; b = gim.encode(gim_bytes(s.d, o, z), im); s.d[o:o + len(b)] = b
        return bytes(s.d)
def gim_bytes(d, o, z): n = struct.unpack_from('<I', d, o + 0x14)[0] + 0x10; return bytes(d[o:o + n])

# ---------------------------------------------------------------- tutorial and rule cards (512x256)
CARD = dict(strokes=[(1.6, (38, 58, 66))], shadow=(.8, .8, (20, 40, 50), .5, .6)); RED = (236, 50, 96); ORANGE = [(255, 226, 60), (255, 150, 20)]
def title(im, s): hfill(im, 100, 23, 410, 53); text(im, (72, 24, 440, 51), s, 18, strokes=[(1.8, (40, 40, 48))], shadow=(1, 1, (30, 30, 40), .5, .6))
def head(im, x, y, s, z=15):
    w = int(width(s, R, z)) + 5; text(im, (x, y, x + w, y + 20), s, z, fill=ORANGE, al='l', strokes=[(1.5, (72, 40, 16))]); d = ImageDraw.Draw(im); d.rectangle((x + 1, y + 19, x + w - 1, y + 20), fill=(226, 130, 24, 255)); d.line((x + 1, y + 21, x + w - 1, y + 21), fill=(72, 40, 16, 255))
def body(im, x, y, lines, z=13, pitch=18.5, fill=W, x1=446):
    for i, l in enumerate(lines.split('\n')):
        if l: c = RED if l[0] == '#' else fill; text(im, (x, y + pitch * i, x1, y + pitch * i + 18), l.lstrip('#'), z, fill=c, al='l', **CARD)
B = 'kpd/battle/tex/tutorial/'
def wipe(im, *keep):
    """clean card body: every row takes its own background colour; the boxes in keep (pictures, icons) stay"""
    K_ = [(b, im.crop(b)) for b in keep]; cfill(im, 68, 54, 447, 233, 68)
    for b, c in K_: im.paste(c, b[:2])
def panel(im, src, y0, y1, right=446):
    """clean dark panel: the flat middle takes the median colour of each row, the faded sides are rebuilt from text-free rows"""
    A = np.asarray(src).astype(float); out = np.asarray(im).astype(float).copy(); fx = min(right, 408); out[y0:y1, 104:fx] = 0
    l = A[y0:y1, 104:fx, :3].sum(2)
    e = np.abs(l[:, 3:] - l[:, :-3]).max(1); g = np.flatnonzero(e < 40); assert len(g) > 3; j = np.arange(y1 - y0)
    for c in range(3): out[y0:y1, 104:fx, c] = np.interp(j, g, np.median(A[y0:y1, 104:fx, c], 1)[g])[:, None]
    out[y0:y1, 104:fx, 3] = 255
    for x0, x1 in [(68, 104)] + ([(408, right)] if right > 408 else []):
        z = A[y0:y1, x0:x1]; v = z[:, :, :3].sum(2); base = np.median(v[g], 0); d = np.abs(v - base).max(1); d = np.where(d > 0, d, 0); k = [i for i in range(len(z)) if d[i] < 45 and all(d[max(i - 1, 0):i + 2] < 60)]; k = k if len(k) > 1 else list(g)
        for x in range(x0, x1):
            for c in range(3): out[y0:y1, x, c] = np.interp(j, k, A[y0:y1, x, c][k])
    im.paste(Image.fromarray(np.round(out).astype(np.uint8), 'RGBA'))
def icon(im, src, bg, x, y, w, h, nx, ny):
    """lift a button icon off its panel (difference between source and cleaned panel) and put it at nx, ny"""
    c = np.asarray(src.crop((x, y, x + w, y + h))).copy(); d = np.abs(c[:, :, :3].astype(int) - np.asarray(bg.crop((x, y, x + w, y + h)))[:, :, :3]).max(2); c[:, :, 3] = np.clip((d - 8) * 12, 0, 255); im.alpha_composite(Image.fromarray(c, 'RGBA'), (nx, ny))
def bubble():
    """the speech bubble shared by three cards, without its text"""
    import cv2
    I = [np.asarray(gim.decode(gim_bytes(open(SRC + B + n + '.gim', 'rb').read(), 0, 0))).copy() for n in ('tu_battle00', 'tu_battle06', 'tu_performer00')]; x0, y0, x1, y1 = 84, 68, 284, 216
    M = [cv2.dilate((a[y0:y1, x0:x1, :3].max(2) < 212).astype(np.uint8), np.ones((9, 9))) for a in I]; A = np.zeros((y1 - y0, x1 - x0, 3), np.float32); c = np.zeros((y1 - y0, x1 - x0, 1), np.float32)
    for a, m in zip(I, M): ok = (m == 0)[..., None]; A += a[y0:y1, x0:x1, :3] * ok; c += ok
    A = np.round(A / np.maximum(c, 1)).astype(np.uint8); return (x0, y0, x1, y1), cv2.inpaint(A, (c[..., 0] == 0).astype(np.uint8), 5, cv2.INPAINT_TELEA)
def bubble_card(im, t, s):
    (x0, y0, x1, y1), A = bubble(); a = np.asarray(im).copy(); yy, xx = np.mgrid[y0:y1, x0:x1]; ok = (yy < 203) | (xx > 96) | ((xx - 96) ** 2 + (yy - 202) ** 2 < 200); a[y0:y1, x0:x1, :3][ok] = A[ok]; im.paste(Image.fromarray(a, 'RGBA')); title(im, t); body(im, 86, 80, s, 13, 19, x1=290)
def b0(im): bubble_card(im, 'Battle Basics', "Yikes... They look ready to\njump us any second, guma...\n\nBut we won't just sit there\nand take it, guma.\nWe'll fight back, guma!")
def b6(im): bubble_card(im, 'Battle Basics', "Use all sorts of commands\nas you fight your way\nthrough the battle, guma!\n\nWhen you're ready, let's\ntry the real thing, gumaaa!")
def p0(im): bubble_card(im, "The Performer's Role", "Haruhi, a new \"Performer,\"\nhas joined our team, guma!\n\nHaruhi's support is\nsuper powerful, guma!")
def b1(im):
    title(im, 'Battle Basics'); wipe(im, (296, 54, 436, 106), (296, 178, 436, 233)); head(im, 84, 61, 'Victory and Defeat'); body(im, 92, 108, "You win when you defeat every enemy."); body(im, 92, 142, "But if every character you control\nruns out of HP (health), you lose.")
def b2(im):
    o = im.copy(); pic = (343, 123, 440, 197); title(im, 'Battle Basics'); cfill(im, 68, 54, 447, 118, 68); im.paste(o.crop((91, 90, 113, 112)), (91, 90)); panel(im, o, 121, 225); im.paste(o.crop((343, 121, 446, 192)), (343, 121))
    head(im, 76, 61, 'Party Commands'); body(im, 114, 92, 'picks an action for the whole party.'); body(im, 82, 126, 'Fight\nRun\n\nFocus', pitch=20); body(im, 126, 126, '...  Battle the enemies\n...  Flee from the enemies\n      (this can fail)', pitch=20, x1=342); body(im, 126, 186, '...  All Attackers strike together', pitch=20)
    hfill(im, 400, 149, 435, 163, 1); text(im, (398, 149, 436, 163), 'Fight', 9.5, strokes=[(1.2, (50, 62, 62))])
def b3(im):
    title(im, 'Focus Attack'); wipe(im, (306, 58, 430, 120), (306, 156, 436, 187)); body(im, 80, 63, "All of your Attackers\ngang up on a single enemy.", x1=306); body(im, 80, 118, "Besides dealing damage,\nyou may also GET outfit items.", x1=310); body(im, 80, 190, "* Needs a certain amount of Tension.\n  (It builds up when you land attacks, etc.)")
def b4(im):
    title(im, 'Focus Attack'); wipe(im, (258, 64, 444, 168), (296, 184, 442, 210)); head(im, 78, 62, 'Just Hit Input'); body(im, 80, 101, "Just before the attack\nlands, press the button\nshown on the screen.", x1=262); body(im, 80, 178, "Success raises damage and\nyour chance to GET an outfit.", x1=297)
    hfill(im, 300, 189, 344, 206, 1); text(im, (300, 189, 344, 206), 'Outfit', 11.5, slant=.2, strokes=[(1.6, (56, 56, 66))])
def b5(im):
    title(im, 'Focus Attack'); wipe(im, (266, 82, 442, 150)); head(im, 80, 61, 'GET Outfits!'); body(im, 80, 98, "You receive outfits on\nthe results screen.", x1=268); body(im, 80, 158, "Will it be a top? A skirt? Which piece you\nget is a surprise for after the battle!")
    hfill(im, 274, 91, 303, 101); hfill(im, 273, 106, 311, 117); hfill(im, 340, 105, 400, 117); text(im, (274, 90, 304, 102), 'EXP', 8.5, fill=(60, 225, 140), al='l', strokes=[(1.8, W), (1, (40, 50, 50))]); text(im, (273, 105, 312, 118), 'Outfits', 8.5, fill=(250, 215, 70), al='l', strokes=[(1.8, W), (1, (50, 50, 40))]); text(im, (338, 105, 404, 118), 'Sailor Skirt', 8.5, strokes=[(1.1, (50, 60, 70))])
def p1(im): title(im, "The Performer's Role"); wipe(im, (292, 54, 440, 158)); head(im, 86, 61, 'Performer'); body(im, 98, 102, "Characters like Haruhi,\nwho have no fighting ability,\ncan give a \"Performance\"\nto support their allies.", x1=292)
def p2(im): title(im, "The Performer's Role"); wipe(im, (312, 54, 436, 90)); head(im, 76, 61, 'Crystals'); body(im, 78, 94, "Some Performances raise or lower\nthe Crystals of enemies or allies."); body(im, 78, 144, "You need Crystals to use attack skills and\nPerformances. In addition,\n#more Crystals make a character stronger,\n#and fewer Crystals make them weaker.")
def p3(im):
    title(im, "The Performer's Role"); wipe(im, (333, 162, 440, 228)); body(im, 80, 64, "When a turn ends, Crystals automatically move\nback toward the base number (3).\nMood changes how much they move by."); body(im, 80, 136, "The Performer's \"Charge\" command raises\nthe number of Crystals you\nrecover when the turn ends.\n* Only when below the base number.", x1=446)
    hfill(im, 392, 176, 432, 190, 1); text(im, (390, 176, 434, 190), 'Charge', 9.5, strokes=[(1.2, (50, 62, 62))])
def p4(im): title(im, "The Performer's Role"); wipe(im, (312, 56, 436, 90), (312, 135, 436, 169)); head(im, 82, 61, 'Full Power!'); body(im, 96, 91, "When your Crystals reach MAX,\nthey won't go down for a certain time."); head(im, 82, 141, 'Crash!'); body(im, 96, 171, "If you take a mind attack with zero Crystals,\n#you can't act for a certain time,\nand a single hit will defeat you.")
def u0(im): title(im, 'Union Skill'); wipe(im, (258, 72, 434, 204)); body(im, 80, 78, "As the name suggests,\ntwo or more allies work\ntogether to unleash a\nUnion Skill.\nIts effect is tremendous.\nIt's the strongest skill!", x1=258)
def u1(im): title(im, 'Union Skill'); wipe(im, (290, 56, 432, 90)); head(im, 88, 61, 'Tension'); body(im, 96, 100, "To unleash a Union Skill,\n#you must build Tension up to the MAX!"); body(im, 96, 156, "* Focus Attack or Union Skill:\n  choosing where to spend Tension is the key!")
def u2(im): title(im, 'Union Skill'); wipe(im, (272, 74, 434, 208)); body(im, 86, 76, "Using a Union Skill once\nputs your Tension\nback to zero.", x1=274); body(im, 86, 150, "So we recommend saving\nit for the moment that\nreally counts!", x1=274)
def rules(im, h, txt, y): o = im.copy(); title(im, 'Basic Rules'); cfill(im, 68, 54, 447, y - 3, 68); panel(im, o, y, 225); head(im, 76, 58, h); body(im, 88, 86 if y < 145 else 91, txt); return o, im.copy()
def m_amh(im):
    o, bg = rules(im, 'Look That Way!', "Play Look That Way! against a Nendoroid.\nThe more you win, the better their Mood gets!!", 136)
    for (x, y, w, nx, ny, s) in ((178, 137, 21, 210, 140, 'Rock'), (256, 137, 21, 278, 140, 'Scissors'), (347, 137, 22, 372, 140, 'Paper'), (218, 159, 22, 210, 162, 'Left'), (322, 159, 21, 278, 162, 'Up'), (218, 181, 22, 372, 162, 'Right'), (322, 181, 21, 278, 184, 'Down'), (263, 204, 32, 270, 205, 'End minigame')):
        h = 20 if ny < 200 else 19; icon(im, o, bg, x, y, w, h, nx, ny); text(im, (nx + w, ny + 1, 446, ny + 19), s, 12.5, al='l', **CARD)
    text(im, (76, 141, 210, 159), 'Rock-Paper-Scissors', 12.5, fill=RED, al='l', **CARD); text(im, (76, 163, 210, 181), 'Look That Way!', 12.5, fill=RED, al='l', **CARD)
def m_hja(im):
    o, bg = rules(im, 'Guess the Face', "Don't let their movements fool you.\nRead the character's expression!!\nSome won't match any of these, so watch out!", 152)
    for x, nx, s in ((137, 112, 'Joy'), (199, 192, 'Mad'), (264, 272, 'Sad'), (329, 352, 'Fun')): icon(im, o, bg, x, 160, 21, 24, nx, 160); text(im, (nx + 22, 162, nx + 74, 180), s, 13, al='l', **CARD)
    icon(im, o, bg, 224, 196, 31, 20, 224, 196); text(im, (257, 196, 430, 214), 'End minigame', 13, al='l', **CARD)
def m_htag(im):
    o, bg = rules(im, 'Flag Raising', "Move the flags quickly as you're told!\nThe higher your score, the better\nthe character's Mood gets!!", 152)
    for x, y, w, nx, ny, s in ((96, 154, 20, 92, 154, 'Raise white flag'), (96, 176, 20, 92, 176, 'Lower white flag'), (260, 154, 20, 260, 154, 'Raise red flag'), (260, 176, 20, 260, 176, 'Lower red flag'), (254, 200, 31, 249, 200, 'End minigame')): icon(im, o, bg, x, y, w, 20 if y < 199 else 18, nx, ny); text(im, (nx + w + 3, ny, 446, ny + 18), s, 13, al='l', **CARD)

# ---------------------------------------------------------------- notices
def caution(im):
    d = ImageDraw.Draw(im); G = (88, 84, 84); RR = (222, 0, 10)
    for b in ((97, 30, 364, 207), (364, 78, 393, 216), (116, 207, 394, 250), (99, 205, 120, 209)): d.rectangle(b, fill=(255, 255, 255, 255))
    text(im, (100, 32, 364, 56), 'Caution', 18, fill=RR); L = [("Distributing or sharing game software online", G), ("without the copyright holder's permission", G), ("is illegal and violates Article 113, Paragraph 1", RR), ("of the Copyright Act.", RR), ("Under the revised Copyright Act, since January", G), ("2010 it is also illegal to download what you know", G), ("to be an illegal Internet release. It does not", G), ("count as copying for private use.", G), ("Thank you for your understanding and cooperation.", G)]
    for i, (s, c) in enumerate(L): text(im, (100, 58 + i * 17.7, 393, 58 + i * 17.7 + 17), s, 12.2, fill=c, al='l' if i < 8 else 'c')
    text(im, (116, 222, 392, 248), 'No illegal copies, guma!!!', 19, fill=RR)
def copyr(im):
    im.paste((0, 0, 0, 255), (0, 48, 512, 240)); L = ['Good Smile Company', 'Team Shanghai Alice', 'NANOHA The MOVIE 1st PROJECT', 'huke / B\u2605RS Project', 'PROJECT DD', '2002-2006 TYPE-MOON', '2006 Nagaru Tanigawa, Noizi Ito / SOS Brigade', '2008 Noboru Yamaguchi, Media Factory / Zero no Tsukaima Production Committee', '2009-2012 5pb./Nitroplus']
    for i, s in enumerate(L):
        y = 52 + i * 18.9; a, *b = ('\u00a9' + s).split('\u2605'); text(im, (12, y, 476, y + 19), a, 13, al='l')
        if b: x = 12 + width(a, R, 13); text(im, (x, y, x + 14, y + 19), '\u2605', 13, F + 'seguisym.ttf', al='l'); text(im, (x + 12, y, 476, y + 19), b[0], 13, al='l')

# ---------------------------------------------------------------- word images
MENU = dict(strokes=[(1.6, (44, 44, 50))])
def t_title(a):
    im = a.im(0); clear(im, (0, 96, 256, 256))
    for uv, s in (((0, 98, 208, 120), 'Downloadable Content'), ((0, 120, 168, 144), 'Data Install'), ((0, 144, 104, 168), 'Options'), ((0, 168, 104, 192), 'Continue'), ((0, 192, 104, 216), 'New Game')): text(im, uv, s, 17.5, fill=[W, (244, 244, 244), (170, 170, 170)], strokes=[(2.6, (40, 16, 14))])
def t_notice(a):
    n = [t[2] for t in a.T]; caution(a.im(n.index('ti_caut'))); copyr(a.im(n.index('ti_copy')))
def menu_words(a):
    """words shared by the menu and shop copies of the menu1 sheet"""
    im = a.im(0); clear(im, (4, 24, 33, 33), (4, 79, 33, 89), (112, 24, 167, 39), (205, 24, 256, 41), (134, 50, 256, 71), (190, 48, 256, 50), (30, 112, 57, 129), (56, 126, 112, 155), (56, 156, 112, 183), (114, 184, 174, 200), (112, 200, 174, 216), (114, 216, 142, 232)); k = dict(z=12.5, **MENU)
    for u, t in (((112, 24, 166, 39), 'Party'), ((206, 24, 256, 40), 'Mission'), ((30, 112, 56, 128), 'Sub'), ((114, 184, 174, 200), 'Attacker'), ((112, 200, 174, 216), 'Performer'), ((56, 145, 112, 162), 'Members')): text(im, u, t, **k)
    for u, t in (((56, 126, 112, 145), 'Accept'), ((56, 163, 112, 182), 'Retire')): text(im, u, t, 16)
    for u, t in (((134, 50, 176, 70), 'Stats'), ((176, 50, 214, 70), 'Equip'), ((214, 50, 256, 70), 'Skills')): text(im, u, t, 14)
    return im, k
def t_menuana(a):
    im, k = menu_words(a); t = Image.new('RGBA', (34, 16), (0, 0, 0, 0)); text(t, (0, 0, 34, 16), 'Main', **k); im.paste(t.crop((0, 0, 34, 8)), (0, 24)); im.paste(t.crop((0, 8, 34, 16)), (0, 80))   # upper and lower half are separate pieces
    a.piece(0, (4, 24, 28, 32), (0, 24, 34, 32), dx=-2); a.piece(0, (4, 80, 32, 88), (0, 80, 34, 88), dx=-4)
    for u in ((116, 216, 130, 232), (240, 48, 256, 64), (162, 188, 174, 198), (162, 188, 174, 196)): a.piece(0, u, hide=True)
    a.piece(0, (112, 24, 166, 38), (112, 24, 166, 39), dx=-1); a.piece(0, (118, 216, 142, 232), (56, 145, 112, 162), dx=12)
    for u in ((114, 200, 172, 216), (116, 200, 172, 216)): a.piece(0, u, (112, 200, 174, 216), dx=5)
    a.piece(0, (116, 184, 174, 200), (114, 184, 174, 200)); a.piece(0, (56, 126, 112, 154), (56, 126, 112, 145)); a.piece(0, (56, 156, 112, 182), (56, 163, 112, 182))
    a.piece(0, (136, 50, 172, 70), (134, 50, 176, 70)); a.piece(0, (176, 50, 212, 70), (176, 50, 214, 70)); a.piece(0, (214, 50, 236, 70), (214, 50, 256, 70))
def t_shop(a): menu_words(a)
def t_field(a):
    im = a.im(0); clear(im, (0, 12, 107, 24), (0, 12, 87, 45)); k = dict(z=12.5, al='c', strokes=[(1.5, (40, 40, 40))])
    text(im, (0, 12, 56, 28), 'Examine', **k); text(im, (56, 12, 88, 28), 'Up', **k); text(im, (0, 30, 54, 45), 'Menu', **k); text(im, (56, 28, 88, 44), 'Down', **k)
    a.piece(0, (42, 12, 56, 28), hide=True); a.piece(0, (56, 28, 84, 44), (56, 28, 88, 44)); 
def t_btmain(a):
    im = a.im(0); clear(im, (77, 97, 121, 119)); text(im, (77, 98, 121, 118), 'Skill Lv.', 11.5, N, strokes=[(1.4, K)])
    n = next(i for i, t in enumerate(a.T) if t[0] == 107904); im = a.im(n); clear(im, (2, 4, 100, 38)); text(im, (4, 6, 98, 36), 'Outfit', 21, slant=.22, fill=[W, (205, 205, 210)], strokes=[(3, (60, 60, 66))], shadow=(1, 1.5, (40, 40, 40), .5, .8))
def t_moji(a):
    """'Surprise!' arrives as five flying pieces: cut between letters and keep them joined on screen.  'Preemptive!' is one picture."""
    im = a.im(0); clear(im, (0, 0, 360, 128)); z = 47; parts = ['Su', 'rp', 'ri', 'se', '!']; x = 1; tw = [width(p, R, z) for p in parts]; tot = sum(tw) * 1.1
    old = [a.recs(0, (72 * i, 0, 72 * i + 72, 64)) for i in range(5)]
    for i, p in enumerate(parts):
        w = int(np.ceil(tw[i] + 13)); uv = (x, 0, x + w, 64); x += w + 1; assert x < 362 and old[i]
        text(im, uv, p, z, fill=[(255, 170, 90), (255, 90, 30), (190, 70, 120), (120, 90, 220)], strokes=[(6, W), (3.2, (84, 16, 60))], minw=.9)
        home = [r[5][0] for r in old[i] if abs(r[7][0] - 1.1) < .02 and r[8][3] == 1][0]; dx = -tot / 2 + (sum(tw[:i]) + tw[i] / 2) * 1.1 + 11 - home
        for r in old[i]: a.edit(r, uv, dx)
    text(im, (0, 64, 360, 128), 'Preemptive!', z, slant=.12, fill=[(255, 250, 90), (120, 230, 170), (30, 200, 250)], strokes=[(6, W), (3.2, (0, 40, 120))])
def t_over(a):
    im = a.im(0); clear(im, (0, 0, 104, 128), (104, 80, 128, 128)); k = dict(z=41, fill=[(200, 255, 255), (90, 210, 255), (100, 150, 255), (130, 190, 255)], strokes=[(4.2, W), (2.2, (24, 70, 150))])
    uv = [(0, 0, 36, 42), (35, 0, 70, 42), (69, 0, 105, 42), (0, 43, 32, 85), (33, 43, 70, 85), (0, 86, 66, 128), (70, 43, 104, 85)]; s = ['G', 'A', 'M', 'E', 'O', 'VE', 'R']; pos = [-160, -122, -82, -43, 22, 86, 144]
    for u, c in zip(uv, s): text(im, u, c, 36 if c not in 'M' else 34, minw=.5, **{x: k[x] for x in k if x != 'z'})
    old = {(0, 8, 56, 68), (56, 0, 104, 24), (56, 24, 106, 80), (0, 68, 50, 126), (56, 80, 112, 128)}; L = [r for r in a.R if tuple(round(x) for x in r[4]) in old]; assert len(L) % 7 == 0
    for g in range(0, len(L), 7):
        G = L[g:g + 7]; ro = [struct.unpack_from('<f', a.d, r[0] + 0x2c)[0] for r in G]; ring = abs(G[0][5][0]) < 1 and abs(G[6][5][0]) < 1; c = sum(ro) / 7; step = (ro[0] - ro[6]) / 6
        for i, r in enumerate(G):
            if ring: struct.pack_into('<f', a.d, r[0] + 0x2c, c - step * pos[i] / 50.)
            a.edit(r, uv[i])
def t_status(a):
    n = [t[2] for t in a.T]; k = dict(z=16, fill=(0, 112, 50), strokes=[(2.4, W)], shadow=(1, 1, (0, 60, 30), .7, .3), minw=.55); im = a.im(ix(a, 55840)); clear(im, (0, 0, 128, 128))
    for uv, s in (((0, 0, 64, 32), 'Attack'), ((64, 0, 128, 32), 'Defense'), ((0, 32, 64, 64), 'Agility'), ((64, 32, 128, 64), 'Evasion'), ((0, 64, 44, 96), 'Heart'), ((44, 64, 84, 96), 'Charm'), ((84, 64, 128, 96), 'Luck'), ((0, 96, 64, 128), 'Accuracy'), ((64, 96, 128, 128), 'Critical')): text(im, uv, s, **k)
    im = a.im(ix(a, 73760)); clear(im, (0, 0, 128, 128)); t = ix(a, 73760)
    def w(uv, s, c, z=17): text(im, uv, s, z, fill=c, strokes=[(2, tuple(int(v * .42) for v in c[1]))], shadow=(.8, .8, K, .4, .5), minw=.55)
    w((18, 0, 112, 24), 'Lovestruck', [(255, 200, 245), (255, 90, 200)]); w((8, 24, 56, 48), 'Timid', [(140, 220, 255), (40, 120, 230)]); w((64, 24, 112, 48), 'Anger', [(255, 190, 40), (240, 70, 10)]); w((8, 48, 56, 72), 'Crying', [(120, 250, 250), (0, 160, 190)]); w((56, 48, 128, 72), 'Ear Ringing', [(235, 130, 255), (150, 10, 220)]); w((8, 72, 80, 96), 'Motivated', [(240, 255, 90), (90, 190, 30)]); w((80, 72, 128, 96), 'Sleep', [(150, 190, 220), (60, 100, 140)]); w((16, 96, 104, 120), 'Shock', [(240, 90, 210), (90, 70, 235)])
def ix(a, off): return next(i for i, t in enumerate(a.T) if t[0] == off)
def next_end(im): clear(im, (26, 0, 64, 22), (0, 22, 64, 42)); k = dict(z=13.5, strokes=[(1.6, (46, 46, 52))]); text(im, (27, 2, 63, 22), 'End', **k); text(im, (0, 23, 50, 42), 'Next', **k)
def t_result(a):
    im = a.im(0); clear(im, (70, 50, 128, 72), (0, 72, 80, 96), (0, 96, 112, 122))
    for uv, s, c in (((70, 48, 128, 72), 'EXP', [(190, 255, 215), (50, 215, 130)]), ((0, 72, 76, 96), 'Outfits', [(255, 245, 160), (240, 190, 40)]), ((0, 96, 110, 120), 'Items', [(255, 215, 180), (240, 130, 70)])): text(im, uv, s, 16, fill=c, al='l' if uv[0] == 0 else 'c', strokes=[(3.2, W), (1.9, (40, 44, 40))])
    next_end(a.im(ix(a, 19040)))
def t_tubattle(a): b0(a.im(0)); next_end(a.im(ix(a, 132416)))
def t_hub(a):
    im = a.im(1); Y = [(255, 236, 0), (255, 170, 0), (255, 110, 0)]; V = [(110, 100, 255), (170, 70, 250), (240, 60, 240)]; Bl = [(50, 80, 170), (110, 110, 210), (170, 150, 240)]
    for uv, s, c in (((0, 0, 128, 32), 'Nendoro Academy', Y), ((128, 0, 256, 32), 'Nendoro Forest', Y), ((0, 32, 128, 64), 'Nendoro Cave', Y), ((128, 64, 256, 96), 'Nendoro Temple', Y), ((8, 96, 120, 128), 'Real Forest', V), ((0, 160, 138, 191), 'Mysterious Cavern', Bl), ((0, 192, 128, 224), 'Negacry Castle', V), ((0, 224, 136, 256), 'Negacry Labyrinth', V)): clear(im, uv); text(im, uv, s, 16.5, fill=c, strokes=[(4, W), (2.1, (52, 28, 8))], shadow=(1.2, 1.6, (50, 50, 56), .75, .4))
def t_install(a):
    im = a.im(1); clear(im, (153, 0, 193, 21), (195, 237, 256, 256), (170, 88, 189, 238), (206, 0, 245, 230)); k = dict(z=12.5, al='l', strokes=[(1.5, (50, 50, 50))])
    text(im, (153, 1, 193, 20), 'Next', **k); text(im, (196, 238, 256, 256), 'Cancel', **k)
    def turned(box, s): t = Image.new('RGBA', (box[3] - box[1], box[2] - box[0]), (0, 0, 0, 0)); text(t, (0, 0) + t.size, s, 12.5, strokes=[(1.5, (60, 60, 60))]); im.paste(t.rotate(-90, expand=True), box[:2])
    turned((170, 88, 188, 236), 'Save complete.'); turned((226, 2, 244, 228), 'Saving...'); turned((206, 2, 224, 228), 'Do not remove the storage media.')
def t_chapter(a):
    im = a.im(0); k = dict(fill=[(255, 244, 60), (255, 200, 50), (255, 150, 70)], strokes=[(5.4, W), (3.6, (24, 24, 24))])
    clear(im, (0, 0, 256, 256))                                       # the suffix piece ("arc") is left empty and the titles are centred instead
    for y, s, dx in ((0, 'School Rumors', 28), (64, 'Game Tournament', 33), (128, 'Treasure Hunt', 35), (192, 'Cake Baking', 31)): text(im, (0, y, 256, y + 64), s, 31, **k)
    a.piece(0, (192, 128, 256, 192), hide=True); a.piece(0, (0, 0, 256, 64), dx=28); a.piece(0, (0, 64, 256, 128), dx=33); a.piece(0, (0, 128, 192, 192), (0, 128, 256, 192), dx=35); a.piece(0, (0, 192, 256, 256), dx=31)
    im = a.im(1); clear(im, (0, 0, 512, 64)); text(im, (0, 0, 448, 64), 'Nendoro World', 40, fill=[(255, 180, 60), (255, 120, 60), (255, 50, 70)], strokes=[(5.4, W), (3.6, (24, 24, 24))]); a.piece(1, (448, 0, 512, 64), hide=True); a.piece(1, (0, 0, 448, 64), dx=25)
def t_clear(a):
    im = a.im(0); clear(im, (0, 0, 256, 256)); k = dict(z=41, slant=.1, fill=[(255, 240, 20), (255, 180, 0), (255, 110, 0)], strokes=[(6, W), (3.2, (76, 34, 4))], shadow=(2, 3, (60, 60, 60), .8, 1)); g = dict(z=41, slant=.1, fill=(255, 255, 224), strokes=[(.8, (255, 255, 224))], soft=1.2)
    text(im, (0, 0, 232, 64), 'Mission', **k); text(im, (0, 64, 232, 128), 'Clear!', **k); text(im, (0, 128, 232, 192), 'Mission', **g); text(im, (0, 192, 232, 256), 'Clear!', **g)
J = dict(strokes=[(6, W), (3, (36, 34, 34))], shadow=(1.5, 3, (30, 30, 34), .8, .8)); OR = [(255, 236, 20), (255, 150, 10), (245, 80, 0)]; GR = [(230, 255, 90), (120, 250, 90), (20, 255, 80)]; CY = [(20, 240, 230), (20, 225, 240), (20, 90, 240)]; YC = [(255, 255, 90), (110, 230, 160), (10, 200, 250)]
def t_amh(a):
    im = a.im(0); clear(im, (0, 92, 152, 128), (0, 128, 126, 136)); text(im, (0, 88, 148, 132), 'Too bad...', 24, fill=[(70, 210, 200), (10, 100, 150)], strokes=[(4, W), (2.2, (24, 40, 44))], shadow=(1, 2, (40, 40, 44), .7, .7))
    im = a.im(1); clear(im, (0, 0, 226, 64), (0, 64, 256, 128), (0, 128, 225, 192), (0, 190, 256, 256)); 
    text(im, (0, 0, 226, 64), 'Rock, Paper,\nScissors...', 24, pitch=27, fill=OR, strokes=[(4, W), (2.2, (36, 34, 34))], shadow=J['shadow']); text(im, (0, 64, 106, 128), 'Shoot', 36, fill=OR, **J); text(im, (0, 128, 198, 190), 'Once more...', 34, fill=OR, **J)
    text(im, (112, 66, 252, 128), 'Look', 40, fill=GR, **J); text(im, (0, 191, 152, 256), 'That...', 40, fill=GR, **J); text(im, (152, 192, 256, 256), 'Way', 40, fill=GR, **J); k = dict(fill=GR, **J); clear(im, (226, 129, 256, 191)); text(im, (226, 130, 256, 192), '!', 40, minw=.4, **k)
    im = a.im(2); clear(im, (0, 0, 128, 64)); text(im, (0, 0, 92, 64), 'Shoot', 33, fill=OR, **J); a.piece(1, (112, 66, 252, 128), dx=6)
    m_amh(a.im(3))
def t_hja(a):
    im = a.im(0); src = im.copy(); d = np.asarray(im).copy(); yy, xx = np.mgrid[:128, :128]
    for cx, cy, s, c0, c1 in ((61, 21, 'JOY', (255, 246, 200), (255, 206, 70)), (22, 60, 'MAD', (255, 214, 206), (255, 96, 84)), (100, 60, 'SAD', (214, 236, 255), (84, 160, 255)), (61, 100, 'FUN', (226, 255, 206), (120, 226, 60))):
        m = (xx - cx + .5) ** 2 + (yy - cy + .5) ** 2 < 15.2 ** 2; t = ((yy - cy + 15) / 30.)[m][:, None].clip(0, 1); d[m, :3] = np.round(np.array(c0) * (1 - t) + np.array(c1) * t)
    im.paste(Image.fromarray(d, 'RGBA'))
    for cx, cy, s in ((61, 21, 'JOY'), (22, 60, 'MAD'), (100, 60, 'SAD'), (61, 100, 'FUN')): text(im, (cx - 17, cy - 10, cx + 17, cy + 10), s, 12.5, strokes=[(1.8, (20, 20, 20))])
    m_hja(a.im(1))
def t_htag(a):
    """flag game shouts: the kana pieces become whole words (RAISE, LOWER, DON'T, RED, WHITE, !)"""
    im = a.im(1); clear(im, (0, 0, 256, 128)); clear(a.im(2), (0, 0, 128, 64)); k = dict(z=29, minw=.7, strokes=[(4.6, W), (2.4, (36, 34, 34))], shadow=(1.2, 2, (30, 30, 34), .8, .6)); RD = [(255, 120, 190), (255, 50, 90), (235, 0, 20)]; WH = [W, (225, 245, 255), (150, 215, 245)]
    U = {'RAISE': (0, 0, 106, 42), 'LOWER': (110, 0, 232, 42), "DON'T": (0, 43, 112, 85), 'WHITE': (114, 43, 232, 85), 'RED': (0, 86, 78, 128), '!': (80, 86, 104, 128)}
    for s, u in U.items(): text(im, u, s, fill={'RED': RD, 'WHITE': WH}.get(s, CY), **k)
    L = [r for r in a.R if r[3] in (1, 2)]; G = []; 
    for r in L:                                                       # one key frame = consecutive records that end with the first kana of the colour
        if not G or done: G.append([]); done = False
        G[-1].append(r); done = r[3] == 1 and round(r[4][0]) in (0, 122) and round(r[4][1]) == 0
    for g in G:
        key = {(r[3], round(r[4][0]), round(r[4][1])) for r in g}; red = (1, 0, 0) in key; neg = (1, 180, 62) in key; down = (1, 0, 62) in key; w = (["DON'T"] if neg else []) + ['LOWER' if down else 'RAISE', 'RED' if red else 'WHITE', '!']
        W0 = [U[s][2] - U[s][0] - 9 for s in w]; gap = [7 if s != '!' and i else 0 for i, s in enumerate(w)]; x = -(sum(W0) + sum(gap)) / 2; y = round(next(r[5][1] for r in g if (r[3], round(r[4][0]), round(r[4][1])) == (1, 58, 62)))
        for i, r in enumerate(reversed(g)):                            # the last record is drawn on top
            if i >= len(w): a.edit(r, hide=True); continue
            x += gap[i]; c = x + W0[i] / 2; x += W0[i]; a.edit(r, U[w[i]], c - r[5][0], y - r[5][1], tex=1)
    m_htag(a.im(4))
def t_mg(a):
    im = a.im(1); clear(im, (0, 0, 156, 192))
    for u, s in (((2, 0, 154, 64), 'Finish'), ((2, 64, 144, 128), 'Ready...'), ((2, 128, 154, 190), 'Start')): text(im, u, s, 38, fill=YC, **J)
def t_dotti(a): im = a.im(3); clear(im, (80, 192, 160, 226)); text(im, (80, 192, 160, 226), 'Mood', 20, fill=[(255, 210, 40), (255, 150, 10)], strokes=[(4, W), (2.2, (36, 34, 34))], shadow=(.6, 1, (40, 40, 44), .6, .5))
JOBS = {'nested/title/ti_logo01.ana': t_title, 'nested/title/ti_logo00.ana': t_notice, 'nested/menu/ana/menu.ana': t_menuana, 'nested/shop/ana/shop.ana': t_shop, 'nested/mapcommon/ana/fd_menu.ana': t_field, 'nested/mapcommon/ana/mi_clear.ana': t_clear,
        'kpd/battle/ana/bt_main.ana': t_btmain, 'kpd/battle/ana/bt_moji.ana': t_moji, 'kpd/battle/ana/bt_game_over.ana': t_over, 'kpd/battle/ana/bt_st_text.ana': t_status, 'kpd/battle/ana/result.ana': t_result, 'kpd/battle/ana/tu_battle.ana': t_tubattle,
        'kpd/im/im_command.ana': t_hub, 'kpd/install/mis.ana': t_install, 'kpd/mapdata/ana/anita_0000.ana': t_chapter, 'nested/ndch/2d/amh.ana': t_amh, 'nested/ndch/2d/hja.ana': t_hja, 'nested/ndch/2d/htag.ana': t_htag, 'nested/ndch/2d/mg.ana': t_mg, 'nested/ndch/2d/nendotti.ana': t_dotti}
JOBS.update({B + n + '.gim': (lambda f: lambda a: f(a.im(0)))(f) for n, f in dict(tu_battle00=b0, tu_battle01=b1, tu_battle02=b2, tu_battle03=b3, tu_battle04=b4, tu_battle05=b5, tu_battle06=b6, tu_performer00=p0, tu_performer01=p1, tu_performer02=p2, tu_performer03=p3, tu_performer04=p4, tu_union00=u0, tu_union01=u1, tu_union02=u2).items()})
def t_banner(a):
    """banner object of the game tournament: paint out only the letter strokes, then write the English"""
    import cv2
    im = a.im(0); p = np.asarray(im).copy(); m = (p[:, :, 2] < 150) & (p[:, :, 1] < 185); m[:20] = 0; m[46:] = 0; m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5))); p[:, :, :3] = cv2.inpaint(p[:, :, :3].copy(), m, 3, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(p, 'RGBA')); text(im, (4, 13, 124, 50), 'Good luck!!', 19, F + 'comicbd.ttf', fill=(158, 78, 24), minw=.5)
JOBS['kpd/mapdata/obj/obj_0030.gmo@8624'] = t_banner
def damage(a):
    """neighbouring art touched by a redraw: sprites (original rectangles) of which only a sliver changed"""
    if not a.path.endswith('.ana'): return []
    o = Ana(a.path); bad = []
    for i in a.ims:
        A, B = (np.asarray(x.im(i).convert('RGBA')).astype(int) for x in (o, a)); H, W_ = A.shape[:2]
        C = (np.abs(A - B).max(2) > 12) & ((A[..., 3] > 12) | (B[..., 3] > 12))
        for uv in {tuple(int(round(v)) for v in r[4]) for r in o.R if r[3] == i}:
            x0, x1, y0, y1 = min(uv[0], uv[2]), max(uv[0], uv[2]), min(uv[1], uv[3]), max(uv[1], uv[3]); c = C[y0:y1, x0:x1]
            if c.any() and y1 - y0 < 200 and (y1 - y0) * (x1 - x0) < .5 * H * W_:   # 200 and taller: strips of a full-screen card, text may cross them
                y, x = np.nonzero(c); w, h = x.max() - x.min() + 1, y.max() - y.min() + 1
                if min(w, h) <= 3 or w * h < .06 * c.size: bad.append((i, uv, (int(x0 + x.min()), int(y0 + y.min()), int(w), int(h))))
    return bad
def one(p):
    a = Ana(p); JOBS[p](a); d = damage(a); assert not d, ('a redraw touches neighbouring art', p, d); p = a.path; b = a.done(); assert len(b) == os.path.getsize(SRC + p), p; n = p.split('/')[-1].split('.')[0]
    for i in a.ims: o, z, _ = a.T[i]; gim.decode(gim_bytes(b, o, z)).save(OUT + '%s_%d.png' % (n, i))
    return p, b
def build(names=None):
    os.makedirs(OUT, exist_ok=True)
    L = [p for p in JOBS if not names or any(n in p for n in names)]
    with multiprocessing.Pool(min(6, len(L))) as pool: return dict(pool.map(one, L, 1))
if __name__ == '__main__': print(len(build(sys.argv[1:])), 'files redrawn; previews in', OUT)
