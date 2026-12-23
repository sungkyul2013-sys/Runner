"""Smoke, dust and shell bursts as real three-dimensional clouds: density built from tumbling puffs and turbulence, sunlight and
skylight followed through them, then photographed once and placed in the scene as a card. Height of a cloud = 1.
python plume.py kind seed out.npz [sun azimuth relative to the view (0 = behind the cloud, 180 = behind the camera), elevation]"""
import os, sys, math, time, numpy as np
from numba import njit, prange
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fields import _vn


@njit(cache=True, fastmath=True)
def fb(x, y, z, o, s):
    a, v, q = 1., 0., 0.
    for k in range(o): v += a * _vn(x, y, z, s + k * 17); q += a; a *= .52; x, y, z = x * 2.03 + 1.7, y * 2.03 - 3.1, z * 2.03 + .9
    return v / q


@njit(cache=True, fastmath=True, parallel=True)
def puffs(f, lo, d, C, R):
    """Smooth union of balls: f = how deep inside the nearest ball (1 centre, 0 skin, negative outside)."""
    nz, ny, nx = f.shape
    for k in prange(nz):
        z = lo[2] + k * d
        for n in range(len(C)):
            r = R[n] * 1.55; dz = z - C[n, 2]
            if abs(dz) > r: continue
            j0, j1 = max(0, int((C[n, 1] - r - lo[1]) / d)), min(ny, int((C[n, 1] + r - lo[1]) / d) + 2); i0, i1 = max(0, int((C[n, 0] - r - lo[0]) / d)), min(nx, int((C[n, 0] + r - lo[0]) / d) + 2)
            for j in range(j0, j1):
                dy = lo[1] + j * d - C[n, 1]
                for i in range(i0, i1):
                    dx = lo[0] + i * d - C[n, 0]; q = 1 - math.sqrt(dx * dx + dy * dy + dz * dz) / R[n]
                    if q > f[k, j, i]: f[k, j, i] = q


@njit(cache=True, fastmath=True, parallel=True)
def turb(f, lo, d, k0, amp, soft, seed, stretch, rise):
    """Cauliflower skin: the distance to the skin is stirred by noise, then turned into density."""
    nz, ny, nx = f.shape
    for k in prange(nz):
        z = lo[2] + k * d
        for j in range(ny):
            y = lo[1] + j * d
            for i in range(nx):
                q = f[k, j, i]
                if q < -.62: f[k, j, i] = 0.; continue
                x = lo[0] + i * d; g = k0 / (.35 + rise * z); w = fb(x * g * .5, y * g * .5, z * g * .5 * stretch, 3, seed + 90) * 1.3; n = fb(x * g + w, y * g - w, z * g * stretch + w, 6, seed); b = 1 - abs(fb(x * g * 1.7 - w, y * g * 1.7 + w, z * g * 1.7 * stretch, 5, seed + 40)) * 2.1; v = q + amp * (n * .85 + (b - .45) * .42); v = v / soft; v = 0. if v < 0 else (1. if v > 1 else v); f[k, j, i] = v * v * (3 - 2 * v)


@njit(cache=True, fastmath=True)
def tri(f, x, y, z):
    nz, ny, nx = f.shape
    if x < 0 or y < 0 or z < 0 or x >= nx - 1 or y >= ny - 1 or z >= nz - 1: return 0.
    i, j, k = int(x), int(y), int(z); u, v, w = x - i, y - j, z - k
    return ((f[k, j, i] * (1 - u) + f[k, j, i + 1] * u) * (1 - v) + (f[k, j + 1, i] * (1 - u) + f[k, j + 1, i + 1] * u) * v) * (1 - w) + ((f[k + 1, j, i] * (1 - u) + f[k + 1, j, i + 1] * u) * (1 - v) + (f[k + 1, j + 1, i] * (1 - u) + f[k + 1, j + 1, i + 1] * u) * v) * w


@njit(cache=True, fastmath=True, parallel=True)
def light(f, d, S, sig, n):
    """Optical depth towards the sun at every other cell."""
    nz, ny, nx = f.shape; a, b, c = nz // 2, ny // 2, nx // 2; T = np.zeros((a, b, c), np.float32)
    for k in prange(a):
        for j in range(b):
            for i in range(c):
                x, y, z = i * 2., j * 2., k * 2.; t, h, s = 0., 1.5, 1.
                for q in range(n): s = s + h * .5; t += tri(f, x + S[0] * s, y + S[1] * s, z + S[2] * s) * h; s += h * .5; h *= 1.16
                T[k, j, i] = t * d * sig
    return T


@njit(cache=True, fastmath=True, parallel=True)
def view(f, T, U, d, sig, g, mu):
    """Look along +y. Returns sunlight and skylight scattered to the camera (premultiplied) and opacity."""
    nz, ny, nx = f.shape; S, A, O, Z = np.zeros((nz, nx), np.float32), np.zeros((nz, nx), np.float32), np.zeros((nz, nx), np.float32), np.zeros((nz, nx), np.float32); hg = lambda q: (1 - q * q) / (1 + q * q - 2 * q * mu) ** 1.5; p1 = .72 * hg(g) + .28 * hg(-.18)
    for k in prange(nz):
        for i in range(nx):
            t, s, a = 1., 0., 0.
            for j in range(ny):
                r = f[k, j, i]
                if r < 1e-3: continue
                e = 1 - math.exp(-r * sig * d); q = tri(T, i * .5, j * .5, k * .5); u = tri(U, i * .5, j * .5, k * .5); s += t * e * (math.exp(-q) * p1 + .34 * math.exp(-q * .28) + .10 * math.exp(-q * .08)); a += t * e * (.25 + .75 * math.exp(-u * .55)); t *= 1 - e
                if t < .003: break
            S[k, i], A[k, i], O[k, i] = s, a, 1 - t
    return S, A, O


def make(kind='column', seed=0, sun=(35., 12.), n=420, sig=26., g=.62):
    rng = np.random.default_rng(seed); az, el = map(math.radians, sun); L = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)])         # view looks along +y; azimuth 0 = the sun stands behind the cloud
    if kind == 'column':        # oil and timber burning: a leaning, widening trunk of smoke
        m = 330; z = rng.random(m) ** 1.35 * .95; r = .026 + .150 * z ** .85; ax = .62 * z ** 1.35 + .03 * np.sin(z * 9 + seed); a, q = rng.uniform(0, 6.28, m), rng.random(m) ** .5 * r * .85; C = np.c_[ax + np.cos(a) * q, np.sin(a) * q, z + rng.normal(0, .3, m) * r]; R = r * rng.uniform(.30, .72, m); lo, hi = np.array([-.12, -.24, 0.]), np.array([.86, .24, 1.08]); k0, amp, soft, st, rise = 10., .95, .34, .9, .42
    elif kind == 'burst':       # a shell in wet earth: a black fountain with fingers, a skirt of dust along the ground
        m = 34; th_ = np.abs(rng.normal(0, .46, m)); ph = rng.uniform(0, 6.28, m); Ln = np.clip(rng.normal(.80, .16, m), .4, 1.) * np.cos(th_ * .75); C, R = [], []
        for t_, p_, l_ in zip(th_, ph, Ln):
            w_ = rng.normal(0, 1, (46, 3)).cumsum(0) * .0035
            for iu, u in enumerate(np.linspace(.03, 1, 46)): c = w_[iu] + np.array([math.sin(t_) * math.cos(p_), math.sin(t_) * math.sin(p_), math.cos(t_)]) * u * l_; C.append(c + [0, 0, -.10 * (u * math.sin(t_) * 2) ** 2]); R.append((.010 + .062 * u ** .7 * (1 - .80 * u ** 2.2) + .055 * math.exp(-(u / .25) ** 2)) * rng.uniform(.72, 1.18))
        for i in range(60): a = rng.uniform(0, 6.28); q = rng.uniform(.05, .52); C.append([math.cos(a) * q, math.sin(a) * q, rng.uniform(0, .10)]); R.append(rng.uniform(.04, .10))
        C, R = np.array(C), np.array(R); lo, hi = np.array([-.66, -.52, -.02]), np.array([.66, .52, 1.06]); k0, amp, soft, st, rise = 15., 1.05, .36, .50, .25
    else:                       # dust hanging over the ground
        m = 90; x = rng.normal(0, .62, m); C = np.c_[x, rng.normal(0, .22, m), np.abs(rng.normal(0, .30, m)) * (1 - .3 * np.abs(x))]; R = rng.uniform(.16, .36, m); lo, hi = np.array([-1.7, -.8, 0.]), np.array([1.7, .8, 1.1]); k0, amp, soft, st, rise = 5., .85, 1.1, 1.3, .2
    d = (hi[2] - lo[2]) / n; sh = tuple(int(v) for v in np.ceil((hi - lo) / d)[::-1]); f = np.full(sh, -1., np.float32); puffs(f, lo, d, C.astype(np.float64), R.astype(np.float64)); turb(f, lo, d, k0, amp, soft, seed * 7 + 3, st, rise)
    if kind == 'column': z = np.arange(sh[0]) * d; f *= np.clip((1.06 - z) / .5, 0, 1)[:, None, None].astype(np.float32) ** 1.2 * (1.25 - .75 * z / 1.08)[:, None, None].astype(np.float32)
    if kind == 'dust': z = np.arange(sh[0]) * d; f *= np.exp(-z / .34)[:, None, None].astype(np.float32)
    T = light(f, d, L, sig, 26); U = light(f, d, np.array([0., -.25, .97]), sig, 14); S, A, O = view(f, T, U, d, sig, g, float(L[1])); return dict(S=S[::1], A=A, O=O, lo=lo, hi=hi)


if __name__ == '__main__':
    k, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; su = tuple(float(v) for v in sys.argv[4:6]) or (35., 12.); t = time.time(); z = make(k, seed, su, int(os.environ.get('N', 420)), float(os.environ.get('SIG', 26))); np.savez_compressed(out, **{a: b.astype(np.float32) for a, b in z.items()}); print(k, z['S'].shape, round(time.time() - t, 1), 's', z['S'].max().round(2), z['O'].max().round(2))
