"""Builds flight/src/assets/seoulData.ts — Seoul from OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0).

World projection is shared with build_korea.py (origin = main airport, metres, +X east, +Z south).

Outputs (zlib + base64):
  BLD    building footprints, struct-of-arrays, rings as zigzag varint deltas in 0.5 m units
  ROAD   road centre lines (width | 64 one-way | 128 bridge), varint deltas in 1 m units
  WATER  signed distance to OSM water areas (+ outside), 32 m nodes, int8 in 2 m units
  URBAN  urban fabric 0..1 (footprint cover, street density, urban land use; minus parks and forest), 64 m cells

usage: python3 extract_seoul.py <seoul.osm.pbf> <out.ts>
"""
import osmium, math, sys, zlib, base64, struct
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

LAT0, LON0, KZ = 37.5583, 126.7906, 110990.0
def kx(lat):
    r = math.radians(lat)
    return 111412.84 * math.cos(r) - 93.5 * math.cos(3 * r)
def proj(lon, lat): return ((lon - LON0) * kx(lat), -(lat - LAT0) * KZ)

# building area (lon/lat) and raster area (world metres)
B_LON0, B_LON1, B_LAT0, B_LAT1 = 126.835, 127.155, 37.455, 37.603
RX0, RX1, RZ0, RZ1 = -2304, 34816, -15616, 14080   # water / green rasters (inside the .pbf extent)

def dp(pts, eps):
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    st = [(0, len(pts) - 1)]
    while st:
        i0, i1 = st.pop()
        ax, az = pts[i0]; bx, bz = pts[i1]
        L = math.hypot(bx - ax, bz - az) or 1e-9
        dm, ix = 0, -1
        for i in range(i0 + 1, i1):
            px, pz = pts[i]
            d = abs((bx - ax) * (az - pz) - (ax - px) * (bz - az)) / L
            if d > dm: dm, ix = d, i
        if dm > eps and ix > 0:
            keep[ix] = True; st.append((i0, ix)); st.append((ix, i1))
    return [p for p, k in zip(pts, keep) if k]
def ring(nodes, eps):
    pts = [proj(n.lon, n.lat) for n in nodes]
    if len(pts) > 3 and pts[0] == pts[-1]: pts = pts[:-1]
    if len(pts) < 3: return None
    k = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    s = dp(pts[:k + 1], eps)[:-1] + dp(pts[k:] + [pts[0]], eps)[:-1]
    return s if len(s) >= 3 else None
def area(r):
    a = 0
    for i in range(len(r)):
        x0, z0 = r[i - 1]; x1, z1 = r[i]
        a += x0 * z1 - x1 * z0
    return a / 2
def num(v):
    try: return float(str(v).split(';')[0].replace('m', '').strip())
    except Exception: return None

KIND = {'apartments': 1, 'residential': 1, 'house': 2, 'detached': 2, 'commercial': 3, 'office': 3, 'retail': 3, 'hotel': 3,
        'industrial': 4, 'warehouse': 4, 'school': 5, 'university': 5, 'college': 5, 'church': 6, 'stadium': 7, 'yes': 0}
ROADW = {'motorway': 26, 'trunk': 24, 'primary': 20, 'secondary': 15, 'tertiary': 11, 'motorway_link': 9, 'trunk_link': 9,
         'primary_link': 8, 'secondary_link': 7, 'tertiary_link': 7}
GREEN_LEISURE = ('park', 'garden', 'golf_course', 'pitch', 'nature_reserve', 'recreation_ground')
GREEN_LANDUSE = ('grass', 'recreation_ground', 'forest', 'meadow', 'village_green', 'cemetery', 'farmland', 'orchard')
GREEN_NATURAL = ('wood', 'scrub', 'grassland', 'heath')
URBAN_LANDUSE = ('residential', 'commercial', 'industrial', 'retail', 'construction', 'railway', 'garages', 'education',
                 'institutional', 'religious', 'brownfield')
STREETS = ('residential', 'service', 'unclassified', 'living_street', 'pedestrian')   # local street density marks the urban fabric

B, WAT, GRN, LU, ST, RD = [], [], [], [], [], []
def inb(lon, lat): return B_LON0 <= lon <= B_LON1 and B_LAT0 <= lat <= B_LAT1

class H(osmium.SimpleHandler):
    def area(self, a):
        t = a.tags
        if 'building' in t or 'building:part' in t:
            for outer in a.outer_rings():
                o = list(outer)
                if len(o) < 4 or not inb(o[0].lon, o[0].lat): continue
                r = ring(o, 0.8)
                if not r: continue
                A = abs(area(r))
                if A < 60: continue
                h = num(t.get('height')); lv = num(t.get('building:levels'))
                mh = num(t.get('min_height')) or 0
                if mh == 0 and 'building:part' in t:
                    ml = num(t.get('building:min_level'))
                    if ml: mh = ml * 3.4
                if h is None and lv: h = lv * 3.4 + 1
                if h is not None and (h < 2 or h > 600): h = None
                B.append((r, h, mh, KIND.get(t.get('building', t.get('building:part', '')), 0), A))
            return
        water = t.get('natural') == 'water' or t.get('waterway') == 'riverbank' or 'water' in t
        green = t.get('leisure') in GREEN_LEISURE or t.get('landuse') in GREEN_LANDUSE or t.get('natural') in GREEN_NATURAL
        urban = t.get('landuse') in URBAN_LANDUSE or t.get('amenity') in ('school', 'university', 'college', 'hospital')
        if not (water or green or urban): return
        for outer in a.outer_rings():
            r = ring(list(outer), 3)
            if not r: continue
            holes = [h for h in (ring(list(inner), 3) for inner in a.inner_rings(outer)) if h]
            (WAT if water else GRN if green else LU).append((r, holes))
    def way(self, w):
        hw = w.tags.get('highway')
        if hw in STREETS:
            ST.append([proj(n.lon, n.lat) for n in w.nodes])
            return
        if hw not in ROADW: return
        nodes = list(w.nodes)
        if hw.startswith('motorway') or hw.startswith('trunk'): ok = True
        else: ok = any(B_LON0 - 0.01 <= n.lon <= B_LON1 + 0.01 and B_LAT0 - 0.01 <= n.lat <= B_LAT1 + 0.01 for n in nodes)
        if not ok or len(nodes) < 2: return
        br = (w.tags.get('bridge') not in (None, 'no')) and w.tags.get('tunnel') in (None, 'no')
        if w.tags.get('tunnel') not in (None, 'no'): return
        width = ROADW[hw]
        ow = w.tags.get('oneway') in ('yes', '1') or hw.endswith('link')
        if ow and not hw.endswith('link'): width = max(7, int(width * 0.6))
        RAW.append((width + (64 if ow else 0), br, [n.ref for n in nodes], [proj(n.lon, n.lat) for n in nodes]))

RAW = []
h = H()
for obj in osmium.FileProcessor(sys.argv[1]).with_locations().with_areas():
    try:
        if obj.is_area(): h.area(obj)
        elif obj.is_way(): h.way(obj)
    except Exception as e:
        pass
# chain ways of the same width/bridge class that share end nodes
from collections import defaultdict
ends = defaultdict(list)
for i, (wd, br, refs, pts) in enumerate(RAW):
    ends[(wd, br, refs[0])].append(i); ends[(wd, br, refs[-1])].append(i)
used = [False] * len(RAW)
def grow(chain_refs, chain_pts, wd, br):
    while True:
        tail = chain_refs[-1]
        nxt = [j for j in ends[(wd, br, tail)] if not used[j]]
        if not nxt: return
        j = nxt[0]; used[j] = True
        r, p = RAW[j][2], RAW[j][3]
        if r[0] != tail: r, p = r[::-1], p[::-1]
        chain_refs += r[1:]; chain_pts += p[1:]
for i, (wd, br, refs, pts) in enumerate(RAW):
    if used[i]: continue
    used[i] = True
    cr, cp = list(refs), list(pts)
    grow(cr, cp, wd, br)
    cr.reverse(); cp.reverse()
    grow(cr, cp, wd, br)
    # keep the parts inside the raster area (the .pbf carries complete ways far beyond Seoul)
    runs, cur = [], []
    for p in cp:
        if RX0 + 200 <= p[0] <= RX1 - 200 and RZ0 + 200 <= p[1] <= RZ1 - 200: cur.append(p)
        else:
            if len(cur) >= 2: runs.append(cur)
            cur = []
    if len(cur) >= 2: runs.append(cur)
    for run in runs:
        sp = dp(run, 2.0 if (wd & 63) >= 15 else 3.5)
        if len(sp) >= 2: RD.append((wd, sp, br))
print('buildings', len(B), 'water', len(WAT), 'green', len(GRN), 'urban landuse', len(LU), 'streets', len(ST), 'roads', len(RD), 'raw ways', len(RAW), file=sys.stderr)

# ---------------------------------------------------------------- varint helpers
def zz(v): return (v << 1) ^ (v >> 63)
def varint(out, v):
    v = zz(v)
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80); v >>= 7
    out.append(v)
def uvarint(out, v):
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80); v >>= 7
    out.append(v)
def blob(parts):
    head = struct.pack('<' + 'I' * len(parts), *[len(p) for p in parts])
    return base64.b64encode(zlib.compress(head + b''.join(bytes(p) for p in parts), 9)).decode()

# ---------------------------------------------------------------- buildings (sorted by 512 m tile, then x)
def morton(i, j):
    k = 0
    for b in range(16): k |= ((i >> b) & 1) << (2 * b) | ((j >> b) & 1) << (2 * b + 1)
    return k
def key(b):
    x, z = b[0][0]
    return morton(int((x + 40000) // 64), int((z + 40000) // 64))
# urban cover raster from every footprint, then keep only the buildings that read from the air
ALLB = [b[0] for b in B]
B = [b for b in B if b[4] >= 200 or (b[1] or 0) >= 15 or b[3] == 7]
B.sort(key=key)
kinds, hts, mins, cnts, crd = bytearray(), bytearray(), bytearray(), bytearray(), bytearray()
px = pz = 0
nmin = 0
for r, hgt, mh, kind, A in B:
    if area(r) < 0: r = r[::-1]
    tagged = hgt is not None
    hasmin = mh > 0.5
    kinds.append(kind | (16 if tagged else 0) | (32 if hasmin else 0))
    hq = int(round((hgt or 0) * 4))
    hts += struct.pack('<H', min(65535, hq))
    if hasmin:
        mins += struct.pack('<H', min(65535, int(round(mh * 4)))); nmin += 1
    uvarint(cnts, len(r))
    for x, z in r:
        qx, qz = int(round(x)), int(round(z))
        varint(crd, qx - px); varint(crd, qz - pz)
        px, pz = qx, qz
BLD = blob([kinds, hts, mins, cnts, crd])
print('bld b64', len(BLD), 'coord bytes', len(crd), 'minH', nmin, file=sys.stderr)

# ---------------------------------------------------------------- roads
cls, rc, rcrd = bytearray(), bytearray(), bytearray()
px = pz = 0
for w, pts, br in RD:
    cls.append(w | (128 if br else 0))
    uvarint(rc, len(pts))
    for x, z in pts:
        qx, qz = int(round(x)), int(round(z))
        varint(rcrd, qx - px); varint(rcrd, qz - pz)
        px, pz = qx, qz
ROAD = blob([cls, rc, rcrd])
print('road b64', len(ROAD), 'bridges', sum(1 for r in RD if r[2]), file=sys.stderr)

# ---------------------------------------------------------------- rasters
def pack(arr):
    a = arr.astype(np.int32) & 0xFF
    p = np.zeros_like(a)
    p[1:, 1:] = a[1:, :-1] + a[:-1, 1:] - a[:-1, :-1]
    p[0, 1:] = a[0, :-1]
    p[1:, 0] = a[:-1, 0]
    return base64.b64encode(zlib.compress(((a - p) & 0xFF).astype(np.uint8).tobytes(), 9)).decode()
def raster(polys, res, lines=()):
    W, Hh = (RX1 - RX0) // res, (RZ1 - RZ0) // res
    img = Image.new('L', (W, Hh), 0)
    d = ImageDraw.Draw(img)
    tr = lambda r: [((x - RX0) / res, (z - RZ0) / res) for x, z in r]
    for r, holes in polys:
        if len(r) >= 3: d.polygon(tr(r), fill=255)
    for r, holes in polys:
        for hh in holes:
            if len(hh) >= 3: d.polygon(tr(hh), fill=0)
    for ln in lines:
        if len(ln) >= 2: d.line(tr(ln), fill=255, width=1)
    return np.asarray(img) > 127
# water: tiny ponds and fountains are dropped
WAT = [w for w in WAT if abs(area(w[0])) > 6000]
m = raster(WAT, 8)
din = ndimage.distance_transform_edt(m); dout = ndimage.distance_transform_edt(~m)
sdf = np.where(m, -(din - 0.5), dout - 0.5) * 8.0    # + outside water
nx, nz = (RX1 - RX0) // 32 + 1, (RZ1 - RZ0) // 32 + 1
ii = np.arange(nx) * 4.0 - 0.5; jj = np.arange(nz) * 4.0 - 0.5
gz, gx = np.meshgrid(jj, ii, indexing='ij')
s = ndimage.map_coordinates(sdf, [gz, gx], order=1, mode='nearest')
wq = np.clip(np.round(s / 2), -80, 80).astype(np.int16)
WATER = pack(wq)
print('water b64', len(WATER), 'grid', wq.shape, 'water frac', round(m.mean(), 3), file=sys.stderr)
# urban fabric: OSM footprints are incomplete in the low-rise districts, the street grid and land use are not
cn = (RX1 - RX0) // 64, (RZ1 - RZ0) // 64
cells = lambda a: a.astype(np.float32).reshape(cn[1], 8, cn[0], 8).mean(axis=(1, 3))
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
bc = cells(raster([(r, []) for r in ALLB], 8))
st = ndimage.gaussian_filter(cells(raster([], 8, ST)), 1.0)
lu = cells(raster(LU, 8))
gr = cells(raster(GRN, 8))
cf = np.maximum.reduce([np.clip(bc / 0.3, 0, 1), sstep(0.03, 0.1, st) * 0.9, lu * 0.75]) * (1 - 0.92 * gr)
cf = ndimage.gaussian_filter(cf, 0.7)
cq = np.round(np.clip(cf, 0, 1) * 15) * 17
URBAN = pack(cq)
print('urban b64', len(URBAN), 'grid', cf.shape, 'mean', round(float(cf.mean()), 3), file=sys.stderr)

with open(sys.argv[2], 'w') as f:
    f.write('// Seoul from OpenStreetMap — © OpenStreetMap contributors, ODbL 1.0 (openstreetmap.org/copyright).\n')
    f.write('// Generated by flight/scripts/extract_seoul.py — do not edit.\n')
    f.write(f'export const SEOUL_META = {{ buildings: {len(B)}, roads: {len(RD)}, raster: {{ x0: {RX0}, z0: {RZ0}, x1: {RX1}, z1: {RZ1} }}, water: {{ nx: {nx}, nz: {nz}, step: 32, unit: 2 }}, urban: {{ nx: {cn[0]}, nz: {cn[1]}, step: 64 }} }};\n')
    f.write(f'export const BLD_B64 = "{BLD}";\n')
    f.write(f'export const ROAD_B64 = "{ROAD}";\n')
    f.write(f'export const WATER_B64 = "{WATER}";\n')
    f.write(f'export const URBAN_B64 = "{URBAN}";\n')
