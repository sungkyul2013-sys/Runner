"""Bare-earth DEM + building height residual for every source mosaic (Copernicus is a surface model: cities are lumpy)."""
import sys, numpy as np, cv2
from world import SRC
def run(name):
    d = np.load(f'{SRC}/dem_{name}.npy')[0]; H, W = d.shape
    px = float(open(f'{SRC}/dem_{name}.txt').read().split()[4]); m = 111000/px
    lc = np.load(f'{SRC}/lc_{name}.npy', mmap_mode='r')[0]
    L = cv2.resize((np.asarray(lc) == 50).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    B = np.clip(cv2.GaussianBlur(L, (0, 0), 55/m)*1.5-.15, 0, 1)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*max(1, round(r/m))+1,)*2)
    s = cv2.medianBlur(d.astype(np.float32), 3)
    o = cv2.morphologyEx(s, cv2.MORPH_OPEN, k(130)); o = cv2.GaussianBlur(o, (0, 0), 70/m)
    o2 = cv2.morphologyEx(s, cv2.MORPH_OPEN, k(300)); o2 = cv2.GaussianBlur(o2, (0, 0), 150/m)
    rough = cv2.GaussianBlur(np.abs(o-o2), (0, 0), 200/m)                    # flat plains can take the wide filter
    f = np.clip(1-rough/6, 0, 1); base = np.minimum(o*(1-f)+o2*f, s+.5)
    t = d*(1-B)+base*B
    np.save(f'{SRC}/dtm_{name}.npy', t[None].astype(np.float32)); np.save(f'{SRC}/bh_{name}.npy', np.clip(d-t, 0, None)[None].astype(np.float32))
    for q in ('dtm', 'bh'): open(f'{SRC}/{q}_{name}.txt', 'w').write(open(f'{SRC}/dem_{name}.txt').read())
    print(name, d.shape, 'mean residual in built areas', float((d-t)[B > .8].mean()) if (B > .8).any() else 0, flush=True)
run(sys.argv[1])
