"""press.py in.npz out.npz   a hand that lies on the other man's cloth presses it in: cloth points above the hand go under it, smoothly"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src')
import body, layers, headmesh as hm
from scipy.spatial import cKDTree
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); D = dict(np.load(sys.argv[1])); own = np.array(p.names)[p.w.argmax(0)]; arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own]) & ~p.isHead; hand = np.array(['hand' in n for n in own]) & ~p.isHead
for w, o in (('south', 'north'), ('north', 'south')):
    A, B = D[o + '_V'].astype(float), D[w + '_V'].astype(float); F = layers.Over(B, hm.normals(B, p.quads), ~arm)
    for rnd in range(4):
        n_ = 0
        for g in ('jacket', 'trousers'):
            k = f'{w}_{g}_X'; X = D[k].astype(float); ok, h, n, f = F(X, .08); ok2, h2, _, f2 = F(A[hand], .09); near = h2[ok2] < .06; hf, hh = f2[ok2][near], h2[ok2][near]
            if not len(hf): continue
            t = cKDTree(hf); idx = np.nonzero(ok)[0]; d, j = t.query(f[ok], k=6, distance_upper_bound=.012); j = np.minimum(j, len(hh) - 1); lim = np.where(np.isfinite(d), hh[j] - .0009, 9.).min(1); lim2 = np.where(np.isfinite(d), hh[j] - .0009 + (np.maximum(d - .0035, 0) * 1.1), 9.).min(1); over = h[ok] - lim2; m = (over > 0) & (over < .045); X[idx[m]] -= n[ok][m] * over[m][:, None]; n_ += int(m.sum()); D[k] = X.astype(D[k].dtype)
        print(w, 'cloth points pressed', n_, flush=True)
        if n_ < 5: break
np.savez(sys.argv[2], **D)
