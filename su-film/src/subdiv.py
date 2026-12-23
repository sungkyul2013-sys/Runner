"""Loop subdivision as one sparse matrix, and a thick shell with a turned hem around the open edges."""
import numpy as np, scipy.sparse as sp


def loop(T, n):
    E = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1); U, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); f = len(T); opp = np.r_[T[:, 2], T[:, 0], T[:, 1]]; m = len(U); bd = cnt == 1; R, C, V = [], [], []
    def put(r, c, v): R.append(r); C.append(c); V.append(np.broadcast_to(v, np.shape(r)))
    r = n + np.arange(m); put(r, U[:, 0], np.where(bd, .5, .375)); put(r, U[:, 1], np.where(bd, .5, .375)); k = ~bd[inv]; put(n + inv[k], opp[k], .125); vb = np.zeros(n, bool); vb[U[bd].ravel()] = True; i = np.r_[U[:, 0], U[:, 1]]; j = np.r_[U[:, 1], U[:, 0]]; eb = np.r_[bd, bd]; val = np.bincount(i, minlength=n); beta = (.625 - (.375 + .25 * np.cos(2 * np.pi / np.maximum(val, 1))) ** 2) / np.maximum(val, 1); s = ~vb[i]; put(i[s], j[s], beta[i[s]]); q = vb[i] & eb; put(i[q], j[q], .125); a = np.arange(n); nb = np.bincount(i[eb], minlength=n); put(a, a, np.where(vb, 1 - .125 * nb, 1 - val * beta)); S = sp.csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), (n + m, n)); e = n + inv.reshape(3, f).T; T2 = np.r_[np.c_[T[:, 0], e[:, 0], e[:, 2]], np.c_[e[:, 0], T[:, 1], e[:, 1]], np.c_[e[:, 2], e[:, 1], T[:, 2]], e]; return S, T2


def corners(uv):
    """Corner UVs (f, 3, 2) of the subdivided triangles, same order as loop()."""
    a, b, c = uv[:, 0], uv[:, 1], uv[:, 2]; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2; return np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])


def normals(X, T): f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), minlength=len(X)) for k in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-14)


class Shell:
    """T: triangles, uv: (f, 3, 2) corner UVs. thick: metres per vertex of the fine mesh."""
    def __init__(s, T, uv, n, levels=1):
        S = sp.identity(n, format='csr')
        for _ in range(levels): A, T = loop(T, S.shape[0]); S = A @ S; uv = corners(uv)
        s.S, s.T, s.n = S.tocsr(), T, S.shape[0]; e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; k = np.sort(e, 1); _, i, c = np.unique(k, axis=0, return_index=True, return_counts=True); s.b = e[i[c == 1]]; b = s.b; n = s.n; s.F = np.r_[T, T[:, ::-1] + n, np.c_[b[:, 1], b[:, 0], b[:, 0] + n], np.c_[b[:, 1], b[:, 0] + n, b[:, 1] + n]]; cu = np.zeros((n, 2)); cu[T.ravel()] = uv.reshape(-1, 2); r = np.r_[np.stack([cu[b[:, 1]], cu[b[:, 0]], cu[b[:, 0]]], 1), np.stack([cu[b[:, 1]], cu[b[:, 0]], cu[b[:, 1]]], 1)]; s.uv = np.concatenate([uv, uv[:, ::-1], r]); s.th = np.full(n, .0045)
        import scipy.sparse.csgraph as g
        ei = np.unique(k, axis=0); s.edges = ei; s.hem = None
    def rim_distance(s, X, reach=.05):
        import scipy.sparse.csgraph as g
        L = np.linalg.norm(X[s.edges[:, 0]] - X[s.edges[:, 1]], axis=1); A = sp.csr_matrix((L, (s.edges[:, 0], s.edges[:, 1])), (s.n, s.n)); return g.dijkstra(A, directed=False, indices=np.unique(s.b), limit=reach, min_only=True)
    def __call__(s, X): Y = s.S @ X; N = normals(Y, s.T); h = s.th[:, None] / 2; return np.r_[Y + N * h, Y - N * h], Y, N
