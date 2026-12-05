"""python sheet.py out_dir shot f1 f2 f3 ... dest.png [--set k=v]  -> stacked contact sheet of graded stills"""
import sys, json, cv2, numpy as np
import film
a = sys.argv[1:]
over = {}
if '--set' in a:
    i = a.index('--set'); [over.__setitem__(kv.split('=',1)[0], json.loads(kv.split('=',1)[1])) for kv in a[i+1:]]; a = a[:i]
out, shot, dest = a[0], int(a[1]), a[-1]
frames = [int(x) for x in a[2:-1]]
tiles = []
for f in frames:
    img = film.process(out, shot, f, over)[138:942]
    tiles.append(cv2.resize(img, (1280, 536), interpolation=cv2.INTER_AREA))
cv2.imwrite(dest, np.vstack(tiles)[..., ::-1])
