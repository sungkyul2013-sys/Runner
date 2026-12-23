"""What the needle leaves behind, drawn on the flat pattern: felled seams with their two rows of stitching, puckers, roped hems, a placket,
worn edges and sweat. One height map (16 bit, millimetres) and one colour-coded mask per garment, plus a way back from the pattern to the
cloth in space for everything that is sewn on (pockets, buttons, belts)."""
import numpy as np, cv2, os
from scipy.spatial import cKDTree
import tailor as W

ss, nrm = W.ss, W.nrm
LOW, SPAN = -1.5, 4.5                   # height map: 0..65535 = LOW..LOW+SPAN millimetres


def noise(shape, cell, seed, octaves=4, k=.5):
    r = np.random.default_rng(seed); out = np.zeros(shape, np.float32); a = 1.; t = 0
    for o in range(octaves):
        h, w = [max(2, int(n / (cell / 2 ** o)) + 3) for n in shape]; out += a * cv2.resize(r.random((h, w), np.float32), shape[::-1], interpolation=cv2.INTER_CUBIC); t += a; a *= k
    return out / t


class Atlas:
    """Lays the pieces of a garment side by side on one sheet."""
    def __init__(s, g, ppm=3000., width=1.32, pad=.006):
        s.g, s.ppm = g, ppm; box = {n: (g.poly[n].min(0) - pad, g.poly[n].max(0) + pad) for n in g.names}; s.at = {}; x = y = row = 0.
        for n in sorted(g.names, key=lambda n: -(box[n][1] - box[n][0])[1]):
            w, h = box[n][1] - box[n][0]
            if x + w > width: x, y, row = 0., y + row, 0.
            s.at[n] = (box[n][0], np.array([x, y]), (w, h)); x += w; row = max(row, h)
        s.size = max(width, y + row); s.n = int(np.ceil(s.size * ppm / 64) * 64); s.size = s.n / ppm

    def uv(s, cuv, pid):
        """Corner coordinates of the triangles on the sheet, 0..1."""
        o = np.array([s.at[n][1] - s.at[n][0] for n in s.g.names]); return (cuv + o[pid][:, None]) / s.size

    def paint(s, path, hem=None, seed=0, sweat=None, placket=None, seam=.0085, pucker=.38):
        g, f = s.g, s.ppm; hem = hem or {}; H = np.zeros((s.n, s.n), np.float32); M = np.zeros((s.n, s.n, 3), np.float32); M[..., 2] = .5; over = {a for _, a, b in g.sewn}; sewn = over | {b for _, a, b in g.sewn}; rng = np.random.default_rng(seed)
        for k, p in enumerate(g.pieces):
            lo, o, (w, h) = s.at[p.name]; x0, y0 = np.round(o * f).astype(int); nx, ny = int(w * f), int(h * f); X, Y = np.meshgrid(lo[0] + (np.arange(nx) + .5) / f, lo[1] + (np.arange(ny) + .5) / f); ins = np.zeros((ny, nx), np.uint8); cv2.fillPoly(ins, [np.round((g.poly[p.name] - lo) * f).astype(np.int32)], 1); ins = cv2.dilate(ins, np.ones((9, 9), np.uint8)) > 0; Q = np.stack([X[ins], Y[ins]], 1); z = np.zeros(len(Q), np.float32); th = np.zeros(len(Q), np.float32); wear = np.zeros(len(Q), np.float32); n1, n2, n3 = [noise((ny, nx), c * f, seed * 31 + 7 * k + i)[ins] for i, c in enumerate((.09, .022, .006))]
            def along(names):
                pts, ls, base = [], [], 0.
                for e in names: P = dict(p.edges)[e]; L = W.length(P); q = W.spread(P, max(2, int(L / .0004))); pts.append(q); ls.append(base + np.linspace(0, L, len(q))); base += L + .05
                t = cKDTree(np.concatenate(pts)); return t, np.concatenate(ls)
            def rows(d, l, at, step=.0031, half=.00030): return sum(np.exp(-((d - a) / half) ** 2) * ss(.12, .30, 1 - np.abs(((l + 7 * a) / step) % 1 * 2 - 1) + .14) for a in at)
            for kind, names in (('over', [e for e, _ in p.edges if (p.name, e) in over and e != 'cf']), ('under', [e for e, _ in p.edges if (p.name, e) in sewn - over and e != 'cf']), ('free', [e for e, _ in p.edges if (p.name, e) not in sewn])):
                if not names: continue
                t, ls = along(names); d, i = t.query(Q, distance_upper_bound=.075, workers=2); ok = np.isfinite(d); d = np.where(ok, d, 1.); l = np.where(ok, ls[np.minimum(i, len(ls) - 1)], 0.); fr = 1 / .0088; ph = 2 * np.pi * (l * fr + 1.1 * np.interp(l, np.linspace(0, l.max() + .01, 90), rng.normal(0, .55, 90).cumsum() * .25)); am = np.interp(l, np.linspace(0, l.max() + .01, 240), rng.uniform(.15, 1.25, 240))
                if kind == 'free':
                    wd = hem.get(p.name.rstrip('LR'), hem.get('', .022)); r_ = (.32 * np.sin(ph * .9 + 2 * np.pi * d / .012 * .55) * am) * ss(0, .003, d) * ss(wd, wd - .004, d); z += .62 * ss(wd + .0003, wd - .0003, d) + r_ - .30 * np.exp(-((d - wd + .0016) / .0009) ** 2); q = rows(d, l, (wd - .0016,) + ((.0020,) if wd > .03 or wd < .01 else ())); z += .16 * q; th += q; wear += .9 * np.exp(-(d / .0011) ** 2) * (.5 + n3) + .55 * np.clip(r_ / .32, 0, 1) + .35 * np.exp(-((d - wd) / .0010) ** 2)
                else:
                    a = pucker * am * np.sin(ph) * np.exp(-(d / .0085) ** 2) * ss(-.0004, .0012, d); z += a; wear += .55 * np.clip(a / pucker, 0, 1) * (.4 + n3)
                    if kind == 'over': z += .60 * ss(seam + .0004, seam - .0004, d) - .32 * np.exp(-(d / .0006) ** 2); q = rows(d, l, (.0018, seam - .0014)); z += .14 * q - .16 * (np.exp(-((d - .0018) / .0010) ** 2) + np.exp(-((d - seam + .0014) / .0010) ** 2)); th += q; wear += .45 * np.exp(-((d - seam) / .0009) ** 2) + .5 * np.exp(-(d / .0009) ** 2)
                    else: z -= .25 * np.exp(-(d / .0010) ** 2)
            if placket and p.name in placket:
                t, ls = along(['cf']); d, i = t.query(Q, distance_upper_bound=.05, workers=2); ok = np.isfinite(d); d = np.where(ok, d, 1.); l = np.where(ok, ls[np.minimum(i, len(ls) - 1)], 0.); q = rows(d, l, (.0050, .0370)); z += 1.3 * ss(.0385, .0378, d) + .14 * q; th += q; wear += .7 * np.exp(-(d / .0012) ** 2)
            wet = np.zeros(len(Q), np.float32)
            for (nm, cx, cy, rx, ry, a) in (sweat or ()):
                if nm != p.name: continue
                e = np.hypot((Q[:, 0] - cx) / rx, (Q[:, 1] - cy) / ry) + (n1 - .5) * 1.1 + (n2 - .5) * .35; wet = np.maximum(wet, a * ss(1.0, .80, e)); wear += .30 * np.exp(-((e - 1.03) / .035) ** 2) * a          # salt left at the rim
            v = H[y0:y0 + ny, x0:x0 + nx]; v[ins] = z; v = M[y0:y0 + ny, x0:x0 + nx]; v[ins] = np.stack([np.clip(th, 0, 1), np.clip(wet, 0, 1), np.clip(.5 * np.clip(wear, 0, 1) + .5 * np.clip(.5 + .9 * (n1 - .5) + .5 * (n2 - .5) + .10 * np.sin(3.1 * k + seed), 0, 1), 0, 1)], 1)
        cv2.imwrite(path + '_h.png', (np.clip((H[::-1] - LOW) / SPAN, 0, 1) * 65535).astype(np.uint16)); cv2.imwrite(path + '_m.png', (np.clip(M[::-1, :, ::-1], 0, 1) * 255).astype(np.uint8)); return s


class Flat:
    """From the pattern to the cloth in space."""
    def __init__(s, T, uv, pid, names, X):
        s.T, s.uv, s.pid, s.names, s.X = T, uv, pid, list(names), np.asarray(X, float); s.tree = {}; f = np.cross(s.X[T[:, 1]] - s.X[T[:, 0]], s.X[T[:, 2]] - s.X[T[:, 0]]); s.N = nrm(np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), minlength=len(s.X)) for k in range(3)], 1))
        for k, n in enumerate(s.names): q = np.nonzero(pid == k)[0]; s.tree[n] = (q, cKDTree(uv[q].mean(1))) if len(q) else None
    def find(s, name, xy, k=14):
        ids, t = s.tree[name]; _, i = t.query(xy, k=min(k, len(ids))); tr = ids[i]; a = s.uv[tr]; e1, e2 = a[:, :, 1] - a[:, :, 0], a[:, :, 2] - a[:, :, 0]; q = np.asarray(xy)[:, None] - a[:, :, 0]; D = e1[..., 0] * e2[..., 1] - e1[..., 1] * e2[..., 0]; b = (q[..., 0] * e2[..., 1] - q[..., 1] * e2[..., 0]) / D; c = (e1[..., 0] * q[..., 1] - e1[..., 1] * q[..., 0]) / D; w = np.stack([1 - b - c, b, c], -1); j = w.min(-1).argmax(1); r = np.arange(len(j)); return tr[r, j], np.clip(w[r, j], -.2, 1.2)
    def __call__(s, name, xy, lift=0.):
        t, w = s.find(name, np.asarray(xy, float)); v = s.T[t]; P = (s.X[v] * w[..., None]).sum(1); N = nrm((s.N[v] * w[..., None]).sum(1)); return P + N * np.asarray(lift, float).reshape(-1, 1) if np.ndim(lift) else P + N * lift, N
