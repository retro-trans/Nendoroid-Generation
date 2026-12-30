"""Unpack the original game into work/source (only read, never changed).   python tools/setup.py
Before the first run: put the original ISO in the project folder and the decrypted program at work/source/eboot/EBOOT.dec.bin
(PPSSPP: Settings > Tools > Developer tools > dump decrypted EBOOT.BIN on game boot)."""
import glob, hashlib, os, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ISO, ELF = 'bd436139bc9cbf149759f6d7ba99ccebf5802d19', 'fc552456149f4395f6417754b9318b8021c15e64'
def sha(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
def run(*a): print('>', *a, flush=True); subprocess.run([sys.executable, *a], check=True)
iso = glob.glob('*(Japan)*.iso')
if not iso or sha(iso[0]) != ISO: sys.exit('the original ISO is missing or is a different version (expected sha1 %s)' % ISO)
elf = 'work/source/eboot/EBOOT.dec.bin'
if not os.path.exists(elf) or sha(elf) != ELF: sys.exit('%s is missing or different (expected sha1 %s)' % (elf, ELF))
run('tools/iso9660.py', iso[0], 'work/source/iso')
run('tools/kpd.py', 'extract', 'work/source/iso/PSP_GAME/USRDIR/DATAPACK.KPD', 'work/source/kpd')
run('tools/kpd_nested.py', 'work/source/kpd/pkdata', 'work/source/nested'); run('tools/extract.py'); run('tools/images_dump.py'); run('tools/roundtrip.py', 'outer')
