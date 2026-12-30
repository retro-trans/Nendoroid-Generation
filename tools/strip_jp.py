"""Write the git-safe copies of the translation files.  python tools/strip_jp.py
work/translation/en/NAME.json -> NAME.en.json (keys are places in the executable, so no Japanese is stored). Fails if any Japanese script is found.
build.py reads either form, so a fresh clone builds from the *.en.json files alone."""
import glob, json, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); JP = re.compile("[\u3040-\u30fa\u30fc-\u30ff\u3400-\u9fff\uff66-\uff9f]"); bad = 0
for p in sorted(glob.glob("work/translation/en/*.json")):
    if p.endswith(".en.json"): continue
    d = json.load(open(p, encoding="utf-8")); s = json.dumps(d, ensure_ascii=False, indent=1); b = JP.findall(s)
    if b: print("ERROR: Japanese left in", p, len(b)); bad = 1; continue
    open(p[:-5] + ".en.json", "w", encoding="utf-8", newline="\n").write(s + "\n"); print("wrote", os.path.basename(p)[:-5] + ".en.json", len(d))
sys.exit(bad)
