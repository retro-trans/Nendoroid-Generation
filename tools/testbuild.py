"""Test-only build: a new game jumps straight to a chosen place. NEVER part of a release.
  python tools/testbuild.py out.iso "AddPartyMember 1 F T" "AddItem 0 5 9" "SetNextMission 9 62" "Map_ChangeMap 62 0 0 0 0" ...
With JP=1 in the environment the same jump is made on untouched Japanese data, for comparison.
"file=PATH" reads the arguments from a file, one per line. Each argument is one engine call (numbers, T/F, or 'text). The calls replace main_func of the first scene script."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import luabc
FIRST = 'nested/script/main_scenario/ch00_gakkou_main00/ch00_gakkou_main00/st00_s000.lbn'
def assemble(d, func, calls):
    r = luabc.parse(d); N = luabc.names(r); f = next(f for f in luabc.walk(r) if N.get(f.path) == func); K = []; code = []
    def k(v):
        if v not in K: K.append(v)
        return K.index(v)
    for c in calls:
        w = c.split(' '); code.append(5 | k(w[0].encode()) << 14)
        for i, x in enumerate(w[1:], 1):
            if x in 'TF': code.append(2 | i << 6 | (x == 'T') << 23)
            else: code.append(1 | i << 6 | k(x[1:].replace('_', ' ').encode() if x[0] == "'" else float(x)) << 14)
        code.append(28 | len(w) << 23 | 1 << 14)
    code.append(30 | 1 << 23); b = struct.pack('<I', len(code)) + struct.pack('<%dI' % len(code), *code) + struct.pack('<I', len(K))
    for v in K: b += b'\4' + struct.pack('<I', len(v) + 1) + v + b'\0' if isinstance(v, bytes) else b'\3' + struct.pack('<f' if d[10] == 4 else '<d', v)
    o = bytearray(d[:f.cpos] + b + d[f.kend:]); o[f.stkpos] = max(f.stk, 12); luabc.parse(bytes(o)); return bytes(o)
if __name__ == '__main__':
    import build; files, iso = ({}, {}) if os.environ.get('JP') else build.english()
    todo = [(FIRST, 'main_func', [])]                                  # "@mission/script[:function]" starts the calls for another script
    for a in (open(sys.argv[2][5:], encoding='utf8').read().split('\n') if sys.argv[2].startswith('file=') else sys.argv[2:]):
        if a[0] == '@':
            m, f = a[1:].split('/'); f, _, fn = f.partition(':'); k = 'normal' if m.startswith('tansaku') else 'sub_mission' if m.startswith('sub') else 'main_scenario'
            todo.append(('nested/script/%s/%s/%s/%s.lbn' % (k, m, m, f), fn or 'main_func', []))
        else: todo[-1][2].append(a)
    for p, fn, calls in todo:
        if calls: files[p] = assemble(files.get(p) or build.src().read(p), fn, calls)
    build.pack(files, iso, sys.argv[1])
