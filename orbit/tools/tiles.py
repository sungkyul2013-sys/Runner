"""Terrain tile builder. usage: tiles.py near|mid|world OUT [procs]
Tile (l,i,j): x0=-131072+i*S, z0=-131072+j*S, S=2048*2^l; 256² albedo, 64² heights at S/64, 128² mask (water distance, trees, ground type)."""
import sys, os, json, zlib, base64, struct, io, time, numpy as np, cv2, multiprocessing as mp
from PIL import Image
from world import sample, smooth, SRC, poly_sdf
HALF = 131072; KALB = 1.25
AP = json.load(open(f'{SRC}/airports.json'))
VEG = np.zeros(256, np.float32); TREE = np.zeros(256, np.float32)
for k, v in {10: .8, 20: .85, 30: 1, 40: .92, 50: 0, 60: .5, 70: .5, 80: .3, 90: .9, 95: .9, 100: .8, 0: .3}.items(): VEG[k] = v
TREE[10] = 1; TREE[20] = .25; TREE[95] = 1

def window(x0, z0, n, res):
    pad = 8; r = sample(x0-pad*res, z0-pad*res, n+2*pad, res); N = n+2*pad
    for f in AP.values():
        for pg in f['pad']:
            P = np.array(pg)
            if P[:, 0].max() < x0-300 or P[:, 0].min() > x0+n*res+300 or P[:, 1].max() < z0-300 or P[:, 1].min() > z0+n*res+300: continue
            ax = x0+(np.arange(N)-pad+.5)*res; az = z0+(np.arange(N)-pad+.5)*res; X, Z = np.meshgrid(ax, az)
            d = poly_sdf(P[:-1], X, Z).astype(np.float32); k = smooth(-170, 0, d)
            r['h'] = r['h']*(1-k)+f['elev']*k; r['sdf'] = np.maximum(r['sdf'], d)
    r['pad'] = pad; return r

def srgb(x): return np.where(x <= .0031308, x*12.92, 1.055*np.power(np.maximum(x, 1e-6), 1/2.4)-.055)
def enc_img(a, q):
    im = np.clip(srgb(np.clip(a*KALB, 0, 1))*255+.5, 0, 255).astype(np.uint8); b = io.BytesIO()
    Image.fromarray(im).save(b, 'WEBP', quality=q, method=5); return b.getvalue()
def box(a, k): h, w = a.shape[:2]; return a[:h//k*k, :w//k*k].reshape(h//k, k, w//k, k, *a.shape[2:]).mean((1, 3))
def enc_h(h):
    q = np.round(np.clip(h, -400, 4090)*8).astype(np.int32)
    p = np.zeros_like(q); p[1:, 1:] = q[1:, :-1]+q[:-1, 1:]-q[:-1, :-1]; p[0, 1:] = q[0, :-1]; p[1:, 0] = q[:-1, 0]
    d = (q-p); d = (((d << 1) ^ (d >> 31)) & 0xffff).astype(np.uint16)
    return (d >> 8).astype(np.uint8).tobytes()+(d & 255).astype(np.uint8).tobytes()
def enc_m(m):  # (128,128,3) uint8 -> planar row deltas
    m = m.astype(np.int16); out = b''
    for c in range(3):
        a = m[..., c]; d = a.copy(); d[:, 1:] = a[:, 1:]-a[:, :-1]; d[1:, 0] = a[1:, 0]-a[:-1, 0]; out += (d & 255).astype(np.uint8).tobytes()
    return out
def tile(r, ox, oz, step, l, q):
    """r: window; ox,oz pixel offset of the tile inside it; step: source pixels per tile image pixel"""
    p = r['pad']; w = 256*step; sl = (slice(oz+p, oz+p+w), slice(ox+p, ox+p+w))
    s = r['sdf'][sl]
    if s.max() < -30*2**l*.5 and r['h'][sl].max() < .5: return None
    img = r['rgb'][sl]; img = box(img, step) if step > 1 else img
    k = 4*step                                       # source px per height sample
    b = max(2, k//2); H = r['h']; H = cv2.blur(H, (b, b), anchor=(b//2, b//2)) if b > 1 else H
    iy = oz+p+np.arange(64)*k; ix = ox+p+np.arange(64)*k; hh = H[np.ix_(iy, ix)]
    m = 2*step; sd = box(s, m); lc = r['lc'][sl]
    tr = cv2.GaussianBlur(box(TREE[lc], m), (0, 0), .7); vg = cv2.GaussianBlur(box(VEG[lc], m), (0, 0), .7)
    R = np.clip(np.round((128+sd/(.75*2**l))/2)*2, 0, 255); G = np.round(tr*15)*17; B = np.round(vg*15)*17
    return enc_img(img, q), enc_h(hh), enc_m(np.stack([R, G, B], -1).astype(np.uint8))
def bundle(path, tiles):
    head, num, imgs = [], b'', b''
    for (l, i, j), t in tiles:
        head.append([l, i, j, len(imgs), len(t[0])]); imgs += t[0]; num += t[1]+t[2]
    h = json.dumps(dict(v=1, t=head)).encode(); z = zlib.compress(num, 9)[2:-4]
    raw = struct.pack('<III', len(h), len(z), len(imgs))+h+z+imgs
    open(path, 'w').write('"'+base64.b64encode(raw).decode()+'"'); return len(raw)
def near(c):
    ci, cj, out = c; x0, z0 = -HALF+ci*8192, -HALF+cj*8192
    r = window(x0, z0, 1024, 8.0); T = []
    for b in range(4):
        for a in range(4):
            t = tile(r, a*256, b*256, 1, 0, 76)
            if t: T.append(((0, ci*4+a, cj*4+b), t))
    for b in range(2):
        for a in range(2):
            t = tile(r, a*512, b*512, 2, 1, 76)
            if t: T.append(((1, ci*2+a, cj*2+b), t))
    if not T: return (ci, cj, 0)
    return ci, cj, bundle(f'{out}/n_{ci}_{cj}.json', T)
def mid(c):
    ci, cj, out = c; x0, z0 = -HALF+ci*32768, -HALF+cj*32768; r = window(x0, z0, 1024, 32.0); T = []
    for b in range(4):
        for a in range(4):
            t = tile(r, a*256, b*256, 1, 2, 74)
            if t: T.append(((2, ci*4+a, cj*4+b), t))
    if not T: return (ci, cj, 0)
    return ci, cj, bundle(f'{out}/m_{ci}_{cj}.json', T)
def world(out):
    T = []
    for l, q in ((5, 80), (4, 76), (3, 72)):
        S = 2048*2**l; n = 2*HALF//S
        for cj in range(n//4):
            for ci in range(n//4):
                r = window(-HALF+ci*4*S, -HALF+cj*4*S, 1024, S/256)
                for b in range(4):
                    for a in range(4):
                        t = tile(r, a*256, b*256, 1, l, q)
                        if t: T.append(((l, ci*4+a, cj*4+b), t))
    return bundle(f'{out}/w.json', T)
if __name__ == '__main__':
    kind, out = sys.argv[1:3]; procs = int(sys.argv[3]) if len(sys.argv) > 3 else 3; os.makedirs(out, exist_ok=True); t0 = time.time()
    if kind == 'world': print('world', world(out), f'{time.time()-t0:.0f}s'); sys.exit()
    if kind == 'mid': jobs = [(i, j, out) for j in range(8) for i in range(8)]; fn = mid
    else: jobs = [(i, j, out) for j in range(12, 23) for i in range(7, 25)]; fn = near
    if len(sys.argv) > 4: a, b = map(int, sys.argv[4].split(',')); jobs = [(a, b, out)]
    with mp.Pool(procs) as P: res = [r for r in P.imap_unordered(fn, jobs)]
    res = [r for r in res if r[2]]; json.dump(sorted(r[:2] for r in res), open(f'{out}/{kind}.idx', 'w'))
    print(kind, len(res), 'bundles', sum(r[2] for r in res)/1e6, 'MB', f'{time.time()-t0:.0f}s', flush=True)
