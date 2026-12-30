"""Minimal ISO9660 reader (PSP UMD images). Read-only on the source image."""
import struct, sys, os

class Iso:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        self.f.seek(16 * 2048)
        self.pvd = self.f.read(2048)
        assert self.pvd[1:6] == b'CD001'
        root = self.pvd[156:190]
        self.files = []   # (path, lba, size, dir_record_offset)
        self._walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')

    def _walk(self, lba, size, prefix):
        self.f.seek(lba * 2048)
        d = self.f.read(size)
        o = 0
        subs = []
        while o < size:
            n = d[o]
            if n == 0:
                o = (o // 2048 + 1) * 2048
                continue
            r = d[o:o + n]
            ext, = struct.unpack_from('<I', r, 2)
            sz, = struct.unpack_from('<I', r, 10)
            nl = r[32]
            name = r[33:33 + nl]
            if name not in (b'\0', b'\1'):
                name = name.decode('ascii').split(';')[0]
                p = prefix + name
                if r[25] & 2:
                    subs.append((ext, sz, p + '/'))
                else:
                    self.files.append((p, ext, sz, lba * 2048 + o))
            o += n
        for s in subs:
            self._walk(*s)

    def read(self, path):
        for p, lba, sz, _ in self.files:
            if p == path:
                self.f.seek(lba * 2048)
                return self.f.read(sz)
        raise KeyError(path)

if __name__ == '__main__':
    iso = Iso(sys.argv[1])
    if len(sys.argv) > 2:
        for p, lba, sz, _ in iso.files:
            out = os.path.join(sys.argv[2], p)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'wb') as g:
                iso.f.seek(lba * 2048)
                left = sz
                while left:
                    b = iso.f.read(min(left, 1 << 22))
                    g.write(b)
                    left -= len(b)
    for p, lba, sz, _ in sorted(iso.files, key=lambda x: x[1]):
        print('%8d %10d %s' % (lba, sz, p))
