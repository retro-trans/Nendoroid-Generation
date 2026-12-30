"""Draw the labelled UI reference.   python tools/ui_label.py      work/ui/ui.json + work/ui/raw/*.png -> work/ui/*.png
Screen is 480x272. Boxes are [x, y, width, height] in screen pixels; 'limit' is the largest text width in tl.width units and the number of lines."""
import json, os
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = json.load(open('work/ui/ui.json', encoding='utf8')); F = ImageFont.load_default(13); C = ['#ff2060', '#00d0ff', '#ffe000', '#50ff50', '#ff80ff', '#ff9000']
for s in D['screens']:
    im = Image.open('work/ui/raw/%s.png' % s['id']).convert('RGB'); w, h = im.size; k = 2; big = im.resize((w * k, h * k), Image.LANCZOS); T = Image.new('RGB', (w * k, h * k + 18 * len(s['elements']) + 26), '#202020'); T.paste(big, (0, 0)); d = ImageDraw.Draw(T)
    d.text((6, h * k + 4), '%s - %s' % (s['id'], s['title']), 'white', F)
    for i, e in enumerate(s['elements']):
        x, y, a, b = [v * k for v in e['box']]; c = C[i % len(C)]; d.rectangle((x, y, x + a, y + b), outline=c, width=2); d.rectangle((x, y, x + 14, y + 16), fill=c); d.text((x + 3, y), str(i + 1), 'black', F)
        d.text((6, h * k + 24 + 18 * i), '%d  %s   box %s   %s   %s' % (i + 1, e['name'], e['box'], 'limit %s' % e['limit'] if e.get('limit') else 'no wrap', e['source']), c, F)
    T.save('work/ui/%s.png' % s['id'])
print(len(D['screens']), 'screens')
