"""Builds flight/src/assets/koreaData.ts — the Korean peninsula world.

Inputs (downloaded once, not committed):
  ne_10m_land.geojson   Natural Earth 10m land polygons (public domain, naturalearthdata.com)
  tiles/<z>_<x>_<y>.png Terrarium elevation tiles (Mapzen / AWS open terrain, SRTM/GMTED/ETOPO1 derived)

Outputs, all zlib-compressed and base64 encoded:
  SDF   signed distance to the coastline (+ land), 2049² nodes at 512 m, int8 in 16 m units (±2 km)
  DEM   land elevation, 513² nodes at 2048 m, uint8 sqrt-encoded 0..2900 m
  SEOUL high-res elevation patch around Seoul, 128 m nodes, uint8 sqrt-encoded 0..900 m
Values pass through a gradient predictor (left + up - upleft, mod 256) before compression.

usage: python3 build_korea.py <ne_10m_land.geojson> <tiles dir> <out.ts>
"""
import json, math, sys, zlib, base64, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

LAT0, LON0 = 37.5583, 126.7906   # world origin: the main airport (Gimpo, Seoul)
HALF = 524288                    # world half-size in metres
KZ = 110990.0
def kx(lat):
    r = math.radians(lat)
    return 111412.84 * math.cos(r) - 93.5 * math.cos(3 * r)
def proj(lon, lat): return ((lon - LON0) * kx(lat), -(lat - LAT0) * KZ)
def unproj(x, z):
    lat = LAT0 - z / KZ
    return LON0 + x / kx(lat), lat

# ---------------------------------------------------------------- coastline
def clip(poly, lo, hi):
    """Sutherland–Hodgman against an axis-aligned square."""
    def edge(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            ia, ib = inside(a), inside(b)
            if ib:
                if not ia: out.append(inter(a, b))
                out.append(b)
            elif ia: out.append(inter(a, b))
        return out
    def ix(c):
        return lambda a, b: (c, a[1] + (b[1] - a[1]) * (c - a[0]) / (b[0] - a[0]))
    def iz(c):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (c - a[1]) / (b[1] - a[1]), c)
    p = poly
    for ins, inter in ((lambda q: q[0] >= lo, ix(lo)), (lambda q: q[0] <= hi, ix(hi)), (lambda q: q[1] >= lo, iz(lo)), (lambda q: q[1] <= hi, iz(hi))):
        if not p: break
        p = edge(p, ins, inter)
    return p

def dp(pts, eps):
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i0, i1 = stack.pop()
        ax, az = pts[i0]; bx, bz = pts[i1]
        L = math.hypot(bx - ax, bz - az) or 1e-9
        dmax, idx = 0, -1
        for i in range(i0 + 1, i1):
            px, pz = pts[i]
            d = abs((bx - ax) * (az - pz) - (ax - px) * (bz - az)) / L
            if d > dmax: dmax, idx = d, i
        if dmax > eps and idx > 0:
            keep[idx] = True; stack.append((i0, idx)); stack.append((idx, i1))
    return [p for p, k in zip(pts, keep) if k]

def rings_from(path):
    g = json.load(open(path))
    out = []
    for f in g['features']:
        geo = f['geometry']
        polys = geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]
        for poly in polys:
            for k, ring in enumerate(poly):
                lons = [p[0] for p in ring]; lats = [p[1] for p in ring]
                if max(lons) < 119 or min(lons) > 135 or max(lats) < 31 or min(lats) > 44: continue
                out.append((k > 0, ring))
    return out

def area(r):
    a = 0
    for i in range(len(r)):
        x0, z0 = r[i - 1]; x1, z1 = r[i]
        a += x0 * z1 - x1 * z0
    return a / 2

# ---------------------------------------------------------------- terrarium
class Mosaic:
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
            hh = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
            oy, ox = (int(ty) - self.y0) * 256, (int(tx) - self.x0) * 256
            self.h[oy:oy + 256, ox:ox + 256] = hh
    def sample(self, lon, lat):
        n = 2 ** self.z
        px = (lon + 180) / 360 * n * 256 - self.x0 * 256 - 0.5
        la = np.radians(lat)
        py = (1 - np.log(np.tan(la) + 1 / np.cos(la)) / math.pi) / 2 * n * 256 - self.y0 * 256 - 0.5
        return ndimage.map_coordinates(self.h, [py, px], order=1, mode='nearest')

def pack(arr):
    # gradient predictor (left + up - upleft, modulo 256) → zlib
    a = arr.astype(np.int32) & 0xFF
    p = np.zeros_like(a)
    p[1:, 1:] = a[1:, :-1] + a[:-1, 1:] - a[:-1, :-1]
    p[0, 1:] = a[0, :-1]
    p[1:, 0] = a[:-1, 0]
    d = ((a - p) & 0xFF).astype(np.uint8)
    return base64.b64encode(zlib.compress(d.tobytes(), 9)).decode()

def main():
    ne, tdir, out = sys.argv[1:4]
    # --- land polygons → 256 m mask
    RES = 256; N = 2 * HALF // RES
    img = Image.new('L', (N, N), 0)
    dr = ImageDraw.Draw(img)
    rings = rings_from(ne)
    lo, hi = -HALF - 6000, HALF + 6000
    kept = 0
    for hole, ring in rings:
        pts = [proj(lon, lat) for lon, lat in ring]
        pts = clip(pts, lo, hi)
        if len(pts) < 3: continue
        k = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
        pts = dp(pts[:k + 1], 40)[:-1] + dp(pts[k:] + [pts[0]], 40)[:-1]
        if len(pts) < 3 or abs(area(pts)) < 120 * 120: continue
        dr.polygon([((x + HALF) / RES, (z + HALF) / RES) for x, z in pts], fill=0 if hole else 255)
        kept += 1
    mask = np.asarray(img) > 127
    print('rings', kept, 'land fraction', round(mask.mean(), 3), file=sys.stderr)
    d_in = ndimage.distance_transform_edt(mask)
    d_out = ndimage.distance_transform_edt(~mask)
    sdf = np.where(mask, d_in - 0.5, -(d_out - 0.5)) * RES
    # nodes at 512 m: node i at x = -HALF + i*512  → pixel coordinate (x + HALF)/256 - 0.5
    NS = 2 * HALF // 512 + 1
    ii = np.arange(NS) * 2.0 - 0.5
    gz, gx = np.meshgrid(ii, ii, indexing='ij')
    s = ndimage.map_coordinates(sdf, [gz, gx], order=1, mode='nearest')
    sq = np.clip(np.round(s / 16), -127, 127).astype(np.int16) & 0xFF
    SDF = pack(sq)
    # --- DEM at 1024 m nodes
    m8 = Mosaic(tdir, 8)
    DSTEP = 2048
    ND = 2 * HALF // DSTEP + 1
    xs = -HALF + np.arange(ND) * float(DSTEP)
    Z, X = np.meshgrid(xs, xs, indexing='ij')
    LAT = LAT0 - Z / KZ
    KXv = 111412.84 * np.cos(np.radians(LAT)) - 93.5 * np.cos(3 * np.radians(LAT))
    LON = LON0 + X / KXv
    h = m8.sample(LON, LAT)
    dq = np.round(255 * np.sqrt(np.clip(h, 0, 2900) / 2900))
    DEM = pack(dq)
    # --- Seoul patch at 128 m nodes
    m11 = Mosaic(tdir, 11)
    PX0, PX1, PZ0, PZ1 = -12288, 45056, -22528, 16384
    xs = np.arange(PX0, PX1 + 1, 128.0); zs = np.arange(PZ0, PZ1 + 1, 128.0)
    Z, X = np.meshgrid(zs, xs, indexing='ij')
    LAT = LAT0 - Z / KZ
    KXv = 111412.84 * np.cos(np.radians(LAT)) - 93.5 * np.cos(3 * np.radians(LAT))
    LON = LON0 + X / KXv
    hp = m11.sample(LON, LAT)
    pq = np.round(255 * np.sqrt(np.clip(hp, 0, 900) / 900))
    SEOUL = pack(pq)
    print('sizes b64: sdf', len(SDF), 'dem', len(DEM), 'seoul', len(SEOUL), 'patch', pq.shape, file=sys.stderr)
    with open(out, 'w') as f:
        f.write('// Korean peninsula world data, generated by flight/scripts/build_korea.py — do not edit.\n')
        f.write('// Coastline: Natural Earth 10m land (public domain). Elevation: Terrarium tiles (Mapzen/AWS Terrain Tiles; SRTM, GMTED2010, ETOPO1).\n')
        f.write(f'export const KOREA = {{ lat0: {LAT0}, lon0: {LON0}, half: {HALF}, kz: {KZ},\n')
        f.write(f'  sdf: {{ n: {NS}, step: 512, unit: 16 }}, dem: {{ n: {ND}, step: {DSTEP}, max: 2900 }},\n')
        f.write(f'  seoul: {{ x0: {PX0}, z0: {PZ0}, nx: {pq.shape[1]}, nz: {pq.shape[0]}, step: 128, max: 900 }} }};\n')
        f.write(f'export const SDF_B64 = "{SDF}";\n')
        f.write(f'export const DEM_B64 = "{DEM}";\n')
        f.write(f'export const SEOUL_B64 = "{SEOUL}";\n')

main()
