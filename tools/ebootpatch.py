"""Program patch: English strings, 5-pixel spaces, install data never loaded.   python tools/ebootpatch.py  (report only)
Every string is reached through one pointer in the string pool, so a string that does not fit its slot is moved into the unused tail of another slot and its pointer is changed."""
import json, re, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ebootlib as eb
D = eb.D
KEEP = {0x20d498, 0x20d4a4, 0x20d8fc, 0x21bce4}   # line-break helper fragments, never referenced
CODE = [(0xd50d8, 0x3c044100, 0x3c0440a0, 'draw: width of a space 8.0 -> 5.0'), (0xd5668, 0x3c044100, 0x3c0440a0, 'measure: width of a space 8.0 -> 5.0'),
        (0xd50b8, 0x3c043f00, 0x3c043ea0, 'draw, proportional windows: space 0.5 -> 0.3125 of 16 px'), (0xd5648, 0x3c043f00, 0x3c043ea0, 'measure, proportional windows: the same'),
        # the game draws every letter at its own width but measures 16 px per letter in window modes 1 and 2, so centred and right-aligned English was misplaced
        (0xd507c, 0x14a60008, 0x10000008, 'draw: mode 1 has no 16 px spaces'), (0xd5610, 0x14b40008, 0x10000008, 'measure: the same'),
        (0xd569c, 0x10940003, 0x00000000, 'measure: mode 1 uses real letter widths'), (0xd56a4, 0x14950003, 0x10000003, 'measure: mode 2 uses real letter widths'),
        (0xd56b4, 0x38930001, 0x34130001, 'measure: look letters up as the drawing code does'),
        (0x23420c, 0x43200000, 0x43250000, 'options menu: the first line of the Data Install button moves from y 160 to 165, the height of the other buttons'),
        (0x146200, 0x3c07c150, 0x3c07c100, 'options menu: the same line follows its button 8 px above the middle like the other labels, not 13'),
        # equipment menu, first page: five right-aligned names share 110 px. Size = 2 - alignment: 0.6 there, still 0.8 in the left-aligned lists
        (0x13578c, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x135798, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x13592c, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x135940, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x135afc, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x135b10, 0x34040002, 0x3a640002, 'equipment names: size from the alignment'),
        (0x135c74, 0x34060004, 0x38a60002, 'equipment names, accessory: the same'), (0x135cd8, 0x34050004, 0x38850002, 'equipment names, empty accessory: the same'),
        (0x135d14, 0xafa40044, 0x00000000, 'equipment names, accessory: keep the size set above')]
def patch(en, log=print):
    d = bytearray(open(eb.P, 'rb').read()); jp = {int(k, 16): v for k, v in json.load(open('work/source/text/eboot.json', encoding='utf8')).items()}; refs = eb.cached()
    for va, old, new, why in CODE:
        assert struct.unpack_from('<I', d, va + D)[0] == old, why; struct.pack_into('<I', d, va + D, new)
    # the Japanese install copy is recognised by this file name pattern; without a match the game reads the (English) archive on the disc.
    # The folder ms0:/PSP/GAME/ULJS00441 itself stays reachable: the DLC packs (DlcPack_NN.EDAT) are loaded from it.
    a = d.index(b'DATAPACK\\.KPD\0'); d[a:a + 13] = b'DATAPACK\\.NIL'
    slot = {}; free = []; late = []
    for o, s in jp.items():
        n = len(s.encode('utf8')); assert d[o:o + n] == s.encode('utf8') and d[o + n] == 0, hex(o)
        slot[o] = (n + 4) & ~3 if o % 4 == 0 else n + 1
    miss = [hex(o) for o in jp if o not in KEEP and '%x' % o not in en]; assert not miss, miss
    for o, s in jp.items():
        if o in KEEP: continue
        t = en['%x' % o].replace('\\n', '\n'); f = lambda x: re.findall('%[0-9]*[a-z]', re.sub(r'(\d|[０-９])[%％]', '', x)); assert f(s) == f(t), (hex(o), f(s), f(t))
        b = t.encode('utf8') + b'\0'
        if len(b) > slot[o]: late.append((o, b)); d[o:o + slot[o]] = bytes(slot[o]); free.append([o, slot[o]]); continue
        d[o:o + slot[o]] = b.ljust(slot[o], b'\0'); e = (o + len(b) + 3) & ~3
        if o + slot[o] - e >= 16: free.append([e, o + slot[o] - e])
    for o, b in sorted(late, key=lambda x: -len(x[1])):
        f = min((f for f in free if f[1] >= len(b)), key=lambda f: f[1]); r = refs[o - D]; assert all(x[0] == 'ptr' for x in r) and r, hex(o)
        for x in r: assert struct.unpack_from('<I', d, x[1] + D)[0] == o - D; struct.pack_into('<I', d, x[1] + D, f[0] - D)
        d[f[0]:f[0] + len(b)] = b; k = (len(b) + 3) & ~3; f[0] += k; f[1] -= k
    log('EBOOT: %d strings, %d moved' % (len(jp) - len(KEEP), len(late))); return bytes(d)
if __name__ == '__main__': patch(__import__('tl').EN('eboot'))
