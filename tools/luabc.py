"""Lua 5.1 bytecode reader/writer (32-bit little endian, float numbers of size 4), enough to list and replace string constants.
  python tools/luabc.py <file.lbn>      print strings and calls in code order"""
import struct, sys
HDR = bytes.fromhex('1b4c7561510001040404')
class Fn: pass
def parse(d):
    """Return the root function. fn.k = constants (str constants as bytes without the NUL); fn.kpos = [(start, end)] of each string constant."""
    assert d[:5] == b'\x1bLuaQ' and d[6] == 1 and d[7:10] == b'\4\4\4', d[:12].hex()
    ns = d[10]; pos = [12]
    def u8(): v = d[pos[0]]; pos[0] += 1; return v
    def u32(): v, = struct.unpack_from('<I', d, pos[0]); pos[0] += 4; return v
    def st():
        n = u32(); s = d[pos[0]:pos[0] + n]; pos[0] += n; return s[:-1] if n else None
    def fn(path):
        f = Fn(); f.path = path; f.src = st(); f.stkpos = pos[0] + 11; f.line, f.last = u32(), u32(); f.nup, f.npar, f.va, f.stk = u8(), u8(), u8(), u8()
        f.cpos = pos[0]; n = u32(); f.code = struct.unpack_from('<%dI' % n, d, pos[0]); pos[0] += 4 * n
        f.k = []; f.kpos = {}
        for i in range(u32()):
            t = u8()
            if t == 0: f.k.append(None)
            elif t == 1: f.k.append(bool(u8()))
            elif t == 3: f.k.append(struct.unpack_from('<f' if ns == 4 else '<d', d, pos[0])[0]); pos[0] += ns
            elif t == 4: a = pos[0]; s = st(); f.k.append(s); f.kpos[i] = (a, pos[0])
            else: raise ValueError('constant type %d at %x' % (t, pos[0]))
        f.kend = pos[0]; f.sub = [fn(path + (i,)) for i in range(u32())]
        n = u32(); f.lines = struct.unpack_from('<%dI' % n, d, pos[0]); pos[0] += 4 * n
        f.loc = [(st(), u32(), u32()) for _ in range(u32())]; f.upn = [st() for _ in range(u32())]; return f
    r = fn(()); assert pos[0] == len(d), (pos[0], len(d)); return r
def walk(f):
    yield f
    for s in f.sub: yield from walk(s)
def replace(d, repl):
    """repl: {(function path, constant index): new bytes}. Lua strings carry their own length, so nothing else moves."""
    if not repl: return d
    out = bytearray(); p = 0
    e = sorted((f.kpos[i], f.path, i) for f in walk(parse(d)) for i in f.kpos if (f.path, i) in repl)
    assert len(e) == len(repl)
    for (a, b), path, i in e:
        s = repl[path, i]; assert b'\0' not in s; out += d[p:a] + struct.pack('<I', len(s) + 1) + s + b'\0'; p = b
    out = bytes(out + d[p:]); parse(out); return out
OPS = 'MOVE LOADK LOADBOOL LOADNIL GETUPVAL GETGLOBAL GETTABLE SETGLOBAL SETUPVAL SETTABLE NEWTABLE SELF ADD SUB MUL DIV MOD POW UNM NOT LEN CONCAT JMP EQ LT LE TEST TESTSET CALL TAILCALL RETURN FORLOOP FORPREP TFORLOOP SETLIST CLOSE CLOSURE VARARG'.split()
def names(root):
    """{function path: global name} from CLOSURE + SETGLOBAL pairs"""
    n = {(): 'main'}
    for f in walk(root):
        for i, c in enumerate(f.code[:-1]):
            if c & 63 == 36:
                q = f.code[i + 1:i + 6]
                for x in q:
                    if x & 63 == 7 and x >> 6 & 255 == c >> 6 & 255: n[f.path + (c >> 14,)] = f.k[x >> 14].decode('utf8', 'replace'); break
    return n
def uses(f):
    """[(constant index, called function name or None)] of string constants in code order"""
    regs = {}; pend = {}; out = []
    for c in f.code:
        o, a, cc, b, bx = c & 63, c >> 6 & 255, c >> 14 & 511, c >> 23, c >> 14; op = OPS[o]
        if op == 'GETGLOBAL': regs[a] = f.k[bx]; pend.pop(a, None)
        elif op == 'LOADK':
            regs[a] = None
            if isinstance(f.k[bx], bytes): pend[a] = len(out); out.append([bx, None, a])
        elif op in ('CALL', 'TAILCALL'):
            for r in [r for r in pend if r > a]:
                if out[pend[r]][1] is None: out[pend[r]][1] = (regs.get(a) or b'?').decode('utf8', 'replace')
                del pend[r]
        elif op == 'MOVE' and a not in regs: regs[a] = regs.get(b)
        for x in (b, cc):
            if op in ('EQ', 'SETTABLE', 'GETTABLE', 'LT', 'LE') and x & 256 and isinstance(f.k[x & 255], bytes): out.append([x & 255, op, a])
    return out
if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); r = parse(d); N = names(r); assert replace(d, {(f.path, i): f.k[i] for f in walk(r) for i in f.kpos if f.k[i] is not None}) == d
    for f in walk(r):
        print('##', f.path, N.get(f.path), f.src)
        for i, call, a in uses(f): print('   ', i, call, f.k[i].decode('utf8', 'replace').replace('\n', '\\n'))
