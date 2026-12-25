"""pickv.py npz cx,cy,cz dist lens az,el size px,py[;px,py...]   the same for pictures made with soldiers2.py"""
import sys, math, numpy as np
a = sys.argv[1:]; d = np.load(a[0], allow_pickle=True); c = np.array(list(map(float, a[1].split(',')))); C = np.array([c[0], -c[2], c[1]]); az, el = (math.radians(float(k)) for k in a[4].split(',')[:2]); b = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)]); e = C + b * float(a[2]); f = -b; r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f); lens, W = float(a[3]), float(a[5]); inv = lambda q: np.array([q[0], q[2], -q[1]])
for k in a[6].split(';'):
    x, y = map(float, k.split(',')); D = f + r * (x - W / 2) / W * 36 / lens - u * (y - W / 2) / W * 36 / lens; D /= np.linalg.norm(D); o, D = inv(e), inv(D); print('pixel', k); L = []
    for n in ('south_jacket', 'north_jacket', 'south_trousers', 'north_trousers'):
        X, T = d[n + '_X'].astype(float), d[n + '_T']; A, B, G = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]; e1, e2 = B - A, G - A; p = np.cross(D, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; s = o - A; uu = np.where(ok, (s * p).sum(1) / np.where(ok, det, 1), -1); q = np.cross(s, e1); vv = np.where(ok, (q @ D) / np.where(ok, det, 1), -1); tt = np.where(ok, (e2 * q).sum(1) / np.where(ok, det, 1), -1)
        for j in np.nonzero((uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0))[0]: L.append((tt[j], n, str(d[n + '_names'][d[n + '_pid'][j]]), (o + D * tt[j]).round(3).tolist()))
    for q in sorted(L)[:4]: print('  ', round(q[0], 3), *q[1:])
