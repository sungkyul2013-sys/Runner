"""The hill of 27 July 1953. Seen from the air its trenches run exactly like the handwriting of the letter (2 m of hill for every
millimetre of paper) and the shell hole where the two men hide lies where the letter has its last full stop.
Units: metres, z up, origin = that shell hole, x to the right of the page, y to its top."""
import os, sys, math, numpy as np, cv2
from numba import njit, prange
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fields as F

M = 2.0
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))


def fbm(x, y, wave, octv=5, seed=0, gain=.5, z=0.):
    P = np.stack([np.ravel(x), np.ravel(y), np.full(np.size(x), z)], -1).astype(np.float64); return F.fbm(np.ascontiguousarray(P), 1. / wave, octv, seed, gain).reshape(np.shape(x)).astype(np.float32)


def noise(shape, cell, wave, octv, seed, gain=.5):
    """Smooth random relief on a raster, built from coarse to fine; about unit variance."""
    h, w = shape; out = np.zeros(shape, np.float32); a, q = 1., 0.; rng = np.random.default_rng(seed)
    for k in range(octv):
        c = wave / cell / 2 ** k
        if c < 1.2: break
        g = rng.normal(0, 1, (int(h / c) + 4, int(w / c) + 4)).astype(np.float32); G = cv2.warpAffine(g, np.array([[c, 0, -c * rng.uniform(1, 2)], [0, c, -c * rng.uniform(1, 2)]], np.float32), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); out += a * G; q += a * a; a *= gain
    return out / math.sqrt(q)


@njit(cache=True, fastmath=True)
def _stamp(H, B, S, cell, C, amp, ph):
    """Shell holes, oldest first. C: x, y, radius, depth, rim, freshness (raster units: metres from its corner). B: newest bowl depth 0..1, S: scorched / thrown earth."""
    ny, nx = H.shape; K = amp.shape[1]
    for n in range(len(C)):
        x, y, R, D, rim, fr = C[n]; r2 = 2.6 * R; i0, i1, j0, j1 = max(0, int((y - r2) / cell)), min(ny, int((y + r2) / cell) + 2), max(0, int((x - r2) / cell)), min(nx, int((x + r2) / cell) + 2); m = 0.; c = 0
        for q in range(24):
            a = q * .2618; i, j = int((y + R * math.sin(a)) / cell), int((x + R * math.cos(a)) / cell)
            if 0 <= i < ny and 0 <= j < nx: m += H[i, j]; c += 1
        if c == 0: continue
        m /= c
        for i in range(i0, i1):
            for j in range(j0, j1):
                dx, dy = j * cell - x, i * cell - y; d = math.sqrt(dx * dx + dy * dy) / R
                if d > 2.6: continue
                a = math.atan2(dy, dx); w = 0.; ray = 0.
                for k in range(K): w += amp[n, k] * math.cos((k + 1) * a + ph[n, k]); ray += amp[n, K - 1 - k] * math.cos((k + 5) * a + ph[n, k] * 2)
                u = d * (1 + w)
                if u < 1: p = -D * (1 - u * u) ** 1.15 + rim * u ** 5; k = 1. if u < .8 else 1. - .55 * (u - .8) / .2
                else: p = rim * math.exp(-(u - 1) * 2.7) * (1 + 1.6 * ray); k = .45 * math.exp(-(u - 1) * 5.)
                H[i, j] = H[i, j] * (1 - k) + m * k + p; b = max(0., 1 - u * u) * fr; B[i, j] = max(B[i, j] * (1 - k), b); s = fr * math.exp(-(u / 1.35) ** 2) * (1 + 1.2 * ray); S[i, j] = max(S[i, j] * (1 - .8 * k), s)


class Hill:
    def __init__(s, sheet, box=(-150., 170., -110., 290.), cell=.125, seed=7, density=1.55, big=2.1, expo=2.35, rmin=.62, rmax=3.6):
        """box: the part of the hill kept in detail."""
        s.sh, s.cell, s.box = sheet, cell, box; x0, x1, y0, y1 = box; nx, ny = int((x1 - x0) / cell), int((y1 - y0) / cell); rng = np.random.default_rng(seed); X, Y = np.meshgrid(x0 + cell * np.arange(nx, dtype=np.float32), y0 + cell * np.arange(ny, dtype=np.float32)); shp = (ny, nx); H = np.zeros(shp, np.float32) + noise(shp, cell, 11., 4, seed + 1) * .22 + noise(shp, cell, 2.2, 4, seed + 2) * .055; B, S = np.zeros(shp, np.float32), np.zeros(shp, np.float32)
        area = (x1 - x0) * (y1 - y0); n = int(area / 11. * density); R = np.clip(rmin * (1 - rng.random(n)) ** (-1 / expo), rmin, rmax); cx, cy = rng.uniform(0, x1 - x0, n), rng.uniform(0, y1 - y0, n); dens = noise((ny // 40 + 2, nx // 40 + 2), 5., 60., 3, seed + 3); keep = dens[(cy / cell / 40).astype(int), (cx / cell / 40).astype(int)] > rng.uniform(-2.4, .8, n); R, cx, cy = R[keep], cx[keep], cy[keep]
        d = sheet.ink((cx + x0) / M * .8, (cy + y0) / M * .8) * M; q = d > -R * 1.15; R = np.where(q, np.minimum(R, 1.5), R); w = (np.hypot(cx + x0, cy + y0) > 7. + R) & ((d < -R - 1.6) | (rng.random(len(R)) < .22)); R, cx, cy = R[w], cx[w], cy[w]; fr = rng.random(len(R)) ** 1.5; C = np.c_[cx, cy, R, R * rng.uniform(.30, .50, len(R)) * (.35 + .65 * fr), R * rng.uniform(.07, .15, len(R)) * (.35 + .65 * fr), fr][np.argsort(fr)]
        dots = np.array([[(q[0] - sheet.o[0]) * M, -(q[1] - sheet.o[1]) * M] for q in sheet.dots[:, :2]]); s.dots = dots; own = [[x - x0, y - y0, 1.75, .95, .26, .8] for x, y in dots[:-1]]; C = np.r_[C, own, [[-x0, -y0, big, 1.42, .36, 1.]]]; K = 5; amp = rng.normal(0, 1, (len(C), K)) * .085 / np.arange(1, K + 1) ** .55; amp[-1] *= .7; _stamp(H, B, S, cell, C.astype(np.float64), amp, rng.uniform(0, 6.28, (len(C), K))); s.C = C
        # trenches: dug along the pen strokes, revetted, half fallen in
        d = sheet.ink(X / M * .8, Y / M * .8) * M
        for x, y in dots: k = np.hypot(X - x, Y - y); d = np.where(k < 3.4, np.minimum(d, k - 6.), d)
        d = d + .46 + noise(shp, cell, 5.5, 4, seed + 5) * .17; dep = 2.0 + .35 * noise(shp, cell, 18., 3, seed + 6); wall = ss(-.10, .42, d); bank = ((.27 + .30 * noise(shp, cell, 4.2, 4, seed + 7)).clip(.02) + (.13 * noise(shp, cell, .8, 3, seed + 9)).clip(-.05)) * np.exp(-((d + .95) / (.95 + .3 * noise(shp, cell, 7., 2, seed + 10))) ** 2) * (d < .1); H += bank - dep * wall; H += noise(shp, cell, .9, 3, seed + 8) * (.030 + .075 * np.exp(-((d + .8) / .8) ** 2)); s.H, s.B, s.S, s.d = H, B, S, d.astype(np.float32); s.dug = (ss(-2.6, -.5, d) * (1 - wall)).astype(np.float32); s.deep = wall
    FOLD = (14.4, 144.4); RULE0, RULE = 253.2, 18.34
    def track(s, x, y):
        """The supply track: how much the ground is worn (0..1) and how deep the two ruts are. It runs exactly where the page was folded."""
        x, y = np.asarray(x, np.float32), np.asarray(y, np.float32); out = np.zeros(np.shape(x), np.float32); rut = np.zeros(np.shape(x), np.float32)
        for q, along, off in ((x, y, s.FOLD[0]), (y, x, s.FOLD[1])):
            d = q - off; k = np.abs(d) < 6.
            if not k.any(): continue
            u, v = along[k], d[k] + .55 * fbm(along[k], 0 * along[k], 31., 3, 131) + .16 * fbm(along[k], 0 * along[k], 5., 2, 132); n = fbm(x[k], y[k], 1.7, 3, 133); m = 1 - ss(1.05, 1.95, np.abs(v) + .35 * n); r = np.exp(-((np.abs(v) - .74 - .08 * n) / .17) ** 2); out[k] = np.maximum(out[k], m * (.72 + .28 * r)); rut[k] = np.maximum(rut[k], r * m)
        return out, rut
    def large(s, x, y):
        """The mountain itself: a bare spur with gullies, then ridge behind ridge."""
        x, y = np.asarray(x, np.float32), np.asarray(y, np.float32); r = np.hypot(x, y); u = x / 420.; top = 34. * np.exp(-(u * u)) + .0; along = -.055 * np.minimum(y, 0) * 0; spur = top - 46. * ss(250., 1050., np.abs(x) + .25 * np.maximum(-y, 0)) - 30. * ss(330., 900., y); g = fbm(x, y, 210., 5, 21, .48) * 9. * ss(60., 420., r) + fbm(x, y, 34., 3, 22) * 1.1 * ss(20., 140., r)
        far = ss(520., 2600., r); wx, wy = x + 420. * fbm(x, y, 2100., 2, 41), y + 420. * fbm(x, y, 2100., 2, 42); a = 1 - np.sqrt(fbm(wx + 900., wy, 3300., 4, 23, .40) ** 2 + .0016) * 1.75; b = 1 - np.sqrt(fbm(wx, wy + 700., 1150., 3, 27, .40) ** 2 + .003) * 1.6; broad = (.52 + 1.15 * fbm(x, y, 7600., 2, 24)).clip(.06, 1.35); m = (560. * np.clip(a, 0, None) ** 2.0 + 120. * np.clip(b, 0, None) ** 1.8) * broad; return spur - 34. + g + far * (m - 175.) + 60. * ss(6000., 13000., r)
    def _r(s, I, x, y, inter=cv2.INTER_LINEAR): return cv2.remap(I, ((np.asarray(x) - s.box[0]) / s.cell).astype(np.float32), ((np.asarray(y) - s.box[2]) / s.cell).astype(np.float32), inter, borderMode=cv2.BORDER_CONSTANT, borderValue=0).reshape(np.shape(x))
    def inside(s, x, y): x0, x1, y0, y1 = s.box; e = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)); return ss(0., 14., e)
    def rough(s, x, y):
        """Beyond the detailed part: the same moonscape, coarser."""
        if not hasattr(s, 'T'):
            rng = np.random.default_rng(99); c, n = .5, 1000; H, B, S = (np.zeros((n, n), np.float32) for _ in range(3)); k = 5200; R = np.clip(1.2 * (1 - rng.random(k)) ** (-1 / 2.), 1.2, 9.); fr = rng.random(k); C = np.c_[rng.uniform(0, n * c, (k, 2)), R, R * .36 * (.3 + .7 * fr), R * .10 * (.3 + .7 * fr), fr]; am = rng.normal(0, 1, (k, 5)) * .085 / np.arange(1, 6) ** .55; _stamp(H, B, S, c, C, am, rng.uniform(0, 6.28, (k, 5))); w = 60; f = np.linspace(0, 1, w)
            for I in (H, B, S): I[:w] = I[:w] * f[:, None] + I[-w:] * (1 - f)[:, None]; I[:, :w] = I[:, :w] * f + I[:, -w:] * (1 - f)
            s.T = [I[:n - w, :n - w] for I in (H, B, S)]
        n = s.T[0].shape[0]; u, v = np.mod(np.asarray(x) / .5, n).astype(np.float32), np.mod(np.asarray(y) / .5, n).astype(np.float32); return [cv2.remap(I, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).reshape(np.shape(x)) for I in s.T]
    def z(s, x, y):
        r = np.hypot(x, y); k = s.inside(x, y); h, b, c = s.rough(x, y); f = 1 - ss(700., 1500., r); return s.large(x, y) + s._r(s.H, x, y, cv2.INTER_CUBIC) * k + h * (1 - k) * f - .10 * s.track(x, y)[1] * k
    def attrs(s, x, y):
        k = s.inside(x, y); h, b, c = s.rough(x, y); r = np.hypot(x, y); f = 1 - ss(900., 1900., r); g = lambda I, J=0.: (s._r(I, x, y) * k + J * (1 - k)) * f; return [('bowl', g(s.B, b)), ('burnt', g(s.S, c)), ('dug', g(s.dug)), ('deep', g(s.deep)), ('green', ss(500., 1700., r)), ('road', s.track(x, y)[0] * k)]
