"""Builds the composite world's raster data (flight/data/world/) — Kanto at its real place around the main airport,
Seoul transplanted across the bay. The Korean peninsula further west still comes from koreaData.ts (build_korea.py).

Sources (downloaded once into a cache, not committed):
  Terrarium elevation tiles (Mapzen / AWS Terrain Tiles: SRTM, GMTED2010, ETOPO1)     <cache>/terrarium, <cache>/terrarium_seoul
  ESA WorldCover 10 m 2021 v200 land cover + Sentinel-2 RGBNIR median composite (CC BY 4.0) <cache>/wc/*.npz
  (fetched with the helper scripts fetch_terrarium.py / fetch_wc.py — see the README credits)

World frame: metres, +X east, +Z south, origin = the main airport. Japan uses a sinusoidal projection around the origin;
the Seoul piece keeps its own projection around Gimpo and is shifted by SEOUL_OFFSET.

Outputs (all little-endian):
  h<grid>.bin   int16 heights in 1/8 m, row-major (z rows), 2-D gradient predictor, zlib
  l<grid>.bin   uint8 land cover planes tree, crop, built, water (0..255 fractions), interleaved RGBA, predictor per plane, zlib
  c<grid>.webp  surface colour (sRGB) from the Sentinel-2 composite
  meta.json     grid placement
usage: python3 build_kanto.py <cache dir> <out dir>
"""
import sys, os, json, math, zlib
import numpy as np
from PIL import Image
from scipy import ndimage

CACHE, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LAT0, LON0 = 35.5470, 139.7900            # main airport (bay)
KZ = 110990.0
KLAT0, KLON0 = 37.5583, 126.7906          # Korea frame (Gimpo) — same as koreaData.ts
SEOUL_OFFSET = (26000.0, 8000.0)          # Korea-local → world
SEOUL_RECT = (-21000.0, -22528.0, 45056.0, 16384.0)   # Korea-local x0, z0, x1, z1
SEOUL_BLEND = 4500.0
JP_FADE = dict(x0=-342000.0, x1=134000.0, z0=-338000.0, z1=154000.0, w=30000.0)
AIRPORT_ZONE = (-4200.0, -3400.0, 3400.0, 3400.0)     # real Haneda painted over (x0, z0, x1, z1)

GRIDS = {
    #          x0        z0     nx    nz   step
    'm': (-32000.0, -30000.0, 1501, 1876, 32.0),     # metro: airport, Tokyo, Yokohama, the bay
    's': (4000.0, -15040.0, 1690, 1001, 40.0),       # Seoul piece (colour only; heights come from m/c)
    'c': (-112000.0, -84000.0, 2209, 2043, 96.0),    # core: Fuji, Hakone, Izu, Tanzawa, Okutama, Boso, Chiba
    'r': (-342016.0, -338432.0, 931, 962, 512.0),    # region: Japan from the Alps to the Pacific
}

def kx(lat):
    r = np.radians(lat)
    return 111412.84 * np.cos(r) - 93.5 * np.cos(3 * r)
def jp_unproj(x, z):
    lat = LAT0 - z / KZ
    return LON0 + x / kx(lat), lat
def kr_unproj(x, z):
    lat = KLAT0 - z / KZ
    return KLON0 + x / kx(lat), lat
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
def vnoise(x, z, seed=0):
    """cheap value noise for edge wobble (numpy)"""
    xi, zi = np.floor(x), np.floor(z)
    fx, fz = x - xi, z - zi
    def h(a, b):
        v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
        return v - np.floor(v)
    fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz)
    return (h(xi, zi) * (1 - fx) + h(xi + 1, zi) * fx) * (1 - fz) + (h(xi, zi + 1) * (1 - fx) + h(xi + 1, zi + 1) * fx) * fz

# ------------------------------------------------------------------ sources
class Terrarium:
    def __init__(self, tdir, z):
        self.z = z
        files = [f for f in os.listdir(tdir) if f.startswith(f'{z}_')]
        xs = sorted({int(f.split('_')[1]) for f in files}); ys = sorted({int(f.split('_')[2].split('.')[0]) for f in files})
        self.x0, self.y0 = xs[0], ys[0]
        W, H = (xs[-1] - xs[0] + 1) * 256, (ys[-1] - ys[0] + 1) * 256
        self.h = np.zeros((H, W), np.float32)
        for f in files:
            _, tx, ty = f.split('.')[0].split('_')
            im = np.asarray(Image.open(os.path.join(tdir, f)).convert('RGB')).astype(np.float32)
            self.h[(int(ty) - self.y0) * 256:(int(ty) - self.y0 + 1) * 256, (int(tx) - self.x0) * 256:(int(tx) - self.x0 + 1) * 256] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
        n = 2 ** z
        self.lon0 = self.x0 / n * 360 - 180; self.lon1 = (xs[-1] + 1) / n * 360 - 180
        def lat_of(y): return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
        self.lat1 = lat_of(self.y0); self.lat0 = lat_of(ys[-1] + 1)
    def coords(self, lon, lat):
        n = 2 ** self.z
        px = (lon + 180) / 360 * n * 256 - self.x0 * 256 - 0.5
        la = np.radians(lat)
        py = (1 - np.log(np.tan(la) + 1 / np.cos(la)) / math.pi) / 2 * n * 256 - self.y0 * 256 - 0.5
        return py, px
    def sample(self, lon, lat, src=None, order=1):
        py, px = self.coords(lon, lat)
        return ndimage.map_coordinates(self.h if src is None else src, [py, px], order=order, mode='nearest')
    def inside(self, lon, lat, m=0.0):
        return (lon > self.lon0 + m) & (lon < self.lon1 - m) & (lat > self.lat0 + m) & (lat < self.lat1 - m)

class WC:
    def __init__(self, name):
        d = np.load(os.path.join(CACHE, 'wc', name + '.npz'))
        self.a = d['a']; self.box = d['box'].astype(float); self.px = float(d['px'])
    def coords(self, lon, lat):
        return (self.box[3] - lat) * self.px - 0.5, (lon - self.box[0]) * self.px - 0.5
    def inside(self, lon, lat, m=0.0):
        return (lon > self.box[0] + m) & (lon < self.box[2] - m) & (lat > self.box[1] + m) & (lat < self.box[3] - m)

def block_mean(a, k):
    H, W = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:H, :W].reshape(H // k, k, W // k, k).mean(axis=(1, 3))

class Cover:
    """WorldCover classes → smooth fraction planes (tree, crop, built, water, sea) + a coast distance field."""
    def __init__(self, wc, dem, k, blur):
        cls = wc.a[0]
        H, W = cls.shape
        # DEM at the raster pixels (for the sea test)
        jj, ii = np.mgrid[0:H, 0:W].astype(np.float32)
        lat = wc.box[3] - (jj + 0.5) / wc.px; lon = wc.box[0] + (ii + 0.5) / wc.px
        hd = dem(lon, lat)
        del jj, ii
        water = (cls == 80) | (cls == 0)
        # sea = water connected to open ocean (nodata or a raster edge that is water) through low ground
        low = water & (hd < 4.0)
        lab, n = ndimage.label(low)
        seeds = set(np.unique(lab[(cls == 0) & low]).tolist())
        for edge in (lab[0], lab[-1], lab[:, 0], lab[:, -1]):
            vals, cnt = np.unique(edge[edge > 0], return_counts=True)
            seeds |= set(vals[cnt > 40].tolist())
        seeds.discard(0)
        # big components only (the open sea and the bays), so ponds next to the shore stay inland
        sizes = ndimage.sum(np.ones_like(lab, np.uint8), lab, index=np.arange(n + 1))
        sea = np.isin(lab, [s for s in seeds if sizes[s] > 2000])
        del lab
        res_m = 111000.0 / wc.px
        d_in = ndimage.distance_transform_edt(~sea) * res_m
        d_out = ndimage.distance_transform_edt(sea) * res_m
        self.sdf = (np.where(sea, -(d_out - 0.5 * res_m), d_in - 0.5 * res_m)).astype(np.float32)
        planes = [(cls == 10) | (cls == 95), (cls == 40), (cls == 50), water & ~sea, sea, (cls == 60) | (cls == 70) | (cls == 100), (cls == 0)]
        self.planes = [ndimage.gaussian_filter(block_mean(p.astype(np.float32), k), blur) for p in planes]
        self.k = k; self.wc = wc
        # bare-earth heights for built-up ground: morphological opening removes buildings / canopy bumps
        self.hd = hd
    def coords_k(self, lon, lat):
        py, px = self.wc.coords(lon, lat)
        return (py + 0.5) / self.k - 0.5, (px + 0.5) / self.k - 0.5
    def frac(self, lon, lat):
        py, px = self.coords_k(lon, lat)
        return [ndimage.map_coordinates(p, [py, px], order=1, mode='nearest') for p in self.planes]
    def coast(self, lon, lat):
        py, px = self.wc.coords(lon, lat)
        return ndimage.map_coordinates(self.sdf, [py, px], order=1, mode='nearest')

def s2_rgb(s2, lon, lat, k):
    """Sentinel-2 median composite → linear reflectance RGB (block-averaged by k, bilinear)."""
    key = id(s2), k
    if key not in s2_cache:
        a = s2.a[:3].astype(np.float32) / 10000.0
        valid = (s2.a[0] > 0).astype(np.float32)
        if k > 1:
            vb = block_mean(valid, k)
            a = np.stack([block_mean(b * valid, k) for b in a]) / np.maximum(vb, 1e-3)
            valid = vb
        s2_cache[key] = (a, valid)
    a, valid = s2_cache[key]
    py, px = s2.coords(lon, lat)
    py = (py + 0.5) / k - 0.5; px = (px + 0.5) / k - 0.5
    rgb = np.stack([ndimage.map_coordinates(b, [py, px], order=1, mode='nearest') for b in a], -1)
    v = ndimage.map_coordinates(valid, [py, px], order=1, mode='nearest')
    return rgb, v
s2_cache = {}

# ------------------------------------------------------------------ piece samplers
print('loading sources …', flush=True)
T = os.path.join(CACHE, 'terrarium')
t12, t11, t9 = Terrarium(T, 12), Terrarium(T, 11), Terrarium(T, 9)
t12s = Terrarium(os.path.join(CACHE, 'terrarium_seoul'), 12)

def jp_dem(lon, lat):
    h = t9.sample(lon, lat)
    for t, m in ((t11, 0.02), (t12, 0.01)):
        ins = t.inside(lon, lat, m)
        if ins.any():
            v = t.sample(lon[ins], lat[ins])
            # land heights from the fine tiles; their sea is 0 (no bathymetry) — keep the coarse depth there
            h[ins] = np.where(v > 0.5, v, np.minimum(h[ins], v))
    return h
def kr_dem(lon, lat):
    return t12s.sample(lon, lat)

print('land cover …', flush=True)
wc_m, wc_c, wc_r, wc_s = WC('lc_metro'), WC('lc_core'), WC('lc_region'), WC('lc_seoul')
cov_m = Cover(wc_m, jp_dem, 2, 0.6)
print(' metro done', flush=True)
cov_c = Cover(wc_c, jp_dem, 2, 0.8)
print(' core done', flush=True)
cov_r = Cover(wc_r, jp_dem, 1, 1.4)
cov_s = Cover(wc_s, kr_dem, 2, 0.6)
print(' all covers done', flush=True)
s2_m, s2_c, s2_r, s2_s = WC('s2_metro'), WC('s2_core'), WC('s2_region'), WC('s2_seoul')

def stack_sample(lon, lat, layers, fn):
    """Finest layer wins, blended over its outer 0.02° (no seams)."""
    out = None
    for lay in layers:  # coarse → fine
        w = np.ones_like(lon) if out is None else (smoothstep(0.0, 0.02, np.minimum.reduce([lon - lay.box[0], lay.box[2] - lon, lat - lay.box[1], lay.box[3] - lat])))
        sel = w > 0
        if not sel.any(): continue
        v = fn(lay, lon[sel], lat[sel])
        if out is None:
            out = [np.zeros(lon.shape + vv.shape[1:], np.float32) for vv in v]
        for o, vv in zip(out, v):
            ww = w[sel].reshape((-1,) + (1,) * (vv.ndim - 1))
            o[sel] = o[sel] * (1 - ww) + vv * ww
    return out

COV = {id(wc_m): cov_m, id(wc_c): cov_c, id(wc_r): cov_r, id(wc_s): cov_s}
S2FOR = {id(wc_m): (s2_m, 1), id(wc_c): (s2_c, 1), id(wc_r): (s2_r, 1), id(wc_s): (s2_s, 1)}

def piece(lon, lat, dem, layers, step):
    """heights, fractions [tree, crop, built, water, sea, bare, nodata] and colour for one piece."""
    def fn(lay, lo, la):
        cv = COV[id(lay)]
        fr = np.stack(cv.frac(lo, la), -1)
        sd = cv.coast(lo, la)
        s2, k = S2FOR[id(lay)]
        kk = max(1, int(round(step / (111000.0 / s2.px) / 1.5)))
        rgb, v = s2_rgb(s2, lo, la, kk)
        return [fr, sd[:, None], rgb, v[:, None]]
    fr, sd, rgb, v = stack_sample(lon, lat, layers, fn)
    h = dem(lon, lat)
    return h, fr, sd[..., 0], rgb, v[..., 0]

def shape_heights(h, fr, sd, step):
    """Coast-aware heights: land never below the tide line, sea depth from bathymetry or shore distance,
    built-up ground flattened (buildings and canopy are in the source DSM)."""
    built = fr[..., 2]
    land = sd > 0
    # sea: bathymetry where the source has it, else a shelf that deepens with distance from the shore
    shelf = -np.minimum(2.0 + np.maximum(-sd, 0) * 0.012 + np.maximum(-sd - 600, 0) * 0.03, 60.0)
    hs = np.where(h < -2.0, np.minimum(h, shelf * 0.5), shelf)
    hs = np.maximum(hs, -480.0)
    hl = np.maximum(h, 0.6 + np.minimum(sd, 400) * 0.004)
    out = np.where(land, hl, hs)
    return out, built

def grid_xy(g):
    x0, z0, nx, nz, step = g
    xs = x0 + np.arange(nx) * step; zs = z0 + np.arange(nz) * step
    Z, X = np.meshgrid(zs, xs, indexing='ij')
    return X, Z

def build(gname):
    x0, z0, nx, nz, step = GRIDS[gname]
    X, Z = grid_xy(GRIDS[gname])
    print(f'grid {gname}: {nx}x{nz} @{step} m', flush=True)
    # ---- Japan
    lon, lat = jp_unproj(X, Z)
    layers = [wc_r, wc_c, wc_m] if gname in ('m', 'c') else [wc_r, wc_c] if gname == 'r' else [wc_r, wc_c, wc_m]
    if gname == 'r': layers = [wc_r]
    h, fr, sd, rgb, v = piece(lon.ravel(), lat.ravel(), jp_dem, layers, step)
    h, fr, sd, rgb, v = h.reshape(X.shape), fr.reshape(X.shape + (7,)), sd.reshape(X.shape), rgb.reshape(X.shape + (3,)), v.reshape(X.shape)
    # Japan piece edges fade into the sea (a soft coast with some wobble)
    F = JP_FADE
    wob = (vnoise(X / 9000.0, Z / 9000.0) - 0.5) * 14000
    e = np.minimum.reduce([X - F['x0'], F['x1'] - X, Z - F['z0'], F['z1'] - Z]) + wob
    wj = smoothstep(0, F['w'], e)
    # ---- Seoul piece
    lx, lz = X - SEOUL_OFFSET[0], Z - SEOUL_OFFSET[1]
    sx0, sz0, sx1, sz1 = SEOUL_RECT
    wob2 = (vnoise(X / 2600.0, Z / 2600.0, 3) - 0.5) * 3000
    es = np.minimum.reduce([lx - sx0, sx1 - lx, lz - sz0, sz1 - lz]) + wob2
    ws = smoothstep(0, SEOUL_BLEND, es)
    sel = ws > 0
    if sel.any():
        slon, slat = kr_unproj(lx[sel], lz[sel])
        hk, frk, sdk, rgbk, vk = piece(slon, slat, kr_dem, [wc_s], step)
        w = ws[sel]
        h[sel] = h[sel] * (1 - w) + hk * w
        fr[sel] = fr[sel] * (1 - w[:, None]) + frk * w[:, None]
        sd[sel] = sd[sel] * (1 - w) + sdk * w
        rgb[sel] = rgb[sel] * (1 - w[:, None]) + rgbk * w[:, None]
        v[sel] = v[sel] * (1 - w) + vk * w
    # sea outside the Japan piece (Korea is added at runtime from koreaData)
    h = h * wj + (-120.0) * (1 - wj)
    rgb = rgb * wj[..., None] + np.array([0.018, 0.035, 0.045]) * (1 - wj[..., None])
    v = v * wj + (1 - wj)
    sd = sd * wj + (-3000.0) * (1 - wj)
    fr[..., 4] = fr[..., 4] * wj + (1 - wj)
    for c in (0, 1, 2, 3, 5): fr[..., c] *= wj
    hh, built = shape_heights(h, fr, sd, step)
    # flatten built-up ground (morphological opening ~150 m) and smooth inland water
    k = max(1, int(round(150 / step)))
    if k > 1:
        opened = ndimage.grey_opening(hh, size=(k, k))
        opened = ndimage.uniform_filter(opened, k)
        b = smoothstep(0.15, 0.6, built)
        hh = np.where(sd > 0, hh * (1 - b) + np.maximum(np.minimum(hh, opened + 1.0), 0.6) * b, hh)
    wtr = fr[..., 3]
    if wtr.max() > 0:
        sm = ndimage.uniform_filter(hh, 3)
        hh = np.where((wtr > 0.4) & (sd > 0), np.minimum(hh, sm), hh)
    # real Haneda under the fictional airport: plain ground (its runways / terminals must not show)
    ax0, az0, ax1, az1 = AIRPORT_ZONE
    ea = np.minimum.reduce([X - ax0, ax1 - X, Z - az0, az1 - Z])
    wa = smoothstep(-300, 300, ea)
    return dict(h=hh, fr=fr, rgb=rgb, valid=v, sd=sd, wa=wa, X=X, Z=Z)

def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

def pack_planes(arr):
    """arr: (nz, nx, C) uint8 → predictor per plane, interleaved, zlib"""
    a = arr.astype(np.int32)
    p = np.zeros_like(a)
    p[1:, 1:] = a[1:, :-1] + a[:-1, 1:] - a[:-1, :-1]
    p[0, 1:] = a[0, :-1]; p[1:, 0] = a[:-1, 0]
    return zlib.compress(((a - p) & 0xFF).astype(np.uint8).tobytes(), 9)

def pack_h(h):
    q = np.clip(np.round(h * 8), -32768, 32767).astype(np.int32)
    p = np.zeros_like(q)
    p[1:, 1:] = q[1:, :-1] + q[:-1, 1:] - q[:-1, :-1]
    p[0, 1:] = q[0, :-1]; p[1:, 0] = q[:-1, 0]
    d = (((q - p + 32768) & 0xFFFF) - 32768).astype(np.int16)   # residual, wrapped to 16 bits
    return zlib.compress(d.astype('<i2').tobytes(), 9)

def main():
    meta = {'origin': [LAT0, LON0], 'kz': KZ, 'seoul': {'offset': SEOUL_OFFSET, 'rect': SEOUL_RECT, 'blend': SEOUL_BLEND},
            'airportZone': AIRPORT_ZONE, 'grids': {}}
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else list(GRIDS)
    for g in only:
        d = build(g)
        x0, z0, nx, nz, step = GRIDS[g]
        h, fr, rgb, v, wa = d['h'], d['fr'], d['rgb'], d['valid'], d['wa']
        # colour: nodata (missing S2 tiles: open ocean) → deep water colour; painted-over airport → mown grass
        sea = fr[..., 4]
        water_col = np.array([0.018, 0.035, 0.045])
        rgb = np.where(v[..., None] > 0.2, rgb / np.maximum(v[..., None], 0.2) * np.minimum(1, v[..., None] / 0.2 + 0) , water_col)
        rgb = rgb * (1 - sea[..., None] * 0.0)
        grass = np.array([0.055, 0.085, 0.032])
        rgb = rgb * (1 - wa[..., None]) + grass * wa[..., None]
        lc = np.stack([fr[..., 0], fr[..., 1], fr[..., 2], np.clip(fr[..., 3] + fr[..., 4], 0, 1)], -1)
        lc[..., 0:3] *= (1 - wa[..., None])
        lc[..., 2] += 0.0 * wa
        lc8 = np.clip(np.round(lc * 255), 0, 255).astype(np.uint8)
        srgb = (linear_to_srgb(rgb * 1.0) * 255 + 0.5).astype(np.uint8)
        if g != 's':
            open(os.path.join(OUT, f'h{g}.bin'), 'wb').write(pack_h(h))
            open(os.path.join(OUT, f'l{g}.bin'), 'wb').write(pack_planes(lc8))
        Image.fromarray(srgb).save(os.path.join(OUT, f'c{g}.webp'), quality=88, method=6)
        meta['grids'][g] = {'x0': x0, 'z0': z0, 'nx': nx, 'nz': nz, 'step': step}
        sz = {f: os.path.getsize(os.path.join(OUT, f)) // 1000 for f in os.listdir(OUT) if f[1:2] == '' or f[1:].startswith(g + '.') or f.startswith(('h' + g, 'l' + g, 'c' + g))}
        print(g, 'h range', float(h.min()), float(h.max()), 'sizes KB', sz, flush=True)
        np.save(os.path.join(CACHE, f'dbg_{g}_h.npy'), h.astype(np.float32))
    old = {}
    mp = os.path.join(OUT, 'meta.json')
    if os.path.exists(mp): old = json.load(open(mp))
    old.update({k: v for k, v in meta.items() if k != 'grids'})
    old.setdefault('grids', {}).update(meta['grids'])
    json.dump(old, open(mp, 'w'), indent=1)

main()
