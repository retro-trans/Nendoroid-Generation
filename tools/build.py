"""Build the patched ISO.   python tools/build.py [out.iso] [--pseudo]
Inputs: the clean ISO (read only), work/source (tools/setup), work/translation/en/*.json, work/glossary/*.json.
Text goes in through tools/tl.py (layout, names, tags); files are re-packed with tools/kpd.py, then written with tools/iso_patch.py."""
import collections, glob, json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0, 'tools')
import kpd, luabc, mwm, iso_patch
SRC = 'work/source/'; PK = 'pkdata/'
class Src:
    """source files read from one mapping of the original archive (opening thousands of small files is slow)"""
    def __init__(s):
        import mmap, functools
        s.f = open(SRC + 'iso/PSP_GAME/USRDIR/DATAPACK.KPD', 'rb'); s.m = mmap.mmap(s.f.fileno(), 0, access=mmap.ACCESS_READ)
        k = kpd.Kpd(SRC + 'iso/PSP_GAME/USRDIR/DATAPACK.KPD'); s.o = {e[0]: e for e in k.files}; s.inner = functools.lru_cache(None)(s._inner)
    def outer(s, p): e = s.o[p]; return s.m[e[1]:e[1] + e[2]]
    def _inner(s, a):
        import io
        d = s.outer(a); k = kpd.Kpd(io.BytesIO(d)); return d, {e[0]: e for e in k.files}
    def read(s, rel):
        a, p = container(rel)
        if a is None: return s.outer(p)
        d, t = s.inner(a); e = t[p]; return d[e[1]:e[1] + e[2]]
_src = None
def src():
    global _src
    if _src is None: _src = Src()
    return _src
def container(rel):
    """'nested/<archive>/<inner>' -> (archive path in the outer KPD, inner path); 'kpd/<path>' -> (None, path)"""
    kind, p = rel.split('/', 1)
    if kind == 'kpd': return None, p
    q = p.split('/')
    for i in range(1, len(q)):
        a = 'pkdata/' + '/'.join(q[:i]) + '.kpd'
        if a in src().o: return a, '/'.join(q[i:])
    raise KeyError(rel)
def lua_files(tr, override={}):
    rec = json.load(open(SRC + 'text/lua.json', encoding='utf8')); by = collections.defaultdict(dict)
    for h, r in rec.items():
        for f, path, i in r['at']:
            t = override.get(h + '@' + f, tr.get(h))
            if t is not None: by[f][tuple(path), i] = t.encode('utf8')
    return {f: luabc.replace(src().read(f), r) for f, r in by.items()}
def mwm_files(tr):
    import tl
    tabs = json.load(open(SRC + 'text/mwm.json', encoding='utf8')); out = {}
    for f, rows in tabs.items():
        new = [(k, tl.mwm_text(f, t, tr[tl.hid(t)]) if tl.hid(t) in tr else t) for i, (k, t) in enumerate(rows)]
        if new != [tuple(r) for r in rows]: out[f] = mwm.build(src().read(f), new)
    return out
def pack(files, isofiles, out):
    """files: {path below work/source: bytes}; isofiles: {ISO path: bytes}"""
    inner = collections.defaultdict(dict); outer = {}
    for rel, b in files.items():
        a, p = container(rel)
        if a: inner[a][p] = b
        else: outer[p] = b
    for a, r in inner.items(): outer[a] = kpd.rebuild(src().outer(a), r)
    d = open(SRC + 'iso/PSP_GAME/USRDIR/DATAPACK.KPD', 'rb').read(); n = kpd.rebuild(d, outer)
    print('archive %d -> %d bytes (%+d), %d inner files, %d outer files' % (len(d), len(n), len(n) - len(d), len(files), len(outer)))
    big = max(((len(b) - src().o[p][2], p) for p, b in outer.items()), default=None); print('largest growth of one loaded file', big)
    tmp = 'work/output/build/' + os.path.basename(out); os.makedirs(tmp, exist_ok=True); reps = []
    for p, b in dict(isofiles, **{'PSP_GAME/USRDIR/DATAPACK.KPD': n}).items():
        q = tmp + '/' + p.replace('/', '_'); open(q, 'wb').write(b); reps.append((p, q))
    iso_patch.patch(glob.glob('*(Japan)*.iso')[0], out, reps)
def pseudo():
    import re, random
    rec = json.load(open(SRC + 'text/lua.json', encoding='utf8')); W = 'The quick brown fox jumps over a lazy dog, while Marisa will fill milk jugs illicitly! WAGON MIMIC? "Yes..." it\'s fine; (OK) 100% & more. '; tr = {}
    for h, r in rec.items():
        if r['call'] != 'SetMes': continue
        m = re.match(r'\[TALK[^\]]*\]', r['jp']); L = r['jp'].count('\n') + 1
        tr[h] = (m.group() if m else '') + '\n'.join((W * 2)[i * 46:i * 46 + 46] for i in range(4))
    return tr
def sfo_title(d, s):
    """replace TITLE in a PARAM.SFO (same field, same file size)"""
    import struct
    d = bytearray(d); kt, dt, n = struct.unpack_from('<III', d, 8)
    for i in range(n):
        k, f, l, m, o = struct.unpack_from('<HHIII', d, 0x14 + 16 * i); e = d.index(0, kt + k)
        if d[kt + k:e] == b'TITLE': b = s.encode() + b'\0'; assert len(b) <= m; d[dt + o:dt + o + m] = b.ljust(m, b'\0'); struct.pack_into('<I', d, 0x14 + 16 * i + 4, len(b)); return bytes(d)
    raise KeyError('TITLE')
def english():
    import tl, font, ebootpatch
    J = lambda n: json.load(open(next(p for p in ('work/translation/en/%s.json' % n, 'work/translation/en/%s.en.json' % n) if os.path.exists(p)), encoding='utf8')); R = tl.LUA(); lua = J('lua')
    files = lua_files({h: tl.lua_text(R[h]['jp'], e) for h, e in lua.items()}); files.update(mwm_files(J('mwm')))
    files.update(font.Font().noto().files())
    import textures; files.update(textures.build())
    return files, {'PSP_GAME/SYSDIR/EBOOT.BIN': ebootpatch.patch(J('eboot')), 'PSP_GAME/PARAM.SFO': sfo_title(open('work/source/iso/PSP_GAME/PARAM.SFO', 'rb').read(), 'Nendoroid Generation')}
if __name__ == '__main__':
    t0 = time.time(); out = next((a for a in sys.argv[1:] if not a.startswith('-')), 'work/output/test.iso')
    if '--pseudo' in sys.argv: pack(lua_files(pseudo()), {}, out)
    else: pack(*english(), out)
    print('%.1fs' % (time.time() - t0), out)
