"""MWMS message tables: 'MWMS', u32 version, u32 header size 0x14, u32 count, u32 entry size 0x10;
entries {u32 id, u32 0, u32 byte length, u32 offset from the end of the table}; UTF-16LE text without terminators, back to back."""
import struct, sys
def read(d):
    assert d[:4] == b'MWMS'; h, n, es = struct.unpack_from('<III', d, 8); b = h + n * es; out = []
    for i in range(n):
        k, z, l, o = struct.unpack_from('<IIII', d, h + es * i); out.append((k, d[b + o:b + o + l].decode('utf-16le')))
    return out
def build(d, rows):
    """d: the original file (header and per-entry flags are kept); rows: [(id, text)]"""
    h, n, es = struct.unpack_from('<III', d, 8); assert len(rows) == n; tab = bytearray(d[:h + n * es]); blob = b''
    for i, (k, t) in enumerate(rows):
        b = t.encode('utf-16le'); struct.pack_into('<I', tab, h + es * i, k)
        o = len(blob) if b or struct.unpack_from('<I', tab, h + es * i + 12)[0] else 0   # some empty rows store offset 0
        struct.pack_into('<II', tab, h + es * i + 8, len(b), o); blob += b
    return bytes(tab) + blob
if __name__ == '__main__':
    for k, t in read(open(sys.argv[1], 'rb').read()): print(k, t.replace('\n', '\\n'))
