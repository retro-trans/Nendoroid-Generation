"""Translation worksheets and layout.
  python tools/tl.py show A B            print Lua rows A..B (sequence numbers in play order) for translation
  python tools/tl.py showm TABLE...      print message-table rows
  python tools/tl.py add FILE...         read "N|English" lines (N = Lua sequence number, mN = message row, eHEX = program string) into work/translation/en/*.json
  python tools/tl.py check               missing rows, tags, widths, line counts, glyphs
Markup in worksheets and translations: {x} = [COL SYS_NAM]x[COL SYS_DEF], <x> = [COL SYS_CHR]x[COL SYS_DEF]; \\n = forced line break, ^ at the start of a line = centred.
The [TALK...] tag is never typed: its speaker name comes from work/glossary/speakers.json. Lines are wrapped here by measured width."""
import collections, functools, glob, hashlib, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0, 'tools')
import font
hid = lambda s: hashlib.sha1(s.encode('utf8')).hexdigest()[:10]
TAG = re.compile(r'\[TALK(_[LR])? ?([^\]]*)\]'); N, C, D = '[COL SYS_NAM]', '[COL SYS_CHR]', '[COL SYS_DEF]'
J = lambda p: json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
SPK = J('work/glossary/speakers.json')
def EN(n): return J('work/translation/en/%s.json' % n) or J('work/translation/en/%s.en.json' % n)     # working file, or the published copy in a fresh clone
def short(s):
    s = re.sub(re.escape(N) + r'([^\[]*?)' + re.escape(D), r'{\1}', s); return re.sub(re.escape(C) + r'([^\[]*?)' + re.escape(D), r'<\1>', s)
def full(s): return re.sub(r'\{([^{}]*)\}', lambda m: N + m[1] + D, re.sub(r'<([^<>]*)>', lambda m: C + m[1] + D, s)).replace('\\n', '\n')
@functools.lru_cache(None)
def F(): return font.Font().noto()
# widest run-time expansions, in the English names
SUB = {'[STR TREASURE_NAME]': 'Black★Rock Shooter Outfit', '[STR ITEM_NAME]': 'Heart Cookie SP', '[NUM SYS_PTY]': '9999', '[NUM LEVEL]': '99'}
def width(s):
    for k, v in SUB.items(): s = s.replace(k, v)
    return sum(F().width(c) for c in re.sub(r'\[[^\]]*\]', '', s))
def wrap(s, w):
    out = []
    for para in s.split('\n'):
        if para.startswith('^'): out.append(' ' * round((w - width(para[1:])) / 2 / F().width(' ')) + para[1:]); continue
        ws = re.findall(r'(?:\[[^\]]*\]|[^ \[])+', para) if not para.startswith(' ') else [para]; cur = ''
        for x in ws:
            t = cur + ' ' + x if cur else x
            if cur and width(t) > w: out.append(cur); cur = x
            else: cur = t
        out.append(cur)
    return '\n'.join(out)
def even(s, w):
    """the narrowest wrap with the same number of lines, so no line ends up with one short word"""
    best = wrap(s, w)
    for v in range(w - 4, 120, -4):
        t = wrap(s, v)
        if t.count('\n') > best.count('\n') or max(map(width, t.split('\n'))) > v: break
        best = t
    return best
def limits(jp):
    m = TAG.match(jp); return (330, 4) if m and m[1] else (396, 3)
def lua_text(jp, en):
    """final string for the script"""
    m = TAG.match(jp); w, n = limits(jp); body = wrap(full(en), w); head = ''
    if m: head = '[TALK%s%s]' % (m[1] or '', ' ' + SPK.get(m[2].strip('\u3000 '), m[2]) if m[2] else (' ' if m[0] == '[TALK ]' else ''))
    return head + body + ('\n' if jp.endswith('\n') else '')
# message tables: file name part -> (pixel width, lines) for wrapped texts; a text is wrapped when its table is listed and it is a sentence
MT = [('item_exp', 272, 3), ('equip_skill', 288, 3), ('skill_', 272, 3), ('talent', 297, 2), ('mission_00', 174, 5), ('ndchdialog', 272, 4), ('systemmessage', 353, 6)]
_goal = set(); _title = set()
BAR = ('item_exp', 'equip_skill', 'skill_', 'talent')      # also shown on the one-line help bar, which drops line breaks: a space goes before each one
def mlimit(table, jp):
    b = os.path.basename(table)
    if 'mission_00' in b and 'mission_00.mwm' in b:      # rows go title, description, goal
        if not _goal: _goal.update(s for i, (k, s) in enumerate(J('work/source/text/mwm.json')[table]) if i % 3 == 2); _title.update(s for i, (k, s) in enumerate(J('work/source/text/mwm.json')[table]) if i % 3 == 0)
        if jp in _goal: return 235, 2
        if jp in _title: return None                    # names are one line in the lists, whatever they end with
    for k, w, n in MT:
        if k in b and ('\n' in jp or '\u3002' in jp or (k == 'mission_00' and jp[-1] in '!\u3002')): return w, n
def mwm_text(table, jp, en):
    m = mlimit(table, jp); t = full(en) if '<' not in jp else en.replace('\\n', '\n')   # the staff roll has real < >
    bar = any(b in os.path.basename(table) for b in BAR)
    if m: t = (even if bar else wrap)(t.replace('\n', ' ') if 'item_exp' in os.path.basename(table) else t, m[0])      # item texts flow as one paragraph
    return re.sub(r' *\n', ' \n', t) if bar else t
LUA = lambda: J('work/source/text/lua.json')
def mrows():
    """unique message-table texts: [(id, table, index, jp)] in table order"""
    seen = {}; out = []
    for t, rows in J('work/source/text/mwm.json').items():
        for i, (k, s) in enumerate(rows):
            if s.strip() and hid(s) not in seen: seen[hid(s)] = 1; out.append((hid(s), t, i, s))
    return out
CJK = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'show':
        L = list(LUA().items()); old = None
        for i in range(int(a[1]), min(int(a[2]), len(L) - 1) + 1):
            h, r = L[i]; f = r['at'][0][0].split('/', 2)[2]; g = (f.split('/')[-3] if f.count('/') > 1 else '') + '/' + os.path.basename(f) + ' ' + ('' if r['fn'].startswith('npc') else r['fn'])
            if g != old: print('##', g); old = g
            m = TAG.match(r['jp']); s = r['jp'][m.end():] if m else r['jp']; who = (SPK.get(m[2].strip('\u3000 '), m[2]) or '-') + (m[1] or '') if m else ''
            print('%d|%s|%s' % (i, who, short(s.rstrip('\n')).replace('\n', '/')))
    elif a[0] == 'showm':
        for i, (h, t, k, s) in enumerate(mrows()):
            if any(x in t for x in a[1:]): print('m%d|%s' % (i, short(s).replace('\n', '\\n')))
    elif a[0] == 'add':
        lk = list(LUA()); mk = [x[0] for x in mrows()]; lua, mw, eb = EN('lua'), EN('mwm'), EN('eboot'); n = 0
        for p in a[1:]:
            for ln in open(p, encoding='utf8'):
                ln = ln.rstrip('\r\n')
                if not ln.strip() or ln.startswith('#'): continue
                k, t = ln.split('|', 1); n += 1
                if k[0] == 'e': eb[k[1:]] = t
                elif k[0] == 'm': mw[mk[int(k[1:])]] = t
                else: lua[lk[int(k)]] = t
        for p, d, o in (('lua', lua, lk), ('mwm', mw, mk)) + ((('eboot', eb, sorted(eb)),) if eb else ()): json.dump({k: d[k] for k in o if k in d}, open('work/translation/en/%s.json' % p, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=0)
        print('read', n, 'rows; lua', len(lua), '/', len(lk), ' mwm', len(mw), '/', len(mk))
    elif a[0] == 'mcheck':
        en = EN('mwm'); f0 = font.Font(); n = 0; bad = 0; plain = lambda s: re.sub(r'\[[^\]]*\]', '', s)
        for t, rows in J('work/source/text/mwm.json').items():
            jw = max([sum(map(f0.width, l)) for _, s in rows if s.strip() and not mlimit(t, s) for l in plain(s).split('\n')] or [0])
            for i, (k, s) in enumerate(rows):
                if not s.strip(): continue
                n += 1; e = en.get(hid(s))
                if e is None: print(t, i, 'missing'); bad += 1; continue
                x = mwm_text(t, s, e); m = mlimit(t, s); p = []; w = max(width(l.rstrip()) for l in x.split('\n')); tg = lambda q: collections.Counter(re.findall(r'\[[^\]]*\]', q))
                if tg(x) != tg(s): p.append('tags')
                if plain(s) and not plain(x): p.append('only a tag: keep one character or space, the game stops if a label has none before its value is known')
                if m and (w > m[0] or x.count('\n') + 1 > m[1]): p.append('box %dx%d > %dx%d' % (w, x.count('\n') + 1, *m))
                j = width(x.replace('\n', ''))
                if any(b in os.path.basename(t) for b in BAR) and j > 605: p.append('bar %d > 605' % j)
                if 'mission_00.mwm' in t and i % 3 == 0 and w > 245: p.append('mission name %d > 245' % w)
                if 'msg_map_00' in t and w > 265 and 'background area' not in e: p.append('place name %d > 265' % w)
                if not m and 'staffroll' in t and w > max(460, jw): p.append('credits %d > %d' % (w, max(460, jw)))
                if not m and w > jw and '-w' in a: p.append('width %d > %d' % (w, jw))
                if not m and 'msg_dance_' in t and '\n' in x and w > 215 and '[' not in x: p.append('dance %d > 215' % w)      # result panel: 2 lines of 215
                if not m and x.count('\n') > s.count('\n') and not ('msg_dance_' in t and x.count('\n') == 1): p.append('lines')
                if CJK.search(x): p.append('Japanese left')
                g = {c for c in plain(x) if c not in ' \n' and c not in F().g}
                if g: p.append('no glyph %s' % g)
                if p: bad += 1; print(os.path.basename(t)[4:-7], 'm%d' % [r[0] for r in mrows()].index(hid(s)), '; '.join(p), '|', e[:140])
        print(n, 'table rows', bad, 'problems')
    elif a[0] == 'check':
        R = LUA(); lua = EN('lua'); keys = list(R); bad = collections.Counter()
        for i, h in enumerate(keys):
            r = R[h]
            if h not in lua: bad['missing'] += 1; continue
            e = lua[h]; t = lua_text(r['jp'], e); body = TAG.sub('', t).rstrip('\n'); w, n = limits(r['jp']); L = body.split('\n'); p = []
            if max(map(width, L)) > w: p.append('wide %d>%d' % (max(map(width, L)), w))
            if len(L) > n: p.append('%d lines>%d' % (len(L), n))
            j = collections.Counter(re.findall(r'\[(?!TALK|COL)[^\]]*\]', r['jp'])); k = collections.Counter(re.findall(r'\[(?!TALK|COL)[^\]]*\]', t))
            if j != k: p.append('tags %s %s' % (dict(j), dict(k)))
            if t.count(N) + t.count(C) != t.count(D) or re.search('[{}<>]', t): p.append('colour markup')
            if CJK.search(t): p.append('Japanese left')
            g = {c for c in re.sub(r'\[[^\]]*\]', '', t) if c not in ' \n' and c not in F().g}
            if g: p.append('no glyph %s' % g)
            if p: print(i, '; '.join(p), '|', e[:150]); bad[p[0].split()[0]] += 1
        print(len(keys), 'rows', dict(bad))
