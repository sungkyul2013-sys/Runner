"""Joins photographic skins with the layouts they were painted from and packs them for the game.
usage: photo.py GUIDES PHOTOS OUT [--sheet]     needs GUIDES/<name>.png|.npz and PHOTOS/<name>.png (missing photos fall back to the guide)
writes hi/lo sets of 2x2 sheets: f<h|l>c<i>.webp colour, f<h|l>d<i>.webp grey data (glass | nx,ny | rough,height) and facades.json"""
import sys, os, json, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
G, P, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True); S = 1024
# name, bay m, floor m, wall roughness, bump
L = [('house_siding', 2.7, 3.15, .8, 1), ('house_plaster', 2.7, 3.15, .93, .6), ('house_modern', 3., 3.15, .85, .8), ('house_dark', 2.7, 3.15, .75, 1), ('villa_brick', 2.9, 3.15, .85, 1.2), ('mansion_glass', 3., 3.15, .5, 1), ('mansion_rail', 3., 3.15, .5, 1), ('mansion_brown', 3.1, 3.15, .45, 1), ('apartment_kr', 3.6, 3.15, .82, .6), ('office_punched', 3.2, 3.6, .8, .8), ('office_ribbon', 3., 3.6, .5, 1), ('office_tile', 3., 3.5, .38, 1), ('office_panel', 3.6, 3.8, .35, .4), ('mixed_old', 3.2, 3.3, .85, .8),
     ('curtain_blue', 3., 4., .3, .3), ('curtain_fins', 2.4, 4., .3, .4), ('curtain_pale', 3., 4., .3, .3), ('tower_dark', 3.2, 4.2, .25, .3), ('side_blank', 3., 3.15, .9, 1), ('side_tile', 3., 3.15, .5, 1), ('warehouse', 5., 5., .5, .5), ('school', 4.2, 3.7, .85, .6), ('shops_a', 4., 3.6, .6, .5), ('shops_b', 4., 3.6, .6, .5), ('shops_c', 4., 3.6, .7, .7), ('shops_k', 4., 3.6, .6, .5), ('lobby', 4., 4., .3, .4), ('mixed_kr', 3.2, 3.4, .7, .5), ('roofs_a', 6., 6., .92, .5), ('roofs_b', 6., 6., .92, .5), ('roofs_c', 12., 12., .92, .5), ('kawara', 1., 1., .45, 1.2), ('slate', 1., 1., .85, .8), ('seam', 1., 1., .4, .4)]
NIGHT = ['shops_a', 'shops_b', 'shops_c', 'shops_k', 'lobby', 'mixed_kr']; DEPTH = 1.4
rd = lambda p: cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB) if os.path.exists(p) else None
def edges(a): g = cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.5); x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); m = np.sqrt(x*x+y*y); return m/(m.mean()+1e-3)
def align(gd, ph):
    """small per-patch shifts from guide to photo, smoothed"""
    a, b = edges(gd), edges(ph); n = 8; q = S//n; w = q+64; pa, pb = np.pad(a, 32, mode='wrap'), np.pad(b, 32, mode='wrap'); H = cv2.createHanningWindow((w, w), cv2.CV_32F); D = np.zeros((n, n, 3), np.float32)
    for j in range(n):
        for i in range(n):
            A, B = pa[j*q:j*q+w, i*q:i*q+w], pb[j*q:j*q+w, i*q:i*q+w]; (dx, dy), r = cv2.phaseCorrelate(np.minimum(A, 6).astype(np.float32), np.minimum(B, 6).astype(np.float32), H); D[j, i] = (dx, dy, r) if abs(dx) < 16 and abs(dy) < 16 else (0, 0, 0)
    m = np.array([np.median(D[..., k][D[..., 2] > np.median(D[..., 2])]) for k in (0, 1)], np.float32); bad = np.abs(D[..., :2]-m).max(-1) > 4.; D[bad, :2] = m; D[bad, 2] *= .3
    W = cv2.GaussianBlur(np.pad(D[..., 2], 2, mode='wrap'), (0, 0), .9)[2:-2, 2:-2]+1e-3; f = [cv2.resize(np.pad(cv2.GaussianBlur(np.pad(D[..., k]*D[..., 2], 2, mode='wrap'), (0, 0), .9)[2:-2, 2:-2]/W, 1, mode='wrap'), (S*(n+2)//n,)*2, interpolation=cv2.INTER_CUBIC)[q:q+S, q:q+S] for k in (0, 1)]
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); return ((xx-f[0]) % S).astype(np.float32), ((yy-f[1]) % S).astype(np.float32), float(np.abs(D[..., :2]).mean()), float(np.abs(np.stack(f)).max())
C, DT, META = [], [], []; K = O+'/cache'; os.makedirs(K, exist_ok=True); FAST = '--fast' in sys.argv
def one(t):
    nm, bay, fh, ro, bump = t; C, DT, META = [], [], []
    ph = rd(f'{P}/{nm}.png'); gd = rd(f'{G}/{nm}.png'); base = nm[:-2] if nm.endswith('_n') else nm
    src = ph if ph is not None else gd if gd is not None else np.full((S, S, 3), 8 if nm.endswith('_n') else 110, np.uint8); a = (src.astype(np.float32)/255)**2.2
    if nm.endswith('_n'): C.append(src); DT.append(None); META.append(dict(name=nm, ok=ph is not None)); return C[0], None, META[0]
    z = np.load(f'{G}/{nm}.npz') if os.path.exists(f'{G}/{nm}.npz') else None; h, g = (z['h'].astype(np.float32), z['g'].astype(np.float32)) if z else (np.zeros((S, S), np.float32),)*2; inf = (0, 0)
    if ph is not None and gd is not None and not nm.startswith('roofs'): mx, my, d0, d1 = align(gd, ph); g = cv2.remap(g, mx, my, cv2.INTER_LINEAR); h = cv2.remap(h, mx, my, cv2.INTER_LINEAR); inf = (round(d0, 1), round(d1, 1))
    lum = a@np.array([.3, .59, .11], np.float32)
    if not nm.startswith(('shops', 'roofs', 'lobby')): # even out broad lighting
        sm = cv2.resize(np.log(lum+.02), (64, 64), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(np.pad(sm, 32, mode='wrap'), (0, 0), 10.6); lo = cv2.resize(sm, (S*2, S*2), interpolation=cv2.INTER_CUBIC)[S//2:-S//2, S//2:-S//2]; a *= np.exp((lo.mean()-lo)*.7)[..., None]
    t = np.pad(cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32)/255, 32, mode='wrap'); hp = np.clip(cv2.GaussianBlur(t, (0, 0), .8)-cv2.GaussianBlur(t, (0, 0), 6), -.12, .12)[32:-32, 32:-32]; px = 4*bay/S; hb = cv2.GaussianBlur(np.pad(h, 32, mode='wrap'), (0, 0), 1.6)[32:-32, 32:-32]
    gr = lambda q: ((np.roll(q, -1, 1)-np.roll(q, 1, 1))/2, (np.roll(q, 1, 0)-np.roll(q, -1, 0))/2); (x0, y0), (x1, y1) = gr(hb), gr(hp); wl = 1-np.clip(g, 0, 1); gx = np.clip(x0/px*.55, -1.6, 1.6)+x1*7*bump*wl; gy = np.clip(y0/px*.55, -1.6, 1.6)+y1*7*bump*wl; q = 1/np.sqrt(1+gx*gx+gy*gy)
    r = np.clip(ro-hp*1.2, .12, 1)*wl+.08*(1-wl); C.append(np.clip(a**(1/2.2)*255+.5, 0, 255).astype(np.uint8)); DT.append([np.clip(v*255+.5, 0, 255).astype(np.uint8) for v in (g, -gx*q*.5+.5, -gy*q*.5+.5, r, h/DEPTH*.5+.5)]); ww = wl[..., None]*(lum > np.percentile(lum, 20))[..., None]; META.append(dict(name=nm, bay=bay, fh=fh, ok=ph is not None, shift=inf, w=[round(float(x), 3) for x in (a*ww).sum((0, 1))/max(1, ww.sum())])); print(nm, 'photo' if ph is not None else 'GUIDE', inf, flush=True)
    return C[0], DT[0], META[0]
def cached(t):
    nm = t[0]; f = f'{K}/{nm}.npz'; src = [q for q in (f'{P}/{nm}.png', f'{G}/{nm}.png', f'{G}/{nm}.npz', __file__) if os.path.exists(q)]; key = str([(os.path.realpath(q), os.path.getmtime(q)) for q in src])+str(t)
    if os.path.exists(f):
        z = np.load(f, allow_pickle=False)
        if str(z['k']) == key: return z['c'], (list(z['d']) if z['d'].size else None), json.loads(str(z['m']))
    c, d, m = one(t); np.savez(f, k=key, c=c, d=np.stack(d) if d else np.zeros(0), m=json.dumps(m)); return c, d, m
with ThreadPoolExecutor(4) as ex:
    for c, d, m in ex.map(cached, L+[(n+'_n', 0, 0, 0, 0) for n in NIGHT]): C.append(c); DT.append(d); META.append(m)
def sheets(tag, s, q):
    def go(i):
        c = np.zeros((2*s, 2*s, 3), np.uint8); n = min(4, len(C)-i); me = 2 if FAST else 6
        for k in range(n): c[k//2*s:k//2*s+s, k % 2*s:k % 2*s+s] = cv2.resize(C[i+k], (s, s), interpolation=cv2.INTER_AREA)
        f = f'{O}/f{tag}c{i//4}.webp'; Image.fromarray(c).save(f, quality=q[0], method=me); tot = os.path.getsize(f)
        if DT[i] is None: return tot
        d = np.zeros((4*s, 2*s), np.uint8); H = s//2
        for k in range(n):
            if DT[i+k] is None: continue
            v = DT[i+k]; y = k*s; d[y:y+s, :s] = cv2.resize(v[0], (s, s), interpolation=cv2.INTER_AREA)
            for m, (yy, xx) in enumerate([(0, 0), (H, 0), (0, H), (H, H)]): d[y+yy:y+yy+H, s+xx:s+xx+H] = cv2.resize(v[1+m], (H, H), interpolation=cv2.INTER_AREA)
        f = f'{O}/f{tag}d{i//4}.webp'; Image.fromarray(d).save(f, quality=q[1], method=me); return tot+os.path.getsize(f)
    with ThreadPoolExecutor(4) as ex: print(tag, s, round(sum(ex.map(go, range(0, len(C), 4)))/1e6, 2), 'MB', flush=True)
sheets('h', S, (76, 72)); sheets('l', S//2, (78, 74)); json.dump(dict(n=len(C), nd=sum(d is not None for d in DT), m=META), open(f'{O}/facades.json', 'w'), separators=(',', ':'))
if '--sheet' in sys.argv:
    c = 8; r = -(-len(C)//c); im = np.zeros((r*256, c*256, 3), np.uint8)
    for i, a in enumerate(C):
        b = cv2.resize(a, (256, 256), interpolation=cv2.INTER_AREA); 
        if DT[i] is not None: e = cv2.resize(DT[i][0], (256, 256), interpolation=cv2.INTER_AREA); e = cv2.Canny(e, 60, 160) > 0; b[e] = (255, 40, 40)
        im[i//c*256:i//c*256+256, i % c*256:i % c*256+256] = b
    Image.fromarray(im).save(f'{O}/sheet.jpg', quality=88)
