"""The scarf inside the hood: a tube of washed wool gauze pulled up over the nose, simulated on the real neck and face and under the real hood.
python scarf.py paths.json <dir with takes> take [take ...]      writes <take>_scarf.npz"""
import os, sys, json, time, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, drape, headmesh as hm
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
C, H, STEP, CZ = .82, .42, .0082, .020


class Scarf:
    def __init__(s, p, base, seed=3):
        s.p = p; b = np.load(base, allow_pickle=True); s.face, s.fq = b['V'].astype(float), b['quads'][b['tile'] == 1001]; s.fv = np.unique(s.fq); own = np.array(p.names)[p.w.argmax(0)]; k = np.isin(own, ['neck', 'spine_3', 'spine_2', 'left_shoulder', 'right_shoulder', 'left_arm', 'right_arm']) & ~p.isHead; s.bv = np.nonzero(k)[0]
        s.nu, s.nv = int(C / STEP), int(H / STEP) + 1; th = np.linspace(-np.pi, np.pi, s.nu, endpoint=False); v = np.linspace(0, H, s.nv); s.th, s.v = (q.ravel() for q in np.meshgrid(th, v)); i = np.arange(s.nu * s.nv).reshape(s.nv, s.nu); j = np.roll(i, -1, 1); a, b_, c, d = i[:-1], j[:-1], j[1:], i[1:]; e = (np.add.outer(np.arange(s.nv - 1), np.arange(s.nu)) % 2 == 0)[..., None]; s.T = np.concatenate([np.where(e, np.stack([a, b_, c], -1), np.stack([a, b_, d], -1)).reshape(-1, 3), np.where(e, np.stack([a, c, d], -1), np.stack([b_, c, d], -1)).reshape(-1, 3)]); s.quads = np.stack([a, b_, c, d], -1).reshape(-1, 4); u = s.th / np.pi * C / 2; s.UV = np.c_[u, s.v, np.zeros(len(u))]
        g = 1 - .24 * ss(.52, .96, s.v / H); r = C / 2 / np.pi * g; s.rest = np.c_[r * np.sin(s.th), s.v, r * np.cos(s.th)]; rng = np.random.default_rng(seed); w = s.v / H; ph = 1.3 * np.sin(s.th + .7) + .8 * np.sin(2 * s.th + 2.1); z = .013 * np.sin(2 * np.pi * 3.3 * w + ph) * (1 - ss(.80, .98, w)) + .004 * np.sin(5 * s.th + 9 * w); f = np.cos(s.th); R = .108 + .020 * (1 - w) + .055 * (1 - ss(0, .30, w)) + z; s.X0 = np.c_[R * np.sin(s.th), 1.372 + .150 * w ** .9 + .046 * w ** 2 * (f + 1) / 2 - .018 * (1 - w) * f + rng.normal(0, .0015, len(w)), CZ + (R + .018 * (f > 0) * f) * np.cos(s.th)]
        # where the upper edge sits on the face: over the nose, under the eyes, below the ears, on the nape
        k = np.nonzero((w > .925) & (np.abs(s.th) < 2.3))[0]; yt = 1.569 - .058 * ((1 - np.cos(s.th[k])) / 2) ** .75 - (H - s.v[k]) * .9; V = p.head(s.face, *p.fk({}, np.zeros(3)))[s.fv]; an, ra = np.arctan2(V[:, 0], V[:, 2] - CZ), np.hypot(V[:, 0], V[:, 2] - CZ); q = []
        for t, y in zip(s.th[k], yt): m = (np.abs(V[:, 1] - y) < .010) & (np.abs((an - t + np.pi) % (2 * np.pi) - np.pi) < .13); q.append(ra[m].max() + .004 if m.any() else .10)
        s.gi, s.gx = k, np.c_[np.array(q) * np.sin(s.th[k]), yt, CZ + np.array(q) * np.cos(s.th[k])]
    def carry(s, X, G, o, w):
        """Rest-frame points taken along by the neck and, higher up, by the head."""
        p = s.p; f = lambda j: (X - p.J[p.j(j)]) @ G[p.j(j)].T + o[p.j(j)]; w = w[:, None]; return f('neck') * (1 - w) + f('head') * w
    def bodies(s, G, o):
        V = s.p.head(s.face, G, o); N = hm.normals(V, s.fq); B = s.p.verts(G, o); M = hm.normals(B, s.p.quads); return V[s.fv], N[s.fv], B[s.bv], M[s.bv]
    def run(s, Gs, os_, cloak=None, tri=None, pre=30, sub=26, log=None):
        """cloak: frames of the cloak's vertices, tri: its triangles; the scarf lies under it."""
        n = len(Gs); B = [s.bodies(G, o) for G, o in zip(Gs, os_)]; L = None
        if cloak is not None:
            c0 = os_[0][s.p.j('neck')]; near = np.linalg.norm(cloak[0].astype(float) - c0, axis=1) < .40; T = tri[near[tri].all(1)]; ids = np.unique(T); L = []
            for X, o in zip(cloak, os_):
                X = X.astype(float); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), minlength=len(X)) for k in range(3)], 1)[ids]; N = nrm(N); a = (o[s.p.j('neck')] * .3 + o[s.p.j('head')] * .7); sg = np.sign((N * (X[ids] - a)).sum(1).mean()); L.append((X[ids], N * sg))
        w = ss(.15, .75, s.v / H); st = s.carry(s.X0, Gs[0], os_[0], w); cl = drape.Cloth(st, s.T, s.UV, rest=s.rest, gsm=230., bend=((1, 40.),), thick=.0034); D = np.zeros((1, 6)); Dr = np.full((1, 2), 1e-4); D[:, 1] = D[:, 4] = -9.; out = []
        def skin(i, j):
            (V0, N0, B0, M0), (V1, N1, B1, M1) = B[i], B[j]
            def f(a, X):
                m = len(X); k = 3 if L else 2; Q, N, M, th = np.zeros((m, k, 3)), np.zeros((m, k, 3)), np.zeros((m, k, 3)), np.zeros((m, k))
                for c, (P0, P1, n0, n1, t) in enumerate(((V0, V1, N0, N1, .0030), (B0, B1, M0, M1, .0120))):
                    P = P0 * (1 - a) + P1 * a; d, q = cKDTree(P).query(X, distance_upper_bound=.05, workers=2); ok = np.isfinite(d); q = np.where(ok, q, 0); Q[:, c], N[:, c], M[:, c], th[:, c] = P[q], nrm(n0[q] * (1 - a) + n1[q] * a), (P1 - P0)[q], np.where(ok, t, 0)
                if L:
                    P = L[i][0] * (1 - a) + L[j][0] * a; d, q = cKDTree(P).query(X, distance_upper_bound=.045, workers=2); ok = np.isfinite(d); q = np.where(ok, q, 0); nn = nrm(L[i][1][q] * (1 - a) + L[j][1][q] * a); lat = np.linalg.norm((X - P[q]) - ((X - P[q]) * nn).sum(1)[:, None] * nn, axis=1); Q[:, 2], N[:, 2], M[:, 2], th[:, 2] = P[q], -nn, (L[j][0] - L[i][0])[q], np.where(ok & (lat < .012), .0055, 0)
                return Q, N, M, th
            return f
        goal = lambda i: (s.gi, s.carry(s.gx, Gs[i], os_[i], np.ones(len(s.gi))), np.full(len(s.gi), 6000.))
        for k in range(pre): cl.frame(D, D, Dr, sub=sub, drag=3. if k < pre * .6 else 1., goal=goal(0), skin=skin(0, 0), look=6, selfc=k > 3)
        out.append(cl.X.copy())
        for i in range(1, n): cl.frame(D, D, Dr, sub=sub, drag=1., goal=goal(i), skin=skin(i - 1, i), look=6); out.append(cl.X.copy())
        return np.array(out, np.float32)


if __name__ == '__main__':
    import inkman
    P = json.load(open(sys.argv[1])); m = inkman.Man(sys.argv[1]); sc = Scarf(m.p, f"{P['actors']}/son/base.npz"); d = sys.argv[2]
    for k in sys.argv[3:]: t = time.time(); z = np.load(f'{d}/{k}.npz'); X = sc.run(z['G'].astype(float), z['o'].astype(float), z['X'], m.T); np.savez(f'{d}/{k}_scarf.npz', X=X); E = np.linalg.norm(X[-1][sc.T[:, 0]] - X[-1][sc.T[:, 1]], axis=1); print(k, X.shape, 'edges', np.percentile(E, [1, 50, 99]).round(4), round(time.time() - t, 1), 's', flush=True)
