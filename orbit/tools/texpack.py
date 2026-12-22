"""Packs texture arrays into plain WebP strips that every phone decodes safely.
colour strip: Z x Z*n (rgb).  data strip (grey): per layer a row of [A Z x Z | B,C stacked Z/2 | D,E stacked Z/2]
usage: texpack.py PH_DIR FAC_DIR OUT"""
import sys, os, json, numpy as np, cv2
from PIL import Image
PH, FAC, OUT = sys.argv[1:4]; Z = 512; os.makedirs(OUT, exist_ok=True)
def strips(name, col, big, quads, q=(82, 80), per=12):
    n = len(col); parts = []
    for p, i in enumerate(range(0, n, per)):
        c = np.concatenate(col[i:i+per]); Image.fromarray(c).save(f'{OUT}/{name}c{p}.webp', quality=q[0], method=6); rows = []
        for k in range(i, min(n, i+per)): h = Z//2; a = [cv2.resize(x, (h, h), interpolation=cv2.INTER_AREA) for x in quads[k]]; rows.append(np.hstack([big[k], np.vstack(a[:2]), np.vstack(a[2:])]))
        g = np.concatenate(rows); Image.fromarray(np.repeat(g[..., None], 3, 2)).save(f'{OUT}/{name}d{p}.webp', quality=q[1], method=6); parts.append(min(n, i+per)-i)
    print(name, n, parts, [round(os.path.getsize(f'{OUT}/{f}')/1024) for f in sorted(os.listdir(OUT)) if f.startswith(name) and f.endswith('webp')], 'KB'); return parts
f = np.load(f'{FAC}/facades.npz'); n = len(f['a'])//Z; s = lambda k: [f[k][i*Z:i*Z+Z] for i in range(n)]
a, g, nn, o, h = s('a'), s('g'), s('n'), s('o'), s('h'); info = {'fac': strips('fac', a, g, [(nn[i][..., 0], nn[i][..., 1], o[i], h[i]) for i in range(n)], per=11)}; info['facm'] = json.load(open(f'{FAC}/facades.json'))
MAT = ['leafy_grass', 'forrest_ground_01', 'dirt_floor', 'aerial_rocks_02', 'sand_01', 'gravel_concrete_03', 'asphalt_04', 'concrete_pavement', 'concrete_floor_worn_001', 'snow_02', 'brick_pavement_02', 'asphalt_track']
KC = [1, 1, .9, 1, .7, .8, .9, 1, .8, .6, 1, 1.]; col, big, quads = [], [], []
def rd(m, k):
    q = [x for x in os.listdir(f'{PH}/{m}') if x.startswith(k+'.')][0]; return cv2.resize(cv2.cvtColor(cv2.imread(f'{PH}/{m}/{q}'), cv2.COLOR_BGR2RGB), (Z, Z), interpolation=cv2.INTER_AREA)
for m, k in zip(MAT, KC):
    d = (rd(m, 'd').astype(np.float32)/255)**2.2; r = d/d.mean((0, 1), keepdims=True); r = 1+(r-1)*k; low = np.stack([cv2.GaussianBlur(np.tile(r[..., c], (3, 3)), (0, 0), 60)[Z:2*Z, Z:2*Z] for c in range(3)], 2); r = r/low
    col.append(np.clip(r*.5*255+.5, 0, 255).astype(np.uint8)); hh = rd(m, 'h')[..., 0].astype(np.float32); hh = (hh-hh.min())/(np.ptp(hh)+1e-3); big.append((hh*255).astype(np.uint8)); nr = rd(m, 'n'); quads.append((nr[..., 0], nr[..., 1], rd(m, 'r')[..., 0], rd(m, 'a')[..., 0]))
info['det'] = strips('det', col, big, quads, per=12); info['detm'] = MAT; json.dump(info, open(f'{OUT}/tex.json', 'w'), separators=(',', ':'))
