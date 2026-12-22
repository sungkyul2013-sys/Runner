"""Joins the road extracts of all pieces into one network: seams, bay bridge, heights, cell bundles and the global graph.
usage: roads_build.py OUT"""
import sys, json, time, struct, zlib, base64, numpy as np, numba as nb, shapely, scipy.sparse as sp, scipy.sparse.linalg as spl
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
log('seam connectors', n, 'of', len(S), 'ends')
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
X = np.zeros((NV, 2)); X[vid] = co; seg = np.nonzero(ix[1:] == ix[:-1])[0]; su, sv = vid[seg], vid[seg+1]; se = ix[seg]; sd = np.maximum(np.hypot(*(co[seg+1]-co[seg]).T), .05)
cls, link, oneway, flag, levl, piece = A_.T; SL = np.array([.045, .06, .075, .09, .11, .14, .16]); ss = SL[cls[se]]; ss = np.where(link[se] > 0, np.maximum(ss, .075), ss)
G = ground(X[:, 0], X[:, 1]); wat = water(X[:, 0], X[:, 1])
deg = np.zeros(nn, int); np.add.at(deg, vid[off[:-1]], 1); np.add.at(deg, vid[off[1:]-1], 1)
fixed = np.zeros(NV, bool); f0 = flag[se] == 0; fixed[su[f0]] = True; fixed[sv[f0]] = True; ends1 = np.zeros(NV, bool); ends1[:nn] = deg == 1; fixed |= ends1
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
lo[B1] = np.where(wat[B1] < 0, np.maximum(3.2, G[B1]+3.2), G[B1]+1.0); q = B1 & (big | (vl >= 2)) & (D > 45); lo[q] = np.maximum(lo[q], G[q]+6.3*np.clip(vl[q], 1, 3))
lo = np.where(B1, np.minimum(lo, base+np.where(big, 8+6.3*np.clip(vl, 1, 3), 9)), lo)   # a deck never climbs a hill it can cut through
bay = B1 & (X[:, 0] > 700) & (X[:, 0] < 17600) & (X[:, 1] > 3300) & (X[:, 1] < 12000) & (vc == 0)   # the bay bridge rides high
r = np.maximum(np.exp(-((np.hypot(X[:, 0]-3600, X[:, 1]-6100))/900)**2), np.exp(-((np.hypot(X[:, 0]-13200, X[:, 1]-7900))/900)**2)); lo[bay] = np.maximum(lo[bay], np.where(D[bay] > 200, 15+34*r[bay], 3)+np.where(vl[bay] >= 2, 8., 0.))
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
ss = np.maximum(ss, np.abs(np.where(f0, gs[su]-gs[sv], base[su]-base[sv]))/sd+.012)          # steep natural roads stay as they are
h = np.where(vf == 0, gs, np.where(fixed, gs, base)); h = np.maximum(h, np.where(vf == 1, lo, -1e9)); CLR = 6.4
k1, t1, o1, e1 = C1[:, 0].astype(int), C1[:, 1], C1[:, 2].astype(int), C1[:, 3]
for it in range(5):
    hu = np.where(vf == 0, np.minimum(h, gs+1.5), h); under = hu[su[o1]]*(1-e1)+hu[sv[o1]]*e1; need = under+CLR-.0; cur = h[su[k1]]*(1-t1)+h[sv[k1]]*t1; add = np.clip(need-cur, 0, 26)
    for a in (su[k1], sv[k1]): np.maximum.at(h, a, h[a]+add); np.maximum.at(lo, a, h[a]-.05)
    n_ = upprop(h, su, sv, sd, ss, 600); log('over pass', it, 'raised', int((add > .1).sum()), 'sweeps', n_)
# tunnels pull down
w_ = np.nonzero(U1)[0]; w_ = w_[np.argsort((np.minimum(np.minimum(base, h), hi)-G)[w_]+np.where(G[w_] > 60, 1e4, 0))[:3]]; log('deep tunnels', np.round(X[w_]).tolist(), 'base', np.round(base[w_], 1).tolist(), 'h', np.round(h[w_], 1).tolist(), 'hi', np.round(hi[w_], 1).tolist(), 'G', np.round(G[w_], 1).tolist())
hi2 = hi.copy(); hh = np.where(U1, np.minimum(np.minimum(base, h), hi), h)
if len(C2):
    k2, t2, o2, e2 = C2[:, 0].astype(int), C2[:, 1], C2[:, 2].astype(int), C2[:, 3]; ov = hh[su[k2]]*(1-t2)+hh[sv[k2]]*t2; lim = ov-CLR
    for a in (su[o2], sv[o2]): mm = vf[a] == 2; np.minimum.at(hh, a[mm], lim[mm])
t = -hh; upprop(t, su, sv, sd, ss, 600); hh = -t; h = np.where(np.abs(hh-h) > 1e-6, hh, h)
lo = np.where(vf == 1, lo, -1e9); relax(h, h.copy(), np.zeros(NV, bool), su, sv, sd, np.where(vf == 0, .25, .02), 30, np.where(vf == 1, np.minimum(lo, h), -1e9), np.where(vf == 2, h+.3, 1e9)); q = (vf == 0); w_ = np.argsort(-(h-gs)*q)[:4]; log('worst lift at', np.round(X[w_]).tolist(), np.round((h-gs)[w_], 1).tolist()); w_ = np.argsort((h-gs)*q)[:4]; log('worst cut at', np.round(X[w_]).tolist(), np.round((h-gs)[w_], 1).tolist()); log('lift pct', np.round(np.percentile((h-gs)[q], [.01, .1, 1, 50, 99, 99.9, 99.99]), 1))
log('heights done; lift max', float((h-gs)[vf == 0].max()), 'cut', float((h-gs)[vf == 0].min()))
np.savez(f'{SRC}/net.npz', co=co, off=off, vid=vid, h=h[vid], g=G[vid], A=A_, deg=deg, nn=nn); log('saved', ne, 'edges')
