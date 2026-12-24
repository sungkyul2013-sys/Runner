"""The coat he wears under the cloak: cut flat like a durumagi (front and back in one piece with the sleeves), sewn, belted and
then dropped on the moving body, so every fold at the elbow, under the arm and over the belt comes from gravity and cut.
python tunic.py <paths.json> <dir with takes> take [take ...]      writes <take>_tunic.npz"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
from scipy.spatial import Delaunay, cKDTree
import body, drape
from perf_fit import rodr, rlog

H = float(os.environ.get('CUT', .0112))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def bez(a, b, c, n=16): t = np.linspace(0, 1, n)[:, None]; a, b, c = map(np.array, (a, b, c)); return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


def outline():
    """Right half of the pattern lying flat, metres; returns closed polyline and for every segment whether it is a seam."""
    S, W = np.array([.176, 1.371]), np.array([.176, 1.371]) + np.array([.70, -.714]) * .535; d = nrm(W - S); n = np.array([-d[1], d[0]]); up, lo = W + n * .078, W - n * .078; P, seam = [], []
    def add(q, s): q = np.asarray(q, float); P.extend(q[:-1].tolist()); seam.extend([s] * (len(q) - 1))
    add([(0, 1.500), (.108, 1.508)], 0)                                                      # top of the funnel collar
    add(bez((.108, 1.508), (.112, 1.452), (.215, 1.430)), 1)                                 # neck into shoulder
    add(bez((.215, 1.430), (.300, 1.405), S + d * .16 + n * .118), 1); add([S + d * .16 + n * .118, up], 1)
    add([up, lo], 0); c = np.array([.315, 1.085]); add([lo, c + (lo - c) * .30], 1); add(bez(c + (lo - c) * .30, c, (.300, 1.00)), 1)
    add([(.300, 1.00), (.455, .535)], 1); add(bez((.455, .535), (.24, .470), (0, .470)), 0); P.append([0, .470]); return np.array(P), np.array(seam)


def pattern():
    """Two identical sheets that share the vertices of every seam."""
    P, sm = outline(); L = np.r_[P, (P * [-1, 1])[::-1][1:]]; sm = np.r_[sm, sm[::-1]]; Q, Z = [], []
    for a, b, s in zip(L[:-1], L[1:], sm):
        k = np.linalg.norm(b - a)
        if k > 1e-9: Q.append((a, b, s))
    # even spacing along the outline, corners between seam and open edge kept
    out, fl = [], []; run = [Q[0]]
    def flush(run):
        c = np.array([r[0] for r in run] + [run[-1][1]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; m = max(2, int(round(l[-1] / H)) + 1); t = np.linspace(0, l[-1], m)[:-1]; out.append(np.stack([np.interp(t, l, c[:, 0]), np.interp(t, l, c[:, 1])], 1)); fl.append(np.full(m - 1, run[0][2]))
    for q in Q[1:]:
        if q[2] != run[-1][2]: flush(run); run = [q]
        else: run.append(q)
    flush(run); B = np.concatenate(out); f = np.concatenate(fl); f = np.maximum(f, np.roll(f, 1)); poly = (B * 1e4).astype(np.float32)[:, None]; lo, hi = B.min(0), B.max(0); g = []
    for j in range(int((hi[1] - lo[1]) / (H * .866)) + 1): x = np.arange(lo[0] + (H / 2 if j % 2 else 0), hi[0], H); g.append(np.c_[x, np.full(len(x), lo[1] + j * H * .866)])
    g = np.concatenate(g); ins = np.array([cv2.pointPolygonTest(poly, (float(a * 1e4), float(b * 1e4)), True) for a, b in g]) / 1e4; g = g[ins > H * .55]; V = np.r_[B, g]; T = Delaunay(V).simplices; c = V[T].mean(1); ok = np.array([cv2.pointPolygonTest(poly, (float(a * 1e4), float(b * 1e4)), False) > 0 for a, b in c]); e = np.stack([np.linalg.norm(V[T[:, i]] - V[T[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).max(1); T = T[ok & (e < H * 2.6)]
    a = V[T]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); T[cr < 0] = T[cr < 0][:, ::-1]; seam = np.r_[f > 0, np.zeros(len(g), bool)]; n = len(V); back = np.where(seam, np.arange(n), n + np.cumsum(~seam) - 1); P2 = np.r_[V, V[~seam]]; sd = np.r_[np.where(seam, 0, 1), np.full((~seam).sum(), -1)]; F = np.r_[T, back[T][:, ::-1]]; uv = np.r_[V[T], (V[T] + [2.2, 0])[:, ::-1]]
    ds = cKDTree(V[seam]).query(P2)[0]; return dict(P=P2, side=sd, T=F, cuv=uv, ds=ds, seam=np.nonzero(seam)[0])


CAPS = [('hips', 'spine_1', .138, .128, (0, -.02, -.01), (0, .03, -.01)), ('spine_1', 'spine_3', .128, .128, (0, 0, -.005), (0, .02, .005)), ('hips', 'left_leg', .115, .105, (.04, -.03, -.01), (.01, -.06, -.02)), ('hips', 'right_leg', .115, .105, (-.04, -.03, -.01), (-.01, -.06, -.02)), ('spine_3', 'spine_3', .112, .112, (.068, .055, .005), (-.068, .055, .005)), ('left_arm', 'right_arm', .060, .060, (.004, .006, 0), (-.004, .006, 0)), ('neck', 'head', .064, .060, (0, -.02, -.005), (0, -.02, -.012)), ('head', 'head', .090, .084, (0, .080, -.006), (0, .036, .016)),
        ('left_arm', 'left_elbow', .054, .045, (0, 0, 0), (0, 0, 0)), ('left_elbow', 'left_hand', .045, .034, (0, 0, 0), (0, 0, 0)), ('right_arm', 'right_elbow', .054, .045, (0, 0, 0), (0, 0, 0)), ('right_elbow', 'right_hand', .045, .034, (0, 0, 0), (0, 0, 0)), ('left_hand', 'left_hand_middle_2', .040, .030, (0, 0, 0), (0, 0, 0)), ('right_hand', 'right_hand_middle_2', .040, .030, (0, 0, 0), (0, 0, 0)),
        ('left_leg', 'left_knee', .094, .074, (0, 0, 0), (0, 0, 0)), ('left_knee', 'left_foot', .078, .066, (0, 0, -.01), (0, .02, 0)), ('right_leg', 'right_knee', .094, .074, (0, 0, 0), (0, 0, 0)), ('right_knee', 'right_foot', .078, .066, (0, 0, -.01), (0, .02, 0))]


class Tunic:
    BELT, W = 1.010, .017

    def __init__(s, p):
        s.p = p; q = s.pat = pattern(); s.T, s.P, s.side = q['T'], q['P'], q['side']; d, r = q['ds'], .165; z = np.sqrt(np.clip(d * (2 * r - np.minimum(d, r)), 0, None)) * s.side; s.X0 = np.c_[s.P, z + .018]; kd = cKDTree(s.P); i, k = kd.query(s.P, k=70, distance_upper_bound=.052)[1], None; a = np.repeat(np.arange(len(s.P)), 70); b = i.ravel(); ok = b < len(s.P); a, b = a[ok], b[ok]; l = np.linalg.norm(s.P[a] - s.P[b], axis=1); ok = (b > a) & (l > .042) & (s.side[a] * s.side[b] >= 0); L = np.c_[a[ok], b[ok]]; rng = np.random.default_rng(0); s.long = L[rng.permutation(len(L))[:int(len(s.P) * 1.8)]]; s.UV = np.c_[s.P, s.side.astype(float)]; import scipy.sparse as sp; e = np.r_[s.T[:, [0, 1]], s.T[:, [1, 2]], s.T[:, [2, 0]]]; W = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(s.P),) * 2).tocsr(); W.data[:] = 1.; s.nbr = sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W

    def lengths(s, E, kind):
        a, b = s.P[E[:, 0]], s.P[E[:, 1]]; d = a - b; y = (a[:, 1] + b[:, 1]) / 2; k = 1 - .30 * np.exp(-((y - s.BELT) / s.W) ** 4) * (np.abs(a[:, 0]) < .33) - .10 * ss(1.475, 1.500, y) * (np.abs(a[:, 0]) < .13); L2 = (d[:, 0] * k) ** 2 + d[:, 1] ** 2; x = s.side[E[:, 0]] * s.side[E[:, 1]] < 0; da, db = s.pat['ds'][E[:, 0]], s.pat['ds'][E[:, 1]]; L = np.sqrt(L2 + np.where(x, 4 * da * db, 0)); return np.maximum(L, .001), np.ones(len(E), bool)

    def caps(s, G, o):
        p = s.p; return np.array([np.r_[o[p.j(a)] + G[p.j(a)] @ np.array(da), o[p.j(b)] + G[p.j(b)] @ np.array(db)] for a, b, _, _, da, db in CAPS])

    def approach(s, G, o, n):
        """From the relaxed stance the coat was cut for into the first pose of the take."""
        p = s.p; par = p.par; R = {nm: (G[par[i]].T @ G[i] if par[i] >= 0 else G[i]) for i, nm in enumerate(p.names)}; w = {k: rlog(v) for k, v in R.items()}; r1 = o[0] - p.J[0]; f = G[0] @ np.array([0, 0, 1.]); yaw = np.arctan2(f[0], f[2]); Y = rodr(np.array([0, yaw, 0]) + 1e-12); w0 = rlog(Y.T @ G[0]); out = []; r0 = np.array([r1[0], 0, r1[2]]) + p.J[0] - p.J[0]
        for t in ss(0, 1, np.linspace(0, 1, n)): q = {k: rodr(v * t + 1e-12) for k, v in w.items()}; q[p.names[0]] = Y @ rodr(w0 * t + 1e-12); out.append(p.fk(q, r0 * (1 - t) + r1 * t))
        return out, Y, r0

    def lid(s, cloak, G, o, gap=.012, reach=.26, cap=.012):
        """The cloak lies over the coat: whatever would stand out through it is pressed back under. Sleeves that come out in front stay out."""
        X, T = cloak; n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; n = nrm(n); ax = o[s.p.j('spine_1')]; n = n * np.sign((n * ((X - ax) * [1, 0, 1])).sum(1).mean()); kd = cKDTree(X); C = s.caps(G, o)
        def press(P):
            best = np.full(len(P), 9.); w = np.zeros_like(P)
            for c in C[:14]: a, b = c[:3], c[3:]; d = b - a; q = np.clip(((P - a) @ d) / max(d @ d, 1e-9), 0, 1); z = a + q[:, None] * d; l = np.linalg.norm(P - z, axis=1); k = l < best; best[k] = l[k]; w[k] = z[k]
            d, i = kd.query(w, distance_upper_bound=.13); ok = np.isfinite(d); i = np.where(ok, i, 0); free = ok & (((w - X[i]) * n[i]).sum(1) > 0); d, i = kd.query(P, k=4, distance_upper_bound=reach); ok = np.isfinite(d[:, 0]) & ~free; i = np.where(np.isfinite(d), i, i[:, :1] * ok[:, None]); i = np.where(i < len(X), i, 0); v = P[:, None] - X[i]; h = (v * n[i]).sum(-1); lat = np.linalg.norm(v - h[..., None] * n[i], axis=-1)[:, 0]; h = np.median(h, 1); q = ok & (h > -gap) & (lat < .030 + .25 * np.abs(h)); f = np.where(q, h + gap, 0.)
            # the push is shared with the cloth around it and never faster than a fold can move
            g = f.copy()
            for _ in range(14): g = np.maximum(.5 * g + .5 * np.asarray(s.nbr @ g), np.minimum(f, cap))
            return P - n[i[:, 0]] * np.minimum(g, cap)[:, None] * ok[:, None], int(q.sum())
        return press

    def run(s, G, o, pre=26, rest=26, sub=40, wind=None, floor=None, log=None, cloak=None):
        ap, Y, r0 = s.approach(G[0], o[0], pre); J = s.p.J[0]; X = (s.X0 - J) @ Y.T + J + r0; seq = ap + [(G[0], o[0])] * rest + [(G[i], o[i]) for i in range(1, len(G))]; C = [s.caps(*q) for q in seq]; D = np.array([[c[2], c[3]] for c in CAPS]); c = drape.Cloth(X, s.T, s.UV, gsm=400., bend=((1, 1.6),), thick=.0045, long_=s.long, long_c=70., cut=s.lengths); fl = floor or (np.full((2, 2), 0.), -50., -50., 100.); W = None if wind is None else np.asarray(wind, float); out = []
        for k in range(10): c.frame(C[0], C[0], D, sub=sub, drag=3., floor=fl, selfc=False)
        for k in range(1, len(seq)):
            if cloak is not None and k > pre * .6:
                f = max(0, k - (pre + rest - 1)); w = s.lid((cloak[0][min(f, len(cloak[0]) - 1)].astype(float), cloak[1]), *seq[k])(c.X); c.X = w[0]
            c.frame(C[k - 1], C[k], D, sub=sub, drag=1.6 if k < pre + rest * .5 else .8, floor=fl, wind=W)
            if k >= pre + rest - 1: out.append(c.X.copy() if cloak is None else s.lid((cloak[0][min(k - (pre + rest - 1), len(cloak[0]) - 1)].astype(float), cloak[1]), *seq[k])(c.X)[0])
        return np.array(out, np.float32)


if __name__ == '__main__':
    paths, d = sys.argv[1:3]; P = json.load(open(paths)); p = body.Person(P['body'], P['h2b'], f"{P['actors']}/son/base.npz"); t = Tunic(p); import inkman; M = inkman.Man(paths); nc = M.info['nc']; TC = M.T[:M.info['first']]; print('coat', len(t.P), 'verts', len(t.T), 'tris', flush=True)
    for k in sys.argv[3:]:
        t0 = time.time(); z = np.load(f'{d}/{k}.npz'); X = t.run(z['G'].astype(float), z['o'].astype(float), wind={'gale': (-1.1, .1, -.4), 'rise': (.2, .0, -.5), 'cover': (.1, .0, -.5), 'walk': (.3, 0, -.3)}.get(k.split('_')[0]), cloak=(z['X'][:, :nc], TC)); np.savez(f'{d}/{k}_tunic.npz', X=X); e = drape.edges_of(t.T); L = np.linalg.norm(X[-1][e[:, 0]] - X[-1][e[:, 1]], axis=1) / t.lengths(e, 'edge')[0]; print(k, X.shape, round(time.time() - t0, 1), 's   stretch 1/50/99%', np.percentile(L, [1, 50, 99]).round(3), X[-1].min(0).round(2), X[-1].max(0).round(2), flush=True)
