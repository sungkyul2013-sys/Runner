"""after the heights are solved: which roads still meet at bumper height? python3 lowcross.py net.npz"""
import sys, numpy as np, numba as nb
sys.path.insert(0, '/home/user/Runner/orbit/tools')
from roads_pack import half
Z = np.load(sys.argv[1]); co, off, vid, h, g, A = Z['co'], Z['off'], Z['vid'], Z['h'].astype(float), Z['g'], Z['A']; ix = np.repeat(np.arange(len(A)), np.diff(off)); s = np.nonzero(ix[1:] == ix[:-1])[0]; se = ix[s]; c, link, one, f, lev = A[se, 0], A[se, 1], A[se, 2], A[se, 3], A[se, 4]; hw = np.array([half(a, b, l) for a, l, b in zip(A[:, 0], A[:, 1], A[:, 2])])[se]
P, Q, hp, hq, a_, b_ = co[s], co[s+1], h[s], h[s+1], vid[s], vid[s+1]
@nb.njit(cache=True)
def run(P, Q, hp, hq, a_, b_, w, f, cell, x0, z0, nx, nz):
    n = len(P); cnt = np.zeros(nx*nz+1, np.int64)
    def rng(k):
        r = w[k]+1.
        return max(int((min(P[k, 0], Q[k, 0])-r-x0)/cell), 0), min(int((max(P[k, 0], Q[k, 0])+r-x0)/cell), nx-1), max(int((min(P[k, 1], Q[k, 1])-r-z0)/cell), 0), min(int((max(P[k, 1], Q[k, 1])+r-z0)/cell), nz-1)
    for k in range(n):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(n):
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for k in range(n):       # middle of k against every deck o that passes over or beside it
        if f[k] == 2: continue
        L = np.hypot(Q[k, 0]-P[k, 0], Q[k, 1]-P[k, 1]); m = max(1, int(L/6))
        for q in range(m):
            t = (q+.5)/m; x = P[k, 0]+(Q[k, 0]-P[k, 0])*t; z = P[k, 1]+(Q[k, 1]-P[k, 1])*t; y = hp[k]+(hq[k]-hp[k])*t; g = int((z-z0)/cell)*nx+int((x-x0)/cell)
            for v in range(cnt[g], cnt[g+1]):
                o = items[v]
                if o == k or f[o] != 1: continue
                rx = Q[o, 0]-P[o, 0]; rz = Q[o, 1]-P[o, 1]; l2 = rx*rx+rz*rz+1e-9; e = ((x-P[o, 0])*rx+(z-P[o, 1])*rz)/l2
                if e < 0 or e > 1: continue
                d = np.hypot(x-P[o, 0]-rx*e, z-P[o, 1]-rz*e)
                if d > w[o]+.35+1.7: continue
                dy = hp[o]+(hq[o]-hp[o])*e-y
                if .3 < dy < 3.6: out.append((float(k), float(o), t, e, dy, d, abs((Q[k, 0]-P[k, 0])*rx+(Q[k, 1]-P[k, 1])*rz)/max(L, .01)/np.sqrt(l2)))
    return out
x0, z0 = co.min(0)-20; nx, nz = ((co.max(0)-co.min(0)+40)/32).astype(int)+1
R = np.array(run(P, Q, hp, hq, a_, b_, hw, f, 32., x0, z0, nx, nz)); k, o = R[:, 0].astype(int), R[:, 1].astype(int); dy, cs = R[:, 4], R[:, 6]; print('samples of 6 m with a deck .3 to 3.6 m above the middle of the road:', len(R))
par = cs > .8
for nm, m in (('side by side', par), ('across', ~par)):
    print(nm, int(m.sum()), 'step .3-1.2:', int((m & (dy < 1.2)).sum()), '1.2-2.6:', int((m & (dy >= 1.2) & (dy < 2.6)).sum())); K = {}
    for a, b, q in zip(np.nonzero(m)[0], k[m], o[m]): t = (f'under c{c[b]}f{f[b]} lev{lev[b]}', f'deck c{c[q]} lev{lev[q]}'); K.setdefault(t, []).append(a)
    for t, l in sorted(K.items(), key=lambda v: -len(v[1]))[:14]: i = l[len(l)//2]; print('   ', t, len(l), 'e.g.', np.round(P[k[i]]+(Q[k[i]]-P[k[i]])*R[i, 2]).tolist(), 'dy', round(dy[i], 1))
