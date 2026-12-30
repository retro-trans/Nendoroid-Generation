"""PPSSPP debugger helpers on top of ppsspp_ctl (module base 0x08804000)."""
import base64, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppsspp_ctl as P
BASE = 0x08804000
class Dbg:
    def __init__(s): s.ws = P.connect(); s.ws.s.settimeout(25)
    def call(s, e, **k): return s.ws.call(e, **k)
    def read(s, a, n): return base64.b64decode(s.call("memory.read", address=a, size=n)["base64"])
    def write(s, a, b): return s.call("memory.write", address=a, base64=base64.b64encode(b).decode())
    def regs(s):
        r = s.call("cpu.getAllRegs"); c = r["categories"][0]; return dict(zip(c["registerNames"], c["uintValues"]))
    def bp(s, va, on=True): return s.call("cpu.breakpoint.add" if on else "cpu.breakpoint.remove", address=va + BASE, **({"enabled": True} if on else {}))
    def resume(s): s.ws.send({"event": "cpu.resume"})
    def wait(s, t=20):
        s.ws.s.settimeout(t)
        while True:
            r = s.ws.recv()
            if r.get("event") == "cpu.stepping": return r
