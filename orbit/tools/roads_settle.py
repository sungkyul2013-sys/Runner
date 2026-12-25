"""last word on the heights of all roads: wherever two of them share a place they are either one surface or one is well above the other.
python3 roads_settle.py state.npz   runs it alone on the state roads_build.py writes with DUMP=state.npz"""
import sys, numpy as np, numba as nb, scipy.sparse as sp, scipy.sparse.linalg as spl
NEED = 5.4                                                                  # metres between two carriageways that cross
@nb.njit(cache=True)
def walk(n, u, v, d, ok, I, J, far):
    """metres along the roads from node I[m] to node J[m], at most `far`"""
    cnt = np.zeros(n+1, np.int64)
    for k in range(len(u)):
        if ok[k]: cnt[u[k]+1] += 1; cnt[v[k]+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); to = np.empty(cnt[-1], np.int64); ln = np.empty(cnt[-1])
    for k in range(len(u)):
        if ok[k]: to[fill[u[k]]] = v[k]; ln[fill[u[k]]] = d[k]; fill[u[k]] += 1; to[fill[v[k]]] = u[k]; ln[fill[v[k]]] = d[k]; fill[v[k]] += 1
    seen = np.full(n, -1, np.int64); D = np.empty(n); q = np.empty(400000, np.int64); out = np.full(len(I), 1e9)
    for m in range(len(I)):
        i = I[m]; h = 0; t = 1; q[0] = i; seen[i] = m; D[i] = 0
        while h < t and t < 399990:
            a = q[h]; h += 1
            for z in range(cnt[a], cnt[a+1]):
                b = to[z]; e = D[a]+ln[z]
                if e > far: continue
                if seen[b] != m or D[b] > e+.5: seen[b] = m; D[b] = e; q[t] = b; t += 1
        if seen[J[m]] == m: out[m] = D[J[m]]
    return out
@nb.njit(cache=True)
def touching(P, u, v, wid, lev, cell, x0, z0, nx, nz):
    """centre lines that cross, whatever their levels: (piece, t, other piece, t)"""
    ns = len(u); cnt = np.zeros(nx*nz+1, np.int64)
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
        a, b, c, d = rng(k); p = P[u[k]]; r = P[v[k]]-p
        for j in range(c, d+1):
            for i in range(a, b+1):
                for z in range(cnt[j*nx+i], cnt[j*nx+i+1]):
                    o = items[z]
                    if o <= k or lev[o] != lev[k] or lev[k] < 1 or u[o] == u[k] or u[o] == v[k] or v[o] == u[k] or v[o] == v[k]: continue
                    q = P[u[o]]; s = P[v[o]]-q; den = r[0]*s[1]-r[1]*s[0]
                    if abs(den) < 1e-9: continue
                    w = q-p; t = (w[0]*s[1]-w[1]*s[0])/den; e = (w[0]*r[1]-w[1]*r[0])/den
                    if t < 0 or t > 1 or e < 0 or e > 1: continue
                    if int((p[0]+r[0]*t-x0)/cell) != i or int((p[1]+r[1]*t-z0)/cell) != j: continue
                    out.append((float(k), t, float(o), e))
    return out
@nb.njit(cache=True)
def edgeways(P, u, v, wid, sel, vw, cell, x0, z0, nx, nz):
    """end nodes that lie on the carriageway of a road they do not belong to: (node, piece, t, metres inside)"""
    ns = len(u); cnt = np.zeros(nx*nz+1, np.int64)
    def rng(k):
        a = P[u[k]]; b = P[v[k]]; w = wid[k]+8.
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
        i = sel[q]; p = P[i]; g = int((p[1]-z0)/cell)*nx+int((p[0]-x0)/cell)
        for z in range(cnt[g], cnt[g+1]):
            k = items[z]
            if u[k] == i or v[k] == i: continue
            a = P[u[k]]; r = P[v[k]]-a; l2 = r[0]*r[0]+r[1]*r[1]+1e-9; t = ((p[0]-a[0])*r[0]+(p[1]-a[1])*r[1])/l2
            if t < 0 or t > 1: continue
            dx = p[0]-a[0]-r[0]*t; dz = p[1]-a[1]-r[1]*t; ov = wid[k]+vw[i]*.7-np.sqrt(dx*dx+dz*dz)
            if ov > .3: out.append((float(i), float(k), t, ov))
    return out
def settle(S, log, rounds=18):
    X, su, sv, sd, vf, vc, h, G, ok_, SB, C1, C2, C3, hwv, sl, fixed, ss, vfs = (S[k] for k in ('X', 'su', 'sv', 'sd', 'vf', 'vc', 'h', 'G', 'ok_', 'SB', 'C1', 'C2', 'C3', 'hwv', 'sl', 'fixed', 'ss', 'flag')); se = S['se']; vfs = vfs[se]; NV = len(X); h = h.copy(); x0, z0 = X.min(0)-20; nx, nz = ((X.max(0)-X.min(0)+40)/48).astype(int)+1; w = hwv[se]; vw = np.zeros(NV); np.maximum.at(vw, su, w); np.maximum.at(vw, sv, w)
    # ---- all pairs as point A on piece a and point B on piece b; a single node is a piece's end
    one = np.full(NV, -1); one[su] = np.arange(len(su)); two = np.full(NV, -1); two[sv] = np.arange(len(sv)); seg = np.where(one >= 0, one, two); at = np.where(one >= 0, 0., 1.)
    def P(a, ta, b, tb, kind, wt): return np.column_stack([a, ta, b, tb, np.full(len(a), kind), wt])
    n1 = SB[:, 0].astype(int); L = [P(seg[n1], at[n1], SB[:, 1], SB[:, 2], 0, SB[:, 3])]
    L.append(P(C1[:, 0], C1[:, 1], C1[:, 2], C1[:, 3], 1, np.ones(len(C1)))); L.append(P(C2[:, 0], C2[:, 1], C2[:, 2], C2[:, 3], 1, np.ones(len(C2)))); n3 = C3[:, 0].astype(int); L.append(P(seg[n3], at[n3], C3[:, 1], C3[:, 2], 1, np.full(len(C3), .6)))
    T = np.array(touching(X, su, sv, w, sl, 48., x0, z0, nx, nz)); hA = lambda a, t: h[su[a.astype(int)]]*(1-t)+h[sv[a.astype(int)]]*t
    dy = hA(T[:, 0], T[:, 1])-hA(T[:, 2], T[:, 3]); far = np.abs(dy) > 2.6; T1 = np.where((dy > 0)[:, None], T, T[:, [2, 3, 0, 1]]); L.append(P(T1[far, 0], T1[far, 1], T1[far, 2], T1[far, 3], 1, np.ones(far.sum()))); L.append(P(T[~far, 0], T[~far, 1], T[~far, 2], T[~far, 3], 0, np.ones((~far).sum()))); log('decks of one storey that cross', len(T), 'kept apart', int(far.sum()))
    deg = np.bincount(np.concatenate([su, sv]), minlength=NV); known = np.unique(np.concatenate([SB[:, 0]*len(su)+SB[:, 1], C3[:, 0]*len(su)+C3[:, 1]]).astype(np.int64)); E = np.array(edgeways(X, su, sv, w, np.nonzero(vf != 2)[0], vw, 48., x0, z0, nx, nz)); E = E[(vf[E[:, 0].astype(int)] != 2) & ok_[E[:, 1].astype(int)]]; key = (E[:, 0]*len(su)+E[:, 1]).astype(np.int64); E = E[~np.isin(key, known)]
    e0 = E[:, 0].astype(int); dy = h[e0]-hA(E[:, 1], E[:, 2]); up = np.abs(dy) > 2.6; a, ta, b, tb = seg[e0], at[e0], E[:, 1], E[:, 2]; hi_ = dy > 0; Q = np.where(hi_[:, None], np.column_stack([a, ta, b, tb]), np.column_stack([b, tb, a, ta])); L.append(P(Q[up, 0], Q[up, 1], Q[up, 2], Q[up, 3], 1, np.full(up.sum(), .6))); L.append(P(a[~up], ta[~up], b[~up], tb[~up], 0, np.minimum(E[~up, 3]/1.6, 1.))); log('ends on a strange carriageway', len(E), 'kept apart', int(up.sum()))
    R = np.concatenate(L); a, b = R[:, 0].astype(int), R[:, 2].astype(int); kind = R[:, 4].astype(int); ta, tb, wt = R[:, 1], R[:, 3], R[:, 5]
    # ---- where the two roads meet a few steps further on there is no room to climb: such places become one surface
    gap = lambda: hA(R[:, 0], ta)-hA(R[:, 2], tb)
    g0 = gap(); bad = np.nonzero((kind == 1) & (g0 < NEED-.3))[0]; I = np.where(ta[bad] < .5, su[a[bad]], sv[a[bad]]); J = np.where(tb[bad] < .5, su[b[bad]], sv[b[bad]]); dn = walk(NV, su, sv, sd, np.ones(len(su), bool), I, J, 240.); room = dn*.075*2/2; low = (dn < 1e8) & (np.maximum(g0[bad], 0)+room < NEED-1.2) & (g0[bad] < 2.4); kind[bad[low]] = 0; log('pairs', len(R), 'too low', len(bad), 'of them joined within 240 m', int((dn < 1e8).sum()), 'no room to climb, made level', int(low.sum()))
    ell = np.where(vf >= 1, 170., np.where(vc <= 2, 110., 60.)); seglen = np.zeros(NV); np.add.at(seglen, su, sd/2); np.add.at(seglen, sv, sd/2); on = (kind == 0) & (np.abs(g0) < 4.6); na = [su[a], sv[a], su[b], sv[b]]
    # steepest a road may be: what the class allows, or the hill it lies on
    cl = S['cls'][se]; lk = S['link'][se] > 0; smax = np.array([.065, .075, .09, .105, .12, .15, .17])[cl]+np.where(lk, .03, 0.); nat = np.abs(S['gs'][su]-S['gs'][sv])/np.maximum(sd, .5)+.012; smax = np.where(vfs == 0, np.maximum(smax, np.minimum(nat, ss)), smax); RHO = 30.; sgn = np.ones(len(R))                            # +1: the first road of the pair is the upper one
    for it in range(rounds):
        if 3 <= it < 15:                                                      # meant to be one surface, but other roads pull them far apart: then really apart. Nothing stays in between
            g = gap(); z = (kind == 0) & (np.abs(g) < NEED) & (np.abs(g) > 2.4) & (on if it > 9 else True); kind[z] = 1; sgn[z] = np.sign(g[z]); q = (kind == 0) & ~on & (np.abs(g) <= 2.4); on |= q; log('  one surface given up, kept apart', int(z.sum()), 'new on one surface', int(q.sum()))
        if it in (9, 13):                                                     # what cannot be kept apart lies on one level, so that nobody runs into the edge of a deck
            g = gap()*sgn; z = (kind == 1) & (g < 3.2) & (g > -3.2); kind[z] = 0; on |= z; log('  made level after all', int(z.sum()))
        if it == 15: g = gap(); z = (kind == 0) & on & (np.abs(g) > .5); on &= ~z; kind[z] = 2; log('  let go', int(z.sum()))
        g = gap(); on |= (kind == 0) & (np.abs(g) < 1.4); u_ = g*sgn; on |= (kind == 1) & (u_ < NEED-.05) & (u_ > -7.); need = np.where(kind == 0, 0., NEED*sgn)-g; free = (kind == 1) & (u_ > NEED+.4); hot = on & (np.abs(need) > .06) & ~free; on &= ~free
        dh = h[su]-h[sv]; lim = smax*sd+.03; ex = np.where(vfs == 2, 0., np.sign(dh)*np.maximum(np.abs(dh)-lim, 0)); steep = np.abs(ex) > .04
        act = np.zeros(NV, bool); act[su[steep]] = True; act[sv[steep]] = True
        for k in na: act[k[hot]] = True
        for r_ in range(30):                                                 # everything within reach of a change, neighbours on the same surface included
            z = act[su] | act[sv]; act[su[z]] = True; act[sv[z]] = True
            if r_ in (4, 12):
                z = on & (act[na[0]] | act[na[1]] | act[na[2]] | act[na[3]])
                for k in na: act[k[z]] = True
        n = np.nonzero(act)[0]; N = len(n); ix = np.full(NV, N); ix[n] = np.arange(N); z = act[su] | act[sv]; A, B, c = ix[su[z]], ix[sv[z]], 1/np.maximum(sd[z], .5); st_ = np.abs(dh[z]) > lim[z]*.9; c = c*np.where(st_, RHO, 1.); q = np.nonzero(on & (act[na[0]] | act[na[1]] | act[na[2]] | act[na[3]]))[0]
        dia = np.append(np.maximum(seglen[n], 2.)/ell[n]**2+1e-9+np.where(fixed[n] & (vf[n] == 1), 4., 0.), 1.); rows = [A, B, A, B, np.arange(N+1)]; cols = [A, B, B, A, np.arange(N+1)]; val = [c, c, -c, -c, dia]; mu = .9*wt[q]; rhs = np.zeros(N+1); np.add.at(rhs, A, -c*ex[z]); np.add.at(rhs, B, c*ex[z])
        F = [(ix[na[0][q]], 1-ta[q]), (ix[na[1][q]], ta[q]), (ix[na[2][q]], -(1-tb[q])), (ix[na[3][q]], -tb[q])]
        for p1, c1 in F:
            np.add.at(rhs, p1, mu*c1*need[q])
            for p2, c2 in F: rows.append(p1); cols.append(p2); val.append(mu*c1*c2)
        rows, cols, val = np.concatenate(rows), np.concatenate(cols), np.concatenate(val); z = (rows < N) & (cols < N); M = sp.csr_matrix((val[z], (rows[z], cols[z])), shape=(N, N)); x, info = spl.cg(M, rhs[:N], rtol=1e-5, maxiter=1500, M=sp.diags(1/M.diagonal())); h[n] += x; g = gap()*sgn; k1 = kind == 1
        dh = h[su]-h[sv]; ov_ = np.abs(dh)-smax*sd; m_ = vfs != 2; log('settle', it, 'roads', N, 'too steep', int((m_ & (ov_ > .1)).sum()), 'worst', np.round(np.percentile(ov_[m_], [99.9, 99.99, 100]), 2).tolist(), 'pairs', len(q), 'cg', info, 'moved pct', np.round(np.percentile(np.abs(x), [50, 90, 99, 100]), 2).tolist(), 'level pairs off pct', np.round(np.percentile(np.abs(g[~k1 & on]), [90, 99, 99.9, 100]), 2).tolist(), 'crossings in the way (< 3.6 m)', int((k1 & (g < 3.6) & (g > -7)).sum()), '< 4.6', int((k1 & (g < 4.6) & (g > -7)).sum()))
    sx = np.abs(h[su]-h[sv])/np.maximum(sd, .5); log('slopes pct 99, 99.9, max', np.round(np.percentile(sx[sd > 6], [99, 99.9, 100]), 3).tolist(), 'ground roads above/below the land pct', np.round(np.percentile((h-G)[vf == 0], [.01, .1, 1, 99, 99.9, 99.99]), 1).tolist())
    S['pairs'] = np.column_stack([R, gap()*sgn, kind, X[su[a]]*(1-ta[:, None])+X[sv[a]]*ta[:, None]]); return h
if __name__ == '__main__':
    import time; t0 = time.time(); S = dict(np.load(sys.argv[1]))
    if len(sys.argv) > 2: Z = np.load(sys.argv[2]); S['h'] = S['h'].copy(); S['h'][Z['vid']] = Z['h']
    h = settle(S, lambda *m: print(f'{time.time()-t0:5.0f}s', *m, flush=True)); np.savez(sys.argv[1].replace('.npz', '_out.npz'), h=h, pairs=S['pairs'])
