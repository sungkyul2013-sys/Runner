"""Dust and smoke: a small incompressible-flow solver (MacCormack advection, exact cosine-transform pressure, vorticity boost).
Fields are (x, y, z) arrays; one cell is `h` metres. Written for bursts of earth, shell smoke and dust fronts."""
import numpy as np, scipy.fft as sf
from numba import njit, prange


@njit(cache=True, fastmath=True, parallel=True)
def _tri(F, X, Y, Z, out):
    nx, ny, nz = F.shape
    for i in prange(out.shape[0]):
        for j in range(out.shape[1]):
            for k in range(out.shape[2]):
                x = min(max(X[i, j, k], 0.), nx - 1.001); y = min(max(Y[i, j, k], 0.), ny - 1.001); z = min(max(Z[i, j, k], 0.), nz - 1.001); a, b, c = int(x), int(y), int(z); u, v, w = x - a, y - b, z - c
                out[i, j, k] = ((F[a, b, c] * (1 - u) + F[a + 1, b, c] * u) * (1 - v) + (F[a, b + 1, c] * (1 - u) + F[a + 1, b + 1, c] * u) * v) * (1 - w) + ((F[a, b, c + 1] * (1 - u) + F[a + 1, b, c + 1] * u) * (1 - v) + (F[a, b + 1, c + 1] * (1 - u) + F[a + 1, b + 1, c + 1] * u) * v) * w


@njit(cache=True, fastmath=True, parallel=True)
def _back(V, dt, X, Y, Z):
    """Where the air in every cell came from (midpoint rule)."""
    nx, ny, nz = V.shape[1:]
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = i - .5 * dt * V[0, i, j, k], j - .5 * dt * V[1, i, j, k], k - .5 * dt * V[2, i, j, k]; x = min(max(x, 0.), nx - 1.001); y = min(max(y, 0.), ny - 1.001); z = min(max(z, 0.), nz - 1.001); a, b, c = int(x), int(y), int(z); u, v, w = x - a, y - b, z - c; r = [0., 0., 0.]
                for q in range(3): F = V[q]; r[q] = ((F[a, b, c] * (1 - u) + F[a + 1, b, c] * u) * (1 - v) + (F[a, b + 1, c] * (1 - u) + F[a + 1, b + 1, c] * u) * v) * (1 - w) + ((F[a, b, c + 1] * (1 - u) + F[a + 1, b, c + 1] * u) * (1 - v) + (F[a, b + 1, c + 1] * (1 - u) + F[a + 1, b + 1, c + 1] * u) * v) * w
                X[i, j, k], Y[i, j, k], Z[i, j, k] = i - dt * r[0], j - dt * r[1], k - dt * r[2]


@njit(cache=True, fastmath=True, parallel=True)
def _fix(F, A, B, X, Y, Z, out):
    """MacCormack correction, limited by the neighbours so nothing overshoots."""
    nx, ny, nz = F.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x = min(max(X[i, j, k], 0.), nx - 1.001); y = min(max(Y[i, j, k], 0.), ny - 1.001); z = min(max(Z[i, j, k], 0.), nz - 1.001); a, b, c = int(x), int(y), int(z); lo, hi = 1e30, -1e30
                for p in range(2):
                    for q in range(2):
                        for r in range(2): f = F[a + p, b + q, c + r]; lo = min(lo, f); hi = max(hi, f)
                out[i, j, k] = min(max(A[i, j, k] + .5 * (F[i, j, k] - B[i, j, k]), lo), hi)


class Smoke:
    def __init__(s, n, h, ground=True):
        s.n, s.h, s.ground = n, h, ground; z = np.zeros(n, np.float32); s.V = np.zeros((3, *n), np.float32); s.D = z.copy(); s.T = z.copy(); s.X, s.Y, s.Z = z.copy(), z.copy(), z.copy(); k = [2 * np.cos(np.pi * np.arange(m) / m) - 2 for m in n]; s.lam = (k[0][:, None, None] + k[1][None, :, None] + k[2][None, None, :]).astype(np.float32); s.lam[0, 0, 0] = 1; g = np.meshgrid(*[np.arange(m, dtype=np.float32) for m in n], indexing='ij'); s.g = g; e = [np.minimum(q, m - 1 - q) for q, m in zip(g, n)]; e[2] = n[2] - 1 - g[2]; s.edge = np.clip(np.minimum(np.minimum(e[0], e[1]), e[2]) / 7, 0, 1)
    def adv(s, F, dt):
        a, b, o = (np.empty_like(F) for _ in range(3)); _tri(F, s.X, s.Y, s.Z, a); _tri(a, 2 * s.g[0] - s.X, 2 * s.g[1] - s.Y, 2 * s.g[2] - s.Z, b); _fix(F, a, b, s.X, s.Y, s.Z, o); return o
    def step(s, dt, buoy=.0, cool=.0, fade=.0, curl=.25, fall=.0, wind=(0., 0.), drag=.0, src=None):
        """V in metres per second. src(s, dt) may add dust, heat, speed or divergence (returned as an array)."""
        V, h = s.V, s.h; div = src(s, dt) if src else None; V[2] += dt * (buoy * s.T - fall * s.D)
        if curl:
            d = lambda F, a: np.gradient(F, axis=a).astype(np.float32); w = np.stack([d(V[2], 1) - d(V[1], 2), d(V[0], 2) - d(V[2], 0), d(V[1], 0) - d(V[0], 1)]); m = np.sqrt((w ** 2).sum(0)); g = np.stack(np.gradient(m)).astype(np.float32); g /= np.sqrt((g ** 2).sum(0)) + 1e-4; k = curl * dt / h * 1.; k = min(k, .9); V += k * np.stack([g[1] * w[2] - g[2] * w[1], g[2] * w[0] - g[0] * w[2], g[0] * w[1] - g[1] * w[0]]) * np.clip(s.D * 4, 0, 1)
        s.project(div); _back(V / h, np.float32(dt), s.X, s.Y, s.Z); s.V = np.stack([s.adv(V[i], dt) for i in range(3)]); s.D = s.adv(s.D, dt); s.T = s.adv(s.T, dt); e = s.edge; s.V *= (1 - drag * dt); s.V[0] += (wind[0] - s.V[0]) * (1 - e) * .2; s.V[1] += (wind[1] - s.V[1]) * (1 - e) * .2; s.V[2] *= .8 + .2 * e; s.D *= np.exp(-fade * dt) * (.86 + .14 * e); s.T *= np.exp(-cool * dt); return s
    def project(s, div=None):
        V = s.V
        if s.ground: V[2][:, :, 0] = np.maximum(V[2][:, :, 0], 0) * 0
        dv = np.zeros(s.n, np.float32)
        for a in range(3):      # differences on cell faces, closed at the box walls only on the ground
            f = np.moveaxis(V[a], a, 0); m = .5 * (f[1:] + f[:-1]); q = np.zeros_like(f); q[:-1] += m; q[1:] -= m
            if a == 2: q[-1] += f[-1]
            else: q[-1] += f[-1]; q[0] -= f[0]
            dv += np.moveaxis(q, 0, a)
        if div is not None: dv -= div * s.h
        dv -= dv.mean() if not s.ground else 0; P = sf.dctn(dv, type=2, workers=-1); P /= s.lam; P[0, 0, 0] = 0; P = sf.idctn(P, type=2, workers=-1).astype(np.float32)
        for a in range(3): V[a] -= np.gradient(P, axis=a).astype(np.float32)


def burst(c, r, T, up=26., out=17., dens=2.4, jets=11, seed=0, heat=0., spread=1.):
    """A shell or a boulder strikes the ground at cell-space centre c (metres): a ring of thrown earth with fingers in it."""
    rng = np.random.default_rng(seed); a, w, l = rng.uniform(0, 2 * np.pi, jets), rng.uniform(.10, .30, jets), rng.uniform(.45, 1.35, jets); e = rng.uniform(.5, 1.5, jets)
    def src(s, dt):
        t = getattr(s, 't', 0.); k = np.exp(-(t / T) ** 2 * 2.2); g = [q * s.h for q in s.g]; x, y, z = g[0] - c[0], g[1] - c[1], g[2] - (c[2] if len(c) > 2 else 0); R = np.sqrt(x * x + y * y) + 1e-6; th = np.arctan2(y, x); f = .25 + sum(l[i] * np.exp(-(np.angle(np.exp(1j * (th - a[i]))) / w[i]) ** 2) for i in range(jets)); lo = np.exp(-(R / r) ** 2 - (z / (r * .55)) ** 2).astype(np.float32); amt = (lo * k * f).astype(np.float32); s.D += dt * dens * 9 * amt; s.T += dt * heat * amt * 9; m = np.clip(lo * k * 1.6, 0, 1) * min(1., dt * 26); d = R / r; s.V[0] += m * (out * spread * f * x / R * np.clip(d * 1.7, 0, 1) - s.V[0]); s.V[1] += m * (out * spread * f * y / R * np.clip(d * 1.7, 0, 1) - s.V[1]); s.V[2] += m * (up * (.35 + f * .8) * np.exp(-(d * .85) ** 2) - s.V[2]); return (lo * k * 4.5 / T * .25).astype(np.float32)
    return src


def fountain(c, n=80, speed=(9., 30.), elev=(48., 88.), r=(.35, 1.), T=.10, g=9.8, dens=3., seed=0, grow=.9, base=2.2):
    """Earth thrown up by an impact: ballistic clods, each dragging its own streak of dust, over a dark boiling foot."""
    rng = np.random.default_rng(seed); az, el = rng.uniform(0, 2 * np.pi, n), np.radians(elev[0] + (elev[1] - elev[0]) * rng.random(n) ** .7); v = speed[0] + (speed[1] - speed[0]) * rng.random(n) ** 1.6; v0 = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1) * v[:, None]; t0, R0 = rng.uniform(0, T, n), rng.uniform(*r, n); m = rng.uniform(.5, 1.6, n); c = np.asarray(c, float)
    def src(s, dt):
        t, h = s.t, s.h; N = s.n
        for i in range(n):
            u = t - t0[i]
            if u < 0 or u > 2.2: continue
            p = c + v0[i] * u - np.array([0, 0, .5 * g * u * u]); q = v0[i] - np.array([0, 0, g * u])
            if p[2] < -.3: continue
            R = R0[i] * (1 + grow * u); lo = np.maximum(((p - 2.1 * R) / h).astype(int), 0); hi = np.minimum(((p + 2.1 * R) / h).astype(int) + 2, N)
            if np.any(hi <= lo): continue
            b = tuple(slice(a, e) for a, e in zip(lo, hi)); d2 = sum((s.g[k][b] * h - p[k]) ** 2 for k in range(3)); w = np.exp(-d2 / (R * R)); s.D[b] += (dt * dens * 11 * m[i] * np.exp(-u / .55) * w).astype(np.float32); k = np.clip(w * .9 * np.exp(-u / .9), 0, 1).astype(np.float32)
            for a in range(3): s.V[a][b] += k * (q[a] * .82 - s.V[a][b])
        if t < T * 3:
            x, y, z = (s.g[k] * h - c[k] for k in range(3)); R = np.sqrt(x * x + y * y) + 1e-6; w = np.exp(-(R / base) ** 2 - (z / (base * .4)) ** 2).astype(np.float32); s.D += dt * dens * 7 * w; s.V[0] += w * .5 * (13 * x / R - s.V[0]) * np.clip(R / base * 2, 0, 1); s.V[1] += w * .5 * (13 * y / R - s.V[1]) * np.clip(R / base * 2, 0, 1); return (w * 3.).astype(np.float32)
    return src


def cache(path, n, h, src, frames, sub=2, fps=24, **kw):
    """Simulate and store half-precision densities: one array (frames, x, y, z)."""
    s = Smoke(n, h); out = np.zeros((frames, *n), np.float16); dt = 1 / fps / sub; q = [np.clip(np.minimum(np.arange(m), m - 1 - np.arange(m)) / (.10 * m), 0, 1) for m in n]; q[2] = np.clip((n[2] - 1 - np.arange(n[2])) / (.16 * n[2]), 0, 1); q = [w * w * (3 - 2 * w) for w in q]; E = (q[0][:, None, None] * q[1][None, :, None] * q[2][None, None, :]).astype(np.float32)
    for f in range(frames):
        for k in range(sub): s.t = f / fps + k * dt; s.step(dt, src=src, **kw)
        out[f] = np.clip(s.D * E, 0, 60)
    np.savez(path, D=out, h=h); return out


def save(path, D, h, origin, T=None):
    """OpenVDB file for Cycles; z up, origin = corner in metres."""
    try: import openvdb as vdb
    except ImportError: import pyopenvdb as vdb
    G = []
    for n, F in (('density', D),) + ((('temperature', T),) if T is not None else ()):
        g = vdb.FloatGrid(); g.copyFromArray(np.where(F > 2e-3, F, 0).astype(np.float32), tolerance=1e-3); g.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*origin, 1]]); g.name = n; g.saveFloatAsHalf = True; G.append(g)
    vdb.write(path, grids=G)


if __name__ == '__main__':
    import sys, time, json, cv2; c = json.loads(sys.argv[1]); t0 = time.time(); n, h = tuple(c['n']), c['h']; ce = (n[0] * h / 2, n[1] * h / 2, 0.); D = cache(c['out'], n, h, fountain(ce, **c.get('burst', {})), c['frames'], c.get('sub', 2), **c.get('flow', dict(fall=.5, fade=.10, curl=.35))); print('sim', D.shape, round(time.time() - t0, 1), 's', round(float(D.max()), 1))
    if c.get('png'): cv2.imwrite(c['png'], np.hstack([np.clip(255 * np.exp(-D[int(f)].astype(np.float32).sum(1).T[::-1] * h * .5), 0, 255) for f in np.linspace(3, c['frames'] - 1, 5)]).astype(np.uint8))
