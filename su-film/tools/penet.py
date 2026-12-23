"""How deep does any part of one man lie inside the other? (millimetres, real body surfaces, not capsules)"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src')
import body, pair, headmesh as hm
from scipy.spatial import cKDTree
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); own = np.array(p.names)[p.w.argmax(0)]
print('body verts', len(p.V), 'quads', p.quads.shape, 'head verts', int(p.isHead.sum())); two = pair.both(p)
part = np.array(['head' if h else 'hand' if 'hand' in n else 'forearm' if 'elbow' in n else 'upper arm' if 'arm' in n or 'shoulder' in n else 'leg' if any(q in n for q in ('leg', 'knee', 'foot', 'toe')) else 'torso' for n, h in zip(own, p.isHead)])
for a, b in (('south', 'north'), ('north', 'south')):
    A, B = two[a][0], two[b][0]; N = hm.normals(B, p.quads); T = cKDTree(B); d, i = T.query(A, k=4); s = np.einsum('nkj,nkj->nk', A[:, None] - B[i], N[i]); inside = (s < 0).all(1); dep = np.where(inside, np.abs(s).min(1), 0) * 1000
    for q in ('hand', 'forearm', 'upper arm', 'torso', 'head', 'leg'):
        k = part == q; sides = {}
        for sd in ('left', 'right'): m = k & np.array([n.startswith(sd) for n in own]); sides[sd] = (round(float(dep[m].max()), 1), int((dep[m] > 2).sum()), int(m.sum())) if m.any() else None
        print(f'{a:6s} {q:10s} deepest {dep[k].max():6.1f} mm   sunk verts {int((dep[k] > 2).sum()):5d} / {int(k.sum())}   into {part[i[k][dep[k].argmax()][0]] if dep[k].max() > 0 else "-":10s}', sides if q in ('hand', 'forearm') else '')
