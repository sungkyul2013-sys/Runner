"""iron.py in.npz out.npz who cx,cy,cz radius [rounds]   a roll of cloth that has pushed itself up over the collar falls flat again: the shirt goes down to the skin, the collar is laid on top of it"""
import sys, numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
a = sys.argv[1:]; d = dict(np.load(a[0], allow_pickle=True)); who = a[2]; oth = 'north' if who == 'south' else 'south'; c = np.array(list(map(float, a[3].split(',')))); r = float(a[4]); N = int(a[5]) if len(a) > 5 else 220; ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1)); nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
X = d[who + '_jacket_X'].astype(float); T = d[who + '_jacket_T'].astype(int); pid = d[who + '_jacket_pid']; nm = [str(k) for k in d[who + '_jacket_names']]; V = d[who + '_V'].astype(float); O = np.concatenate([d[oth + '_jacket_X'], d[oth + '_V']]).astype(float); t = cKDTree(V); to = cKDTree(O); n = len(X); col = pid == nm.index('collar'); cv = np.unique(T[col]); sv = np.unique(T[~col]); only = np.setdiff1d(cv, sv)
def graph(F): e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); return A, np.maximum(np.asarray(A.sum(1)).ravel(), 1)
def normals(P, F): m = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); Q = np.zeros_like(P); [np.add.at(Q, F[:, k], m) for k in range(3)]; return nrm(Q)
w = ss(r, r * .45, np.linalg.norm(X - c, axis=1)); As, ds = graph(T[~col]); Ac, dc = graph(T[col]); Y = X.copy(); s = np.zeros(n, bool); s[sv] = True; b = np.zeros(n, bool); b[only] = True
def skin(P): q, i = t.query(P, k=6); g = 1 / np.maximum(q, 1e-4) ** 2; g /= g.sum(1, keepdims=True); return (V[i] * g[..., None]).sum(1)
act = np.nonzero(s & (w > 0))[0]; ca = np.nonzero(b & (w > 0))[0]
for k in range(N):
    Y[act] += (((As @ Y) / ds[:, None] - Y) * (w * .5)[:, None])[act]; P = Y[act]; S_ = skin(P); u = P - S_; q = np.linalg.norm(u, axis=1); goal = .0085; Y[act] = P - u / np.maximum(q, 1e-6)[:, None] * (np.maximum(q - goal, 0) * w[act] * .05)[:, None]; q, _ = t.query(Y[act]); low = q < .0055; u = Y[act] - skin(Y[act]); Y[act] = np.where(low[:, None], Y[act] + u / np.maximum(np.linalg.norm(u, axis=1), 1e-6)[:, None] * (.0055 - q)[:, None], Y[act])
    if k % 4 == 3:
        Nj = normals(Y, T[~col]); tk = cKDTree(Y[sv]); Y[ca] += (((Ac @ Y) / dc[:, None] - Y) * (w * .4)[:, None])[ca]; dd, jj = tk.query(Y[ca], 6); g = np.exp(-(dd / .008) ** 2) + 1e-6; g /= g.sum(1, keepdims=True); C = (Y[sv][jj] * g[..., None]).sum(1); M = nrm((Nj[sv][jj] * g[..., None]).sum(1)); side = ((Y[ca] - C) * M).sum(1); Y[ca] += M * (np.clip(.0036 - side, -.0008, .003) * (dd[:, 0] < .025) * w[ca])[:, None]
# keep a hair's breadth from the other man where they touched before
q0, _ = to.query(X); q1, j1 = to.query(Y); near = (q1 < np.minimum(q0, .0025)) & (w > 0); print('closer to the other man than before:', int(near.sum()))
m = np.linalg.norm(Y - X, axis=1); print('moved', int((m > .001).sum()), 'points, most', round(m.max() * 1000, 1), 'mm; stand-off of the shirt there before', (np.percentile(t.query(X[act])[0], [50, 95, 100]) * 100).round(1), 'after', (np.percentile(t.query(Y[act])[0], [50, 95, 100]) * 100).round(1)); d[who + '_jacket_X'] = Y.astype(d[who + '_jacket_X'].dtype); np.savez(a[1], **d); print('saved', a[1])
