"""Play step by step and keep every frame.   python tools/play.py N RUN "circle 1" "~up .3" ...     N = emulator instance (port 45740+N)
Steps: =X,Y@FRAMES moves the stick (-1..1); button[+button][@frames to hold] or - , then seconds to wait; ~ = keep no frame; "circle*5 1" repeats; "speed 400"; "save x.ppst" / "load x.ppst" (RUN/states).
Frames: RUN/frames/N_0001.png ... ; contact sheet with their numbers: RUN/sheet_N.png."""
import os, sys, time, glob, re
n, run = int(sys.argv[1]), sys.argv[2]; os.environ['PPSSPP_PORT'] = str(45740+n); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppsspp_ctl as P
from PIL import Image, ImageDraw
P.PORT = 45740+n; F = run + '/frames'; S = run + '/states'; os.makedirs(F, exist_ok=True); os.makedirs(S, exist_ok=True)
k = max([int(re.findall(r'_(\d+)\.', f)[0]) for f in glob.glob(F + '/%d_*.png' % n)] + [0]); so = sys.stdout; sys.stdout = open(os.devnull, 'w'); ws = P.connect(); ws.s.settimeout(10); fr = []; err = ''
for st in sys.argv[3:]:
    try:
        b, *w = st.split(); keep = not b.startswith('~'); b = b.lstrip('~'); b, _, r = b.partition('*')
        if b in ('save', 'load'): ws.call('game.state.' + b, path=os.path.abspath(S + '/' + w[0])); time.sleep(.6); continue
        b, _, hold = b.partition('@'); hold = int(hold or 4)
        if b == 'speed': ws.call('game.speed.set', percent=int(w[0])); continue
        for _ in range(int(r or 1)):
            if b[0] == '=': x, y = b[1:].split(','); ws.call('input.analog.send', stick='left', x=float(x), y=float(y)); time.sleep(hold/60); ws.call('input.analog.send', stick='left', x=0, y=0)
            elif b != '-': P.press(ws, b.split('+'), hold)
            time.sleep(float(w[0]) if w else 1)
            if keep: k += 1; p = F + '/%d_%04d.png' % (n, k); P.shot(ws, p); fr.append((k, Image.open(p).convert('RGB').resize((480, 272))))
    except Exception as e: err = 'STOPPED at %r: %r' % (st, e); break
sys.stdout = so
if fr:
    c = min(3 if len(fr) < 13 else 4, len(fr)); w, h = (480, 272) if c < 4 else (360, 204); o = Image.new('RGB', (w*c, h*-(-len(fr)//c))); d = ImageDraw.Draw(o)
    for i, (q, m) in enumerate(fr): x, y = i % c*w, i//c*h; o.paste(m if c < 4 else m.resize((w, h), 1), (x, y)); d.rectangle((x+w-34, y, x+w-1, y+11), fill=(255, 0, 255)); d.text((x+w-31, y), '%04d' % q, fill=(255, 255, 255))
    o.save(run + '/sheet_%d.png' % n)
print(len(fr), 'frames', err)
