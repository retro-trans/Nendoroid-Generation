"""Contact sheets of the dumped textures.  python tools/sheet.py <out prefix> <width> <path substring> [...]"""
import sys, json
from PIL import Image, ImageDraw
out, W, subs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
idx = json.load(open('work/source/tex_index.json')); items = []
for h, e in idx.items():
    if e['w'] and any(s in a[0] for a in e['at'] for s in subs):
        im = Image.open('work/source/tex/%s.png' % h).convert('RGBA'); bg = Image.new('RGBA', im.size, (90, 100, 140, 255)); bg.alpha_composite(im)
        items.append((h, e['at'][0][0].split('/')[-1] + ':' + e['at'][0][3], bg.convert('RGB')))
x = y = rh = pg = 0; H = 1400; S = Image.new('RGB', (W, H)); d = ImageDraw.Draw(S)
def flush():
    global S, d, x, y, rh, pg
    S.crop((0, 0, W, min(H, y + rh))).save('%s_%d.png' % (out, pg)); pg += 1; S = Image.new('RGB', (W, H)); d = ImageDraw.Draw(S); x = y = rh = 0
for h, nm, im in items:
    if x + im.width > W: x = 0; y += rh; rh = 0
    if y + im.height + 12 > H: flush()
    S.paste(im, (x, y + 12)); d.text((x, y), '%s %s' % (h[:6], nm), fill=(255, 255, 0)); x += max(im.width, 110) + 4; rh = max(rh, im.height + 14)
flush(); print(len(items), 'items', pg, 'pages')
