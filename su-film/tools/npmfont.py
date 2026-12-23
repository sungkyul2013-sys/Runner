"""npmfont.py name...   fetch @noonnu/@kfonts packages (plain tarballs, nothing is executed) and keep only the font files"""
import sys, json, io, tarfile, urllib.request, os, concurrent.futures as cf
OUT = '/tmp/claude-0/s/673020358756/scratchpad/work/npmfonts/f'; os.makedirs(OUT, exist_ok=True)
def one(n):
    try:
        sc = n if n.startswith('@') else '@noonnu/' + n; m = json.load(urllib.request.urlopen('https://registry.npmjs.org/' + sc.replace('/', '%2f'), timeout=30)); v = m['dist-tags']['latest']; d = m['versions'][v]; t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(d['dist']['tarball'], timeout=60).read())); k = []
        for f in t.getmembers():
            b = os.path.basename(f.name)
            if f.isfile() and b.lower().endswith(('.ttf', '.otf', '.woff', '.woff2')): p = f'{OUT}/{sc.split("/")[1]}__{b}'; open(p, 'wb').write(t.extractfile(f).read()); k.append((b, f.size))
            elif f.isfile() and b.lower() in ('license', 'license.md', 'license.txt', 'readme.md', 'ofl.txt'): open(f'{OUT}/{sc.split("/")[1]}__{b}.txt', 'wb').write(t.extractfile(f).read())
        return n, v, d.get('license'), k[:4]
    except Exception as e: return n, 'ERR', str(e)[:100], []
with cf.ThreadPoolExecutor(8) as p:
    for r in p.map(one, sys.argv[1:]): print(r)
