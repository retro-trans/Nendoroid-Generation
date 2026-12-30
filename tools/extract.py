"""Extract every text of the game to work/source/text/ (Japanese, never committed).
  lua.json   {id: {jp, n, first, tag, call, at: [[file, function, constant index]...]}}   id = first 10 hex of sha1(jp)
  mwm.json   {table path: [[row id, jp]...]}         record id in translations: "<table>:<row index>"
  eboot.json {hex file offset: jp}                   UTF-8 strings of the executable
"""
import glob, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import luabc, mwm
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff\uff00-\uffef]'); OUT = 'work/source/text'; os.makedirs(OUT, exist_ok=True)
hid = lambda s: hashlib.sha1(s.encode('utf8')).hexdigest()[:10]
def order(f):
    f = f.replace('\\', '/'); g = next((i for i, x in enumerate(('main_scenario', 'sub_mission', 'normal', 'ndch', 'battle')) if x in f), 9)
    b = os.path.basename(f); return g, os.path.dirname(f), 0 if b.startswith('st') else 1 if b.startswith('talk') else 2, b
def main():
    rec = {}
    for f in sorted([f for r in ('kpd', 'nested') for f in glob.glob('work/source/%s/**/*.lbn' % r, recursive=True)], key=order):
        t = luabc.parse(open(f, 'rb').read()); N = luabc.names(t); rel = f.replace('\\', '/')[len('work/source/'):]
        fns = sorted(luabc.walk(t), key=lambda x: (0 if N.get(x.path) == 'main_func' else 1, x.path))
        for fn in fns:
            tag = ''; us = luabc.uses(fn); seen = {u[0] for u in us}; us += [[i, 'UNUSED', 0] for i in fn.kpos if i not in seen]; done = set()
            for i, call, _ in us:
                if fn.k[i] is None: continue
                s = fn.k[i].decode('utf8')
                if not JP.search(s): tag = s; continue
                h = hid(s); r = rec.setdefault(h, {'jp': s, 'n': 0, 'call': call, 'tag': tag, 'fn': N.get(fn.path, '?'), 'at': []})
                assert r['jp'] == s
                if i not in done: r['n'] += 1; r['at'].append([rel, list(fn.path), i]); done.add(i)
    json.dump(rec, open(OUT + '/lua.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    tabs = {}
    for f in sorted(f for r in ('kpd', 'nested') for f in glob.glob('work/source/%s/**/*.mwm' % r, recursive=True)):
        tabs[f.replace('\\', '/')[len('work/source/'):]] = mwm.read(open(f, 'rb').read())
    json.dump(tabs, open(OUT + '/mwm.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    d = open('work/source/eboot/EBOOT.dec.bin', 'rb').read(); eb = {}
    for m in re.finditer(rb'[^\0]+(?=\0)', d[0x209fe0:0x24a270]):
        try: s = m.group().decode('utf8')
        except UnicodeDecodeError: continue
        if JP.search(s) and all(c >= ' ' or c in '\n\r\t' for c in s): eb['%x' % (0x209fe0 + m.start())] = s
    json.dump(eb, open(OUT + '/eboot.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print('lua', len(rec), 'unique', sum(r['n'] for r in rec.values()), 'places; mwm', len(tabs), 'tables', sum(map(len, tabs.values())), 'rows', sum(len(t) for v in tabs.values() for _, t in v), 'chars; eboot', len(eb))
main()
