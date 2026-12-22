"""Mesh helpers shared by the performance and render scripts (numpy / scipy only)."""
import numpy as np, scipy.sparse as sp


def subdivide(quads, n, uv=None):
    """One Catmull-Clark step. Returns (M, quads2, uv2, parent_face); new_verts = M @ verts."""
    Q = np.asarray(quads, np.int64); F = len(Q)
    a = Q.reshape(-1); b = np.roll(Q, -1, 1).reshape(-1); f = np.repeat(np.arange(F), 4)
    key = np.minimum(a, b) * n + np.maximum(a, b)
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); E = len(uk)
    e0, e1 = uk // n, uk % n
    fp = sp.csr_matrix((np.full(4 * F, .25), (f, a)), (F, n))
    inc = sp.csr_matrix((np.ones(4 * F), (inv, f)), (E, F))                      # edge -> faces
    mid = sp.csr_matrix((np.full(2 * E, .5), (np.r_[np.arange(E)] .repeat(2), np.c_[e0, e1].reshape(-1))), (E, n))
    inner = cnt == 2
    ep = sp.diags(np.where(inner, .5, 1.)) @ mid + sp.diags(np.where(inner, .25, 0.)) @ inc @ fp
    # vertices
    val = np.bincount(np.r_[e0, e1], minlength=n).astype(float)
    bval = np.bincount(np.r_[e0[~inner], e1[~inner]], minlength=n)
    onb = bval > 0; lone = val == 0
    vf = sp.csr_matrix((np.ones(4 * F), (a, f)), (n, F)); nf = np.maximum(np.asarray(vf.sum(1)).ravel(), 1)
    Fav = sp.diags(1 / nf) @ vf @ fp
    ve = sp.csr_matrix((np.ones(2 * E), (np.r_[e0, e1], np.r_[np.arange(E), np.arange(E)])), (n, E))
    Rav = sp.diags(1 / np.maximum(val, 1)) @ ve @ mid
    I = sp.identity(n, format='csr'); k = np.maximum(val, 1)
    vi = sp.diags(1 / k) @ Fav + sp.diags(2 / k) @ Rav + sp.diags((k - 3) / k) @ I
    be = sp.csr_matrix((np.ones(2 * (~inner).sum()), (np.r_[e0[~inner], e1[~inner]], np.r_[e1[~inner], e0[~inner]])), (n, n))
    vb = .75 * I + .125 * be
    corner = bval > 2
    vp = sp.diags(((~onb) & (~lone)).astype(float)) @ vi + sp.diags((onb & ~corner).astype(float)) @ vb + sp.diags((lone | corner).astype(float)) @ I
    M = sp.vstack([vp, ep, fp]).tocsr()
    ei = inv.reshape(F, 4) + n; fc = np.arange(F) + n + E
    q2 = np.stack([np.stack([Q[:, i], ei[:, i], fc, ei[:, (i - 1) % 4]], 1) for i in range(4)], 1).reshape(-1, 4)
    uv2 = None
    if uv is not None:
        m = .5 * (uv + np.roll(uv, -1, 1)); c = uv.mean(1)
        uv2 = np.stack([np.stack([uv[:, i], m[:, i], c, m[:, (i - 1) % 4]], 1) for i in range(4)], 1).reshape(-1, 4, 2)
    return M, q2, uv2, np.repeat(np.arange(F), 4)


def compact(quads, uv, keep):
    """Keep a subset of faces; returns (quads, uv, original vertex ids)."""
    q = quads[keep]; ids = np.unique(q); re = np.full(quads.max() + 1, -1); re[ids] = np.arange(len(ids))
    return re[q], uv[keep], ids


def normals(V, quads):
    a, b, c, d = (V[quads[:, i]] for i in range(4)); n = np.cross(c - a, d - b)
    N = np.zeros_like(V)
    for i in range(4): np.add.at(N, quads[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def loops(edges):
    """Chain undirected edges into ordered vertex loops / paths."""
    adj = {}
    for a, b in edges: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, out = set(), []
    starts = [v for v in adj if len(adj[v]) == 1] + list(adj)
    for s in starts:
        if s in seen: continue
        path = [s]; seen.add(s)
        while True:
            nx = [w for w in adj[path[-1]] if w not in seen]
            if not nx: break
            path.append(nx[0]); seen.add(nx[0])
        out.append((path, path[0] in adj[path[-1]] and len(path) > 2))
    return out
