"""Baseline check: rebuilding every archive, script and message table without changes must give identical bytes."""
import glob, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kpd, luabc, mwm
bad = n = 0
for f in glob.glob('work/source/kpd/pkdata/**/*.kpd', recursive=True):
    d = open(f, 'rb').read(); n += 1
    try: ok = kpd.rebuild(d, {}) == d
    except Exception as e: ok = False; print(repr(e))
    if not ok: bad += 1; print('DIFF', f)
print('nested archives', n, 'bad', bad); m = bad; n = 0
for r in ('kpd', 'nested'):
    for f in glob.glob('work/source/%s/**/*.lbn' % r, recursive=True):
        d = open(f, 'rb').read(); n += 1; t = luabc.parse(d)
        if luabc.replace(d, {(x.path, i): x.k[i] for x in luabc.walk(t) for i in x.kpos if x.k[i] is not None}) != d: m += 1; print('DIFF', f)
    for f in glob.glob('work/source/%s/**/*.mwm' % r, recursive=True):
        d = open(f, 'rb').read(); n += 1
        if mwm.build(d, mwm.read(d)) != d: m += 1; print('DIFF', f)
print('scripts and tables', n, 'bad total', m)
if len(sys.argv) > 1:
    d = open('work/source/iso/PSP_GAME/USRDIR/DATAPACK.KPD', 'rb').read(); print('outer', kpd.rebuild(d, {}) == d)
