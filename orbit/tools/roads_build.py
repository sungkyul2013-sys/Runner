"""Joins the road extracts of all pieces into one network: seams, bay bridge, heights, cell bundles and the global graph.
usage: roads_build.py OUT"""
import os, sys, json, time, struct, zlib, base64, numpy as np, numba as nb, shapely, scipy.sparse as sp, scipy.sparse.linalg as spl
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
# the lower deck at Banpo is missing from the source: it runs just above the river between the pillars of the upper bridge
JAMSU = np.array([(38548., 12068.), (38576., 12074.), (38612., 12084.), (38652., 12100.), (38690., 12127.), (38716., 12160.), (38727.9, 12186.), (39049., 13020.), (39054., 13032.), (39055., 13042.)])
EDG.append([4, 0, 0, 0, 0, 2, JAMSU])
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
    out = np.zeros(len(EDG), bool); out[ei[~ok]] = True; out &= ~np.array([e[0] == 0 and e[3] == 1 and e[5] == 0 and e[6][:, 0].mean() > 900 and 2900 < e[6][:, 1].mean() < 12500 for e in EDG]);   # the bridges between the cities cross open sea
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
trim()
# ---------------------------------------------------------------- roads over open water that the source does not call bridges
def afloat():
    n0 = len(EDG); new = []; tot = 0.; big = []
    ln = np.array([len(e[6]) for e in EDG]); P = np.concatenate([e[6] for e in EDG]); o = np.append(0, np.cumsum(ln)); wv = water(P[:, 0], P[:, 1]); sg = np.append(np.hypot(*np.diff(P, axis=0).T), 0); hit = np.zeros(len(EDG), bool); m = np.minimum(wv[:-1], wv[1:]) < 8; ei = np.repeat(np.arange(len(EDG)), ln); hit[ei[:-1][m & (ei[:-1] == ei[1:])]] = True
    lon = np.nonzero(sg > 24)[0]; lon = lon[ei[lon] == ei[np.minimum(lon+1, len(P)-1)]]
    for q in (.25, .5, .75): mid = P[lon]+(P[lon+1]-P[lon])*q; hit[ei[lon[water(mid[:, 0], mid[:, 1]) < 0]]] = True
    for i in np.nonzero(hit)[0]:
        e = EDG[i]
        if e[3] != 0: continue
        p = e[6]; s = np.append(0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))); L = s[-1]
        if L < 10: continue
        t = np.linspace(0, L, max(3, int(L/4)+1)); x = np.interp(t, s, p[:, 0]); z = np.interp(t, s, p[:, 1]); w = water(x, z); a = w < -5
        if not a.any(): continue
        runs = []; k = 0
        while k < len(t):
            if a[k]:
                j = k
                while j+1 < len(t) and a[j+1]: j += 1
                runs.append([k, j]); k = j+1
            else: k += 1
        for q in runs:                                            # out to dry land, a little way up the bank
            while q[0] > 0 and w[q[0]] < 3: q[0] -= 1
            while q[1] < len(t)-1 and w[q[1]] < 3: q[1] += 1
        mer = [runs[0]]
        for q in runs[1:]:
            if t[q[0]]-t[mer[-1][1]] < 26: mer[-1][1] = max(q[1], mer[-1][1])
            else: mer.append(q)
        cuts = []
        for u, v in mer:
            a0, b0 = t[u], t[v]
            if b0-a0 < 22 and not (a0 == 0 or b0 == L): continue
            if b0-a0 < 8: continue
            cuts.append((0. if a0 < 9 else a0, L if L-b0 < 9 else b0))
        if not cuts: continue
        at = lambda c, d: np.vstack([[np.interp(c, s, p[:, 0]), np.interp(c, s, p[:, 1])], p[(s > c+.5) & (s < d-.5)], [np.interp(d, s, p[:, 0]), np.interp(d, s, p[:, 1])]]) if c > 0 or d < L else p
        x0 = 0.; out = []
        for c, d in cuts:
            if c > x0: out.append((0, x0, c))
            out.append((1, c, d)); x0 = d; tot += d-c; big.append((d-c, np.round([np.interp((c+d)/2, s, p[:, 0]), np.interp((c+d)/2, s, p[:, 1])]).astype(int).tolist(), e[0]))
        if x0 < L: out.append((0, x0, L))
        for k, (f, c, d) in enumerate(out):
            q = at(c, d).copy()
            if c > 0: q[0] = np.round(q[0]*20)/20
            if d < L: q[-1] = np.round(q[-1]*20)/20
            n = e[:6]+[q]
            if f: n[3] = 1; n[4] = 1
            if k: new.append(n)
            else: EDG[i] = n
    EDG.extend(new); big.sort(reverse=True); log('over water without a bridge: pieces', len(big), 'km', round(tot/1000, 1), 'longest', [(round(a), b, c) for a, b, c in big[:14]])
afloat()
# ---------------------------------------------------------------- roads that cross on the ground although the source knows no junction there
@nb.njit(cache=True)
def meet(P, Q, own, cell, x0, z0, nx, nz):
    cnt = np.zeros(nx*nz+1, np.int64); ns = len(P)
    def rng(k): return max(int((min(P[k, 0], Q[k, 0])-x0)/cell), 0), min(int((max(P[k, 0], Q[k, 0])-x0)/cell), nx-1), max(int((min(P[k, 1], Q[k, 1])-z0)/cell), 0), min(int((max(P[k, 1], Q[k, 1])-z0)/cell), nz-1)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for g in range(nx*nz):
        for y in range(cnt[g], cnt[g+1]):
            k = items[y]; p = P[k]; r = Q[k]-p
            for z in range(y+1, cnt[g+1]):
                o = items[z]
                if own[o] == own[k]: continue
                w = Q[o]-P[o]; den = r[0]*w[1]-r[1]*w[0]
                if abs(den) < 1e-9: continue
                v = P[o]-p; t = (v[0]*w[1]-v[1]*w[0])/den; e = (v[0]*r[1]-v[1]*r[0])/den
                if t < 0 or t > 1 or e < 0 or e > 1 or int((p[1]+r[1]*t-z0)/cell)*nx+int((p[0]+r[0]*t-x0)/cell) != g: continue
                out.append((float(k), t, float(o), e, abs(den)/np.sqrt((r[0]**2+r[1]**2)*(w[0]**2+w[1]**2))))
    return out
def crossings():
    """an expressway goes over on a bridge, everything else gets a real junction. Left alone, each of the two roads kept a height of its own and one stood as a step across the other"""
    from roads_pack import half
    ln = np.array([len(e[6]) for e in EDG]); P = np.concatenate([e[6] for e in EDG]); o0 = np.append(0, np.cumsum(ln)); ei = np.repeat(np.arange(len(EDG)), ln); fl = np.array([e[3] for e in EDG]); sg = np.hypot(*np.diff(P, axis=0).T); cs = np.append(0, np.cumsum(np.where(ei[1:] == ei[:-1], sg, 0))); k = np.nonzero((ei[1:] == ei[:-1]) & (fl[ei[:-1]] == 0))[0]
    x0, z0 = P.min(0)-10; nx, nz = ((P.max(0)-P.min(0)+20)/48).astype(int)+1; R = np.array(meet(P[k], P[k+1], ei[k], 48., x0, z0, nx, nz)); ends_ = {}
    for i, e in enumerate(EDG):
        for q in (0, 1): ends_.setdefault(key(e[6][-q]), []).append(i)
    wide = lambda e: e[0] == 0 or (e[0] == 1 and all(EDG[j][0] <= 1 or EDG[j][1] for q in (0, 1) for j in ends_[key(e[6][-q])]))   # no ordinary road joins it: an expressway
    X = []; lift = {}; n0 = 0
    for a, t, b, u, sn in R:
        ka, kb = k[int(a)], k[int(b)]; i, j = int(ei[ka]), int(ei[kb]); sa, sb = cs[ka]-cs[o0[i]]+t*sg[ka], cs[kb]-cs[o0[j]]+u*sg[kb]; La, Lb = cs[o0[i+1]-1]-cs[o0[i]], cs[o0[j+1]-1]-cs[o0[j]]; p = P[ka]+(P[ka+1]-P[ka])*t; A, B = EDG[i], EDG[j]
        near = [key(A[6][0 if sa < La/2 else -1]), key(B[6][0 if sb < Lb/2 else -1])]
        if near[0] == near[1] and min(sa, La-sa) < 1.5 and min(sb, Lb-sb) < 1.5: continue
        n0 += 1; wa, wb = wide(A), wide(B); up = None
        if wa != wb: up = i if wa else j
        elif wa and wb and bool(A[1]) != bool(B[1]) and sn > .42: up = i if A[1] else j
        if up is not None and sn > .3:
            w = (half(*( (B if up == i else A)[q] for q in (0, 2, 1)))+4.2)/max(sn, .4); lift.setdefault(up, []).append([(sa if up == i else sb)-w, (sa if up == i else sb)+w]); continue
        X.append((i, sa, La, j, sb, Lb, p))
    for i, l in lift.items():
        l.sort(); m = [l[0]]
        for a, b in l[1:]:
            if a < m[-1][1]+30: m[-1][1] = max(b, m[-1][1])
            else: m.append([a, b])
        L = cs[o0[i+1]-1]-cs[o0[i]]; lift[i] = [(0. if a < 9 else a, L if b > L-9 else b) for a, b in m]
    cut = {}; under = 0
    for i, sa, La, j, sb, Lb, p in X:
        if any(a-1 < sa < b+1 for a, b in lift.get(i, [])) or any(a-1 < sb < b+1 for a, b in lift.get(j, [])): under += 1; continue
        ea, eb = min(sa, La-sa) < 1.2, min(sb, Lb-sb) < 1.2
        if ea and eb: continue
        p = EDG[i][6][0 if sa < La/2 else -1] if ea else EDG[j][6][0 if sb < Lb/2 else -1] if eb else np.round(p*20)/20
        if not ea: cut.setdefault(i, []).append((sa, p))
        if not eb: cut.setdefault(j, []).append((sb, p))
    new = []
    for i in set(cut) | set(lift):
        e = EDG[i]; q = e[6]; s = cs[o0[i]:o0[i+1]]-cs[o0[i]]; L = s[-1]; at = lambda c: np.array([np.interp(c, s, q[:, 0]), np.interp(c, s, q[:, 1])]); pos = {0.: q[0], L: q[-1]}
        for a, b in lift.get(i, []):
            for c in (a, b): pos.setdefault(c, np.round(at(c)*20)/20)
        for c, p in cut.get(i, []):
            if min(abs(c-d) for d in pos) > .6: pos[c] = p
        c = sorted(pos); out = []
        for a, b in zip(c[:-1], c[1:]):
            w = np.vstack([[pos[a]], q[(s > a+.3) & (s < b-.3)], [pos[b]]]); n = e[:6]+[w]
            if any(u-.01 <= (a+b)/2 <= v+.01 for u, v in lift.get(i, [])): n[3] = 1; n[4] = 1
            if len(w) > 2 or (w[0] != w[-1]).any(): out.append(n)
        EDG[i] = out[0]; new += out[1:]
    EDG.extend(new); log('crossings on the ground without a junction', n0, '| bridges', sum(len(v) for v in lift.values()), '| new junctions', len(X)-under, '| under a new bridge', under, '| edges now', len(EDG))
    dg = {}
    for e in EDG:
        for q in (0, 1): z = key(e[6][-q]); dg[z] = dg.get(z, 0)+1
    log('loose ends', sum(v == 1 for v in dg.values()))
crossings()
# ---------------------------------------------------------------- merge chains through plain degree-2 nodes
inc = {}
for i, e in enumerate(EDG):
    inc.setdefault(key(e[6][0]), []).append((i, 0)); inc.setdefault(key(e[6][-1]), []).append((i, 1))
def same(a, b): return a[0] == b[0] and a[1] == b[1] and a[2] == b[2] and a[3] == b[3] and a[4] == b[4]
done = np.zeros(len(EDG), bool); CH = []
def walk(i, w):
    """follow from the end w of edge i; returns list of (edge, reversed)"""
    out = []; cur, end = i, w
    while True:
        k = key(EDG[cur][6][-1 if end else 0]); q = inc[k]
        if len(q) != 2: break
        o = q[0] if q[1] == (cur, end) else q[1]
        if o[0] == cur or done[o[0]] or not same(EDG[cur], EDG[o[0]]): break
        if EDG[cur][2] and o[1] == end: break
        done[o[0]] = True; out.append((o[0], o[1] == 1)); cur, end = o[0], 1-o[1]
        if len(out) > 400: break
    return out
for i, e in enumerate(EDG):
    if done[i]: continue
    done[i] = True; f = walk(i, 1); b = walk(i, 0); parts = [e[6]]
    for j, r in f: q = EDG[j][6]; parts.append((q[::-1] if r else q)[1:])
    for j, r in b: q = EDG[j][6]; parts.insert(0, (q if r else q[::-1])[:-1])
    CH.append(e[:6]+[np.concatenate(parts)])
log('chains', len(CH)); EDG = CH
g_ = shapely.linestrings(np.concatenate([e[6] for e in EDG]), indices=np.repeat(np.arange(len(EDG)), [len(e[6]) for e in EDG])); tol = np.array([.22 if e[0] <= 4 else .5 for e in EDG]); g_ = shapely.simplify(g_, tol)
main_ = np.array([e[0] <= 4 or e[3] != 0 for e in EDG]); g_[main_] = shapely.segmentize(g_[main_], 24.)
g_[~main_] = shapely.segmentize(g_[~main_], 40.)
co, ix = shapely.get_coordinates(g_, return_index=True); off = np.append(np.searchsorted(ix, np.arange(len(EDG))), len(ix)); log('vertices', len(co))
# ---------------------------------------------------------------- vertex graph
A_ = np.array([e[:6] for e in EDG], np.int32); ne = len(EDG); nid = {}; vid = np.zeros(len(co), np.int64)
for i in range(ne):
    for q in (off[i], off[i+1]-1):
        k = key(co[q]); vid[q] = nid.setdefault(k, len(nid))
nn = len(nid); intr = np.ones(len(co), bool); intr[off[:-1]] = False; intr[off[1:]-1] = False; vid[intr] = nn+np.arange(intr.sum()); NV = nn+int(intr.sum())
X = np.zeros((NV, 2)); X[vid] = co
if os.path.exists(f'{SRC}/aside.npz'):                              # parallel roads on different heights give way sideways (roads_aside.py looks at the last result)
    M_ = np.load(f'{SRC}/aside.npz')['M']
    if len(M_) == NV: X += M_; co = X[vid]; log('parallel roads moved apart:', int((np.hypot(*M_.T) > .1).sum()), 'points')
    else: log('aside.npz belongs to another network, ignored')
seg = np.nonzero(ix[1:] == ix[:-1])[0]; su, sv = vid[seg], vid[seg+1]; se = ix[seg]; sd = np.maximum(np.hypot(*(co[seg+1]-co[seg]).T), .05)
cls, link, oneway, flag, levl, piece = A_.T; SL = np.array([.045, .06, .075, .09, .11, .14, .16]); ss = SL[cls[se]]; ss = np.where(link[se] > 0, np.maximum(ss, .075), ss)
G = ground(X[:, 0], X[:, 1]); wat = water(X[:, 0], X[:, 1])
deg = np.zeros(nn, int); np.add.at(deg, vid[off[:-1]], 1); np.add.at(deg, vid[off[1:]-1], 1)
fixed = np.zeros(NV, bool); f0 = flag[se] == 0; fixed[su[f0]] = True; fixed[sv[f0]] = True; tun = np.zeros(NV, bool); tun[su[flag[se] == 2]] = True; tun[sv[flag[se] == 2]] = True; ends1 = np.zeros(NV, bool); ends1[:nn] = deg == 1; fixed |= ends1 & ~tun
vf = np.zeros(NV, np.int32); vl = np.zeros(NV, np.int32); vc = np.full(NV, 9)
for F in (1, 2): m = flag[se] == F; vf[su[m]] = F; vf[sv[m]] = F
np.maximum.at(vl, su, np.abs(levl[se])*(flag[se] > 0)); np.maximum.at(vl, sv, np.abs(levl[se])*(flag[se] > 0)); np.minimum.at(vc, su, cls[se]); np.minimum.at(vc, sv, cls[se])
# smooth ground along the road first
@nb.njit(cache=True)
def relax(h, g, fix, u, v, d, lam, it, lo, hi):
    n = len(h); a = np.empty(n); w = np.empty(n)
    for _ in range(it):
        a[:] = 0; w[:] = 0
        for k in range(len(u)):
            c = 1/max(d[k], 2.); a[u[k]] += c*h[v[k]]; w[u[k]] += c; a[v[k]] += c*h[u[k]]; w[v[k]] += c
        for i in range(n):
            if fix[i] or w[i] == 0: continue
            q = (a[i]/w[i]+lam[i]*g[i])/(1+lam[i]); q = .75*q+.25*h[i]; h[i] = min(max(q, lo[i]), hi[i])
@nb.njit(cache=True)
def upprop(h, u, v, d, s, it):
    for q in range(it):
        ch = 0
        r = range(len(u)) if q % 2 == 0 else range(len(u)-1, -1, -1)
        for k in r:
            a = h[u[k]]; b = h[v[k]]; m = s[k]*d[k]
            if a < b-m: h[u[k]] = b-m; ch += 1
            elif b < a-m: h[v[k]] = a-m; ch += 1
        if ch == 0: return q
    return it
@nb.njit(cache=True)
def dist(D, u, v, d, m, it):
    for q in range(it):
        ch = 0
        r = range(len(u)) if q % 2 == 0 else range(len(u)-1, -1, -1)
        for k in r:
            if not m[k]: continue
            if D[u[k]] > D[v[k]]+d[k]: D[u[k]] = D[v[k]]+d[k]; ch += 1
            elif D[v[k]] > D[u[k]]+d[k]: D[v[k]] = D[u[k]]+d[k]; ch += 1
        if ch == 0: return
inf = np.full(NV, 1e9)
gs = G.copy(); lam = np.where(vc <= 1, .05, np.where(vc <= 3, .12, .3)); m0 = f0
relax(gs, G, np.zeros(NV, bool), su[m0], sv[m0], sd[m0], lam, 60, -inf, inf); log('ground smoothed')
# baseline of bridges and tunnels: straight lines between their fixed ends (graph Laplacian)
free = np.nonzero(~fixed)[0]; fi = np.full(NV, -1); fi[free] = np.arange(len(free)); m = flag[se] > 0; u, v, c = su[m], sv[m], 1/sd[m]
rows, cols, val = [], [], []; rhs = np.zeros(len(free)); dia = np.zeros(len(free))
for a, b in ((u, v), (v, u)):
    k = fi[a] >= 0; np.add.at(dia, fi[a[k]], c[k]); kk = k & (fi[b] >= 0); rows.append(fi[a[kk]]); cols.append(fi[b[kk]]); val.append(-c[kk]); q = k & (fi[b] < 0); np.add.at(rhs, fi[a[q]], c[q]*gs[b[q]])
M = sp.csc_matrix((np.concatenate(val+[dia+1e-9]), (np.concatenate(rows+[np.arange(len(free))]), np.concatenate(cols+[np.arange(len(free))]))), shape=(len(free),)*2); base = gs.copy(); base[free] = spl.spsolve(M, rhs); log('baseline', len(free))
D = np.where(fixed, 0., 1e9); D[(vf == 0)] = 0; dist(D, su, sv, sd, m, 4000)
# lower bounds for bridges
lo = np.full(NV, -1e9); B1 = (vf == 1) & ~fixed; big = vc <= 1
wl = np.where(vc <= 4, np.clip(3.4+(D-40)*.04, 3.4, 11.), np.clip(3.2+(D-40)*.03, 3.2, 6.)); lo[B1] = np.where(wat[B1] < 0, np.maximum(0, G[B1])+wl[B1], G[B1]+1.0); q = B1 & (big | (vl >= 2)) & (D > 45); lo[q] = np.maximum(lo[q], G[q]+6.3*np.clip(vl[q], 1, 3))
lo = np.where(B1, np.minimum(lo, base+np.where(big, 8+6.3*np.clip(vl, 1, 3), 9)), lo)   # a deck never climbs a hill it can cut through
bay = B1 & (X[:, 0] > 700) & (X[:, 0] < 17600) & (X[:, 1] > 3300) & (X[:, 1] < 12000) & (vc == 0)   # the bay bridge rides high
r = np.maximum(np.exp(-((np.hypot(X[:, 0]-3600, X[:, 1]-6100))/900)**2), np.exp(-((np.hypot(X[:, 0]-13200, X[:, 1]-7900))/900)**2)); lo[bay] = np.maximum(lo[bay], np.where(D[bay] > 200, 15+34*r[bay], 3)+np.where(vl[bay] >= 2, 8., 0.))
jm = B1 & (vc == 4) & (np.asarray(shapely.distance(shapely.points(X), shapely.LineString(JAMSU))) < 1.5); lo[jm] = np.maximum(0, G[jm])+3.1; log('low bridge points', int(jm.sum()))
hi = np.full(NV, 1e9); U1 = (vf == 2) & ~fixed; q = U1 & (D > 38); hi[q] = np.where(wat[q] < 0, G[q]-9, G[q]-6.2)
# crossings between a flagged segment and anything on a lower level
@nb.njit(cache=True)
def cross(P, u, v, lev, sel, cell, x0, z0, nx, nz):
    cnt = np.zeros(nx*nz+1, np.int64); ns = len(u)
    def rng(k):
        a = P[u[k]]; b = P[v[k]]
        return max(int((min(a[0], b[0])-x0)/cell), 0), min(int((max(a[0], b[0])-x0)/cell), nx-1), max(int((min(a[1], b[1])-z0)/cell), 0), min(int((max(a[1], b[1])-z0)/cell), nz-1)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for k in range(ns):
        if not sel[k]: continue
        a, b, c, d = rng(k); p = P[u[k]]; r = P[v[k]]-p
        for j in range(c, d+1):
            for i in range(a, b+1):
                for z in range(cnt[j*nx+i], cnt[j*nx+i+1]):
                    o = items[z]
                    if lev[o] >= lev[k] or u[o] == u[k] or u[o] == v[k] or v[o] == u[k] or v[o] == v[k]: continue
                    q = P[u[o]]; s = P[v[o]]-q; den = r[0]*s[1]-r[1]*s[0]
                    if abs(den) < 1e-9: continue
                    w = q-p; t = (w[0]*s[1]-w[1]*s[0])/den; e = (w[0]*r[1]-w[1]*r[0])/den
                    if t < 0 or t > 1 or e < 0 or e > 1: continue
                    if int((p[0]+r[0]*t-x0)/cell) != i or int((p[1]+r[1]*t-z0)/cell) != j: continue
                    out.append((float(k), t, float(o), e))
    return out
sl = levl[se].astype(np.int64); sl = np.where((flag[se] == 1) & (sl < 1), 1, np.where((flag[se] == 2) & (sl > -1), -1, np.where(flag[se] == 0, 0, sl)))
x0, z0 = X.min(0)-10; nx, nz = ((X.max(0)-X.min(0)+20)/48).astype(int)+1
C1 = np.array(cross(X, su, sv, sl, sl > 0, 48., x0, z0, nx, nz)); C2 = np.array(cross(X, su, sv, sl, sl == 0, 48., x0, z0, nx, nz)); log('crossings over', len(C1), 'under', len(C2))
@nb.njit(cache=True)
def stacked(P, u, v, lev, wid, sel, vlev, vwid, cell, x0, z0, nx, nz):
    cnt = np.zeros(nx*nz+1, np.int64); ns = len(u)
    def rng(k):
        a = P[u[k]]; b = P[v[k]]; w = wid[k]+12.
        return max(int((min(a[0], b[0])-w-x0)/cell), 0), min(int((max(a[0], b[0])+w-x0)/cell), nx-1), max(int((min(a[1], b[1])-w-z0)/cell), 0), min(int((max(a[1], b[1])+w-z0)/cell), nz-1)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(ns):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for q in range(len(sel)):
        i = sel[q]; p = P[i]; gx = int((p[0]-x0)/cell); gz = int((p[1]-z0)/cell); best = -1
        for z in range(cnt[gz*nx+gx], cnt[gz*nx+gx+1]):
            k = items[z]
            if lev[k] >= vlev[i] or u[k] == i or v[k] == i: continue
            a = P[u[k]]; r = P[v[k]]-a; l2 = r[0]*r[0]+r[1]*r[1]+1e-9; t = ((p[0]-a[0])*r[0]+(p[1]-a[1])*r[1])/l2
            if t < 0 or t > 1: continue
            dx = p[0]-a[0]-r[0]*t; dz = p[1]-a[1]-r[1]*t
            if np.sqrt(dx*dx+dz*dz) < wid[k]+vwid[i]-1.6: out.append((float(i), float(k), t))
    return out
from roads_pack import half
hwv = np.array([half(c, o, l) for c, l, o in zip(cls, link, oneway)]); vw = np.zeros(NV); np.maximum.at(vw, su, hwv[se]); np.maximum.at(vw, sv, hwv[se]); vlv = np.zeros(NV, np.int64); fd = flag[se] == 1; np.maximum.at(vlv, su[fd], np.maximum(levl[se][fd], 1)); np.maximum.at(vlv, sv[fd], np.maximum(levl[se][fd], 1))
C3 = np.array(stacked(X, su, sv, np.where(flag[se] == 2, -1, np.where(flag[se] == 1, np.maximum(levl[se], 1), 0)).astype(np.int64), hwv[se], np.nonzero(B1 & (D > 55))[0], vlv, vw, 48., x0, z0, nx, nz)); C3 = C3[flag[se[C3[:, 1].astype(int)]] != 2]; log('decks above other roads: points', len(C3))
# ---------------------------------------------------------------- roads side by side: where a ramp still lies on the deck it leaves, or two carriageways touch, both are one surface. Roads that have nothing to do with each other stay apart
@nb.njit(cache=True)
def beside(P, u, v, wid, ok, cell, x0, z0, nx, nz):
    cnt = np.zeros(nx*nz+1, np.int64); ns = len(u)
    def rng(k):
        a = P[u[k]]; b = P[v[k]]; w = wid[k]+11.
        return max(int((min(a[0], b[0])-w-x0)/cell), 0), min(int((max(a[0], b[0])+w-x0)/cell), nx-1), max(int((min(a[1], b[1])-w-z0)/cell), 0), min(int((max(a[1], b[1])+w-z0)/cell), nz-1)
    for k in range(ns):
        if not ok[k]: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(ns):
        if not ok[k]: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for s in range(ns):
        if not ok[s]: continue
        A = P[u[s]]; B = P[v[s]]; L = np.sqrt((B[0]-A[0])**2+(B[1]-A[1])**2)+1e-9
        for w_ in range(2):
            i = v[s] if w_ else u[s]; p = P[i]; g = int((p[1]-z0)/cell)*nx+int((p[0]-x0)/cell)
            for z in range(cnt[g], cnt[g+1]):
                k = items[z]
                if k == s or u[k] == i or v[k] == i: continue
                a = P[u[k]]; r = P[v[k]]-a; l2 = r[0]*r[0]+r[1]*r[1]+1e-9; t = ((p[0]-a[0])*r[0]+(p[1]-a[1])*r[1])/l2
                if t < 0 or t > 1: continue
                dx = p[0]-a[0]-r[0]*t; dz = p[1]-a[1]-r[1]*t; ov = wid[k]+wid[s]-np.sqrt(dx*dx+dz*dz)
                if ov < .4 or abs((B[0]-A[0])*r[0]+(B[1]-A[1])*r[1])/L/np.sqrt(l2) < .8: continue
                out.append((float(i), float(k), t, min(ov/1.6, 1.), float(s)))
    return out
@nb.njit(cache=True)
def joined(n, u, v, d, ok, I, K, far):
    """can one get from point I to piece K on the road within `far` metres?"""
    cnt = np.zeros(n+1, np.int64)
    for k in range(len(u)):
        if ok[k]: cnt[u[k]+1] += 1; cnt[v[k]+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); to = np.empty(cnt[-1], np.int64); ln = np.empty(cnt[-1])
    for k in range(len(u)):
        if ok[k]: to[fill[u[k]]] = v[k]; ln[fill[u[k]]] = d[k]; fill[u[k]] += 1; to[fill[v[k]]] = u[k]; ln[fill[v[k]]] = d[k]; fill[v[k]] += 1
    seen = np.full(n, -1, np.int64); D = np.empty(n); q = np.empty(200000, np.int64); out = np.zeros(len(I), nb.boolean); last = -1
    for m in range(len(I)):
        i = I[m]
        if i != last:
            last = i; h = 0; t = 1; q[0] = i; seen[i] = m; D[i] = 0; mark = m
            while h < t and t < 199990:
                a = q[h]; h += 1
                for z in range(cnt[a], cnt[a+1]):
                    b = to[z]; e = D[a]+ln[z]
                    if e > far: continue
                    if seen[b] != mark or D[b] > e+1.: seen[b] = mark; D[b] = e; q[t] = b; t += 1
        out[m] = seen[u[K[m]]] == mark or seen[v[K[m]]] == mark
    return out
ok_ = flag[se] != 2; SB = np.array(beside(X, su, sv, hwv[se], ok_, 48., x0, z0, nx, nz)); SB = SB[np.argsort(SB[:, 0], kind='stable')]; bi, bk, bs = SB[:, 0].astype(np.int64), SB[:, 1].astype(np.int64), SB[:, 4].astype(int)
linked = joined(NV, su, sv, sd, flag[se] != 2, bi, bk, 330.); lvS = np.where(flag[se] == 1, np.maximum(levl[se], 1), 0); alike = (lvS[bs] == lvS[bk]); JOIN = linked | alike; log('side by side: pairs', len(SB), 'linked', int(linked.sum()), 'same storey', int((alike & ~linked).sum()), 'to be kept apart', int((~JOIN).sum()))
q_ = np.sort(bi[JOIN]*len(su)+bk[JOIN]); kk = C3[:, 0].astype(np.int64)*len(su)+C3[:, 1].astype(np.int64); at_ = np.clip(np.searchsorted(q_, kk), 0, len(q_)-1); C3 = C3[q_[at_] != kk]
P3 = SB[~JOIN]; up_ = lvS[bs[~JOIN]] > lvS[bk[~JOIN]]; P3 = P3[up_ & (vf[bi[~JOIN]] == 1) & (D[bi[~JOIN]] > 55)]; C3 = np.concatenate([C3, P3[:, :3]]); SB = SB[JOIN]
def level(h, most, lab):
    """moves both roads of every such pair to one height and lets the change fade out along them"""
    R = SB; R = R[np.abs(h[su[R[:, 1].astype(int)]]*(1-R[:, 2])+h[sv[R[:, 1].astype(int)]]*R[:, 2]-h[R[:, 0].astype(int)]) < most]; i, k, t, w = R[:, 0].astype(int), R[:, 1].astype(int), R[:, 2], R[:, 3]; gap = h[su[k]]*(1-t)+h[sv[k]]*t-h[i]
    m = ok_; seglen = np.zeros(NV); np.add.at(seglen, su, sd/2); np.add.at(seglen, sv, sd/2); ell = np.where(vf == 1, 170., np.where(vc <= 2, 90., 45.)); act = np.zeros(NV, bool); act[i] = True; act[su[k]] = True; act[sv[k]] = True
    for _ in range(26):                                             # everything within reach of a change
        q = act[su] | act[sv]; q &= m; act[su[q]] = True; act[sv[q]] = True
    n = np.nonzero(act)[0]; at = np.full(NV, -1); at[n] = np.arange(len(n)); q = m & act[su] & act[sv]; a, b, c = at[su[q]], at[sv[q]], 1/sd[q]; N = len(n); mu = .9*w; I = at[i]; U = at[su[k]]; V = at[sv[k]]
    rows = np.concatenate([a, b, a, b, np.arange(N)]); cols = np.concatenate([a, b, b, a, np.arange(N)]); val = np.concatenate([c, c, -c, -c, np.maximum(seglen[n], 2.)/ell[n]**2+1e-9])
    J = [(I, np.ones(len(I))), (U, -(1-t)), (V, -t)]; rr, cc, vv = [rows], [cols], [val]
    for p1, c1 in J:
        for p2, c2 in J: rr.append(p1); cc.append(p2); vv.append(mu*c1*c2)
    M = sp.csr_matrix((np.concatenate(vv), (np.concatenate(rr), np.concatenate(cc))), shape=(N, N)); rhs = np.zeros(N)
    for p1, c1 in J: np.add.at(rhs, p1, mu*c1*gap)
    d_ = 1/M.diagonal(); x_, info = spl.cg(M, rhs, rtol=1e-6, maxiter=1500, M=sp.diags(d_)); out = h.copy(); out[n] += x_; left = out[su[k]]*(1-t)+out[sv[k]]*t-out[i]
    log(lab, 'pairs', len(R), 'cg', info, 'step before pct', np.round(np.percentile(np.abs(gap), [50, 90, 99, 100]), 2).tolist(), 'after', np.round(np.percentile(np.abs(left), [50, 90, 99, 100]), 2).tolist(), 'moved pct', np.round(np.percentile(np.abs(x_), [50, 90, 99, 100]), 2).tolist()); return out
ss = np.maximum(ss, np.abs(np.where(f0, gs[su]-gs[sv], base[su]-base[sv]))/sd+.012)          # steep natural roads stay as they are
UPC = np.array([9., 8., 7., 6., 5., 4., 4., 0, 0, 0]); DNC = np.array([8., 8., 7., 6., 5.5, 5., 5., 0, 0, 0]); SX = np.array([.07, .08, .095, .11, .125, .15, .17]); sx = np.where(f0, np.maximum(ss, .17), np.maximum(SX[cls[se]], ss)); gv = vf == 0; jn = np.zeros(NV, bool); jn[su[f0]] = True; jn[sv[f0]] = True   # jn: touched by a road on the ground
cap = np.where(jn | gv, gs+UPC[vc], 1e9); t = -cap; upprop(t, su, sv, sd, sx, 900); cap = -t; cut = np.where(jn | gv, gs-DNC[vc], -1e9); upprop(cut, su, sv, sd, sx, 900); cap = np.maximum(cap, np.where(jn | gv, gs, -1e9)); cut = np.minimum(cut, np.where(jn | gv, gs, 1e9))
h = np.where(vf == 0, gs, np.where(fixed, gs, base)); h = np.maximum(h, np.where(vf == 1, lo, -1e9)); CLR = 6.4
k1, t1, o1, e1 = C1[:, 0].astype(int), C1[:, 1], C1[:, 2].astype(int), C1[:, 3]
for it in range(5):
    hu = np.where(vf == 0, np.minimum(h, gs+1.5), np.where(vf == 2, np.minimum(h, G-1.), h)); under = hu[su[o1]]*(1-e1)+hu[sv[o1]]*e1; need = under+CLR-.0; cur = h[su[k1]]*(1-t1)+h[sv[k1]]*t1; add = np.clip(need-cur, 0, 26)
    for a in (su[k1], sv[k1]): np.maximum.at(h, a, h[a]+add); np.maximum.at(lo, a, h[a]-.05)
    k3, o3, t3 = C3[:, 0].astype(int), C3[:, 1].astype(int), C3[:, 2]; hu = np.where(vf == 0, np.minimum(h, gs+1.5), h); np.maximum.at(h, k3, hu[su[o3]]*(1-t3)+hu[sv[o3]]*t3+CLR); np.maximum.at(lo, k3, h[k3]-.05)
    h = np.minimum(h, cap); n_ = upprop(h, su, sv, sd, ss, 600); h = np.minimum(h, cap); log('over pass', it, 'raised', int((add > .1).sum()), 'sweeps', n_)
for it in range(3):
    top_ = h[su[k1]]*(1-t1)+h[sv[k1]]*t1; lw = h[su[o1]]*(1-e1)+h[sv[o1]]*e1; dn = np.clip(lw+5.2-top_, 0, 8)*((top_-lw) > -4.5); hh = h.copy()
    for a in (su[o1], sv[o1]): mm = vf[a] != 2; np.minimum.at(hh, a[mm], (h[a]-dn)[mm])
    hh = np.maximum(hh, cut); t = -hh; upprop(t, su, sv, sd, np.maximum(ss, .1), 200); hh = np.maximum(-t, cut); log('under pass', it, 'too low', int((dn > .3).sum()), 'lowered', int((hh < h-.05).sum())); h = np.where(hh < h, hh, h)
# tunnels pull down
w_ = np.nonzero(U1)[0]; w_ = w_[np.argsort((np.minimum(np.minimum(base, h), hi)-G)[w_]+np.where(G[w_] > 60, 1e4, 0))[:3]]; log('deep tunnels', np.round(X[w_]).tolist(), 'base', np.round(base[w_], 1).tolist(), 'h', np.round(h[w_], 1).tolist(), 'hi', np.round(hi[w_], 1).tolist(), 'G', np.round(G[w_], 1).tolist())
hi2 = hi.copy(); hh = np.where(U1, np.minimum(np.minimum(base, h), hi), h)
if len(C2):
    k2, t2, o2, e2 = C2[:, 0].astype(int), C2[:, 1], C2[:, 2].astype(int), C2[:, 3]; ov = hh[su[k2]]*(1-t2)+hh[sv[k2]]*t2; lim = ov-CLR
    for a in (su[o2], sv[o2]): mm = vf[a] == 2; np.minimum.at(hh, a[mm], lim[mm])
hh = np.maximum(hh, cut); t = -hh; upprop(t, su, sv, sd, ss, 600); hh = np.maximum(-t, cut); h = np.where(np.abs(hh-h) > 1e-6, hh, h)
lo = np.where(vf == 1, lo, -1e9); relax(h, h.copy(), np.zeros(NV, bool), su, sv, sd, np.where(vf == 0, .25, .02), 30, np.where(vf == 1, np.minimum(lo, h), cut), np.where(vf == 2, h+.3, cap)); q = (vf == 0); w_ = np.argsort(-(h-gs)*q)[:4]; log('worst lift at', np.round(X[w_]).tolist(), np.round((h-gs)[w_], 1).tolist()); w_ = np.argsort((h-gs)*q)[:4]; log('worst cut at', np.round(X[w_]).tolist(), np.round((h-gs)[w_], 1).tolist()); log('lift pct', np.round(np.percentile((h-gs)[q], [.01, .1, 1, 50, 99, 99.9, 99.99]), 1))
def apart():
    """how far each road that passes over another still has to rise"""
    k3, o3, t3 = C3[:, 0].astype(int), C3[:, 1].astype(int), C3[:, 2]; cu = h[su[k1]]*(1-t1)+h[sv[k1]]*t1; un = h[su[o1]]*(1-e1)+h[sv[o1]]*e1; return k3, h[su[o3]]*(1-t3)+h[sv[o3]]*t3+5.5, np.clip(un+5.5-cu, 0, 26)
for it in range(7):
    h = level(h, 4.6, 'side by side %d' % it); k3, y3, add = apart(); n3 = int((h[k3] < y3-.3).sum())
    for a in (su[k1], sv[k1]): mm = vf[a] == 1; np.maximum.at(h, a[mm], (h[a]+add)[mm])
    np.maximum.at(h, k3, y3); h = np.minimum(h, np.maximum(cap, gs)); h2 = h.copy(); upprop(h2, su, sv, sd, np.maximum(ss, .09), 400); h = np.where(vf == 2, h, np.minimum(h2, np.maximum(cap, gs))); log('   apart again: crossings raised', int((add > .3).sum()), 'stacked raised', n3)
h = level(h, 4.6, 'side by side, last'); k3, y3, add = apart(); log('   left: crossings too low', int((add > 1).sum()), 'stacked too low', int((h[k3] < y3-1).sum()), 'of', len(k3))
log('heights done; lift max', float((h-gs)[vf == 0].max()), 'cut', float((h-gs)[vf == 0].min()))
for nm, K_, up in (('over', C1, 1), ('under', C2, 0)):
    a_, ta, b_, tb = K_[:, 0].astype(int), K_[:, 1], K_[:, 2].astype(int), K_[:, 3]; top_ = h[su[a_]]*(1-ta)+h[sv[a_]]*ta; low = h[su[b_]]*(1-tb)+h[sv[b_]]*tb; cl = top_-low; xy = X[su[a_]]*(1-ta[:, None])+X[sv[a_]]*ta[:, None]; o = np.argsort(cl); log(nm, 'crossings', len(cl), 'clearance pct', np.round(np.percentile(cl, [.5, 1, 2, 5, 10, 50, 99]), 1).tolist(), 'below 4.2 m', int((cl < 4.2).sum()), 'really in the way', int((np.abs(cl) < 4.2).sum()), [(np.round(xy[i]).tolist(), round(float(cl[i]), 1), int(cls[se[a_[i]]]), int(cls[se[b_[i]]])) for i in np.nonzero(np.abs(cl) < 4.2)[0][::25]], [(np.round(xy[i]).tolist(), round(float(cl[i]), 1), int(cls[se[a_[i]]]), int(cls[se[b_[i]]])) for i in o[:12]])
q = (vf == 1) & ~fixed; w_ = np.argsort(-(h-G)*q)[:12]; log('highest decks', [(np.round(X[i]).tolist(), round(float(h[i]-G[i]), 1)) for i in w_])
wd = q & (wat < 0); w_ = np.argsort(np.where(wd, h-G, 1e9))[:200]; log('decks over water', int(wd.sum()), 'under 2.5 m above it', int((wd & (h-G < 2.5)).sum()), 'under 0', int((wd & (h-G < 0)).sum()), [(np.round(X[i]).tolist(), round(float(h[i]-G[i]), 1), round(float(G[i]), 1)) for i in w_[::20]])
np.savez(f'{SRC}/net.npz', co=co, off=off, vid=vid, h=h[vid], g=G[vid], A=A_, deg=deg, nn=nn); log('saved', ne, 'edges')
