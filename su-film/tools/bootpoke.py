"""bootpoke.py take:frame ...   how far boots, trousers and gloves stand outside the cloak (cm) after everything has been tucked in"""
import sys, os, numpy as np, bpy; sys.path.insert(0, '/home/user/Runner/su-film/src'); import inkman, manview; from scipy.spatial import cKDTree; from mathutils import Matrix
R0 = '/tmp/claude-0/s/673020358756/scratchpad'; m = inkman.Man(R0 + '/paths.json'); nc = m.info['nc']; Tc = m.T[:m.info['first']]
co = lambda o: (lambda X: (o.data.vertices.foreach_get('co', X), X.reshape(-1, 3))[1])(np.empty(len(o.data.vertices) * 3))
for a in sys.argv[sys.argv.index('--') + 1:]:
    t, _, f = a.partition(':'); f = int(f or 0); bpy.ops.wm.read_factory_settings(use_empty=True); fo = next(f'{R0}/work/{q}/{t}' for q in ('man5', 'man4') if os.path.exists(f'{R0}/work/{q}/{t}_tunic.npz')); z = np.load(fo + '.npz'); v = manview.View(m, Matrix.Identity(4), lantern=None, clean=True); v.wear(np.load(fo + '_tunic.npz')['X']); v.set(z['X'][f], z['G'][f], z['o'][f], (0., 0.), f)
    X = manview.Z(z['X'][f].astype(float))[:nc]; cn = np.zeros((nc, 3)); fn = np.cross(X[Tc[:, 1]] - X[Tc[:, 0]], X[Tc[:, 2]] - X[Tc[:, 0]]); [np.add.at(cn, Tc[:, k], fn) for k in range(3)]; cn = inkman.nrm(cn); kd = cKDTree(X); c = manview.Z(z['o'][f][m.p.j('spine_1')][None])[0]; cn = cn * np.sign((cn * ((X - c) * [1, 1, 0])).sum(1).mean()); r = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.name.startswith(('cloak', 'void', 'mantle', 'Lantern', 'flame')) or not len(o.data.vertices): continue
        P = co(o); d, j = kd.query(P); h = ((P - X[j]) * cn[j]).sum(1); lat = np.linalg.norm(P - X[j] - h[:, None] * cn[j], axis=1); q = (d < .15) & (h > .001) & (lat < .02) & (P[:, 2] > X[:, 2].min() + .03); r.append(f"{o.name[:14]} {int(q.sum())}/{100 * h[q].max() if q.any() else 0:.1f}")
    print(t, f, ' | '.join(r), flush=True)
