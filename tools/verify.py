"""Check a finished build against the source and the translation.   python tools/verify.py [build.iso]
The ISO is read back from scratch: nothing is taken from the build step except the translation files. Exit code 1 when anything is wrong."""
import collections, glob, io, json, os, re, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0, 'tools')
import build, ebootlib, ebootpatch, kpd, luabc, mwm, tl
JP = re.compile('[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]'); S = 2048; bad = collections.Counter(); ok = collections.Counter()
def fail(k, *a):
    bad[k] += 1
    if bad[k] <= 8: print('  FAIL', k, *a)
def tree(f):
    """{path: (extent, size)} of every file in an ISO"""
    out = {}
    def walk(ext, size, pre):
        f.seek(ext * S); d = f.read(size); p = 0
        while p < len(d):
            n = d[p]
            if not n: p = (p // S + 1) * S; continue
            r = d[p:p + n]; p += n; nm = r[33:33 + r[32]]; e, z = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
            if nm in (b'\0', b'\1'): continue
            q = pre + nm.decode('ascii', 'replace').split(';')[0]
            if r[25] & 2: walk(e, z, q + '/')
            else: out[q] = (e, z)
    f.seek(16 * S); v = f.read(S); walk(struct.unpack_from('<I', v, 158)[0], struct.unpack_from('<I', v, 166)[0], ''); return out
def same(f, a, g, b):
    if a[1] != b[1]: return False
    f.seek(a[0] * S); g.seek(b[0] * S); n = a[1]
    while n:
        k = min(n, 1 << 22)
        if f.read(k) != g.read(k): return False
        n -= k
    return True
def main(new):
    old = glob.glob('*(Japan)*.iso')[0]; f, g = open(old, 'rb'), open(new, 'rb'); A, B = tree(f), tree(g); J = tl.EN
    print(new); CH = {'PSP_GAME/SYSDIR/EBOOT.BIN', 'PSP_GAME/PARAM.SFO', 'PSP_GAME/USRDIR/DATAPACK.KPD'}
    if set(A) != set(B): fail('iso file list', set(A) ^ set(B))
    for p in A:
        if p in CH: continue
        if same(f, A[p], g, B[p]): ok['iso files unchanged'] += 1
        else: fail('iso file changed', p)
    ext = sorted((e, z, p) for p, (e, z) in B.items() if z)
    for x, y in zip(ext, ext[1:]):
        if x[0] * S + x[1] > y[0] * S and x[0] != y[0]: fail('iso overlap', x, y)
    if os.path.getsize(old) != os.path.getsize(new): fail('iso size', os.path.getsize(new))
    get = lambda h, t, p: (h.seek(t[p][0] * S), h.read(t[p][1]))[1]
    # archive
    d = get(g, B, 'PSP_GAME/USRDIR/DATAPACK.KPD'); K = {e[0]: e for e in kpd.Kpd(io.BytesIO(d)).files}; src = build.src(); cache = {}
    if list(K) != list(src.o): fail('archive list')
    last = 0
    for n, e in sorted(K.items(), key=lambda x: x[1][1]):
        if e[1] < last or e[1] + e[2] > len(d): fail('archive bounds', n)
        last = e[1] + e[2]
    def read(rel):
        a, p = build.container(rel)
        if a is None: e = K[p]; return d[e[1]:e[1] + e[2]]
        if a not in cache: x = d[K[a][1]:K[a][1] + K[a][2]]; cache[a] = x, {e[0]: e for e in kpd.Kpd(io.BytesIO(x)).files}
        x, t = cache[a]; e = t[p]; return x[e[1]:e[1] + e[2]]
    want, _ = build.english(); touched = {}; plainf = set()
    for rel in want:
        a, p = build.container(rel); touched.setdefault(a, set()).add(p) if a else plainf.add(p)
        if read(rel) != want[rel]: fail('file differs from its rebuild', rel)
        else: ok['changed files match'] += 1
    for p in src.o:
        if p in plainf: continue
        if p in touched:
            read('nested/' + p[7:-4] + '/' + next(iter(touched[p]))); x, t = cache[p]; o, u = src.inner(p)
            if list(t) != list(u): fail('inner list', p)
            for q in u:
                if q in touched[p]: continue
                if o[u[q][1]:u[q][1] + u[q][2]] == x[t[q][1]:t[q][1] + t[q][2]]: ok['untouched inner files identical'] += 1
                else: fail('untouched inner file changed', p, q)
        elif d[K[p][1]:K[p][1] + K[p][2]] == src.outer(p): ok['untouched archive files identical'] += 1
        else: fail('untouched file changed', p)
    # dialogue, by id and place
    R = tl.LUA(); L = J('lua'); by = collections.defaultdict(dict)
    for h, r in R.items():
        if h not in L: fail('lua missing', h); continue
        for fn, path, i in r['at']: by[fn][tuple(path), i] = h
    for fn, m in by.items():
        a, b = luabc.parse(src.read(fn)), luabc.parse(read(fn)); fa, fb = ({x.path: x for x in luabc.walk(t)} for t in (a, b))
        if set(fa) != set(fb): fail('lua functions', fn); continue
        for p in fa:
            if fa[p].code != fb[p].code or len(fa[p].k) != len(fb[p].k): fail('lua code', fn, p); continue
            for i, (x, y) in enumerate(zip(fa[p].k, fb[p].k)):
                h = m.get((tuple(p), i))
                if h is None:
                    if x != y: fail('lua constant changed', fn, p, i)
                elif y.decode('utf8') != tl.lua_text(R[h]['jp'], L[h]): fail('lua text', fn, h)
                else: ok['dialogue places'] += 1
                if isinstance(y, bytes) and JP.search(y.decode('utf8', 'replace')): fail('Japanese in script', fn, p, i)
    # tables
    M = J('mwm')
    for t, rows in json.load(open('work/source/text/mwm.json', encoding='utf8')).items():
        n = mwm.read(read(t))
        if [r[0] for r in n] != [r[0] for r in rows]: fail('table ids', t); continue
        for (k, s), (_, e) in zip(rows, n):
            if not s.strip(): ok['empty table rows'] += 1; continue
            if tl.hid(s) not in M: fail('table missing', t, k)
            elif e != tl.mwm_text(t, s, M[tl.hid(s)]): fail('table text', t, k)
            else: ok['table rows'] += 1
            if JP.search(e): fail('Japanese in table', t, k)
    # program strings, through their pointers
    E = J('eboot'); a = open(ebootlib.P, 'rb').read(); b = get(g, B, 'PSP_GAME/SYSDIR/EBOOT.BIN'); refs = ebootlib.cached(); D = ebootlib.D
    if len(a) != len(b): fail('program size')
    for h, s in json.load(open('work/source/text/eboot.json', encoding='utf8')).items():
        o = int(h, 16)
        if o in ebootpatch.KEEP: ok['program fragments kept (unused)'] += 1; continue
        t = E[h].replace('\\n', '\n').encode('utf8')
        for x in refs[o - D]:
            q = struct.unpack_from('<I', b, x[1] + D)[0] + D if x[0] == 'ptr' else o
            if b[q:b.index(0, q)] != t: fail('program string', h)
        ok['program strings'] += 1
    c = ebootlib.sections(a); tx = next(x for x in c if x[0] == '.text'); lo, z = tx[5], tx[6]
    df = {i // 4 * 4 - D for i in range(lo, lo + z) if a[i] != b[i]}; ex = {x[0] for x in ebootpatch.CODE if lo <= x[0] + D < lo + z}; dv = [x for x in ebootpatch.CODE if x[0] not in ex]
    if df != ex: fail('program code', [hex(x) for x in df ^ ex])
    else: ok['program instructions changed as listed'] = len(ex)
    for x in dv:
        if struct.unpack_from('<I', b, x[0] + D)[0] != x[2]: fail('program data', hex(x[0]))
        ok['program data values'] += 1
    for k, v in ok.items(): print('  ok   %-42s %d' % (k, v))
    print('VERIFY', 'FAILED %s' % dict(bad) if bad else 'OK'); return bool(bad)
if __name__ == '__main__': sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob('work/output/*(English*.iso'))[-1]))
