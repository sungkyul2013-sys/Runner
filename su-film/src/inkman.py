"""The man who is a full stop: a hooded black cloak, gloves, boots and a lantern. His face is never seen.
Everything is computed in his own frame (metres, y up, facing +z) and written out as plain arrays for the renderer."""
import os, sys, json, math, numpy as np
from scipy.spatial import Delaunay, cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, mocap, drape
from body import rot

ez_ = np.array([0, 0, 1.])
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
R0, R1, SWEEP, STEP = .160, 1.500, 206., .0132              # cape pattern: inner and outer radius, angle, vertex spacing


def ring(th, y=1.402, a=.124, b=.112, cz=-.006):
    """Neckline: th = 0 in front, positive to his left, +-pi at the nape. It climbs at the back."""
    th = np.asarray(th, float); return np.stack([a * np.sin(th) * 1.08, y + .058 * (1 - np.cos(th)) / 2, cz + b * np.cos(th)], -1)


PANEL = {**dict(d=.385, h=.408, neck=.352, over=-.034, round=.070), **json.loads(os.environ.get('HOODCUT', '{}'))}            # one half of the hood, lying flat: depth, height, length sewn to the neckline, brow overhang


def panel(p, u):
    """Pattern of the hood: two flat panels, folded over the crown and seamed down the back. u: -1 .. 1 from one side of the neck over the top to the other.
    Returns the cloth coordinates (signed distance from the fold line, depth from the front edge)."""
    q = PANEL; D, H, r = q['d'], q['h'], q['round']; a0 = q['over']; C = np.r_[np.c_[np.linspace(a0, D - r, 40), H - .030 * np.linspace(0, 1, 40) ** 2], [[D - r + r * math.sin(b), H - .030 - r + r * math.cos(b)] for b in np.linspace(0, np.pi / 2, 24)[1:]], np.c_[np.full(20, D), np.linspace(H - .030 - r, 0, 21)[1:]]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; l = p * L[-1]; A = np.array([np.interp(l, L, C[:, 0]), np.interp(l, L, C[:, 1])]); N = np.array([q['neck'] * p, 0.]); t = np.abs(u)[:, None]; P = A * (1 - t) + N * t; return np.c_[np.where(u < 0, -1., 1.) * (H - P[:, 1]), P[:, 0]]


def cloak():
    """One mesh: cape (a cone that unrolls flat) and hood joined at the neckline. Returns positions, triangles, UV+piece, info."""
    w = np.radians(SWEEP); n0 = int(w * R0 / STEP * 1.25) // 2 * 2 + 1; f = SWEEP / 360.; rows = []; 
    # cape: concentric arcs with as many points as each arc needs
    r = np.linspace(R0, R1, int((R1 - R0) / (STEP * .9)) + 1); P2 = []; arc = []
    for i, q in enumerate(r): m = n0 if i == 0 else max(n0, int(w * q / STEP)); a = np.linspace(-w / 2, w / 2, m) if i == 0 or 1 else 0; j = (.5 * (a[1] - a[0]) if i % 2 else 0) * np.r_[0, np.ones(m - 2), 0]; a = a + j * .5; P2.append(np.c_[q * np.sin(a), q * np.cos(a)]); arc.append(np.c_[np.full(m, q), a])
    P2, arc = np.concatenate(P2), np.concatenate(arc)
    # the two front corners of the hem are cut round, the way a tailor cuts a cloak
    Rc = .150; sd, td = arc[:, 0] * (w / 2 - np.abs(arc[:, 1])), R1 - arc[:, 0]; k = (sd < Rc) & (td < Rc) & (np.hypot(Rc - sd, Rc - td) > Rc - .45 * STEP); P2, arc = P2[~k], arc[~k]; b = np.linspace(0, np.pi / 2, int(Rc * np.pi / 2 / STEP) + 2); q, a = R1 - Rc + Rc * np.sin(b), 0; a = w / 2 - (Rc - Rc * np.cos(b)) / q; q, a = np.r_[q, q], np.r_[a, -a]; P2, arc = np.r_[P2, np.c_[q * np.sin(a), q * np.cos(a)]], np.r_[arc, np.c_[q, a]]; T = Delaunay(P2).simplices; c = arc[T]; cen = P2[T].mean(1); ok = (np.hypot(*cen.T) > R0 * .999) & (np.abs(np.arctan2(cen[:, 0], cen[:, 1])) < w / 2 - 1e-4); e = np.stack([np.linalg.norm(P2[T[:, i]] - P2[T[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).max(1); T = T[ok & (e < STEP * 3.2)]
    th = arc[:, 1] / (w / 2) * np.pi; th = -np.sign(th) * (np.pi - np.abs(th))   # the split of the pattern is worn in front
    th[np.abs(arc[:, 1]) < 1e-9] = np.pi; rho = arc[:, 0] - R0; k = np.array([np.sin(th) * 1.0, np.zeros(len(th)), np.cos(th)]).T; base = ring(th); s_ = f; X = base + k * (rho * s_)[:, None]; X[:, 1] = base[:, 1] - rho * math.sqrt(1 - s_ ** 2); nc = len(X); nk = n0
    # hood: arches from one side of the neckline to the other, swinging from the brow to the nape
    na = 44; phi = np.linspace(0, 1, na); H, UVh = [], []; top = np.array([[0, 1.668, .178], [0, 1.748, .104], [0, 1.782, .008], [0, 1.776, -.080], [0, 1.722, -.158], [0, 1.610, -.180], [0, 1.462, -.114]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))]; from scipy.interpolate import CubicSpline; cs = CubicSpline(L / L[-1], top); idx = []; m = 57; u = np.linspace(-1, 1, m)
    tn = th[:nk]; o = np.argsort(tn); half = (nk - 1) // 2
    for i, p in enumerate(phi):
        apex = cs(p); e = half * (1 - p) if i < na - 1 else 0; front = np.pi * (1 - (1 - .055) * (1 - p) ** 1.0); th_e = np.pi * (.055 + .945 * p); lo, hi = ring(-th_e), ring(th_e); mid = (lo + hi) / 2; wd = .112 * (1 - p ** 3.2) ** .5 * (1 + .16 * np.sin(np.pi * p)) + 1e-4; up = apex - mid; ang = u * np.pi / 2; q = 2.5; cx = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** (2 / q); cy = np.abs(np.cos(ang)) ** (2 / q); t = np.abs(u)[:, None]; side = (lo + hi) * 0
        A = mid + up * cy[:, None]; A[:, 0] += cx * (wd * (1 - t[:, 0] ** 6) + np.abs(hi[0]) * t[:, 0] ** 6); A[0], A[-1] = lo, hi; H.append(A); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; UVh.append(panel(p, u))
    H = np.array(H); UVh = np.array(UVh); g = np.arange(na * m).reshape(na, m); hv = H.reshape(-1, 3); ht = []
    for i in range(na - 1):
        for j in range(m - 1): a, b, c_, d = g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]; ht += [(a, b, c_), (a, c_, d)] if (i + j) % 2 else [(a, b, d), (b, c_, d)]
    ht = np.array(ht); m_ = np.full(len(hv), -1); 
    # weld the arch ends to the cape's neckline and drop slivers
    neck = X[:nk]; kd = cKDTree(neck); ends = np.r_[g[:, 0], g[:, -1], g[-1]]; d, i = kd.query(hv[ends]); m_[ends] = i; free = np.nonzero(m_ < 0)[0]; m_[free] = nc + np.arange(len(free)); hu = (UVh.reshape(-1, 2) + [0, 3.])[ht]; ht = m_[ht]; gd = (ht[:, 0] != ht[:, 1]) & (ht[:, 1] != ht[:, 2]) & (ht[:, 0] != ht[:, 2]); ht, hu = ht[gd], hu[gd]; cuv = np.concatenate([P2[T], hu]); Xa = np.r_[X, hv[free]]; Ta = np.r_[T, ht]; UV = np.r_[np.c_[P2, np.zeros(nc)], np.c_[UVh.reshape(-1, 2)[free] + [0, 3.], np.ones(len(free))]]
    e1, e2 = Xa[Ta[:, 1]] - Xa[Ta[:, 0]], Xa[Ta[:, 2]] - Xa[Ta[:, 0]]; gd = np.linalg.norm(np.cross(e1, e2), axis=1) > 1e-9; Ta, cuv = Ta[gd], cuv[gd]; used = np.unique(Ta); lookup = np.full(len(Xa), -1); lookup[used] = np.arange(len(used)); Xa, UV, Ta = Xa[used], UV[used], lookup[Ta]; cn = Xa[Ta].mean(1); fn = np.cross(Xa[Ta[:, 1]] - Xa[Ta[:, 0]], Xa[Ta[:, 2]] - Xa[Ta[:, 0]]); out = cn - np.array([0, 1.60, 0]) * (cn[:, 1:2] > 1.46) - np.c_[np.zeros(len(cn)), cn[:, 1] - .2, np.zeros(len(cn))] * (cn[:, 1:2] <= 1.46); bad = (fn * out).sum(1) < 0; Ta[bad] = Ta[bad][:, ::-1]; cuv[bad] = cuv[bad][:, ::-1]
    return Xa, Ta, UV, dict(nc=int((used < nc).sum()), neck=lookup[:nk], hood=np.nonzero(UV[:, 2] == 1)[0], r=np.hypot(UV[:, 0], UV[:, 1]), cuv=cuv)


CAPS = [  # joint a, joint b, radius a, radius b, offsets (his frame at rest)
    ('hips', 'spine_1', .135, .128, (0, -.02, -.01), (0, .03, -.01)), ('spine_1', 'spine_3', .128, .130, (0, 0, -.005), (0, .02, .005)), ('hips', 'left_leg', .115, .105, (.04, -.03, -.01), (.01, -.06, -.02)), ('hips', 'right_leg', .115, .105, (-.04, -.03, -.01), (-.01, -.06, -.02)), ('spine_3', 'spine_3', .118, .118, (.070, .05, .005), (-.070, .05, .005)), ('left_arm', 'right_arm', .068, .068, (.004, .004, 0), (-.004, .004, 0)), ('neck', 'head', .064, .062, (0, -.02, -.005), (0, .0, -.01)), ('head', 'head', .094, .086, (0, .080, -.006), (0, .030, .018)),
    ('left_arm', 'left_elbow', .062, .050, (0, 0, 0), (0, 0, 0)), ('left_elbow', 'left_hand', .050, .040, (0, 0, 0), (0, 0, 0)), ('right_arm', 'right_elbow', .062, .050, (0, 0, 0), (0, 0, 0)), ('right_elbow', 'right_hand', .050, .040, (0, 0, 0), (0, 0, 0)), ('left_hand', 'left_hand_middle_2', .040, .034, (0, 0, 0), (0, 0, 0)), ('right_hand', 'right_hand_middle_2', .040, .034, (0, 0, 0), (0, 0, 0)),
    ('left_leg', 'left_knee', .092, .066, (0, 0, 0), (0, 0, 0)), ('left_knee', 'left_foot', .070, .062, (0, 0, -.01), (0, .02, 0)), ('right_leg', 'right_knee', .092, .066, (0, 0, 0), (0, 0, 0)), ('right_knee', 'right_foot', .070, .062, (0, 0, -.01), (0, .02, 0)), ('left_foot', 'left_toe_base', .058, .046, (0, -.02, -.02), (0, .03, .03)), ('right_foot', 'right_toe_base', .058, .046, (0, -.02, -.02), (0, .03, .03))]


def capsules(p, G, o, lantern=None):
    C = np.array([np.r_[o[p.j(a)] + G[p.j(a)] @ np.array(da), o[p.j(b)] + G[p.j(b)] @ np.array(db)] for a, b, _, _, da, db in CAPS]); D = np.array([[c[2], c[3]] for c in CAPS])
    if lantern: h = o[p.j(lantern + '_hand_middle_1')] * .42 + o[p.j(lantern + '_hand_middle_2')] * .58; C = np.r_[C, [np.r_[h - [0, .07, 0], h - [0, .23, 0]]]]; D = np.r_[D, [[.052, .070]]]
    return C, D


def fist(R, side, amt=1.):
    for f in ('index', 'middle', 'ring', 'pinky'):
        for k, a in ((1, 62), (2, 78), (3, 40)): sg = 1 if side == 'left' else -1; ax = np.array([.72 * sg, -.05, -.69]); R[f'{side}_hand_{f}_{k}'] = rot(ax * -1 * sg if False else np.array([.70, 0, .71 * sg]), a * amt)
    return R


def outfit(r1=.500):
    """Two garments cut from the same melton: a long cloak gathered at the collar and, worn over it, a hooded shoulder cape.
    The hood is not modelled into shape: its pattern has room at the neck, and weight and friction decide how it falls."""
    import scipy.sparse as sp, subdiv, fields as F
    X, T, UV, i = cloak(); nc = i['nc']; r = i['r']; cp = UV[:, 2] == 0; an = np.arctan2(UV[:, 0], UV[:, 1]); lim = r1 + .050 * np.cos(an * 1.7) + .010 * np.sin(an * 5 + 1); k2 = np.where(cp, r < lim, True)[T].all(1); k1 = (T < nc).all(1); f = T[k2]; ids = np.unique(f); inv = np.full(len(X), -1); inv[ids] = np.arange(len(ids)); f = inv[f]
    a, b = f.ravel(), np.roll(f, -1, 1).ravel(); W = sp.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (len(ids),) * 2).tocsr(); W.data[:] = 1.; W = sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W; q = X[ids]; hood = ~cp[ids]; E = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); U, c = np.unique(E, axis=0, return_counts=True); bd = np.zeros(len(ids), bool); bd[U[c == 1].ravel()] = True
    m = (np.where(hood, 1 - ss(1.56, 1.68, q[:, 1]), 1 - ss(.30, .435, r[ids])) * np.where(bd, .30, 1.))[:, None]; w = q.copy()
    for _ in range(int(110 * (.0170 / STEP) ** 2)): w = w + m * .92 * (W @ w - w)
    N = subdiv.normals(w, f); g = q.mean(0); N = np.where((N * np.c_[q[:, 0] - g[0], np.full(len(q), .02), q[:, 2] - g[2]]).sum(1).mean() > 0, 1., -1.) * N; Y = np.where(m > .02, q + N * np.maximum(((w - q) * N).sum(1), 0)[:, None] + (w - q) * .35, q) + N * (.017 + .010 * m)
    U2 = UV[ids].copy(); U2[:, 2] = np.where(hood, 6, 5); e = [np.nonzero((U2[:, 2] == 5) & (np.abs(an[ids] - z * np.radians(SWEEP) / 2) < 1e-6) & (r[ids] > R0 + .004))[0] for z in (-1, 1)]; e = [v[np.argsort(r[ids][v])] for v in e]; n = min(map(len, e)); st = np.c_[e[0][:n], e[1][:n]] + nc
    A = np.r_[X[:nc], Y]; Tn = np.r_[T[k1], f + nc]; fo = np.full((len(A), 2), np.nan); hq = np.nonzero(hood)[0]; fo[nc + hq] = U2[hq, :2] - [0, 3.]; nk = i['neck']; look = np.full(len(X), -1); look[ids] = np.arange(len(ids)); th = np.arctan2(X[nk, 0], X[nk, 2]); g = look[nk] >= 0; fo[nc + look[nk][g]] = np.c_[np.sign(th[g] + 1e-12) * PANEL['h'], (np.abs(th[g]) / np.pi - .055) / .945 * PANEL['neck']]; sd = np.sign(np.where(np.abs(A[:, 0]) < 1.5e-3, 0., A[:, 0])); info = dict(side=sd, fold=fo, nc=nc, neck=i['neck'], hood=nc + np.nonzero(hood)[0], cowl=nc + np.arange(len(ids)), r=np.r_[r[:nc], r[ids]], cuv=np.r_[i['cuv'][k1], i['cuv'][k2]], stitch=st, first=int(k1.sum())); return A, Tn, np.r_[UV[:nc], U2], info


class Man:
    def __init__(s, paths, who='son'):
        P = json.load(open(paths)) if isinstance(paths, str) else paths; s.p = body.Person(P['body'], P['h2b'], f"{P['actors']}/{who}/base.npz"); s.X0, s.T, s.UV, s.info = outfit(); i = s.info; e = drape.edges_of(s.T); s.rest = s.X0.copy()
        # stiffness over a hand's breadth makes broad wool folds instead of crumples
        kd = cKDTree(s.UV * [1, 1, 50]); d, q = kd.query(s.UV * [1, 1, 50], k=120, distance_upper_bound=.058); a = np.repeat(np.arange(len(q)), q.shape[1]).reshape(q.shape); ok = (q < len(q)) & (d > .047) & (q > a); rng = np.random.default_rng(0); L = np.c_[a[ok], q[ok]]; L = L[rng.permutation(len(L))[:int(len(q) * 2.2)]]; s.long = L; r = s.info['r']; a = np.arctan2(s.UV[:, 0], s.UV[:, 1]); cp = s.UV[:, 2] == 0; w = np.radians(SWEEP) / 2; el, er = (np.nonzero(cp & (np.abs(a - q * w) < 1e-6) & (r > R0 + .012) & (r < R0 + .250))[0] for q in (-1, 1)); el, er = el[np.argsort(r[el])], er[np.argsort(r[er])]; n = min(len(el), len(er)); s.clasp = np.c_[el[:n], er[:n]]
    def lengths(s, E, kind):
        """Cut lengths. The hood's come from its flat pattern: beside the crown fold and the back seam each half is measured on its own."""
        L = np.linalg.norm(s.rest[E[:, 0]] - s.rest[E[:, 1]], axis=1); H = PANEL['h']; h = s.UV[:, 2] == 6; f = s.info['fold']; q = (h[E[:, 0]] | h[E[:, 1]]) & np.isfinite(f[E]).all((1, 2)); a, b = f[E[:, 0]], f[E[:, 1]]; sd = s.info['side']; same = sd[E[:, 0]] * sd[E[:, 1]] >= 0; flat = np.hypot(np.abs(a[:, 0]) - np.abs(b[:, 0]), a[:, 1] - b[:, 1]); open_ = np.hypot(np.abs(a[:, 0]) + np.abs(b[:, 0]), a[:, 1] - b[:, 1]); L = np.where(q, np.maximum(np.where(same | (kind == 'edge'), flat, open_), .0015), L); keep = ~(q & ~same & (np.minimum(np.abs(a[:, 0]), np.abs(b[:, 0])) > .05) & (kind != 'edge')); return L, keep
    def frame_of(s, G, o, j='spine_3'): k = s.p.j(j); return G[k], o[k] - G[k] @ s.p.J[k]
    def neck_targets(s, G, o):
        """The neckline rides on the chest and a little on the neck; the hood follows the head."""
        A, a = s.frame_of(G, o); B, b = s.frame_of(G, o, 'neck'); n = s.X0[s.info['neck']]; return (n @ A.T + a) * .6 + (n @ B.T + b) * .4
    def opened(s, left, right, r1=.34):
        """The cloak put on with its front edges already apart (degrees from straight ahead): cloth never starts out pierced by a raised arm."""
        X = s.X0.copy(); i = np.nonzero(s.UV[:, 2] == 0)[0]; r = s.info['r'][i]; w = np.radians(SWEEP) / 2; a = np.arctan2(s.UV[i, 0], s.UV[i, 1]) / w * np.pi; th = -np.sign(a) * (np.pi - np.abs(a)); th[np.abs(a) < 1e-9] = np.pi; k = ss(R0 + .015, r1, r); L = np.radians(np.where(th >= 0, left, right)) * k; t = np.sign(np.where(th == 0, 1e-9, th)) * (L + (np.pi - L) * np.abs(th) / np.pi); q = SWEEP / 360.; rho = r - R0; ruf = .5 + .5 * np.cos(t * 13.) * ss(.3, .9, r); X[i] = ring(th) + np.c_[np.sin(t), np.zeros(len(t)), np.cos(t)] * (rho * q * (.80 + .20 * ruf))[:, None]; X[i, 1] = ring(th)[:, 1] - rho * math.sqrt(1 - q * q); return X
    def start(s, G, o, part=None, **kw):
        kw = {**dict(bend=((1, 5.),), long_c=45.), **kw}; X0 = s.X0 if part is None else s.opened(*part)
        A, a = s.frame_of(G, o); X = X0 @ A.T + a; h = s.info['hood']; B, b = s.frame_of(G, o, 'head'); t = ss(1.47, 1.60, s.X0[h, 1])[:, None]; X[h] = X[h] * (1 - t) + (s.X0[h] @ B.T + b) * t; s.c = drape.Cloth(X, s.T, s.UV, rest=s.rest, pins=s.info['neck'], long_=s.long, cut=s.lengths, **kw); nk = s.info['neck']; r = s.info['r']; d = np.full(len(X), 9.); cp = np.nonzero(s.UV[:, 2] == 0)[0]; ang = np.arctan2(s.UV[cp, 0], s.UV[cp, 1]); an = np.arctan2(s.UV[nk, 0], s.UV[nk, 1]); anchor = np.full(len(X), nk[0]); anchor[cp] = nk[np.abs(ang[:, None] - an[None]).argmin(1)]; d[cp] = (r[cp] - R0) * 1.012 + .004; s.c.leash(anchor, d); off = np.arange(2); cl = s.clasp if part is None else s.clasp[r[s.clasp[:, 0]] < R0 + .060]; s.c.sets.append([cl.astype(np.int64), np.full(len(cl), .010), np.array([0, len(cl)]), 1e-4]); st = s.info['stitch']; s.c.sets.append([st.astype(np.int64), np.full(len(st), .008), np.array([0, len(st)]), 1e-4]); return s
    def hood_goal(s, G, o, c=1.):
        """Soft pull that keeps the hood deep over the brow."""
        h = s.info['hood']; B, b = s.frame_of(G, o, 'head'); A, a = s.frame_of(G, o); t = ss(1.47, 1.62, s.X0[h, 1])[:, None]; X = (s.X0[h] @ A.T + a) * (1 - t) + (s.X0[h] @ B.T + b) * t; v = s.UV[h, 1] - 3.; return h, X, c * (9000. + 6e6 * ss(.020, .10, v) + 6e6 * ss(.11, .24, np.abs(s.UV[h, 0])))
    def join(s, a, b): return np.r_[a[0], b[0]], np.r_[a[1], b[1]], np.r_[np.broadcast_to(a[2], len(a[0])), np.full(len(b[0]), 600.)]
    def curtain(s, G, o, left, right, band=.16, r0=.22):
        """Targets that hold the two front edges apart (degrees from straight ahead) while the cloak settles."""
        r = s.info['r']; a = np.arctan2(s.UV[:, 0], s.UV[:, 1]); w = np.radians(SWEEP) / 2; cp = (s.UV[:, 2] == 0) & (r > r0); A, c = s.frame_of(G, o); I, X = [], []
        for sg, dg in ((-1, left), (1, right)):      # which pattern edge lies on his left is read from the start position
            e = np.nonzero(cp & ((w - sg * a) * r < band))[0]; side = np.sign(s.X0[e, 0].mean()); t = np.radians(dg) * side + side * ((w - sg * a[e]) * r[e]) / (r[e] * .62 + .1); q = np.stack([np.sin(t) * (r[e] * .60 + .02), 1.42 - (r[e] - R0) * .80, np.cos(t) * (r[e] * .60 + .02)], -1); I.append(e); X.append(q)
        I, X = np.concatenate(I), np.concatenate(X); f = A @ ez_; yaw = np.arctan2(f[0], f[2]); C, S = np.cos(yaw), np.sin(yaw); Q = np.stack([X[:, 0] * C + X[:, 2] * S, X[:, 1], -X[:, 0] * S + X[:, 2] * C], -1); n = A @ np.array([0, 1.42, 0]) + c; Q += [n[0], n[1] - 1.42, n[2]]; return I, Q
    def run(s, poses, pre=30, wind=None, floor=None, sub=30, hood=1., log=None, part=None, lantern='left', **kw):
        """poses: list of (local rotations, root). Returns cloth positions per frame."""
        fk = [s.p.fk(R, r) for R, r in poses]; C = [capsules(s.p, G, o, lantern) for G, o in fk]; N = [s.neck_targets(G, o) for G, o in fk]; s.start(*fk[0], part=part, **kw); out = []; wf = wind or (lambda t, X: None)
        for k in range(pre): s.c.frame(C[0][0], C[0][0], C[0][1], N[0], N[0], sub=sub, drag=2.2 if k < pre * .6 else .8, floor=floor, goal=s.hood_goal(*fk[0], hood) if part is None or k > pre * .5 else s.join(s.hood_goal(*fk[0], hood), s.curtain(*fk[0], *part)), wind=wf(0., s.c.X[s.T].mean(1)), selfc=k > 4)
        out.append(s.c.X.copy())
        for k in range(1, len(poses)): s.c.frame(C[k - 1][0], C[k][0], C[k][1], N[k - 1], N[k], sub=sub, floor=floor, goal=s.hood_goal(*fk[k], hood), wind=wf(k / 24, s.c.X[s.T].mean(1))); out.append(s.c.X.copy())
        return np.array(out, np.float32), fk


if __name__ == '__main__':
    import time; X, T, UV, i = cloak(); e = drape.edges_of(T); L = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1); print('verts', len(X), 'tris', len(T), 'edge', np.percentile(L, [0, 1, 50, 99, 100]).round(4), 'neck', len(i['neck']), 'hood', len(i['hood']), X.min(0).round(2), X.max(0).round(2))
