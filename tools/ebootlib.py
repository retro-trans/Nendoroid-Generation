"""Decrypted EBOOT helpers: sections, relocations, references, disassembly.  file offset = vaddr + 0xA0 for .text/.rodata/.data
  python tools/ebootlib.py refs <fileoff> ... | dis <vaddr> <count>"""
import struct, sys, collections, pickle, os
P = "work/source/eboot/EBOOT.dec.bin"; D = 0xA0
def sections(d):
    sh = struct.unpack_from("<I", d, 32)[0]; n, s = struct.unpack_from("<HH", d, 48)
    S = [struct.unpack_from("<10I", d, sh + 40 * i) for i in range(n)]; so = S[s][4]
    return [(d[so + x[0]:d.index(b"\0", so + x[0])].decode(),) + x for x in S]
def references(d):
    """{target vaddr: [(kind, site vaddr)]} from every PRX relocation section."""
    seg = [struct.unpack_from("<8I", d, 52 + 32 * i)[2] for i in range(2)]
    out = collections.defaultdict(list); hi = []
    w = lambda a: struct.unpack_from("<I", d, a + D)[0]
    for s in sections(d):
        if s[2] != 0x700000A0: continue
        hi = []
        for k in range(s[5], s[5] + s[6], 8):
            o, info = struct.unpack_from("<II", d, k); t = info & 0xFF
            site = o + seg[info >> 8 & 0xFF]; b = seg[info >> 16 & 0xFF]
            if t == 2: out[w(site) + b].append(("ptr", site))
            elif t == 5:
                if hi and hi[-1][1]: hi = []
                hi.append([site, False])
            elif t == 6:
                lo = w(site) & 0xFFFF; lo -= (lo & 0x8000) << 1
                for h in hi:
                    out[((w(h[0]) & 0xFFFF) << 16) + lo + b].append(("lo", site, h[0]))
                    h[1] = True
            elif t == 4: out[((w(site) & 0x3FFFFFF) << 2) + b].append(("jal", site))
    return out
def cached():
    c = "work/source/eboot/refs.pkl"
    if os.path.exists(c): return pickle.load(open(c, "rb"))
    r = dict(references(open(P, "rb").read())); pickle.dump(r, open(c, "wb")); return r
def dis(d, va, n):
    from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN
    m = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 + CS_MODE_LITTLE_ENDIAN); m.skipdata = True
    for i in m.disasm(d[va + D:va + D + 4 * n], va): print("  %06x %-8s %s" % (i.address, i.mnemonic, i.op_str))
if __name__ == "__main__":
    d = open(P, "rb").read()
    if sys.argv[1] == "refs":
        r = cached()
        for a in sys.argv[2:]:
            t = int(a, 16) - D; print(a, [(k[0],) + tuple(map(hex, k[1:])) for k in r.get(t, [])][:12])
    else: dis(d, int(sys.argv[2], 16), int(sys.argv[3]))
