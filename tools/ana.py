"""Sprite animation archives (.ana).  python tools/ana.py FILE [uv filter: u0,v0,u1,v1]
Layout: @ANA header, texture table at 0x30 (offset,size,name), GIM images, then animations.
Each '@ANT' block: 0x20 header, then 0x60-byte sprite records (one per sprite per key frame):
  +00 u32 texture index?  +10 float u0,v0,u1,v1 (pixels)  +20 float x,y (screen, origin = centre)  +30 float half width, half height, x,y
  +40 float scale x,y ... +50 colour r,g,b,a (0..1)
records(d) -> [(offset, block number, block name, texture, (u0,v0,u1,v1), (x,y), (hw,hh), (sx,sy), rgba)]"""
import struct, sys, collections
def textures(d): return [(o, s, n.split(b'\0')[0].decode('latin1')) for o, s, n in (struct.unpack_from('<II8s', d, 0x30 + 16 * i) for i in range(struct.unpack_from('<I', d, 0x20)[0]))]
def blocks(d):
    b, = struct.unpack_from('<I', d, 8); n, = struct.unpack_from('<I', d, b)
    return [(o, s, nm.split(b'\0')[0].decode('latin1')) for o, s, nm in (struct.unpack_from('<II8s', d, b + 0x10 + 16 * i) for i in range(n))]
def records(d):
    out = []; p = d.find(b'@ANT'); k = 0; B = blocks(d)
    while p >= 0:
        e = d.find(b'@ANT', p + 4); e = len(d) if e < 0 else e; nm = next((n for o, s, n in B if o <= p < o + s), '')
        for q in range(p + 0x20, e - 0x5f, 0x60):
            r = struct.unpack_from('<4I20f', d, q)
            if r[0] > 16 or r[2] > 16: break
            out.append((q, k, nm, r[0], r[4:8], r[8:10], r[12:14], r[16:18], r[20:24]))
        k += 1; p = d.find(b'@ANT', p + 4)
    return out
if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); T = textures(d); R = records(d); print(T, len(blocks(d)), 'animations', len(R), 'records')
    f = tuple(map(float, sys.argv[2].split(','))) if len(sys.argv) > 2 else None; c = collections.OrderedDict()
    for r in R:
        if f and not (r[4][0] < f[2] and r[4][2] > f[0] and r[4][1] < f[3] and r[4][3] > f[1]): continue
        c.setdefault((r[3], r[4]), []).append(r)
    for (t, uv), L in sorted(c.items()):
        pos = collections.Counter((r[1], r[2]) + tuple(round(x, 1) for x in r[5] + r[6] + r[7]) for r in L)
        print('tex', t, 'uv', tuple(round(x, 1) for x in uv), len(L), 'x', list(pos)[:4], '...' if len(pos) > 4 else '')
