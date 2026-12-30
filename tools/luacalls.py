"""Show calls to engine functions with their constant arguments.   python tools/luacalls.py NAME[,NAME...] [max]      (needs work/local/allbn.pkl; made on first run)"""
import os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import luabc
C = 'work/local/allbn.pkl'
def scripts():
    if not os.path.exists(C):
        import build; S = build.src(); a = []
        for p in S.o:
            if p.endswith('.lbn'): a.append((p, S.outer(p)))
            elif p.endswith('.kpd'):
                d, t = S.inner(p); a += [(p + '!' + q, d[e[1]:e[1] + e[2]]) for q, e in t.items() if q.endswith('.lbn')]
        pickle.dump(a, open(C, 'wb'))
    return pickle.load(open(C, 'rb'))
def calls(f):
    """[(pc, function, [args])] - registers followed inside straight code"""
    R = {}; out = []; s = lambda x: x.decode('utf8', 'replace') if isinstance(x, bytes) else x
    rk = lambda x: s(f.k[x & 255]) if x & 256 else R.get(x, 'r%d' % x)
    for pc, c in enumerate(f.code):
        o, a, cc, b, bx = luabc.OPS[c & 63], c >> 6 & 255, c >> 14 & 511, c >> 23, c >> 14
        if o == 'GETGLOBAL': R[a] = '$' + s(f.k[bx])
        elif o == 'LOADK': R[a] = s(f.k[bx])
        elif o == 'LOADBOOL': R[a] = bool(b)
        elif o == 'LOADNIL':
            for i in range(a, b + 1): R[i] = None
        elif o == 'MOVE': R[a] = R.get(b, 'r%d' % b)
        elif o == 'GETTABLE': R[a] = '%s[%s]' % (R.get(b), rk(cc))
        elif o in ('CALL', 'TAILCALL'): out.append((pc, R.get(a), [R.get(i, 'r%d' % i) for i in range(a + 1, a + b)] if b else ['...'])); R[a] = '%s()' % R.get(a)
        else: R[a] = 'r%d' % a
    return out
if __name__ == '__main__':
    want = {'$' + x for x in sys.argv[1].split(',')}; m = int(sys.argv[2]) if len(sys.argv) > 2 else 40; n = 0; seen = set()
    for name, d in scripts():
        r = luabc.parse(d); N = luabc.names(r)
        for f in luabc.walk(r):
            for pc, fn, a in calls(f):
                if fn in want and (fn, str(a)) not in seen:
                    seen.add((fn, str(a))); n += 1
                    if n <= m: print(name.split('/', 1)[-1][-60:], N.get(f.path), fn[1:], a)
