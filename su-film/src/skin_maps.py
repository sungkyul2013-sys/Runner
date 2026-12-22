"""Bake skin maps for a GNM head: pores, micro relief, wrinkles, blood and melanin. Units: millimetres."""
import sys, os, time, json, numpy as np, cv2
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm, fields as F


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blob(P, c, r):
    r = np.broadcast_to(np.asarray(r, np.float32), 3); q = 0.0
    for k in range(3): q = q + ((P[:, k] - c[k]) / r[k]) ** 2
    return np.exp(-q)


def mir(P, c, r): return blob(P, c, r) + blob(P, (-c[0], c[1], c[2]), r)


def dist2poly(P, poly, reach):
    """Distance from points to a dense 3D polyline plus its arc parameter 0..1."""
    t = cKDTree(poly); d = np.full(len(P), 1e3, np.float32); s = np.zeros(len(P), np.float32)
    lo, hi = poly.min(0) - reach, poly.max(0) + reach; k = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
    if len(k): dd, i = t.query(P[k], workers=2, distance_upper_bound=reach); ok = np.isfinite(dd); d[k[ok]] = dd[ok]; s[k[ok]] = i[ok] / max(len(poly) - 1, 1)
    return d, s


def main(cfg):
    S, out, rc, rh = cfg['base'], cfg['out'], cfg['color_res'], cfg['height_res']; os.makedirs(out, exist_ok=True); T0 = time.time()
    rng = np.random.default_rng(cfg['seed']); age = cfg['age']; log = lambda *a: print(f'[{time.time()-T0:5.1f}s]', *a, flush=True)
    d = np.load(S); V = d['V'] * 1000.; Q, uv, tile = d['quads'], d['uv'], d['tile']; names = list(d['names']); g = d['groups']
    M, q1, uv1, _ = hm.subdivide(Q[tile == 1001], len(V), uv[tile == 1001]); M2, q2, uv2, _ = hm.subdivide(q1, M.shape[0], uv1); A = M2 @ M; V2 = A @ V
    lipw = A @ g[names.index('upper_lip')] + A @ g[names.index('lower_lip')]; ear = A @ g[names.index('ears')]; sock = A @ (g[names.index('mouth_sock')] + g[names.index('eye_sockets')])
    tri = np.r_[q2[:, [0, 1, 2]], q2[:, [0, 2, 3]]]; tuv = np.r_[uv2[:, [0, 1, 2]], uv2[:, [0, 2, 3]]].astype(np.float32)
    val = np.c_[V2, lipw, ear, sock].astype(np.float32)
    img, cov = F.raster(tuv, val[tri], rc); log('raster colour', cov.mean())
    # ---------- anatomy fields on any point set
    N = hm.normals(V2, q2); front = (N[:, 2] > .15) & (V2[:, 2] > 60) & (sock < .5); ft = cKDTree(V2[front][:, :2]); fv = V2[front]
    def onto(xy, step=.15):
        xy = np.asarray(xy, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; n = max(int(s[-1] / step), 8); u = np.linspace(0, s[-1], n)
        p = np.c_[CubicSpline(s, xy[:, 0])(u), CubicSpline(s, xy[:, 1])(u)]; j = np.cumsum(rng.normal(0, 1, (n, 2)), 0); j -= np.linspace(j[0], j[-1], n); j = cv2.GaussianBlur(j.astype(np.float32), (1, 0 or 31), 7); p += j / max(np.abs(j).max(), 1e-6) * .35
        dd, i = ft.query(p, k=4); w = 1 / (dd + .05); w /= w.sum(1, keepdims=True); return np.c_[p, (fv[i][:, :, 2] * w).sum(1)]
    both = lambda pts: [onto(pts), onto([(-x + rng.normal(0, .5), y + rng.normal(0, .5)) for x, y in pts])]
    wr = []   # polyline, static depth, dynamic depth, width
    def add(ps, sd, dd, w): wr.extend((p, sd * rng.uniform(.8, 1.2), dd * rng.uniform(.8, 1.2), w) for p in ps)
    add(both([(18.5, 295.6), (26, 292.6), (34, 291.8), (41.5, 294)]), .07 * age, .10, .28)
    add(both([(17, 293), (23.5, 288.3), (31.5, 286.2), (39.5, 287.6)]), .13 * age, .12, .9)
    add(both([(27, 290.6), (33, 289.4), (39, 290.4)]), .05 * age, .08, .22); add(both([(22, 291.2), (28, 288.6), (35, 287.8)]), .045 * age, .07, .2)
    for e, s, q in (((57, 306), .07, .26), ((59.5, 301), .09, .30), ((58, 295.5), .08, .28), ((54, 291), .05, .2)): add(both([(47.5, 300 + (e[1] - 300) * .15), ((47.5 + e[0]) / 2, 300 + (e[1] - 300) * .65), e]), s * age, q, .32)
    add(both([(16.5, 262.5), (21.5, 255), (26.8, 246), (30.6, 236.5)]), .11 * age, .26, 1.7); add(both([(26.6, 228), (28.4, 221), (28.8, 213.5)]), .05 * age, .10, 1.4)
    for y, w in ((327.5, .55), (335, .6), (342.5, .6), (349, .5)):
        x = np.linspace(-37, 37, 9); add([onto(np.c_[x, y + 2.2 * np.cos(x / 19) + rng.normal(0, .7, 9)])], .055 * age, .42, w)
    add(both([(4.2, 311.5), (5.0, 317), (6.0, 323)]), .05 * age, .45, .55); add(both([(8.3, 313.5), (9.6, 318.5)]), .02 * age, .25, .5); add(both([(6.5, 301), (9.5, 297.5), (11.5, 293)]), .015, .16, .4)
    log('wrinkles', len(wr))
    def zones(P):
        z = {}
        z['nose'] = np.clip(blob(P, (0, 266, 140), (15, 17, 26)) + .75 * mir(P, (13.5, 261, 126), 9), 0, 1); z['cheek_in'] = np.clip(mir(P, (25, 268, 117), (15, 19, 22)), 0, 1)
        z['cheek'] = np.clip(mir(P, (41, 266, 106), (20, 19, 24)), 0, 1); z['fore'] = np.clip(blob(P, (0, 336, 116), (42, 20, 40)), 0, 1); z['chin'] = np.clip(blob(P, (0, 206, 120), (22, 15, 26)), 0, 1)
        z['under'] = np.clip(mir(P, (30, 289.5, 112), (15, 6.5, 16)), 0, 1); z['lid'] = np.clip(mir(P, (31, 305.5, 113), (15, 6, 14)), 0, 1); z['inner'] = np.clip(mir(P, (15.5, 298, 113), (6.5, 8, 10)), 0, 1)
        z['perioral'] = np.clip(blob(P, (0, 231, 126), (34, 18, 30)), 0, 1); z['neck'] = ss(196, 176, P[:, 1]) * ss(-60, 0, P[:, 2]); return z
    # ---------- colour (4k)
    k = np.nonzero(cov.reshape(-1))[0]; X = img.reshape(-1, 6)[k]; P = X[:, :3]; lw, ew, sw = X[:, 3], X[:, 4], X[:, 5]; z = zones(P); n = lambda f, o, s: F.fbm(P, f, o, s)
    n8, n3, n1, nf = n(1 / 14, 3, 11), n(1 / 5, 3, 23), n(1 / 1.7, 3, 37), n(1 / .5, 2, 51)
    lip = ss(.24, .86, lw + .10 * n3 + .07 * n1) ** 1.15; H = .10 + .03 * n8 + .040 * n3 + .030 * n1 + .012 * nf; Me = .05 + .05 * n8 + .030 * n3 + .022 * n1 + .012 * nf
    H += .21 * z['cheek'] * (1 + .5 * n3) + .15 * z['cheek_in'] + .24 * z['nose'] * (1 + .35 * n1) + .13 * z['chin'] + .16 * z['lid'] + .17 * z['inner'] + .13 * z['under'] + .08 * z['perioral'] - .05 * z['fore']
    Me += (.03 + .09 * age) * z['under'] + .10 * z['lid'] + .10 * z['inner'] + .03 * z['fore'] + .07 * z['perioral'] + .05 * z['neck'] + .05 * z['cheek'] * age
    H += .46 * np.clip(ew, 0, 1); jawz = np.clip(ss(236, 205, P[:, 1]) * ss(20, 60, P[:, 2]) + .8 * z['perioral'], 0, 1) * (1 - lip); car = .20 * z['fore'] + .05 * z['under'] + .06 * z['neck']; cool = cfg.get('cool', .07) * jawz * (1 + .5 * n3); H += .22 * ss(5, 0, np.abs(np.abs(P[:, 0]) - 8.5)) * ss(4, 0, np.abs(P[:, 1] - 254.5)) * (P[:, 2] > 116)
    # capillaries around the nose wings and cheeks
    v = np.abs(F.fbm(P, 1 / 3.1, 3, 77)); H += .16 * ss(.045, 0, v) * np.clip(z['nose'] * .8 + z['cheek_in'] + .5 * z['cheek'], 0, 1) * ss(-.1, .5, F.fbm(P, 1 / 9., 2, 78))
    # freckles, age spots, moles
    tw = np.clip((V2[tri[:, 0], 2] - 55) / 40, 0, 1) * (sock[tri[:, 0]] < .3); tr3 = V2[tri]
    for sp, lo, hi, dep, frac, sd in ((5.5, .22, .50, .16 * cfg['spots'], .5, 1), (16, .7, 1.7, .10 * cfg['spots'], .5, 2), (52, .40, .80, .8, .30 * cfg['spots'], 3)):
        fp, _, _ = F.blue_points(tr3, tw, sp, np.random.default_rng(cfg['seed'] * 10 + sd)); fp = fp[rng.random(len(fp)) < frac]; r = rng.uniform(lo, hi, len(fp)); a = dep * rng.uniform(.4, 1.1, len(fp)); cs = hi * 3
        d1, _, ix = F.nearest2(P.astype(np.float64), fp, cs, *F.grid_build(fp, cs), np.ones(3)); ok = ix >= 0; q = np.zeros(len(P), np.float32); q[ok] = a[ix[ok]] * ss(1.25, .55, d1[ok] / r[ix[ok]] + .25 * n1[ok]); Me += q * (1 - lip)
    edge = np.clip(4 * lip * (1 - lip), 0, 1); H, Me = H * (1 - lip), Me * (1 - lip) + .03 * edge; LC = lip * (cfg['lip'] * (.92 + .16 * n3 + .10 * n1) + .10 * ss(232, 228, P[:, 1]) * 0 + .12 * np.exp(-((P[:, 1] - 232.5) / 2.2) ** 2))
    hair = ss(337, 352, P[:, 1] - .00 * P[:, 0]) + ss(66, 74, np.abs(P[:, 0])) * ss(292, 304, P[:, 1]); Me += .10 * np.clip(hair, 0, 1)
    ab, am = np.array([.10, .86, .72]), np.array([.42, .82, 1.12]); C = np.array(cfg['tone'])[None] * np.exp(-np.clip(H, 0, 3)[:, None] * ab - np.clip(Me, 0, 3)[:, None] * am - np.clip(LC, 0, 3)[:, None] * np.array(cfg['lip_tint']) - (car * (1 - lip))[:, None] * np.array([.02, .10, .75]) - (cool * (1 - lip))[:, None] * np.array([1.05, .55, .45]))
    C = np.where(sw[:, None] > .5, C * [1, .62, .58], C); srgb = np.where(C <= .0031308, C * 12.92, 1.055 * np.clip(C, 1e-6, 1) ** (1 / 2.4) - .055)
    def bleed(im, cv):   # pad islands so filtering never reads the background
        for _ in range(6): b = cv2.blur(np.where(cv[..., None] > 0, im, 0).astype(np.float32), (5, 5)); c = cv2.blur((cv > 0).astype(np.float32), (5, 5)); f = (cv == 0) & (c > 0); im = im.astype(np.float32); im[f] = b[f] / c[f][:, None] if im.shape[2] > 1 else (b[f] / c[f])[:, None]; cv = (cv > 0) | f
        return im
    o = np.zeros((rc * rc, 3), np.float32); o[k] = srgb * 255; cv2.imwrite(out + '/albedo.png', np.clip(bleed(o.reshape(rc, rc, 3), cov.copy()), 0, 255).astype(np.uint8)[..., ::-1])
    # blood map for crying: where redness rises. roughness: oily T-zone, drier cheeks, moist lips
    R = .52 - .19 * z['nose'] - .14 * z['fore'] - .11 * z['chin'] - .07 * z['cheek_in'] - .08 * z['lid'] - .08 * z['under'] + .02 * z['cheek'] + .045 * n3 + .05 * n1 + .04 * nf; R = R * (1 - lip) + lip * (.25 + .05 * n1 + .04 * n3)
    B = np.clip(1.0 * z['lid'] + .9 * z['under'] + .9 * z['nose'] + .7 * z['inner'] + .35 * z['cheek'] + .3 * z['cheek_in'] + .4 * z['chin'], 0, 1); o = np.zeros((rc * rc, 3), np.float32); o[k] = np.c_[np.clip(R, .05, 1), B, lip] * 255
    cv2.imwrite(out + '/rough_blood_lip.png', np.clip(bleed(o.reshape(rc, rc, 3), cov.copy()), 0, 255).astype(np.uint8)[..., ::-1]); log('colour written'); del X, P, img, o, C, srgb
    # ---------- height (8k), only where the camera can come close
    tr3 = V2[tri]; img, cov = F.raster(tuv, tr3.astype(np.float32), rh); log('raster height', cov.mean()); lipm = cv2.resize(cv2.imread(out + '/rough_blood_lip.png')[..., 0], (rh, rh), interpolation=cv2.INTER_LINEAR).reshape(-1) / 255.
    P0 = img.reshape(-1, 3); K = np.nonzero((cov.reshape(-1) > 0) & (P0[:, 2] > 20) & (P0[:, 1] < 372))[0]; log('texels', len(K)); act = np.clip((tr3[:, 0, 2] - 10) / 30, 0, 1)
    cells = []
    for sp, w, dep, sd in ((.62, .085, .020, 5), (.30, .05, .0085, 6)): c, _, _ = F.blue_points(tr3, act, sp, np.random.default_rng(sd)); cells.append((sp, w, dep, c, F.grid_build(c, sp * 1.6))); log('relief points', len(c))
    dens = lambda q: np.clip(.10 + 1.0 * q['nose'] + .85 * q['cheek_in'] + .35 * q['cheek'] + .35 * q['fore'] + .35 * q['chin'], 0, 1); zt = zones(tr3.mean(1).astype(np.float32))
    c, _, _ = F.blue_points(tr3, act * dens(zt), .74, np.random.default_rng(8)); zc = zones(c.astype(np.float32)); pr_, pa_ = .10 + .11 * rng.random(len(c)) * (.6 + .4 * zc['nose']), (.030 + .072 * dens(zc)) * rng.uniform(.35, 1.15, len(c)); pg = F.grid_build(c, 1.25); log('pores', len(c))
    out16 = {nm: np.full(rh * rh, 32768, np.uint16) for nm in ('height', 'wrinkle')}; lo, hi = 9., -9.
    for i0 in range(0, len(K), 3_000_000):      # small slices keep memory low
        k = K[i0:i0 + 3_000_000]; P = P0[k]; z = zones(P); L = lipm[k].astype(np.float32); Pd = P.astype(np.float64); h = np.zeros(len(k), np.float32); dy = np.zeros(len(k), np.float32)
        warp = Pd + .10 * np.stack([F.fbm(P, 1.6, 2, s) for s in (91, 92, 93)], 1)
        for sp, w, dep, cc, gr in cells: d1, d2, _ = F.nearest2(warp, cc, sp * 1.6, *gr, np.array([1., .74, 1.])); h -= dep * np.exp(-((d2 - d1) / w) ** 2) * (.75 + .5 * (1 - z['nose']))
        d1, _, ix = F.nearest2(Pd, c, 1.25, *pg, np.array([1.08, .84, 1.])); ok = ix >= 0; q = d1[ok] / pr_[ix[ok]]; h[ok] -= pa_[ix[ok]] * np.exp(-q ** 2) - .25 * pa_[ix[ok]] * np.exp(-((q - 1.7) / .6) ** 2)
        h += .020 * F.fbm(P, 1 / 1.3, 3, 61) + .040 * F.fbm(P, 1 / 4.5, 2, 62) + .003 * F.fbm(P, 1 / .12, 2, 63)
        for p, sd, dd, w in wr:
            r, s = dist2poly(P, p, w * 6); m = r < 1e2; r, s = r[m], s[m]; t = np.sin(np.pi * np.clip(s, .02, .98)) ** .6; pr = -np.exp(-(r / w) ** 1.5) + .30 * np.exp(-((r - 2.1 * w) / (1.1 * w)) ** 2); h[m] += sd * t * pr; dy[m] += dd * t * pr
        # chin dimpling appears only when the chin muscle tightens
        dy += z['chin'] * .16 * F.fbm(P, 1 / 2.4, 2, 71); Lq = P.copy(); Lq[:, 1] *= .10; Lq[:, 2] *= .25; gl = np.abs(F.fbm(Lq, 1 / 1.5, 2, 81)); lh = -.15 * ss(.20, 0, gl) + .035 * F.fbm(P, 1 / .9, 2, 82) - .055 * ss(.2, 0, np.abs(F.fbm(Lq, 1 / .6, 2, 83))) - .018 * ss(.2, 0, np.abs(F.fbm(Lq, 1 / .3, 2, 84))); h = h * (1 - .85 * L) + L * lh
        lo, hi = min(lo, h.min()), max(hi, h.max())
        for nm, a in (('height', h), ('wrinkle', dy)): out16[nm][k] = np.clip((a + 1) * 32767.5, 0, 65535).astype(np.uint16)
    for nm in out16: cv2.imwrite(f'{out}/{nm}.png', out16[nm].reshape(rh, rh), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    log('height written', float(lo), float(hi))


if __name__ == '__main__': main(json.load(open(sys.argv[1])))
