"""pick.py npz ex,ey,ez ax,ay,az lens W H px,py[;px,py...]   which point of the clothes is seen at a picture position (camera given in the trench's coordinates)"""
import sys, numpy as np
a = sys.argv[1:]; d = np.load(a[0], allow_pickle=True); e, t = (np.array(list(map(float, k.split(',')))) for k in a[1:3]); lens, W, H = float(a[3]), float(a[4]), float(a[5]); f = t - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f); back = lambda q: np.array([.15 - q[0], q[2] - .015, q[1]]); bd = lambda q: np.array([-q[0], q[2], q[1]])
for k in a[6].split(';'):
    x, y = map(float, k.split(',')); D = f + r * (x - W / 2) / W * 36 / lens - u * (y - H / 2) / W * 36 / lens; D /= np.linalg.norm(D); o, D = back(e), bd(D); print('pixel', k)
    for n in ('south_jacket', 'south_trousers', 'north_jacket', 'south_V', 'north_V'):
        if n.endswith('_V'): continue
        X, T = d[n + '_X'].astype(float), d[n + '_T']; A, B, C = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]; e1, e2 = B - A, C - A; p = np.cross(D, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; s = o - A; uu = np.where(ok, (s * p).sum(1) / np.where(ok, det, 1), -1); q = np.cross(s, e1); vv = np.where(ok, (q @ D) / np.where(ok, det, 1), -1); tt = np.where(ok, (e2 * q).sum(1) / np.where(ok, det, 1), -1); h = (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0); i = np.nonzero(h)[0]; i = i[np.argsort(tt[i])]
        for j in i[:5]: print('  ', n, 'piece', str(d[n + '_names'][d[n + '_pid'][j]]), 'at', (o + D * tt[j]).round(3).tolist(), 'distance', tt[j].round(3), 'front' if (np.cross(e1[j], e2[j]) @ D) < 0 else 'back side')
