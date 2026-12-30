"""Start/stop this project's own PPSSPPHeadless (no window, no sound). Never touches another instance.
  python tools/emu.py start [iso] [n] | stop [n]       n = instance 0..9 (port 45740+n, own memory stick)"""
import os, subprocess, sys, time, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HL = os.path.join(ROOT, "work", "emulator", "headless")
EXE = os.path.join(HL, "Release", "PPSSPPHeadless.exe")
pidf = lambda n: os.path.join(HL, "pid-%d.txt" % n)
def alive(pid):
    return '"%s"' % pid in subprocess.run(["tasklist", "/FI", "PID eq %s" % pid, "/FI", "IMAGENAME eq PPSSPPHeadless.exe", "/NH", "/FO", "CSV"], capture_output=True, text=True).stdout
def stop(n=0):
    if not os.path.exists(pidf(n)): return
    pid = open(pidf(n)).read().strip()
    if alive(pid): subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
    while alive(pid): time.sleep(.1)
    os.remove(pidf(n))
def start(iso, n=0):
    stop(n); ms = os.path.join(HL, "ms_%d" % n); os.makedirs(ms, exist_ok=True); log = open(os.path.join(HL, "log_%d.txt" % n), "wb")
    cmd = [EXE, "--graphics=" + os.environ.get("GFX", "vulkan"), "--memstick=" + ms, "--debugger-run=%d" % (45740 + n), "--realtime", "--timeout-wall=7200", "--log", "--loglevel=2", os.path.abspath(iso)]
    p = subprocess.Popen(cmd, creationflags=0x08000208, close_fds=True, stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=os.path.dirname(EXE))
    open(pidf(n), "w").write(str(p.pid)); print("pid", p.pid, "port", 45740 + n)
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "stop": stop(int(a[1]) if len(a) > 1 else 0)
    else: start(a[1] if len(a) > 1 else glob.glob(os.path.join(ROOT, "*.iso"))[0], int(a[2]) if len(a) > 2 else 0)
