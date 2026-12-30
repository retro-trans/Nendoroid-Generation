"""Extract every nested .kpd into <out>/<same path without .kpd>/ and print a summary.   python tools/kpd_nested.py work/source/kpd/pkdata work/source/nested"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kpd import Kpd
src, dst = sys.argv[1], sys.argv[2]
cnt = collections.Counter(); size = collections.Counter(); bad = []
for r, _, fs in os.walk(src):
    for fn in fs:
        if not fn.endswith('.kpd'):
            continue
        p = os.path.join(r, fn)
        try:
            k = Kpd(p)
        except AssertionError:
            bad.append(p); continue
        base = os.path.join(dst, os.path.relpath(p, src)[:-4])
        for e in k.files:
            ext = os.path.splitext(e[0])[1].lower()
            cnt[ext] += 1; size[ext] += e[2]
            if ext in ('.gmo', '.at3', '.gim', '.efa'):
                continue
            q = os.path.join(base, e[0])
            os.makedirs(os.path.dirname(q), exist_ok=True)
            open(q, 'wb').write(k.read(e))
for x in cnt: print(cnt[x], size[x], x)
print('bad magic:', len(bad), bad[:5])
