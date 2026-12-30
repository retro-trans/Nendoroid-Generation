"""DPLK archive (DATAPACK.KPD) reader. Usage: kpd.py list|extract <kpd> [outdir]

Layout (all little endian)
  0x00 'DPLK' u32 ver, u64 total size, u64 alignment, 0x18 u64 toc off, u64 toc size, u64 data off, u64 data size
  TOC: directory blocks. Each block:
    +00 u32 leaf flag, +04 u32 entry table off, +08 u32 entry table size,
    +10 u64 child block base, +18 u64 child blocks size, +20 u64 data off, +28 u64 data size
    +30 u16 entry count, u16 alignment, u16 hash prime (997), 997*u16 bucket heads
  Entry (0x50): u64 is_file, u64 offset, u64 size, u16 next-in-bucket, char name[0x36]
    dir offset is relative to the child base of the parent; file offset to the data off of its block.
"""
import struct, sys, os

class Kpd:
    def __init__(self, path):
        self.f = open(path, 'rb') if isinstance(path, str) else path
        h = self.f.read(0x40)
        assert h[:4] == b'DPLK'
        self.total, = struct.unpack_from('<Q', h, 8)
        self.align, self.toc_off, self.toc_size, self.data_off, self.data_size = struct.unpack_from('<QQQQQ', h, 0x10)
        self.f.seek(self.toc_off)
        self.toc = self.f.read(self.toc_size)
        self.files = []  # path, absolute offset, size, entry offset (absolute)
        self._dir(0, '')

    def _dir(self, b, prefix):
        t = self.toc
        leaf, eo, es = struct.unpack_from('<III', t, b)
        cb, cs, do, ds = struct.unpack_from('<QQQQ', t, b + 0x10)
        n, = struct.unpack_from('<H', t, b + 0x30)
        for i in range(n):
            e = b + eo + i * 0x50
            isf, off, sz = struct.unpack_from('<QQQ', t, e)
            name = t[e + 26:e + 0x50].split(b'\0')[0].decode('cp932')
            if isf:
                self.files.append((prefix + name, self.data_off + do + off, sz, self.toc_off + e))
            else:
                self._dir(b + cb + off, prefix + name + '/')

    def read(self, ent):
        self.f.seek(ent[1])
        return self.f.read(ent[2])

def rebuild(data, repl):
    """Return the archive bytes with files replaced: repl = {path: bytes}. Order, names, hash chains and attributes stay.
    Files keep their original distance to the next file when it still fits, so repl={} gives identical bytes."""
    import io
    k = Kpd.__new__(Kpd); k.f = io.BytesIO(data); h = data[:0x40]; assert h[:4] == b'DPLK'
    k.total, = struct.unpack_from('<Q', h, 8)
    k.align, k.toc_off, k.toc_size, k.data_off, k.data_size = struct.unpack_from('<QQQQQ', h, 0x10)
    k.toc = data[k.toc_off:k.toc_off + k.toc_size]; k.files = []; k._dir(0, '')
    left = set(repl) - {f[0] for f in k.files}; assert not left, left
    al = k.align; toc = bytearray(k.toc); out = bytearray(); new = {}
    order = sorted(k.files, key=lambda f: (f[1], f[3]))
    for i, (p, off, sz, e) in enumerate(order):
        b = repl.get(p, None)
        if b is None: b = data[off:off + sz]
        end = order[i + 1][1] if i + 1 < len(order) else k.data_off + k.data_size
        room = -(-sz // al) * al; gap = end - off - room      # padding beyond plain alignment, kept
        assert gap >= 0, (p, gap)
        new[e] = (len(out), len(b)); out += b + bytes(-len(b) % al) + data[off + room:off + room + gap]
    head = k.data_off
    def fix(b):
        leaf, eo, es = struct.unpack_from('<III', toc, b); cb, = struct.unpack_from('<Q', toc, b + 0x10); n, = struct.unpack_from('<H', toc, b + 0x30)
        fs = []; 
        for i in range(n):
            e = b + eo + i * 0x50; isf, off, sz = struct.unpack_from('<QQQ', toc, e)
            if isf: fs.append((e, new[k.toc_off + e]))
            else: fs += fix(b + cb + off)
        return fs
    # data offset / size of every directory block: files of the block and of its children are contiguous
    pos = {}
    def blocks(b):
        eo, = struct.unpack_from('<I', toc, b + 4); cb, = struct.unpack_from('<Q', toc, b + 0x10); n, = struct.unpack_from('<H', toc, b + 0x30)
        yield b
        for i in range(n):
            isf, off = struct.unpack_from('<QQ', toc, b + eo + i * 0x50)
            if not isf: yield from blocks(b + cb + off)
    old_starts = [f[1] - k.data_off for f in order] + [k.data_size]; new_starts = [new[f[3]][0] for f in order] + [len(out)]
    import bisect
    def remap(x):
        i = bisect.bisect_left(old_starts, x); assert old_starts[i] == x, hex(x); return new_starts[i]
    for b in list(blocks(0)):
        do, ds = struct.unpack_from('<QQ', toc, b + 0x20); eo, = struct.unpack_from('<I', toc, b + 4); n, = struct.unpack_from('<H', toc, b + 0x30)
        nd = remap(do); struct.pack_into('<QQ', toc, b + 0x20, nd, remap(do + ds) - nd)
        for i in range(n):
            e = b + eo + i * 0x50; isf, = struct.unpack_from('<Q', toc, e)
            if isf: o, s = new[k.toc_off + e]; struct.pack_into('<QQ', toc, e + 8, o - nd, s)
    hd = bytearray(data[:k.data_off]); hd[k.toc_off:k.toc_off + k.toc_size] = toc
    tail = data[k.data_off + k.data_size:]
    struct.pack_into('<Q', hd, 8, len(hd) + len(out) + k.total - k.data_off - k.data_size); struct.pack_into('<Q', hd, 0x30, len(out))
    return bytes(hd) + bytes(out) + tail

if __name__ == '__main__':
    k = Kpd(sys.argv[2])
    if sys.argv[1] == 'extract':
        for e in k.files:
            p = os.path.join(sys.argv[3], e[0])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(k.read(e))
        print(len(k.files), 'files')
    else:
        for e in k.files:
            print('%10x %8d %s' % (e[1], e[2], e[0]))
