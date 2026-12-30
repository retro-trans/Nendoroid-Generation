"""Review aids.   python tools/review.py A B          dialogue rows A..B, Japanese and English together
                  python tools/review.py mwm A B      table rows (unique texts)
                  python tools/review.py names        glossary terms in the Japanese that have no counterpart in the English
                  python tools/review.py lint         typography, doubled words, repeated English for different Japanese, voice rules"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tl
def sheet():
    """latest markup of every row, as written in the worksheets"""
    L = {}; M = {}
    for f in sorted(glob.glob('work/translation/en/batches/*.txt')):
        for l in open(f, encoding='utf8'):
            a, _, b = l.rstrip('\n').partition('|')
            if re.fullmatch(r'm\d+', a): M[int(a[1:])] = b
            elif a.isdigit(): L[int(a)] = b
    return L, M
def rows():
    L, M = sheet(); lua = list(tl.LUA().values())
    for i, r in enumerate(lua):
        m = re.match(r'\[(?:TALK\S*?|MES)?(?:\s+([^\]]*))?\]', r['jp']); w = m.group(1) if m else None
        yield i, r['at'][0][0], w or '-', (r['jp'][m.end():] if m else r['jp']).replace('\n', '/'), L.get(i, '')
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'mwm':
        L, M = sheet(); last = None
        for i, r in enumerate(tl.mrows()):
            if int(a[1]) <= i < int(a[2]): f = r[1].split('/')[-1]; print(('## ' + f + '\n' if f != last else '') + 'm%d|%s\n  %s' % (i, r[3].replace('\n', '/'), M.get(i, '?'))); last = f
    elif a[0].isdigit():
        sp = json.load(open('work/glossary/speakers.json', encoding='utf8')); last = None
        for i, f, w, j, e in rows():
            if not int(a[0]) <= i < int(a[1]): continue
            f = '/'.join(f.split('/')[-2:])
            if f != last: print('##', f); last = f
            print('%d %s|%s\n  %s' % (i, sp.get(w, w), j, e))
    elif a[0] in ('names', 'lint'):
        clean = lambda s: re.sub(r'\[COL [^\]]*\]|[{}<>^]', '', s)
        R = [('%d' % i, f.split('/')[-2], w, clean(j), clean(e)) for i, f, w, j, e in rows()]; L, M = sheet()
        R += [('m%d' % i, r[1].split('/')[-1], '', clean(r[3]).replace('\n', '/'), clean(M.get(i, ''))) for i, r in enumerate(tl.mrows())]
        if a[0] == 'names':
            T = json.load(open('work/glossary/terms.json', encoding='utf8')); n = collections.Counter()
            for id, f, w, j, e in R:
                s = j.replace('/', '')
                for t, en in T.items():
                    if t in s and not re.search(en, e, re.I): n[t] += 1; print(id, t, '|', j[:110], '|', e[:160])
                    s = s.replace(t, '#')
            print(len(R), 'rows', dict(n))
        else:
            G = collections.defaultdict(set); D = collections.defaultdict(set)
            for id, f, w, j, e in R:
                for name, p in (('double space', r'\S  +\S'), ('doubled word', r'\b([a-z]+) \1\b'), ('space before mark', r' [,.!?](?!\.)'), ('odd dots', r'(?<!\.)\.\.(?!\.)|\.{4,}'), ('kana left', r'[぀-ヿ一-鿿]'),
                                ('lower-case start', r'^[a-z]'), ('no end mark', None), ('curly', '[“”’‘]'), ('british', r'\b(colour|favour|honour|realis|centre|defence|grey)')):
                    if p is None:
                        if id.isdigit() and w not in '-' and not re.search(r'''[.!?~♪☆★"')♥—-]$''', e): print(name, id, e[-60:])
                    elif re.search(p, e): print(name, id, e[:140])
                if 'ぐま子' in w and re.search(r"\b(I|I'm|I'll|I've|I'd|me|my|mine|myself)\b", e): print('GUMAKO-I', id, j, '|', e)
                D[j].add(e); G[e].add(j)
            for e, js in G.items():
                if len(js) > 1 and len(e) > 14 and any(x[0].startswith('m') and x[4] == e for x in R): print('same English', e[:80], js)
