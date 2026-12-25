"""pokes.py take[:frame,frame..] ...   how far each hand stands outside the cloak (cm), for every frame asked"""
import sys, os, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import inkman; from scipy.spatial import cKDTree
R0 = '/tmp/claude-0/s/673020358756/scratchpad'; m = inkman.Man(R0 + '/paths.json'); p = m.p; own = np.array(p.own); nc = m.info['nc']; Tc = m.T[:m.info['first']]
for a in sys.argv[1:]:
    t, _, fr = a.partition(':'); fo = next(f'{R0}/work/{q}/{t}' for q in ('man5', 'man4') if os.path.exists(f'{R0}/work/{q}/{t}.npz')); z = np.load(fo + '.npz'); n = len(z['X']); fs = [int(k) for k in fr.split(',')] if fr else range(0, n, max(1, n // 12))
    for f in fs:
        X = z['X'][f].astype(float); G, o = z['G'][f], z['o'][f]; V = p.verts(G, o); cn = np.zeros((nc, 3)); fn = np.cross(X[Tc[:, 1]] - X[Tc[:, 0]], X[Tc[:, 2]] - X[Tc[:, 0]]); [np.add.at(cn, Tc[:, k], fn) for k in range(3)]; cn = inkman.nrm(cn); kd = cKDTree(X[:nc]); ax = o[p.j('spine_1')]; cn = cn * np.sign((cn * ((X[:nc] - ax) * [1, 0, 1])).sum(1).mean()); r = []
        for sd in ('left', 'right'):
            i = np.nonzero([k.startswith(sd + '_hand') or k.startswith(sd + '_wrist') for k in own])[0]; d, j = kd.query(V[i]); h = ((V[i] - X[j]) * cn[j]).sum(1); q = (d < .25) & (h > -.002); r.append(f'{sd} {100 * q.mean():.0f}% max {100 * h[q].max() if q.any() else 0:.1f}cm')
        print(t, f, ' | '.join(r), flush=True)
