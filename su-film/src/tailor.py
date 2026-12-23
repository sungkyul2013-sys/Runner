"""A cutting table: flat pattern pieces with named edges, sewn edge to edge into one mesh that remembers its cut lengths.

Pieces are drawn in metres. y is the height at which the cloth hangs on the standing man, x runs sideways from his middle, so the
patterns can be read like the ones pinned to a tailor's wall. Every triangle keeps the flat coordinates of its corners: that is what the
solver holds on to (drape.py) and what the weave, the stitching and the pockets are drawn on."""
import numpy as np, cv2
from numba import njit
from scipy.spatial import Delaunay, cKDTree
import drape

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
length = lambda P: float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def line(*p): return np.array(p, float)


def curve(*p, n=14):
    """Smooth line through the points (Catmull-Rom)."""
    p = np.array(p, float); q = np.r_[[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]; t = np.linspace(0, 1, n, endpoint=False)[:, None]; out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])]; return np.r_[np.concatenate(out), p[-1:]]


def spread(P, n):
    """n + 1 points at equal steps along a polyline."""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, l[-1], n + 1); return np.stack([np.interp(t, l, P[:, k]) for k in (0, 1)], 1)


mirror = lambda P: (np.asarray(P) * [-1, 1])[::-1]


class Piece:
    """edges: [(name, polyline), ...] once round, each starting where the last one ended. place(xy) -> 3-D start positions.
    out: +1 if the outside faces the viewer when the piece lies on the table, -1 for the mirrored half."""
    def __init__(s, name, edges, place, out=1): s.name, s.edges, s.place, s.out = name, edges, place, out


class Garment:
    def __init__(s, pieces, seams, H, scale=None, grain=None):
        """seams: ((piece, edge), (piece, edge), reversed). scale(piece, x, y) -> (sx, sy): cloth taken in by belts, cuffs and gathers."""
        s.H = H; s.pieces = pieces; s.names = [p.name for p in pieces]; cnt = {(p.name, e): max(1, int(round(length(P) / H))) for p in pieces for e, P in p.edges}; L = {(p.name, e): length(P) for p in pieces for e, P in p.edges}
        for a, b, _ in seams: cnt[a] = cnt[b] = max(1, int(round((L[a] + L[b]) / 2 / H)))
        P, T, X, pid, look = [], [], [], [], {}; n0 = 0; s.edge_len = L; s.poly = {}
        for k, p in enumerate(pieces):
            B, at = [], 0
            for e, q in p.edges: r = spread(q, cnt[p.name, e]); B.append(r[:-1]); look[p.name, e] = n0 + np.arange(at, at + len(r)); at += len(r) - 1
            B = np.concatenate(B);
            for e, _ in p.edges: look[p.name, e] = n0 + (look[p.name, e] - n0) % len(B)
            V, F = s.fill(B, H); s.poly[p.name] = B; a = V[F]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); F[(cr < 0) == (p.out > 0)] = F[(cr < 0) == (p.out > 0)][:, ::-1]; P.append(V); T.append(F + n0); X.append(p.place(V)); pid.append(np.full(len(F), k)); n0 += len(V)
        P, T, X, s.pid = np.concatenate(P), np.concatenate(T), np.concatenate(X), np.concatenate(pid); root = np.arange(n0)
        def find(i):
            while root[i] != i: root[i] = root[root[i]]; i = root[i]
            return i
        for a, b, rev in seams:
            for i, j in zip(look[a], look[b][::-1] if rev else look[b]): i, j = find(i), find(j); root[max(i, j)] = min(i, j)
        r = np.array([find(i) for i in range(n0)]); u, inv = np.unique(r, return_inverse=True); c = np.bincount(inv); s.X0 = np.stack([np.bincount(inv, X[:, k]) / c for k in range(3)], 1); s.cuv = P[T]; s.T = inv[T]; s.P = np.full((len(u), 2), np.nan); s.P[inv[::-1]] = P[::-1]; ok = (s.T[:, 0] != s.T[:, 1]) & (s.T[:, 1] != s.T[:, 2]) & (s.T[:, 0] != s.T[:, 2]); s.T, s.cuv, s.pid = s.T[ok], s.cuv[ok], s.pid[ok]; s.n = len(u); s.look = {k: inv[v] for k, v in look.items()}; vp = np.zeros(s.n, int); vp[s.T.ravel()] = np.repeat(s.pid, 3); s.vp = vp; s.sewn = [(s.look[a], a, b) for a, b, _ in seams]; s.scale = scale; s.grain = grain

    @staticmethod
    def fill(B, H):
        lo = B.min(0) - .02; f = 2500.; m = np.zeros((np.ceil((B.max(0) - lo + .02) * f).astype(int) + 1)[::-1], np.uint8); cv2.fillPoly(m, [np.round((B - lo) * f).astype(np.int32)], 1); d = cv2.distanceTransform(m, cv2.DIST_L2, 5) / f; hi = B.max(0); g = []
        for j in range(int((hi[1] - lo[1]) / (H * .866)) + 1): x = np.arange(lo[0] + (H / 2 if j % 2 else 0), hi[0], H); g.append(np.c_[x, np.full(len(x), lo[1] + j * H * .866)])
        g = np.concatenate(g); i = np.round((g - lo) * f).astype(int); i = np.clip(i, 0, np.array(m.shape[::-1]) - 1); g = g[d[i[:, 1], i[:, 0]] > H * .62]; V = np.r_[B, g]; T = Delaunay(V).simplices; c = np.round((V[T].mean(1) - lo) * f).astype(int); e = np.stack([np.linalg.norm(V[T[:, k]] - V[T[:, (k + 1) % 3]], axis=1) for k in range(3)], 1).max(1); a = V[T]; ar = np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])) / 2; return V, T[(m[c[:, 1], c[:, 0]] > 0) & (e < H * 2.4) & (ar > H * H * .02)]

    def finer(s):
        """The same garment with every triangle cut in four."""
        import copy
        q = copy.copy(s); E = np.sort(np.r_[s.T[:, [0, 1]], s.T[:, [1, 2]], s.T[:, [2, 0]]], 1); U, inv = np.unique(E, axis=0, return_inverse=True); f = len(s.T); e = s.n + inv.reshape(3, f).T; q.T = np.r_[np.c_[s.T[:, 0], e[:, 0], e[:, 2]], np.c_[e[:, 0], s.T[:, 1], e[:, 1]], np.c_[e[:, 2], e[:, 1], s.T[:, 2]], e]; a, b, c = s.cuv[:, 0], s.cuv[:, 1], s.cuv[:, 2]; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2; q.cuv = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]); q.pid = np.tile(s.pid, 4); q.n = s.n + len(U); q.H = s.H / 2; q.mid = U; q.X0 = np.r_[s.X0, (s.X0[U[:, 0]] + s.X0[U[:, 1]]) / 2]; q.vp = np.zeros(q.n, int); q.vp[q.T.ravel()] = np.repeat(q.pid, 3); q.P = np.zeros((q.n, 2)); q.P[q.T.ravel()] = q.cuv.reshape(-1, 2); return q

    def lift(s, X): return np.r_[X, (X[s.mid[:, 0]] + X[s.mid[:, 1]]) / 2]

    def rest(s, rough=0., seed=0):
        """Edges and hinges with the lengths they were cut to. rough: uneven growth of washed cotton (part of the length)."""
        T, c = s.T, s.cuv.copy(); f = len(T); d = np.stack([c[:, 1] - c[:, 0], c[:, 2] - c[:, 1], c[:, 0] - c[:, 2]], 1); m = np.stack([c[:, 1] + c[:, 0], c[:, 2] + c[:, 1], c[:, 0] + c[:, 2]], 1) / 2; sx = np.ones((f, 3)); sy = np.ones((f, 3))
        if s.scale is not None:
            for k, nm in enumerate(s.names):
                q = s.pid == k
                if q.any(): sx[q], sy[q] = s.scale(nm, m[q, :, 0], m[q, :, 1])
        if rough:
            r = np.random.default_rng(seed); K = r.normal(0, 1, (40, 2)) * 2 * np.pi / .055; a = r.uniform(0, 2 * np.pi, 40); w = np.sin(m @ K.T + a + (s.pid[:, None] * 1.7)[..., None]).sum(-1) / 20 ** .5; sx = sx * (1 + rough * w); w = np.sin(m[..., ::-1] @ K.T + a * 1.3 + (s.pid[:, None] * 2.3)[..., None]).sum(-1) / 20 ** .5; sy = sy * (1 + rough * .6 * w)
        l = np.sqrt((d[..., 0] * sx) ** 2 + (d[..., 1] * sy) ** 2); E = np.sort(np.stack([T, np.roll(T, -1, 1)], -1), -1).reshape(-1, 2); key = E[:, 0].astype(np.int64) * s.n + E[:, 1]; u, i, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True); L = np.bincount(inv, l.ravel()) / cnt; Ue = E[i]
        # facing pairs, unfolded flat: height above the shared edge on both sides and the offset along it
        o = np.stack([T[:, 2], T[:, 0], T[:, 1]], 1).ravel(); l0, l1, l2 = l[:, 0], l[:, 1], l[:, 2]; tri = lambda e, a, b: ((e ** 2 + a ** 2 - b ** 2) / (2 * e), None)
        al = np.stack([tri(l0, l2, l1)[0], tri(l1, l0, l2)[0], tri(l2, l1, l0)[0]], 1); side = np.stack([l2, l0, l1], 1); hh = np.sqrt(np.maximum(side ** 2 - al ** 2, 1e-12)); fwd = np.stack([T[:, 0] < T[:, 1], T[:, 1] < T[:, 2], T[:, 2] < T[:, 0]], 1); al = np.where(fwd, al, l - al).ravel(); hh = hh.ravel(); od = np.argsort(key, kind='stable'); st = np.r_[0, np.cumsum(cnt)][:-1][cnt == 2]; a, b = od[st], od[st + 1]; Hg = np.c_[o[a], o[b]]; Lh = np.sqrt((hh[a] + hh[b]) ** 2 + (al[a] - al[b]) ** 2); ok = Hg[:, 0] != Hg[:, 1]; s.edges, s.seam_edge = Ue, cnt; mm = m.reshape(-1, 2); pp = np.repeat(s.pid, 3); s.hinge_soft = np.minimum(s.soft(pp[a], mm[a]), s.soft(pp[b], mm[b]))[ok]; return (Ue, L), (Hg[ok], Lh[ok])

    stiff = None
    def soft(s, pid, xy):
        r = np.ones(len(xy))
        if s.stiff is not None:
            for k, nm in enumerate(s.names): q = pid == k; r[q] = s.stiff(nm, xy[q, 0], xy[q, 1]) if q.any() else 1.
        return r


@njit(cache=True)
def _colour(E, n):
    used = np.zeros((n, 2), np.uint64); col = np.empty(len(E), np.int64)
    for i in range(len(E)):
        a, b = E[i, 0], E[i, 1]
        for w in range(2):
            m = used[a, w] | used[b, w]
            if m != np.uint64(0xFFFFFFFFFFFFFFFF):
                c = 0
                while (m >> np.uint64(c)) & np.uint64(1): c += 1
                used[a, w] |= np.uint64(1) << np.uint64(c); used[b, w] |= np.uint64(1) << np.uint64(c); col[i] = w * 64 + c; break
    return col


@njit(cache=True)
def _near(X, U, r, rest, cap):
    """Vertices that are close now but lie apart on the finished garment (U: the garment laid out round a dummy)."""
    n = len(X); lo = np.array([X[:, 0].min(), X[:, 1].min(), X[:, 2].min()]); c = np.empty((n, 3), np.int64)
    for i in range(n):
        for k in range(3): c[i, k] = int((X[i, k] - lo[k]) / r)
    d = np.array([c[:, 0].max() + 1, c[:, 1].max() + 1, c[:, 2].max() + 1]); key = (c[:, 0] * d[1] + c[:, 1]) * d[2] + c[:, 2]; o = np.argsort(key); ks = key[o]; out = np.empty((cap, 2), np.int64); m = 0
    for i in range(n):
        for a in range(-1, 2):
            for b in range(-1, 2):
                x, y = c[i, 0] + a, c[i, 1] + b
                if x < 0 or y < 0 or x >= d[0] or y >= d[1]: continue
                k0 = (x * d[1] + y) * d[2] + c[i, 2] - 1; j = np.searchsorted(ks, k0)
                while j < n and ks[j] <= k0 + 2:
                    q = o[j]; j += 1
                    if q <= i: continue
                    dx, dy, dz = X[i, 0] - X[q, 0], X[i, 1] - X[q, 1], X[i, 2] - X[q, 2]
                    if dx * dx + dy * dy + dz * dz < r * r and (U[i, 0] - U[q, 0]) ** 2 + (U[i, 1] - U[q, 1]) ** 2 + (U[i, 2] - U[q, 2]) ** 2 > rest * rest and m < cap: out[m, 0], out[m, 1] = i, q; m += 1
    return out[:m]


class Sewn(drape.Cloth):
    """The solver of drape.py, fed with sewn garments instead of one sheet."""
    def __init__(s, X, garments, gsm=270., bend=6., thick=.004, rough=0., seed=0, stretch=1e-7, soft=()):
        """garments: list of Garment; X: their vertices one after the other. bend: compliance of the hinges (larger = limper)."""
        n = [g.n for g in garments]; at = np.r_[0, np.cumsum(n)]; s.at = at; E, LE, Hg, LH, T, U, m, SO = [], [], [], [], [], [], np.zeros(at[-1]), []
        for k, g in enumerate(garments):
            (e, l), (h, lh) = g.rest(rough, seed + k); E.append(e + at[k]); LE.append(l); Hg.append(h + at[k]); LH.append(lh); SO.append(g.hinge_soft); T.append(g.T + at[k]); U.append(g.X0 + [0, 0, 20. * k]); a = g.cuv; A = .5 * np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])); m[at[k]:at[k + 1]] = np.bincount(g.T.ravel(), np.repeat(A / 3, 3), minlength=g.n) * gsm * .001
        s.X, s.V, s.T, s.UV, s.th = X.astype(np.float64).copy(), np.zeros_like(X, dtype=np.float64), np.concatenate(T).astype(np.int64), np.concatenate(U), thick; s.w = 1. / np.maximum(m, 1e-7); s.w0 = s.w.copy(); s.pin = np.zeros(0, np.int64); s.sets = []; s.lra = None; s.F = np.zeros_like(s.X); s.edge = float(np.median(np.concatenate(LE)))
        Hg, LH, SO = np.concatenate(Hg), np.concatenate(LH), np.concatenate(SO); bands = [(Hg[q], LH[q], bend * f) for f in np.unique(SO) for q in (SO == f,)]
        for e, l, c in [(np.concatenate(E), np.concatenate(LE), stretch)] + bands: col = _colour(e.astype(np.int64), at[-1]); o = np.argsort(col, kind='stable'); s.sets.append([e[o].astype(np.int64), l[o], np.r_[0, np.cumsum(np.bincount(col))], c])
    def frame(s, *a, **k):
        keep = drape._pairs; drape._pairs = _near
        try: return super().frame(*a, **k)
        finally: drape._pairs = keep
