"""Make a patched copy of the game ISO by replacing individual files.

Usage:
  python tools/iso_patch.py <original.iso> <out.iso> <iso_path>=<file> [...]
  e.g. PSP_GAME/SYSDIR/EBOOT.BIN=work/output/vwf/PSP_GAME/SYSDIR/EBOOT.BIN

Everything not replaced stays byte-identical. A replacement that fits in the
sectors of the original file is written in place; a bigger one is appended at
the end of the image. Then its ISO 9660 directory record (extent and size) and,
when the image grows, the volume size in the primary volume descriptor are
updated.
"""

import os
import shutil
import struct
import sys

SECTOR = 2048
shutil_copy = lambda h, f: [f.write(b) for b in iter(lambda: h.read(1 << 22), b"")]


def both32(v):
    return struct.pack("<I", v) + struct.pack(">I", v)


def find_record(f, path):
    """Return (byte offset of the directory record, extent, size) for an ISO path."""
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    if pvd[1:6] != b"CD001":
        raise ValueError("not an ISO 9660 image")
    root = pvd[156:156 + 34]
    ext, size = struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]
    parts = [p for p in path.upper().split("/") if p]
    for depth, name in enumerate(parts):
        found = None
        pos = 0
        f.seek(ext * SECTOR)
        data = f.read(size)
        while pos < len(data):
            ln = data[pos]
            if ln == 0:  # records do not cross sectors
                pos = (pos // SECTOR + 1) * SECTOR
                continue
            rec = data[pos:pos + ln]
            nlen = rec[32]
            rname = rec[33:33 + nlen].decode("ascii", "replace").upper().split(";")[0]
            if rname == name:
                found = (ext * SECTOR + pos, struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0])
                break
            pos += ln
        if not found:
            raise FileNotFoundError(path)
        if depth < len(parts) - 1:
            _, ext, size = found
    return found


def patch(src, out, replacements):
    # a finished earlier build of the same size only gets its replaced files rewritten; the mark is removed while writing
    mark = out + ".done"; names = sorted(p for p, _ in replacements)
    if not (os.path.exists(mark) and open(mark).read() == repr(names) and os.path.getsize(out) == os.path.getsize(src)): shutil.copyfile(src, out)
    if os.path.exists(mark): os.remove(mark)
    with open(src, "rb") as g, open(out, "r+b") as f:
        for iso_path, local in replacements:
            new = os.path.getsize(local)
            rec_off, ext, size = find_record(g, iso_path)  # room comes from the untouched source, also when "out" is an earlier build
            room = -(-size // SECTOR) * SECTOR
            where = "in place"
            if new > room:
                f.seek(0, 2); ext = -(-f.tell() // SECTOR); room = -(-new // SECTOR) * SECTOR
                where = "appended at sector %d" % ext
            f.seek(ext * SECTOR)
            with open(local, "rb") as h: shutil_copy(h, f)
            left = room - new
            while left: n = min(left, 1 << 22); f.write(bytes(n)); left -= n
            f.seek(rec_off + 2)
            f.write(both32(ext) + both32(new))
            print("%s: %d -> %d bytes, %s" % (iso_path, size, new, where))
        f.seek(0, 2)
        sectors = f.tell() // SECTOR
        f.seek(16 * SECTOR + 80)
        f.write(both32(sectors))
    if os.path.getsize(out) == os.path.getsize(src): open(mark, "w").write(repr(names))


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    reps = []
    for arg in sys.argv[3:]:
        iso_path, local = arg.split("=", 1)
        reps.append((iso_path, local))
    patch(sys.argv[1], sys.argv[2], reps)


if __name__ == "__main__":
    main()
