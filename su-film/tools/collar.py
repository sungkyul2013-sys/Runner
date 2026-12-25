"""collar.py in.npz out.npz   the teacher's right collar end had been rolled up beside his jaw: it is folded down again the way his left one lies, then laid on the cloth"""
import sys, numpy as np
from scipy.spatial import cKDTree
R0 = '/tmp/claude-0/s/673020358756/scratchpad/'; nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
d = dict(np.load(sys.argv[1], allow_pickle=True)); X = d['north_jacket_X'].astype(float); T = d['north_jacket_T']; pid = d['north_jacket_pid']; uv = d['north_jacket_uv']; m = pid == 5; Tc = T[m]; v = np.unique(Tc); U = np.full((len(X), 2), np.nan); U[Tc.ravel()] = uv[m].reshape(-1, 2); s, h = U[v].T; P = X[v].copy()
def normals(X, T): n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N = np.zeros_like(X); [np.add.at(N, T[:, k], n) for k in range(3)]; return nrm(N)
import json; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body; pp = json.load(open(R0 + 'paths.json')); p = body.Person(pp['body'], pp['h2b'], pp['actors'] + '/son/base.npz'); o = d['north_o'].astype(float); a, b = o[p.j('neck')], o[p.j('head')]; ax = nrm(b - a)
# the seam: position on the neckline for every s
e = h < .004; k = np.argsort(s[e]); se, Pe = s[e][k], P[e][k]; seam = lambda q: np.stack([np.interp(q, se, Pe[:, i]) for i in range(3)], 1); g = np.linspace(-.19, .19, 153); S_ = seam(g)
for _ in range(70): S_[1:-1] = (S_[:-2] + 2 * S_[1:-1] + S_[2:]) / 4
at = lambda q: np.stack([np.interp(q, g, S_[:, i]) for i in range(3)], 1); tan = nrm(np.gradient(S_, axis=0)); c = a + ((S_ - a) @ ax)[:, None] * ax; out = S_ - c; out = nrm(out - (out * tan).sum(1)[:, None] * tan); up = np.cross(tan, out); up *= np.sign((up @ ax))[:, None]; fr = lambda q, F: np.stack([np.interp(q, g, F[:, i]) for i in range(3)], 1)
def local(q, P): D = P - at(q); return np.stack([(D * fr(q, out)).sum(1), (D * fr(q, up)).sum(1), (D * fr(q, tan)).sum(1)], 1)
L = local(s, P); print('profiles in the frame of the seam (outward, up), cm:')
for nm, w in (('his left', (s > .06) & (s < .17)), ('his right', (s < -.06) & (s > -.17))): print(nm, [(round(float(x), 3), (100 * np.median(L[w & (np.abs(h - x) < .006)][:, :2], 0)).round(1).tolist()) for x in np.linspace(0, .07, 8)])
B = d['south_V'].astype(float); kb = cKDTree(B); J = d['south_jacket_X'].astype(float); kj = cKDTree(J); q = np.linspace(-.18, -.04, 8); Q = at(q); print('boy near the seam, cm: skin', (100 * kb.query(Q)[0]).round(1), 'jacket', (100 * kj.query(Q)[0]).round(1)); print('seam', Q.round(3).tolist())
if len(sys.argv) > 3 and sys.argv[3] == 'look': sys.exit()
# the way a worn collar falls: a stand of 2 cm, a soft fold, the leaf lying down on the shirt
hh = np.array([0, .010, .019, .025, .031, .040, .050, .060, .070]); oo = np.array([0, .0012, .0030, .0062, .0100, .0128, .0158, .0190, .0215]); uu = np.array([0, .0075, .0150, .0168, .0135, .0050, -.0045, -.0140, -.0232])
w = ss(-.015, -.055, s); w = np.where(s < 0, w, 0.); q = s; raw = seam(q); soft = ss(.0, .022, h)[:, None]; new = raw * (1 - soft) + at(q) * soft + fr(q, out) * np.interp(h, hh, oo)[:, None] + fr(q, up) * np.interp(h, hh, uu)[:, None]; end = np.clip((-.150 - s) / .04, 0, 1); new += fr(q, tan) * (-.010 * end * ss(.02, .07, h))[:, None]      # the point of the collar swings forward a little
Y = X.copy(); Y[v] = P * (1 - w[:, None]) + new * w[:, None]
# neighbours inside the collar, for smoothing
idx = -np.ones(len(X), int); idx[v] = np.arange(len(v)); E = np.concatenate([Tc[:, [0, 1]], Tc[:, [1, 2]], Tc[:, [2, 0]]]); E = idx[np.unique(np.sort(E, 1), axis=0)]; rest = np.linalg.norm(U[v][E[:, 0]] - U[v][E[:, 1]], axis=1)
rest3 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); J_ = T[~m]; ov = np.unique(J_); Nj = normals(X, J_); kd = cKDTree(X[ov]); bodyN = np.zeros_like(d['north_V'], float); Bd = d['north_V'].astype(float); kb2 = cKDTree(Bd); Fb = np.asarray(p.tri) if hasattr(p, 'tri') else None
Q = Y[v].copy(); fixed = (h < .002) | (w < 1e-3)
deg = np.bincount(E.ravel(), minlength=len(Q)).astype(float)
def soften(F, n):
    for _ in range(n): a_ = np.zeros_like(F); np.add.at(a_, E[:, 0], F[E[:, 1]]); np.add.at(a_, E[:, 1], F[E[:, 0]]); F = .5 * F + .5 * a_ / np.maximum(deg, 1)[:, None]; F[fixed] = 0
    return F
for it in range(12):
    dd, jj = kd.query(Q, 6); g_ = np.exp(-(dd / .008) ** 2) + 1e-6; g_ /= g_.sum(1, keepdims=True); C_ = (X[ov][jj] * g_[..., None]).sum(1); N_ = nrm((Nj[ov][jj] * g_[..., None]).sum(1)); side = ((Q - C_) * N_).sum(1); near = (dd[:, 0] < .016) & (h > .030) & (side > -.014); push = np.where(near, np.clip(.0034 - side, 0, .004), 0); F_ = soften(N_ * push[:, None], 6); Q = Q + 1.6 * F_
D = Q[E[:, 1]] - Q[E[:, 0]]; L_ = np.linalg.norm(D, axis=1); worst = np.argsort(-L_)[:6]; print('longest edges mm', [(U[v][E[k_, 0]].round(3).tolist(), round(1000 * float(L_[k_]), 1), round(1000 * float(rest[k_]), 1)) for k_ in worst])
Y[v] = Q; st = np.linalg.norm(Q[E[:, 1]] - Q[E[:, 0]], axis=1) / rest; print('stretch 1/50/99 %', np.percentile(st, [1, 50, 99]).round(2), 'before', np.percentile(rest3 / rest, [1, 50, 99]).round(2)); L2 = local(s, Q)
for nm, w_ in (('his left', (s > .06) & (s < .17)), ('his right', (s < -.06) & (s > -.17))): print(nm, [(round(float(x), 3), (100 * np.median(L2[w_ & (np.abs(h - x) < .006)][:, :2], 0)).round(1).tolist()) for x in np.linspace(0, .07, 8)])
print('nearest skin now, cm', (100 * kb2.query(Q)[0]).min().round(2), 'moved mm 50/99', (1000 * np.percentile(np.linalg.norm(Q - P, axis=1), [50, 99])).round(1)); d['north_jacket_X'] = Y.astype(np.float32); np.savez(sys.argv[2], **d); print('saved', sys.argv[2])
