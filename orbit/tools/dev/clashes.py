"""where does the surface of one road stand in the lane of another? python3 clashes.py net.npz [out.npy]
samples every 4 m on the middle and both halves of every road that is not in a tunnel; counts other surfaces .12 to 3.8 m above"""
import sys, numpy as np, numba as nb
sys.path.insert(0, '/home/user/Runner/orbit/tools')
from roads_pack import half
Z = np.load(sys.argv[1]); co, off, vid, h, g, A, deg = Z['co'], Z['off'], Z['vid'], Z['h'].astype(float), Z['g'], Z['A'], Z['deg']; ne = len(A); ix = np.repeat(np.arange(ne), np.diff(off)); s = np.nonzero(ix[1:] == ix[:-1])[0]; se = ix[s]
HW = np.array([half(a, b, l) for a, l, b in zip(A[:, 0], A[:, 1], A[:, 2])]); f = A[se, 3]; P, Q, hp, hq = co[s], co[s+1], h[s], h[s+1]; L = np.hypot(*(Q-P).T); cs = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(co, axis=0).T))]); s0 = cs[s]-cs[off[se]]; LE = (cs[off[1:]-1]-cs[off[:-1]])[se]; na, nb_ = vid[off[se]], vid[off[se+1]-1]
@nb.njit(cache=True)
def run(P, Q, hp, hq, w, f, se, L, cell, x0, z0, nx, nz):
    n = len(P); cnt = np.zeros(nx*nz+1, np.int64)
    def rng(k):
        r = w[k]
        return max(int((min(P[k, 0], Q[k, 0])-r-x0)/cell), 0), min(int((max(P[k, 0], Q[k, 0])+r-x0)/cell), nx-1), max(int((min(P[k, 1], Q[k, 1])-r-z0)/cell), 0), min(int((max(P[k, 1], Q[k, 1])+r-z0)/cell), nz-1)
    for k in range(n):
        if f[k] == 2: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(n):
        if f[k] == 2: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for k in range(n):
        if f[k] == 2 or L[k] < .05: continue
        m = max(1, int(L[k]/4)); ux = (Q[k, 0]-P[k, 0])/L[k]; uz = (Q[k, 1]-P[k, 1])/L[k]
        for q in range(m):
            t = (q+.5)/m
            for sd in (0., -.5, .5):
                x = P[k, 0]+(Q[k, 0]-P[k, 0])*t-uz*w[k]*sd; z = P[k, 1]+(Q[k, 1]-P[k, 1])*t+ux*w[k]*sd; y = hp[k]+(hq[k]-hp[k])*t; cx = int((x-x0)/cell); cz = int((z-z0)/cell)
                if cx < 0 or cz < 0 or cx >= nx or cz >= nz: continue
                G = cz*nx+cx
                for v in range(cnt[G], cnt[G+1]):
                    o = items[v]
                    if se[o] == se[k]: continue
                    rx = Q[o, 0]-P[o, 0]; rz = Q[o, 1]-P[o, 1]; l2 = rx*rx+rz*rz+1e-9; e = ((x-P[o, 0])*rx+(z-P[o, 1])*rz)/l2
                    if e < 0 or e > 1: continue
                    d = np.hypot(x-P[o, 0]-rx*e, z-P[o, 1]-rz*e)
                    if d > w[o]-.1: continue
                    dy = hp[o]+(hq[o]-hp[o])*e-y
                    if .12 < dy < 3.8: out.append((float(k), float(o), t, e, dy, d, abs(ux*rx+uz*rz)/np.sqrt(l2), sd))
    return out
x0, z0 = co.min(0)-20; nx, nz = ((co.max(0)-co.min(0)+40)/32).astype(int)+1
R = np.array(run(P, Q, hp, hq, HW[se], f, se, L, 32., x0, z0, nx, nz)); k, o = R[:, 0].astype(int), R[:, 1].astype(int); dy, cr, sd = R[:, 4], R[:, 6], R[:, 7]
sk = s0[k]+R[:, 2]*L[k]; so = s0[o]+R[:, 3]*L[o]; near = np.zeros(len(R), bool)
for a, ra in ((na[k], sk), (nb_[k], LE[k]-sk)):
    for b, rb in ((na[o], so), (nb_[o], LE[o]-so)): near |= (a == b) & (ra+rb < 60)
if __name__ == '__main__':
    print('samples', len(R), 'of which within 60 m of a common junction', int(near.sum()))
    for nm, M in (('no common junction', ~near), ('near a common junction', near)):
        for a, b in ((.12, .3), (.3, .6), (.6, 1.2), (1.2, 2.2), (2.2, 3.8)):
            m = M & (dy >= a) & (dy < b); print(f'  {nm} dy {a}-{b}: {int(m.sum())} (across {int((m & (cr < .85)).sum())}), pairs {len(np.unique(se[k[m]].astype(np.int64)*10**7+se[o[m]]))}')
        m = M & (dy > .3); K = {}
        for i in np.nonzero(m)[0]: a, b = se[k[i]], se[o[i]]; t = (f'c{A[a,0]}f{f[k[i]]}lev{A[a,4]}', f'c{A[b,0]}f{f[o[i]]}lev{A[b,4]}', 'across' if cr[i] < .85 else 'along'); K.setdefault((t[0][2:], t[1][2:], t[2]), []).append(i)
        for t, l in sorted(K.items(), key=lambda v: -len(v[1]))[:12]: i = l[len(l)//2]; print('     ', t, len(l), 'e.g.', np.round(P[k[i]]+(Q[k[i]]-P[k[i]])*R[i, 2]).astype(int).tolist(), 'dy', round(dy[i], 2))
    if len(sys.argv) > 2: np.save(sys.argv[2], np.column_stack([se[k], se[o], sk, so, dy, cr, sd, near, *(P[k]+(Q[k]-P[k])*R[:, 2:3]).T]))
