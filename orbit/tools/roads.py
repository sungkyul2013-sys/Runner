"""Road network: Overture segments of all pieces -> one world graph with heights.
Output SRC/roads.npz : nodes, edges (class, width, lanes, oneway, flags), vertices x,z,y,level."""
import sys, os, json, time, numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc, shapely, numba as nb, cv2
from world import PIECES, SRC, warp, poly_sdf, UNION, BAY, FUJI, SEOUL, OSHIMA
OV = os.path.join(os.path.dirname(SRC), 'ov')
CLS = {'motorway': 0, 'trunk': 1, 'primary': 2, 'secondary': 3, 'tertiary': 4, 'unclassified': 5, 'residential': 6, 'living_street': 6}
# total lanes when two-way, lanes when one-way, lane width, shoulder (each side)
SPEC = {0: (4, 2, 3.5, 1.6), 1: (4, 2, 3.4, .9), 2: (4, 2, 3.3, .7), 3: (2, 2, 3.25, .6), 4: (2, 1, 3.1, .5), 5: (2, 1, 2.7, .3), 6: (1, 1, 4.4, .3)}
LIM = (-73000, -34000, 73500, 64000)
def dom_at(p, x, z):
    X, Z = x[None], z[None]; n = 200000; d = np.empty(len(x), np.float32); u = np.empty(len(x), np.float32)
    for a in range(0, len(x), n):
        sx, sz = x[a:a+n], z[a:a+n]
        if p is OSHIMA: d[a:a+n] = 1e4; u[a:a+n] = 1e4; continue
        # remap needs 2-D float32 inputs
        m = len(sx); w = 1000; h = -(-m//w); px = np.resize(sx, h*w).reshape(h, w); pz = np.resize(sz, h*w).reshape(h, w)
        wx, wz = warp(px, pz, 8); d[a:a+n] = poly_sdf(p.poly, wx, wz).reshape(-1)[:m]; u[a:a+n] = poly_sdf(UNION, wx, wz).reshape(-1)[:m]
    return d, u
def load(p, fn):
    t0 = time.time(); t = pq.read_table(f'{OV}/{fn}', columns=['geometry', 'bbox', 'subtype', 'class', 'subclass', 'road_flags', 'level_rules', 'connectors', 'access_restrictions'])
    t = t.filter(pc.and_(pc.equal(t['subtype'], 'road'), pc.is_in(t['class'], value_set=pa.array(list(CLS)))))
    bb = t['bbox'].combine_chunks(); cx = (bb.field('xmin').to_numpy()+bb.field('xmax').to_numpy())/2; cy = (bb.field('ymin').to_numpy()+bb.field('ymax').to_numpy())/2
    x, z = p.xz(cx, cy); d, u = dom_at(p, x, z)
    others = [dom_at(q, x, z)[0] for q in (BAY, FUJI, SEOUL) if q is not p] if p is not OSHIMA else []
    keep = (d > -150) & (u > 20) & (x > LIM[0]) & (x < LIM[2]) & (z > LIM[1]) & (z < LIM[3])
    for o in others: keep &= (d >= o-60)
    t = t.filter(pa.array(keep)); g = shapely.from_wkb(t['geometry'].to_pylist())
    co, idx = shapely.get_coordinates(g, return_index=True); xz = np.stack(p.xz(co[:, 0], co[:, 1]), 1)
    print(p.name, t.num_rows, 'segments', len(xz), 'verts', f'{time.time()-t0:.0f}s', flush=True)
    cl = np.array([CLS[c] for c in t['class'].to_pylist()], np.int8); link = np.array([s == 'link' for s in t['subclass'].to_pylist()])
    return t, xz, np.append(np.searchsorted(idx, np.arange(t.num_rows)), len(idx)), cl, link
def pw(rules, key):
    """[(a,b,value)] piecewise rules"""
    return [((r['between'] or [0, 1])[0], (r['between'] or [0, 1])[1], r[key]) for r in rules] if rules else []
def edges_of(p, fn, base):
    t, xz, off, cl, link = load(p, fn); con = t['connectors'].to_pylist(); fl = t['road_flags'].to_pylist(); lv = t['level_rules'].to_pylist(); ac = t['access_restrictions'].to_pylist()
    use = {}
    for c in con:
        for k in c: use[k['connector_id']] = use.get(k['connector_id'], 0)+1
    E = []; V = []
    for i in range(len(con)):
        pts = xz[off[i]:off[i+1]]; seg = np.hypot(*np.diff(pts, axis=0).T); L = np.concatenate([[0], np.cumsum(seg)]); T = L[-1]
        if T < 1: continue
        ats = sorted({0., 1.} | {k['at'] for k in con[i] if use[k['connector_id']] > 1})
        one = any(a['access_type'] == 'denied' and a['when'] and a['when'].get('heading') == 'backward' and not a['when'].get('mode') and not a['when'].get('vehicle') and not a['when'].get('during') for a in (ac[i] or []))
        F = pw(fl[i], 'values'); LV = pw(lv[i], 'value')
        # cut positions where flags change, resample long pieces
        for a, b in zip(ats[:-1], ats[1:]):
            if (b-a)*T < .5: continue
            s = [a*T]+[q for q in L if a*T+.4 < q < b*T-.4]+[q*T for r in (F+LV) for q in r[:2] if a*T+1 < q*T < b*T-1]+[b*T]
            s = np.unique(np.round(s, 2)); P = np.stack([np.interp(s, L, pts[:, 0]), np.interp(s, L, pts[:, 1])], 1)
            mid = (s/T)
            lev = np.zeros(len(s), np.int8); br = np.zeros(len(s), np.int8)
            for x0, x1, v in LV: lev[(mid >= x0-1e-6) & (mid <= x1+1e-6)] = v
            for x0, x1, v in F:
                m = (mid >= x0-1e-6) & (mid <= x1+1e-6)
                if 'is_bridge' in v: br[m] = 1; lev[m & (lev == 0)] = 1
                if 'is_tunnel' in v: br[m] = 2; lev[m & (lev == 0)] = -1
            E.append((int(cl[i]), bool(link[i]), one, len(V), len(P))); V.extend(zip(P[:, 0], P[:, 1], lev, br))
    print(p.name, len(E), 'edges', len(V), 'verts', flush=True)
    return E, np.array(V, np.float64)
if __name__ == '__main__':
    p = {q.name: q for q in PIECES}[sys.argv[1]]; E, V = edges_of(p, sys.argv[2], 0)
    np.savez(f'{SRC}/road_{p.name}.npz', E=np.array(E, np.int32), V=V.astype(np.float64)); print('saved', flush=True)
