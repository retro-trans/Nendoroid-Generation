"""Dump every unique texture of the interface archives (.ana/.efa/.gim) to work/source/tex/*.png and write index.json
(png name -> list of [archive path, offset, size, name]). GIM data is found by its magic, so any container works."""
import sys, os, json, glob, hashlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gim
OUT = 'work/source/tex'; os.makedirs(OUT, exist_ok=True)
idx = {}; n = 0; err = 0
fs = [f for r in ('work/source/kpd', 'work/source/nested') for e in ('ana', 'efa', 'gim') for f in glob.glob(r + '/**/*.' + e, recursive=True)]
for f in sorted(fs):
    d = open(f, 'rb').read(); names = {}
    if d[:4] == b'@ANA':
        c, = struct.unpack_from('<I', d, 0x20)
        for i in range(c):
            o, s, nm = struct.unpack_from('<II8s', d, 0x30 + 16 * i); names[o] = nm.split(b'\0')[0].decode('latin1')
    p = d.find(b'MIG.00.1PSP')
    while p >= 0:
        sz = struct.unpack_from('<I', d, p + 0x14)[0] + 0x10; g = d[p:p + sz]
        h = hashlib.md5(g).hexdigest()[:10]
        if h not in idx:
            try:
                im = gim.decode(g); idx[h] = {'w': im.width, 'h': im.height, 'at': []}; im.save('%s/%s.png' % (OUT, h)); n += 1
            except Exception as e:
                err += 1; idx[h] = {'w': 0, 'h': 0, 'err': repr(e), 'at': []}
        idx[h]['at'].append([f.replace('\\', '/'), p, sz, names.get(p, '')]); p = d.find(b'MIG.00.1PSP', p + 16)
json.dump(idx, open('work/source/tex_index.json', 'w'), indent=0)
print(len(fs), 'files', n, 'textures', err, 'errors')
