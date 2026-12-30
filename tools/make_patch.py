"""Make and test the xdelta patch.  python tools/make_patch.py [path of xdelta3.exe]  -> work/output/<build>.xdelta and checksums.txt
The patch is applied to the clean original and the result must equal the build, byte for byte."""
import glob, hashlib, os, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'work/xdelta/xdelta3-3.1.0-x86_64.exe')
def sha(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
src = [p for p in glob.glob('*.iso') if '(Japan)' in p][0]; new = sorted(glob.glob('work/output/*(English*.iso'))[-1]; out = new[:-4] + '.xdelta'; tmp = 'work/output/patchtest.iso'
subprocess.run([X, '-e', '-f', '-9', '-S', 'djw', '-A', '-s', src, new, out], check=True); subprocess.run([X, '-d', '-f', '-s', src, out, tmp], check=True)
a, b, c = sha(src), sha(new), sha(tmp); os.remove(tmp); ok = b == c
t = '%s\n%s\noriginal sha1 %s  %d bytes\npatched  sha1 %s  %d bytes\npatch    sha1 %s  %d bytes\n' % (os.path.basename(out), 'PATCH OK' if ok else 'PATCH FAILED', a, os.path.getsize(src), b, os.path.getsize(new), sha(out), os.path.getsize(out))
open('work/output/checksums.txt', 'w').write(t); print(t); sys.exit(not ok)
