"""Is any point of a hand, forearm or face of one man covered by the other's clothes where it should lie on top? Heights over the wearer's own skin."""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src')
import body, hug, layers, headmesh as hm
from scipy.spatial import cKDTree
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = np.load(sys.argv[1]); own = np.array(p.names)[p.w.argmax(0)]; arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own]) & ~p.isHead
part = {'hand': np.array(['hand' in n for n in own]) & ~p.isHead, 'forearm': np.array(['elbow' in n for n in own]) & ~p.isHead}
for w, o in (('south', 'north'), ('north', 'south')):
    A, B = d[o + '_V'].astype(float), d[w + '_V'].astype(float); s = hug.Field.exact(B, hm.normals(B, p.quads), A) * 1000; print(f'{o} body inside {w} body: deepest {max(0, -s.min()):.1f} mm'); F = layers.Over(B, hm.normals(B, p.quads), ~arm); X = np.concatenate([d[f'{w}_{q}_X'] for q in ('jacket', 'trousers')]).astype(float); ok, h, n, f = F(X, .08); t = cKDTree(f[ok]); hh = h[ok]
    for q, m in part.items():
        ok2, h2, _, f2 = F(A[m], .09); j = t.query_ball_point(f2[ok2], .004); top = np.array([hh[i].max() if len(i) else -9. for i in j]); near = h2[ok2] < .06; ov = (top - h2[ok2]) * 1000; k = near & (ov > .5) & (ov < 40); print(f'   {o} {q:8s} points under {w} cloth: {int(k.sum())} of {int(near.sum())}, deepest {ov[k].max() if k.any() else 0:.1f} mm')
