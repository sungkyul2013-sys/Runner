"""How far is the soil photograph stretched on the trench wall? Ratio of real length to length in the photograph, along the wall's height and its run."""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import trench as X, earth as E
c = json.load(open('work/trench.json')); c.update(json.load(open('work/wall2.json'))); tr = X.Trench(c); K = tr.K; ss = X.ss
u = np.linspace(K[1] - .3, K[4], 700); t = np.linspace(-1.3, -.7, 300); U, V = np.meshgrid(u, t, indexing='ij'); P = tr.P(U, V)
a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(a, b); N /= np.linalg.norm(N, axis=-1, keepdims=True); N *= np.sign(N[..., 0].mean())
W = E.tri_w(N.reshape(-1, 3)).reshape(N.shape); Q, A = E.skin(P.reshape(-1, 3), N.reshape(-1, 3), 5, wall='brown_mud_dry', top='brown_mud_rocks_01', amp=(.0165, .0066), mix=np.zeros(U.size), k=.1, least=.004, mid=.3, cut=np.array([0., 1., 0.]), cuts=.8, honest=True); Q = Q.reshape(P.shape)
q = Q.reshape(P.shape); dom = W.argmax(-1); ab = np.array([[1, 2], [0, 2], [0, 1]])[dom]; tx = np.take_along_axis(P, ab, 2)
for nm, ax in (('height', 0), ('run', 1)):
    r = np.linalg.norm(np.gradient(q, axis=ax), axis=-1) / np.maximum(np.linalg.norm(np.gradient(tx, axis=ax), axis=-1), 1e-9); print(nm, 'median by height band'); print([(round(float(P[i:i + 70, :, 2].mean()), 2), round(float(np.median(r[i:i + 70])), 2), round(float(np.percentile(r[i:i + 70], 90)), 2)) for i in range(0, 700, 70)])
print('dominant axis share by band', [(round(float(P[i:i + 70, :, 2].mean()), 2), [round(float((dom[i:i + 70] == k).mean()), 2) for k in range(3)], N[i:i + 70].mean((0, 1)).round(2).tolist()) for i in range(0, 700, 70)])
