"""second look at the solved network: where a rising or falling road still hangs over the lanes of a parallel one, both give way sideways.
python3 roads_aside.py SRC  ->  SRC/aside.npz (a shift for every point), used by the next run of roads_build.py"""
import sys, os, numpy as np, numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roads_pack import half
SRC = sys.argv[1]; Z = np.load(SRC+'/net.npz'); co, off, vid, h, A = Z['co'], Z['off'], Z['vid'], Z['h'].astype(float), Z['A']
ix = np.repeat(np.arange(len(A)), np.diff(off)); s = np.nonzero(ix[1:] == ix[:-1])[0]; se = ix[s]; NV = int(vid.max())+1; X = np.zeros((NV, 2)); X[vid] = co; H = np.zeros(NV); H[vid] = h; u, v = vid[s], vid[s+1]
c, link, one, f = A[se, 0], A[se, 1], A[se, 2], A[se, 3]; hw = np.array([half(a, b, l) for a, l, b in zip(A[:, 0], A[:, 1], A[:, 2])])[se]; sd = np.maximum(np.hypot(*(X[v]-X[u]).T), .05)
old = np.load(SRC+'/aside.npz')['M'] if os.path.exists(SRC+'/aside.npz') else None
if old is None or len(old) != NV: old = np.zeros((NV, 2))
@nb.njit(cache=True)
def find(X, H, u, v, w, f, cell, x0, z0, nx, nz):
    n = len(u); cnt = np.zeros(nx*nz+1, np.int64)
    def rng(k):
        r = w[k]+9.; a = X[u[k]]; b = X[v[k]]
        return max(int((min(a[0], b[0])-r-x0)/cell), 0), min(int((max(a[0], b[0])+r-x0)/cell), nx-1), max(int((min(a[1], b[1])-r-z0)/cell), 0), min(int((max(a[1], b[1])+r-z0)/cell), nz-1)
    for k in range(n):
        if f[k] != 1: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): cnt[j*nx+i+1] += 1
    cnt = np.cumsum(cnt); fill = cnt[:-1].copy(); items = np.empty(cnt[-1], np.int32)
    for k in range(n):
        if f[k] != 1: continue
        a, b, c, d = rng(k)
        for j in range(c, d+1):
            for i in range(a, b+1): items[fill[j*nx+i]] = k; fill[j*nx+i] += 1
    out = []
    for k in range(n):
        if f[k] == 2: continue
        P = X[u[k]]; Q = X[v[k]]; L = np.hypot(Q[0]-P[0], Q[1]-P[1]); m = max(1, int(L/6))
        for q in range(m):
            t = (q+.5)/m; x = P[0]+(Q[0]-P[0])*t; z = P[1]+(Q[1]-P[1])*t; y = H[u[k]]+(H[v[k]]-H[u[k]])*t; g = int((z-z0)/cell)*nx+int((x-x0)/cell)
            for r in range(cnt[g], cnt[g+1]):
                o = items[r]
                if o == k or u[o] == u[k] or u[o] == v[k] or v[o] == u[k] or v[o] == v[k]: continue
                a = X[u[o]]; b = X[v[o]]; rx = b[0]-a[0]; rz = b[1]-a[1]; l2 = rx*rx+rz*rz+1e-9; e = ((x-a[0])*rx+(z-a[1])*rz)/l2
                if e < 0 or e > 1: continue
                d = np.hypot(x-a[0]-rx*e, z-a[1]-rz*e)
                if d > w[o]+w[k]+.5: continue
                dy = H[u[o]]+(H[v[o]]-H[u[o]])*e-y
                if not .3 < dy < 4.2: continue
                if abs((Q[0]-P[0])*rx+(Q[1]-P[1])*rz)/max(L, .01)/np.sqrt(l2) < .8: continue
                out.append((float(k), float(o), t, e, dy, d))
    return out
@nb.njit(cache=True)
def push(X, u, v, sd, w, K, O, T, E, M0, it, fade, most):
    n = len(X); M = np.zeros((n, 2)); Q = np.zeros(n); ln = np.zeros(n)
    for s in range(len(u)): c = 1/max(sd[s], 3.); Q[u[s]] += c; Q[v[s]] += c; ln[u[s]] += sd[s]*.5; ln[v[s]] += sd[s]*.5
    Q += ln/fade**2
    for r in range(it):
        F = np.zeros((n, 2)); W = np.zeros(n)
        for m in range(len(K)):
            k = K[m]; o = O[m]; t = T[m]; e = E[m]; a, b, c, d = u[k], v[k], u[o], v[o]
            rx = X[d, 0]-X[c, 0]; rz = X[d, 1]-X[c, 1]; L = np.sqrt(rx*rx+rz*rz)+1e-9; nx = -rz/L; nz = rx/L
            s0 = (X[a, 0]*(1-t)+X[b, 0]*t-X[c, 0]*(1-e)-X[d, 0]*e)*nx+(X[a, 1]*(1-t)+X[b, 1]*t-X[c, 1]*(1-e)-X[d, 1]*e)*nz; sg = 1. if s0 >= 0 else -1.
            now = s0+(M[a, 0]*(1-t)+M[b, 0]*t-M[c, 0]*(1-e)-M[d, 0]*e)*nx+(M[a, 1]*(1-t)+M[b, 1]*t-M[c, 1]*(1-e)-M[d, 1]*e)*nz; need = w[k]+w[o]+.6-sg*now
            if need <= 0: continue
            dx = sg*nx*need*.5; dz = sg*nz*need*.5
            F[a, 0] += dx*(1-t); F[a, 1] += dz*(1-t); W[a] += 1-t; F[b, 0] += dx*t; F[b, 1] += dz*t; W[b] += t; F[c, 0] -= dx*(1-e); F[c, 1] -= dz*(1-e); W[c] += 1-e; F[d, 0] -= dx*e; F[d, 1] -= dz*e; W[d] += e
        for i in range(n):
            if W[i] > 1e-3: M[i, 0] += F[i, 0]/max(W[i], .3)*.7; M[i, 1] += F[i, 1]/max(W[i], .3)*.7
        R = np.zeros((n, 2))
        for s in range(len(u)): c = 1/max(sd[s], 3.); a = u[s]; b = v[s]; R[a, 0] += M[b, 0]*c; R[a, 1] += M[b, 1]*c; R[b, 0] += M[a, 0]*c; R[b, 1] += M[a, 1]*c
        for i in range(n):
            if Q[i] <= 0: continue
            p = .25 if W[i] > 1e-3 else .8; M[i, 0] = M[i, 0]*(1-p)+R[i, 0]/Q[i]*p; M[i, 1] = M[i, 1]*(1-p)+R[i, 1]/Q[i]*p; x = M[i, 0]+M0[i, 0]; z = M[i, 1]+M0[i, 1]; l = np.sqrt(x*x+z*z)
            if l > most: M[i, 0] = x*most/l-M0[i, 0]; M[i, 1] = z*most/l-M0[i, 1]
    return M
x0, z0 = X.min(0)-20; nx, nz = ((X.max(0)-X.min(0)+40)/48).astype(int)+1
R = np.array(find(X, H, u, v, hw, f, 48., x0, z0, nx, nz)); K, O = R[:, 0].astype(np.int64), R[:, 1].astype(np.int64); need = hw[K]+hw[O]+.6-R[:, 5]; print('places of 6 m where a parallel road hangs over another:', len(R), 'overlap pct', np.round(np.percentile(need, [10, 50, 90, 100]), 1).tolist())
side = R[:, 5] > (hw[K]+hw[O])*.28; print('beside each other', int(side.sum()), 'right on top', int((~side).sum())); K, O, T, E = K[side], O[side], R[side, 2], R[side, 3]
M = push(X, u, v, sd, hw, K, O, T, E, old, 220, 70., 4.5); l = np.hypot(*M.T); print('points moved more than .1 m', int((l > .1).sum()), 'pct of those', np.round(np.percentile(l[l > .1], [50, 90, 100]), 2).tolist())
Y = X+M; S = np.array(find(Y, H, u, v, hw, f, 48., x0, z0, nx, nz)); print('left with the same heights', len(S), 'overlap pct', np.round(np.percentile((hw[S[:, 0].astype(int)]+hw[S[:, 1].astype(int)]+.6-S[:, 5]), [10, 50, 90]), 1).tolist())
np.savez(SRC+'/aside.npz', M=old+M)
