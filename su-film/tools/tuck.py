"""tuck.py in out [up]   the boy's neckline had slid down so that its lowest curve peeped out as a round patch below the other man's hand: the whole back of the shirt is drawn up a little, until the seam lies under the hand"""
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
a = sys.argv[1:]; d = dict(np.load(a[0], allow_pickle=True)); up = float(a[2]) if len(a) > 2 else .048; X = d['south_jacket_X'].astype(float); T = d['south_jacket_T'].astype(int); V = d['south_V'].astype(float); ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1))
# the skin of the back as a height map z(x, y)
k = (V[:, 2] < -.12) & (V[:, 1] > 1.10) & (V[:, 1] < 1.56) & (V[:, 0] > -.10) & (V[:, 0] < .30); B = V[k]; g = {}
for p in B: q = (int(p[0] // .010), int(p[1] // .010)); g[q] = min(g.get(q, 9.), p[2])
K = np.array([(i * .010 + .005, j * .010 + .005) for i, j in g]); z = np.array(list(g.values())); t = cKDTree(K); near = t.query_ball_point(K, .021); z2 = np.array([np.percentile(z[l], 15) for l in near]); ok = z - z2 < .02; f = LinearNDInterpolator(K[ok], z[ok])
c = .098; s = (X[:, 2] < -.22) & (np.abs(X[:, 0] - c) < .135) & (X[:, 1] > 1.12) & (X[:, 1] < 1.52); P = X[s]; w = ss(.135, .035, np.abs(P[:, 0] - c)) * np.where(P[:, 1] < 1.385, .3 * ss(1.12, 1.385, P[:, 1]) + .7 * np.clip((P[:, 1] - 1.12) / .265, 0, 1), ss(1.515, 1.385, P[:, 1])); y = P[:, 1] + up * w; dz = f(np.c_[P[:, 0], y]) - f(P[:, :2]); dz = np.where(np.isfinite(dz), dz, 0.); from scipy.ndimage import gaussian_filter
Q = np.c_[P[:, 0], y, P[:, 2] + dz]; tp = cKDTree(P); q, i = tp.query(P, 12); dz = dz[i].mean(1); Q[:, 2] = P[:, 2] + dz; Y = X.copy(); Y[s] = Q; e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); l0, l1 = (np.linalg.norm(q_[e[:, 0]] - q_[e[:, 1]], axis=1) for q_ in (X, Y)); m = (l0 > .002) & s[e].all(1); print('moved', int((w > .01).sum()), 'most', round(np.linalg.norm(Q - P, axis=1).max() * 1000, 1), 'mm; cloth stretched 50/95/99/100 %', (np.percentile(l1[m] / l0[m], [50, 95, 99, 100]) * 100 - 100).round(0))
sk, _ = cKDTree(V).query(Q); print('stand-off from the skin 1/50/99 %, mm', (np.percentile(sk, [1, 50, 99]) * 1000).round(1)); d['south_jacket_X'] = Y.astype(d['south_jacket_X'].dtype); np.savez(a[1], **d); print('saved', a[1])
