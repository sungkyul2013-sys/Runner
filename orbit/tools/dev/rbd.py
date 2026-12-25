import sys; sys.path.insert(0,'/home/user/Runner/orbit/tools')
"""Joins the road extracts of all pieces into one network: seams, bay bridge, heights, cell bundles and the global graph.
usage: roads_build.py OUT"""
import sys, json, time, struct, zlib, base64, numpy as np, numba as nb, shapely, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree; from scipy.sparse.csgraph import connected_components
from world import SRC, BAY, FUJI, SEOUL
from roads import SPEC, dom_at
import hgrid as HG
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.0f}s', *a, flush=True)
g = np.load(f'{SRC}/hgrid.npz'); H, W = g['H'], g['W']
def ground(x, z):
    u = (x-HG.X0)/32; v = (z-HG.Z0)/32; i = np.clip(np.floor(u).astype(int), 0, HG.NX-2); j = np.clip(np.floor(v).astype(int), 0, HG.NZ-2); f = np.clip(u-i, 0, 1); t = np.clip(v-j, 0, 1)
    return (H[j, i]*(1-f)+H[j, i+1]*f)*(1-t)+(H[j+1, i]*(1-f)+H[j+1, i+1]*f)*t
def water(x, z):
    i = np.clip(((x-HG.X0)/16-.5).round().astype(int), 0, HG.NX*2-1); j = np.clip(((z-HG.Z0)/16-.5).round().astype(int), 0, HG.NZ*2-1); return W[j, i]
class Net: pass
def key(p): return (round(p[0]*20), round(p[1]*20))
# ---------------------------------------------------------------- load + split at bridge / tunnel changes
EDG = []   # [cls, link, oneway, flag, lev, piece, pts]
for pi, p in enumerate((BAY, FUJI, SEOUL)):
    d = np.load(f'{SRC}/road_{p.name}.npz'); E, V = d['E'], d['V']
    for c, li, on, s, n in E.tolist():
        q = V[s:s+n]; fl = q[:, 3].astype(int); lv = np.where(fl > 0, q[:, 2].astype(int), 0)
        if n < 2: continue
        k = np.nonzero((fl[1:] != fl[:-1]) | (lv[1:] != lv[:-1]))[0]+1
        if not len(k): EDG.append([c, li, on, int(fl[0]), int(lv[0]), pi, q[:, :2]]); continue
        k = [0, *k.tolist(), n]
        for a, b in zip(k[:-1], k[1:]):                       # the joint vertex belongs to the flagged run
            i0 = a if a == 0 or fl[a] else a-1; i1 = n-1 if b == n else (b if fl[b] else b-1)
            if i1 > i0: EDG.append([c, li, on, int(fl[a]), int(lv[a]), pi, q[i0:i1+1, :2]])
EDG = [e for e in EDG if len(e[6]) > 2 or np.hypot(*(e[6][-1]-e[6][0])) > .3]
log('edges', len(EDG))
def snap(R=.36):
    """ends that lie within a hand's breadth of each other are one and the same crossing. Rounding alone tore every hundredth of them apart, and each half then got a height of its own"""
    P = np.array([q for e in EDG for q in (e[6][0], e[6][-1])]); u, inv = np.unique(P, axis=0, return_inverse=True); inv = inv.ravel(); pr = cKDTree(u).query_pairs(R, output_type='ndarray')
    _, lab = connected_components(sp.coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(u),)*2), directed=False); n = np.bincount(lab); c = np.stack([np.bincount(lab, u[:, k])/n for k in (0, 1)], 1); c = np.round(c*20)/20; T = c[lab[inv]]; mv = 0
    for i, e in enumerate(EDG):
        a, b = T[2*i], T[2*i+1]
        if (e[6][0] != a).any() or (e[6][-1] != b).any(): e[6] = e[6].copy(); e[6][0] = a; e[6][-1] = b; mv += 1
    EDG[:] = [e for e in EDG if len(e[6]) > 2 or (e[6][0] != e[6][-1]).any()]; log('snapped', len(u), 'ends to', len(c), 'crossings; edges touched', mv)
snap()
# ---------------------------------------------------------------- bay bridge: the bay tunnel becomes a bridge and carries on to the other city
br = [e for e in EDG if e[0] == 0 and e[5] == 0 and e[6][:, 0].mean() > 900 and e[6][:, 1].mean() > 3300]
for e in br:
    if e[3] == 2: e[3], e[4] = 1, 1
def ends(sel):
    deg = {}
    for e in EDG:
        for q in (e[6][0], e[6][-1]): deg[key(q)] = deg.get(key(q), 0)+1
    r = []
    for i in sel:
        e = EDG[i]
        for w in (0, 1):
            q = e[6][-1 if w else 0]
            if deg[key(q)] == 1: b = e[6][-2 if w else 1]; t = q-b; r.append((i, w, q, t/np.hypot(*t)))
    return r
def bez(p0, t0, p1, t1, k=.36, step=22.):
    D = np.hypot(*(p1-p0)); a = p0+t0*D*k; b = p1+t1*D*k; n = max(3, int(D/step)); s = np.linspace(0, 1, n+1)[:, None]
    return (1-s)**3*p0+3*(1-s)**2*s*a+3*(1-s)*s*s*b+s**3*p1
A = [q for q in ends([i for i, e in enumerate(EDG) if e[0] == 0 and e[5] == 0]) if q[2][0] > 6500 and q[2][1] > 8000]; B = [q for q in ends([i for i, e in enumerate(EDG) if e[0] <= 1 and e[5] == 2]) if q[2][0] < 18600 and 5000 < q[2][1] < 7500]
log('bay ends', [(np.round(q[2]).tolist(), 'out' if q[1] else 'in', EDG[q[0]][2]) for q in A], 'seoul ends', [(np.round(q[2]).tolist(), 'out' if q[1] else 'in', EDG[q[0]][:3]) for q in B])
used = set(); lev = 1
for a in A:
    c = [b for b in B if b[0] not in used and (a[1] != b[1] or not EDG[b[0]][2])]
    if not c: continue
    b = min(c, key=lambda b: np.hypot(*(b[2]-a[2]))); used.add(b[0]); P = bez(a[2], a[3], b[2], b[3], .34, 30)
    if not a[1]: P = P[::-1]
    EDG.append([0, 0, 1, 1, lev, 0, P]); lev += 1; log('bay link', len(P), np.round(P[0]), np.round(P[-1]))
# ---------------------------------------------------------------- other seams
S = []
for pi, p in enumerate((BAY, FUJI, SEOUL)):
    r = ends([i for i, e in enumerate(EDG) if e[0] <= 3 and not e[1] and e[5] == pi]); X = np.array([q[2] for q in r]); d, u = dom_at(p, X[:, 0], X[:, 1])
    S += [(pi,)+q for q, dd, uu in zip(r, d, u) if dd < 4500 and uu > 250]
C = []; XS = np.array([q[3] for q in S]); TS = np.array([q[4] for q in S]); PS = np.array([q[0] for q in S]); CS = np.array([EDG[q[1]][0] for q in S]); OS = np.array([EDG[q[1]][2] for q in S]); WS = np.array([q[2] for q in S])
for i in range(len(S)):
    v = XS-XS[i]; D = np.hypot(*v.T)+1e-9; al = (v@TS[i])/D; be = -(v*TS).sum(1)/D; dc = np.abs(CS-CS[i]); mc = np.minimum(CS, CS[i])
    ok = (PS > PS[i]) & (D < 6500) & (al > -.35) & (be > -.35) & (dc <= 2) & (mc <= 2) & ~((OS > 0) & (OS[i] > 0) & (WS == WS[i]))
    for j in np.nonzero(ok)[0]: C.append((D[j]*(1+.35*dc[j]+.5*(OS[i] != OS[j]))*(3-al[j]-be[j])/(1+.45*(3-mc[j])), i, int(j)))
C.sort(); us = {}; n = 0; L = []; log('candidates', len(C), 'ends per piece', [int((PS == k).sum()) for k in range(3)])
for c, i, j in C:
    ci, cj = (1 if OS[i] else 2), (1 if OS[j] else 2); one = OS[i] or OS[j]; use = 1 if one else 2
    if us.get(i, 0)+use > ci+(0 if OS[i] else 0) or us.get(j, 0)+use > cj or c > 9000: continue
    P = bez(XS[i], TS[i], XS[j], TS[j]); ls = shapely.LineString(P); cr = sum(ls.crosses(q) for q in L)
    if cr > 3: continue
    us[i] = us.get(i, 0)+use; us[j] = us.get(j, 0)+use; L.append(ls); e = EDG[S[i][1]]; f = EDG[S[j][1]]
    if (OS[i] and not WS[i]) or (not OS[i] and OS[j] and WS[j]): P = P[::-1]
    EDG.append([int(max(e[0], f[0])), 0, int(one), 1 if cr else 0, cr, 0 if PS[j] == 1 else int(PS[j]), P]); n += 1
log('seam connectors', n, 'of', len(S), 'ends'); snap()
# ---------------------------------------------------------------- no roads where the detailed land ends, none that run out into the sea
def trim():
    near = {tuple(c) for c in json.load(open(f'{sys.argv[1]}/near.idx'))}; ln = np.array([len(e[6]) for e in EDG]); P = np.concatenate([e[6] for e in EDG]); ei = np.repeat(np.arange(len(EDG)), ln); C = np.floor((P+131072)/8192).astype(int); N = np.zeros((40, 40), bool)
    for c in near: N[c[1], c[0]] = True
    M = 60; ok = np.ones(len(P), bool)
    for dx in (-M, M):
        for dz in (-M, M): c = np.floor((P+[dx, dz]+131072)/8192).astype(int); ok &= N[np.clip(c[:, 1], 0, 39), np.clip(c[:, 0], 0, 39)]
    out = np.zeros(len(EDG), bool); out[ei[~ok]] = True; out &= ~np.array([e[0] == 0 and e[3] == 1 and 6900 < e[6][:, 0].mean() < 19500 and 2900 < e[6][:, 1].mean() < 12500 for e in EDG]);   # the bridges between the cities cross open sea
    n0 = len(EDG); EDG[:] = [e for e, o in zip(EDG, out) if not o]; log('beyond the detailed land', int(out.sum()), 'of', n0)
    deg = {}
    for e in EDG:
        for q in (e[6][0], e[6][-1]): k = key(q); deg[k] = deg.get(k, 0)+1
    inc_ = {}
    for i, e in enumerate(EDG):
        for q in (0, 1): inc_.setdefault(key(e[6][-q]), []).append(i)
    stub = set()                                                   # a scrap of road between the edge of the map and a tunnel would hold the tunnel up in the air
    for i, e in enumerate(EDG):
        if e[3] != 0 or e[0] > 4: continue
        for q in (0, 1):
            if deg[key(e[6][-q])] == 1 and deg[key(e[6][q-1])] == 2 and all(EDG[j][3] == 2 for j in inc_[key(e[6][q-1])] if j != i): stub.add(i)
    for i in stub:
        for q in (0, 1): deg[key(EDG[i][6][-q])] -= 1
    EDG[:] = [e for i, e in enumerate(EDG) if i not in stub]; log('scraps in front of tunnels', len(stub))
    ends_ = np.array([q for e in EDG for q in (e[6][0], e[6][-1])]); w = water(ends_[:, 0], ends_[:, 1]).reshape(-1, 2); at = {}; work = []
    for i, e in enumerate(EDG):
        for q in (0, 1):
            if w[i, q] < 0:
                k = key(e[6][-q]); at.setdefault(k, []).append((i, q))
                if deg[k] == 1: work.append((i, q))
    dead = set(); km = 0.; cutn = 0
    while work:
        i, q = work.pop()
        if i in dead: continue
        e = EDG[i]; p = e[6] if q == 0 else e[6][::-1]; k0 = key(p[0])
        if deg.get(k0, 0) != 1: continue
        s_ = np.append(0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))); L = s_[-1]; t = np.linspace(0, L, max(3, int(L/4)+1)); x = np.interp(t, s_, p[:, 0]); z = np.interp(t, s_, p[:, 1]); dry = np.nonzero(water(x, z) >= 5)[0]
        if len(dry) and e[3] == 0 and L-t[dry[0]] > 14:            # back to the shore
            c = t[dry[0]]; km += c; cutn += 1; n = np.vstack([[np.interp(c, s_, p[:, 0]), np.interp(c, s_, p[:, 1])], p[s_ > c+.5]]); n[0] = np.round(n[0]*20)/20; deg[k0] = 0; k = key(n[0]); deg[k] = deg.get(k, 0)+1; e[6] = n if q == 0 else n[::-1]; continue
        if len(dry) and e[3] != 0 and L > 1500: continue           # the bridges between the cities
        dead.add(i); km += L; k1 = key(p[-1]); deg[k0] = 0; deg[k1] -= 1
        if deg[k1] == 1:
            for j, r_ in at.get(k1, []):
                if j != i and j not in dead: work.append((j, r_))
    EDG[:] = [e for i, e in enumerate(EDG) if i not in dead]; log('running out into the water: dropped', len(dead), 'cut back', cutn, 'km', round(km/1000, 1))

def show(tag):
    for x, z in ((17091, 6344), (17368, 6407), (16280, 6280), (17800, 6100)):
        for i, e in enumerate(EDG):
            P = e[6]
            if min(np.hypot(P[0, 0]-x, P[0, 1]-z), np.hypot(P[-1, 0]-x, P[-1, 1]-z)) < 320 and e[0] <= 1: print(tag, (x, z), e[:6], np.round(P[0], 1).tolist(), np.round(P[-1], 1).tolist(), len(P), 'water', np.round(water(P[[0, -1], 0], P[[0, -1], 1])).tolist(), flush=True)
show('before')
trim()
show('after')
sys.exit()
