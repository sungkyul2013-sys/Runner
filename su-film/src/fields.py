"""Fast noise, rasterising and cell-distance kernels (numba)."""
import numpy as np, numba as nb


@nb.njit(cache=True, inline='always')
def _h(ix, iy, iz, s):
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + s * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n / 4294967295.0


@nb.njit(cache=True, inline='always')
def _vn(x, y, z, s):
    ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    fx, fy, fz = x - ix, y - iy, z - iz
    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10); v = fy * fy * fy * (fy * (fy * 6 - 15) + 10); w = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
    r = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * _h(ix + a, iy + b, iz + c, s)
    return r * 2 - 1


@nb.njit(cache=True, parallel=True)
def fbm(P, freq, octaves, seed, gain=0.5):
    """Smooth noise in about [-1, 1] at points P (n,3); freq in cycles per unit."""
    n = P.shape[0]; out = np.empty(n, np.float32)
    for i in nb.prange(n):
        f, a, r, t = freq, 1.0, 0.0, 0.0
        for o in range(octaves):
            r += a * _vn(P[i, 0] * f + 17.3 * o, P[i, 1] * f + 5.1 * o, P[i, 2] * f - 9.7 * o, seed + o); t += a; a *= gain; f *= 2.03
        out[i] = r / t * 1.6
    return out


@nb.njit(cache=True, parallel=True)
def raster(tri_uv, tri_val, res):
    """Interpolate per-corner values (t,3,c) into a UV image (res,res,c); returns image and coverage."""
    c = tri_val.shape[2]; img = np.zeros((res, res, c), np.float32); cov = np.zeros((res, res), np.uint8)
    for t in nb.prange(tri_uv.shape[0]):
        x0, y0 = tri_uv[t, 0, 0] * res - .5, (1 - tri_uv[t, 0, 1]) * res - .5
        x1, y1 = tri_uv[t, 1, 0] * res - .5, (1 - tri_uv[t, 1, 1]) * res - .5
        x2, y2 = tri_uv[t, 2, 0] * res - .5, (1 - tri_uv[t, 2, 1]) * res - .5
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        for y in range(max(0, int(np.floor(min(y0, y1, y2)))), min(res - 1, int(np.ceil(max(y0, y1, y2)))) + 1):
            for x in range(max(0, int(np.floor(min(x0, x1, x2)))), min(res - 1, int(np.ceil(max(x0, x1, x2)))) + 1):
                a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den; b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den; g = 1 - a - b
                if a >= -.02 and b >= -.02 and g >= -.02:
                    for k in range(c): img[y, x, k] = a * tri_val[t, 0, k] + b * tri_val[t, 1, k] + g * tri_val[t, 2, k]
                    cov[y, x] = 1
    return img, cov


@nb.njit(cache=True, inline='always')
def _hc(x, y, z, mask):
    return ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) & mask


@nb.njit(cache=True)
def grid_build(P, cell):
    """Hashed grid: small tables even for sub-millimetre cells."""
    lo = np.array([P[:, 0].min(), P[:, 1].min(), P[:, 2].min()]) - 2 * cell; n = P.shape[0]; m = 1024
    while m < 2 * n: m *= 2
    mask = m - 1; cid = np.empty(n, np.int64)
    for i in range(n): cid[i] = _hc(int((P[i, 0] - lo[0]) / cell), int((P[i, 1] - lo[1]) / cell), int((P[i, 2] - lo[2]) / cell), mask)
    order = np.argsort(cid); start = np.zeros(m + 1, np.int64)
    for i in range(n): start[cid[i] + 1] += 1
    return lo, mask, order, np.cumsum(start)


@nb.njit(cache=True, parallel=True)
def nearest2(X, P, cell, lo, mask, order, start, stretch):
    """Distance to the two nearest feature points (metric scaled by stretch), and the nearest id."""
    n = X.shape[0]; d1 = np.full(n, 1e9, np.float32); d2 = np.full(n, 1e9, np.float32); idx = np.full(n, -1, np.int32)
    for i in nb.prange(n):
        c0, c1, c2 = int((X[i, 0] - lo[0]) / cell), int((X[i, 1] - lo[1]) / cell), int((X[i, 2] - lo[2]) / cell); a, b, m = 1e18, 1e18, -1
        for x in range(c0 - 1, c0 + 2):
            for y in range(c1 - 1, c1 + 2):
                for z in range(c2 - 1, c2 + 2):
                    g = _hc(x, y, z, mask)
                    for k in range(start[g], start[g + 1]):
                        j = order[k]
                        if j == m: continue
                        e0, e1, e2 = (X[i, 0] - P[j, 0]) * stretch[0], (X[i, 1] - P[j, 1]) * stretch[1], (X[i, 2] - P[j, 2]) * stretch[2]
                        q = e0 * e0 + e1 * e1 + e2 * e2
                        if q < a: b = a; a = q; m = j
                        elif q < b: b = q
        d1[i] = np.sqrt(min(a, 1e12)); d2[i] = np.sqrt(min(b, 1e12)); idx[i] = m
    return d1, d2, idx


def blue_points(tri, weight, spacing, rng, over=5.0):
    """Poisson-like points on triangles (t,3,3); weight scales density (0..1)."""
    a = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2 * weight
    n = int(a.sum() / spacing ** 2 * over); t = rng.choice(len(tri), n, p=a / a.sum()); u, v = rng.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = (tri[t, 0] + u[:, None] * (tri[t, 1] - tri[t, 0]) + v[:, None] * (tri[t, 2] - tri[t, 0])).astype(np.float64)
    keep = _thin(P, spacing * .82, *grid_build(P, spacing * .82)); return P[keep], t[keep], np.c_[1 - u - v, u, v][keep]


@nb.njit(cache=True)
def _thin(P, r, lo, mask, order, start):
    n = P.shape[0]; dead = np.zeros(n, np.bool_); r2 = r * r
    for i in range(n):
        if dead[i]: continue
        c0, c1, c2 = int((P[i, 0] - lo[0]) / r), int((P[i, 1] - lo[1]) / r), int((P[i, 2] - lo[2]) / r)
        for x in range(c0 - 1, c0 + 2):
            for y in range(c1 - 1, c1 + 2):
                for z in range(c2 - 1, c2 + 2):
                    g = _hc(x, y, z, mask)
                    for k in range(start[g], start[g + 1]):
                        j = order[k]
                        if j > i and not dead[j] and (P[i, 0] - P[j, 0]) ** 2 + (P[i, 1] - P[j, 1]) ** 2 + (P[i, 2] - P[j, 2]) ** 2 < r2: dead[j] = True
    return ~dead
