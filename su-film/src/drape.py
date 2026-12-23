"""Heavy-cloth solver (XPBD, many small steps) with exact capsule bodies, ground, wind and self contact. Metres, y up."""
import numpy as np
from numba import njit, prange


def edges_of(T):
    e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1); return np.unique(e, axis=0)


def hinges(T):
    """Pairs of vertices facing each other across every inner edge."""
    d = {}; out = []
    for a, b, c in T.tolist():
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            q = (min(i, j), max(i, j)); o = d.pop(q, None)
            if o is None: d[q] = k
            elif o != k: out.append((o, k))
    return np.array(out)


def coloured(E, n):
    """Order the constraints in groups that share no vertex, so each group can run in parallel."""
    used = [set() for _ in range(n)]; col = np.empty(len(E), int)
    for i, (a, b) in enumerate(E.tolist()):
        c = 0
        while c in used[a] or c in used[b]: c += 1
        used[a].add(c); used[b].add(c); col[i] = c
    o = np.argsort(col, kind='stable'); return o, np.r_[0, np.cumsum(np.bincount(col))]


@njit(cache=True, fastmath=True, parallel=True)
def _dist(P, w, E, L, off, al, cmpf):
    for g in range(len(off) - 1):
        for q in prange(off[g], off[g + 1]):
            a, b = E[q, 0], E[q, 1]; s = w[a] + w[b]
            if s == 0.: continue
            dx, dy, dz = P[a, 0] - P[b, 0], P[a, 1] - P[b, 1], P[a, 2] - P[b, 2]; d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; c = d - L[q]
            k = al if c > 0 else al * cmpf; m = -c / (s + k) / d; P[a, 0] += w[a] * m * dx; P[a, 1] += w[a] * m * dy; P[a, 2] += w[a] * m * dz; P[b, 0] -= w[b] * m * dx; P[b, 1] -= w[b] * m * dy; P[b, 2] -= w[b] * m * dz


@njit(cache=True, fastmath=True, parallel=True)
def _collide(P, X, w, A0, A1, D, rad, th, mu, fl, fx0, fz0, fs, h):
    """Capsules move from A0 to A1 during the step; D holds their radii at both ends."""
    n = len(P); nc = len(A1)
    for i in prange(n):
        if w[i] == 0.: continue
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        for c in range(nc):
            ax, ay, az = A1[c, 0], A1[c, 1], A1[c, 2]; bx, by, bz = A1[c, 3] - ax, A1[c, 4] - ay, A1[c, 5] - az; px, py, pz = x - ax, y - ay, z - az; bb = bx * bx + by * by + bz * bz + 1e-12; t = min(1., max(0., (px * bx + py * by + pz * bz) / bb)); r = D[c, 0] * (1 - t) + D[c, 1] * t + th; dx, dy, dz = px - t * bx, py - t * by, pz - t * bz; d2 = dx * dx + dy * dy + dz * dz
            if d2 < r * r:
                d = np.sqrt(d2) + 1e-9; k = (r - d) / d; x += dx * k; y += dy * k; z += dz * k
                # friction against the moving limb
                vx = (x - X[i, 0]) - ((A1[c, 0] - A0[c, 0]) * (1 - t) + (A1[c, 3] - A0[c, 3]) * t); vy = (y - X[i, 1]) - ((A1[c, 1] - A0[c, 1]) * (1 - t) + (A1[c, 4] - A0[c, 4]) * t); vz = (z - X[i, 2]) - ((A1[c, 2] - A0[c, 2]) * (1 - t) + (A1[c, 5] - A0[c, 5]) * t); nx, ny, nz = dx / d, dy / d, dz / d; vn = vx * nx + vy * ny + vz * nz; vx -= vn * nx; vy -= vn * ny; vz -= vn * nz; v = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-12; f = min(1., mu * (r - d) / v); x -= vx * f; y -= vy * f; z -= vz * f
        u, q = (x - fx0) / fs, (z - fz0) / fs; iu, iq = min(max(int(u), 0), fl.shape[1] - 2), min(max(int(q), 0), fl.shape[0] - 2); u = min(max(u - iu, 0.), 1.); q = min(max(q - iq, 0.), 1.); g = (fl[iq, iu] * (1 - u) + fl[iq, iu + 1] * u) * (1 - q) + (fl[iq + 1, iu] * (1 - u) + fl[iq + 1, iu + 1] * u) * q + th * .6
        if y < g: p = g - y; y = g; vx, vz = x - X[i, 0], z - X[i, 2]; v = np.sqrt(vx * vx + vz * vz) + 1e-12; f = min(1., 1.2 * mu * p / v); x -= vx * f; z -= vz * f
        P[i, 0], P[i, 1], P[i, 2] = x, y, z


@njit(cache=True, fastmath=True, parallel=True)
def _field(P, X, w, D, lx, ly, lz, g, th, mu):
    """Bodies at rest given as a signed-distance grid of their real skin: cloth slides on the surface, never through it."""
    nx, ny, nz = D.shape
    for i in prange(len(P)):
        if w[i] == 0.: continue
        for _ in range(2):
            u, v, q = (P[i, 0] - lx) / g, (P[i, 1] - ly) / g, (P[i, 2] - lz) / g
            if u < 1 or v < 1 or q < 1 or u >= nx - 2 or v >= ny - 2 or q >= nz - 2: break
            a, b, c = int(u), int(v), int(q); fu, fv, fq = u - a, v - b, q - c
            c000, c100, c010, c110, c001, c101, c011, c111 = D[a, b, c], D[a + 1, b, c], D[a, b + 1, c], D[a + 1, b + 1, c], D[a, b, c + 1], D[a + 1, b, c + 1], D[a, b + 1, c + 1], D[a + 1, b + 1, c + 1]
            d = ((c000 * (1 - fu) + c100 * fu) * (1 - fv) + (c010 * (1 - fu) + c110 * fu) * fv) * (1 - fq) + ((c001 * (1 - fu) + c101 * fu) * (1 - fv) + (c011 * (1 - fu) + c111 * fu) * fv) * fq
            if d >= th: break
            gx = ((c100 - c000) * (1 - fv) + (c110 - c010) * fv) * (1 - fq) + ((c101 - c001) * (1 - fv) + (c111 - c011) * fv) * fq; gy = ((c010 - c000) * (1 - fu) + (c110 - c100) * fu) * (1 - fq) + ((c011 - c001) * (1 - fu) + (c111 - c101) * fu) * fq; gz = ((c001 - c000) * (1 - fu) + (c101 - c100) * fu) * (1 - fv) + ((c011 - c010) * (1 - fu) + (c111 - c110) * fu) * fv
            l = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9; gx, gy, gz = gx / l, gy / l, gz / l; k = min(th - d, .006); P[i, 0] += gx * k; P[i, 1] += gy * k; P[i, 2] += gz * k
            vx, vy, vz = P[i, 0] - X[i, 0], P[i, 1] - X[i, 1], P[i, 2] - X[i, 2]; vn = vx * gx + vy * gy + vz * gz; vx -= vn * gx; vy -= vn * gy; vz -= vn * gz; m = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-12; f = min(1., mu * k / m); P[i, 0] -= vx * f; P[i, 1] -= vy * f; P[i, 2] -= vz * f


@njit(cache=True, fastmath=True, parallel=True)
def _skin(P, X, w, Q, N, M, th, a, da, mu):
    """Moving bodies seen from every cloth vertex: the nearest points Q of the real skin, outward normals N, their motion M over the frame
    and the room th the cloth needs in front of them. a: part of the frame gone since the points were looked up."""
    for i in prange(len(P)):
        if w[i] == 0.: continue
        for k in range(Q.shape[1]):
            t = th[i, k]
            if t <= 0.: continue
            nx, ny, nz = N[i, k, 0], N[i, k, 1], N[i, k, 2]; d = (P[i, 0] - Q[i, k, 0] - M[i, k, 0] * a) * nx + (P[i, 1] - Q[i, k, 1] - M[i, k, 1] * a) * ny + (P[i, 2] - Q[i, k, 2] - M[i, k, 2] * a) * nz
            if d >= t or d < -.035: continue
            c = min(t - d, .008); P[i, 0] += nx * c; P[i, 1] += ny * c; P[i, 2] += nz * c
            vx, vy, vz = P[i, 0] - X[i, 0] - M[i, k, 0] * da, P[i, 1] - X[i, 1] - M[i, k, 1] * da, P[i, 2] - X[i, 2] - M[i, k, 2] * da; vn = vx * nx + vy * ny + vz * nz; vx -= vn * nx; vy -= vn * ny; vz -= vn * nz; m = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-12; f = min(1., mu * c / m); P[i, 0] -= vx * f; P[i, 1] -= vy * f; P[i, 2] -= vz * f


@njit(cache=True)
def _pairs(X, U, r, rest, cap):
    """Vertices that are close now but far apart on the cloth."""
    n = len(X); lo = np.array([X[:, 0].min(), X[:, 1].min(), X[:, 2].min()]); c = np.empty((n, 3), np.int64)
    for i in range(n):
        for k in range(3): c[i, k] = int((X[i, k] - lo[k]) / r)
    d = np.array([c[:, 0].max() + 1, c[:, 1].max() + 1, c[:, 2].max() + 1]); key = (c[:, 0] * d[1] + c[:, 1]) * d[2] + c[:, 2]; o = np.argsort(key); ks = key[o]; out = np.empty((cap, 2), np.int64); m = 0
    for i in range(n):
        for a in range(-1, 2):
            for b in range(-1, 2):
                x, y = c[i, 0] + a, c[i, 1] + b
                if x < 0 or y < 0 or x >= d[0] or y >= d[1]: continue
                k0 = (x * d[1] + y) * d[2] + c[i, 2] - 1; j = np.searchsorted(ks, k0)
                while j < n and ks[j] <= k0 + 2:
                    q = o[j]; j += 1
                    if q <= i: continue
                    dx, dy, dz = X[i, 0] - X[q, 0], X[i, 1] - X[q, 1], X[i, 2] - X[q, 2]
                    if dx * dx + dy * dy + dz * dz < r * r and (U[i, 2] != U[q, 2] or (U[i, 0] - U[q, 0]) ** 2 + (U[i, 1] - U[q, 1]) ** 2 > rest * rest) and m < cap: out[m, 0], out[m, 1] = i, q; m += 1
    return out[:m]


@njit(cache=True, fastmath=True)
def _self(P, X, w, S, th, mu):
    for a, b in S:
        s = w[a] + w[b]
        if s == 0.: continue
        d = P[a] - P[b]; l = np.sqrt((d * d).sum()) + 1e-12
        if l < th:
            c = (th - l) / s / l; P[a] += w[a] * c * d; P[b] -= w[b] * c * d; v = ((P[a] - X[a]) - (P[b] - X[b])); n = d / l; v = v - n * (v * n).sum(); P[a] -= v * mu * w[a] / s; P[b] += v * mu * w[b] / s


@njit(cache=True, fastmath=True, parallel=True)
def _wind(V, X, T, inv, W, rho, h, F):
    F[:] = 0.
    for t in range(len(T)):
        a, b, c = T[t]; e1x, e1y, e1z = X[b, 0] - X[a, 0], X[b, 1] - X[a, 1], X[b, 2] - X[a, 2]; e2x, e2y, e2z = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]; nx, ny, nz = e1y * e2z - e1z * e2y, e1z * e2x - e1x * e2z, e1x * e2y - e1y * e2x; A = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-14; vx = W[t, 0] - (V[a, 0] + V[b, 0] + V[c, 0]) / 3; vy = W[t, 1] - (V[a, 1] + V[b, 1] + V[c, 1]) / 3; vz = W[t, 2] - (V[a, 2] + V[b, 2] + V[c, 2]) / 3; k = (vx * nx + vy * ny + vz * nz) / A; s = np.sqrt(vx * vx + vy * vy + vz * vz); f = rho * .5 * k * s / 6.
        for i in (a, b, c): F[i, 0] += f * nx; F[i, 1] += f * ny; F[i, 2] += f * nz
    for i in prange(len(X)):
        for k in range(3): V[i, k] += h * F[i, k] * inv[i]


class Cloth:
    def __init__(s, X, T, UV, rest=None, gsm=520., stretch=1e-7, bend=((1, 3e-2),), thick=.006, pins=None, long_=(), long_c=.05, hold=None, cut=None):
        """rest: positions that define the cut lengths. UV: (u, v, piece). bend: compliance of the facing pairs. long_: stiffness pairs over larger distances."""
        s.X, s.V, s.T, s.UV, s.th = X.astype(np.float64).copy(), np.zeros_like(X, dtype=np.float64), T.astype(np.int64), UV.astype(np.float64), thick; R = X if rest is None else rest; ln = lambda E: np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1); s.rest = R; A = .5 * np.linalg.norm(np.cross(R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]), axis=1); m = np.bincount(T.ravel(), np.repeat(A / 3, 3), minlength=len(X)) * gsm * .001; s.w = 1. / m; s.pin = np.zeros(0, np.int64) if pins is None else pins; s.w0 = s.w.copy(); s.w[s.pin] = 0.; s.sets = []
        for E, c, k in ((edges_of(T), stretch, 'edge'), (hinges(T), bend[0][1], 'hinge')) + (((long_, long_c, 'long'),) if len(long_) else ()):
            if cut is not None: _, ok = cut(E, k); E = E[ok]
            o, off = coloured(E, len(X)); s.sets.append([E[o].astype(np.int64), ln(E[o]) if cut is None else cut(E[o], k)[0], off, c])
        s.F = np.zeros_like(s.X); s.edge = float(np.median(s.sets[0][1])); s.lra = None
    def leash(s, anchor, length): s.lra = (anchor.astype(np.int64), length)
    def frame(s, C0, C1, D, pin0=None, pin1=None, dt=1 / 24, sub=36, g=9.81, wind=None, rho=1.2, drag=.6, mu=.45, floor=None, goal=None, selfc=True, field=None, skin=None, look=9):
        """Advance one film frame. C: capsules (n, 6); D: radii (n, 2). wind: (triangles, 3) air velocity. floor: (heights, x0, z0, step). goal: (ids, targets, compliance)."""
        h = dt / sub; fl = floor or (np.full((2, 2), -99.), -50., -50., 100.); S = np.zeros((0, 2), np.int64); W = np.zeros((len(s.T), 3)) if wind is None else np.broadcast_to(wind, (len(s.T), 3)).astype(np.float64).copy()
        for k in range(sub):
            if selfc and k % 12 == 0: S = _pairs(s.X, s.UV, s.th * 2.6, s.edge * 2.2, 400000)
            s.V[:, 1] -= g * h * (s.w > 0); s.V *= max(0., 1 - drag * h); _wind(s.V, s.X, s.T, s.w, W, rho, h, s.F); sp = np.linalg.norm(s.V, axis=1); q = sp > 12.; s.V[q] *= (12. / sp[q])[:, None]; P = s.X + h * s.V
            a0, a1 = k / sub, (k + 1) / sub; A0, A1 = C0 * (1 - a0) + C1 * a0, C0 * (1 - a1) + C1 * a1
            if len(s.pin): P[s.pin] = pin0 * (1 - a1) + pin1 * a1
            for E, L, off, c in s.sets: _dist(P, s.w, E, L, off, c / h ** 2 * 1e-3, 1.)
            if goal is not None: i, tg, cg = goal; P[i] += (tg - P[i]) * (s.w[i] / (s.w[i] + np.asarray(cg) / h ** 2 * 1e-3))[:, None]
            if s.lra is not None: i, L = s.lra; d = P - P[i]; l = np.linalg.norm(d, axis=1); q = (l > L) & (s.w > 0); P[q] -= d[q] * (1 - L[q] / l[q])[:, None]
            if len(S): _self(P, s.X, s.w, S, s.th * 1.7, .25)
            _collide(P, s.X, s.w, A0, A1, D, 0., s.th, mu, *fl, h)
            if skin is not None:
                if k % look == 0: K, k0 = skin(k / sub, s.X), k / sub
                _skin(P, s.X, s.w, *K, a1 - k0, 1 / sub, mu)
            if field is not None: f, lo, g, t0, t1 = field; _field(P, s.X, s.w, f, lo[0], lo[1], lo[2], g, t0 * (1 - a1) + t1 * a1, mu)
            s.V = (P - s.X) / h; s.X = P
        return s.X
