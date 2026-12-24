"""meshpic: orthographic pictures of a textured triangle mesh, by dense point splatting with a depth buffer"""
import numpy as np, cv2
def splat(P, C, size, scale, centre):
    """P: (n,3) with x right, y up, z toward the viewer. C: (n,3) colours."""
    w, h = size; x = np.round((P[:, 0] - centre[0]) * scale + w / 2).astype(int); y = np.round(-(P[:, 1] - centre[1]) * scale + h / 2).astype(int); k = (x >= 0) & (x < w) & (y >= 0) & (y < h); x, y, z, c = x[k], y[k], P[k, 2], C[k]; o = np.argsort(z); im = np.full((h, w, 3), 90., np.float32); zb = np.full((h, w), -1e9); im[y[o], x[o]] = c[o]; zb[y[o], x[o]] = z[o]; ix = np.full((h, w), -1); ix[y[o], x[o]] = np.nonzero(k)[0][o]; return im, zb, ix
def dense(V, F, T, FT, tex, step=.5):
    """points on the triangles about `step` apart with texture colour"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; rng = np.random.default_rng(0); n = np.maximum(1, (ar / step ** 2 * 2.2)).astype(int); f = np.repeat(np.arange(len(F)), n); r = rng.dirichlet([1, 1, 1], len(f)); P = (V[F[f]] * r[..., None]).sum(1); uv = (T[FT[f]] * r[..., None]).sum(1); h, w = tex.shape[:2]; m = np.c_[uv[:, 0] * w - .5, (1 - uv[:, 1]) * h - .5].astype(np.float32); col = np.concatenate([cv2.remap(tex.astype(np.float32), m[i:i + 30000, 0:1], m[i:i + 30000, 1:2], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0] for i in range(0, len(m), 30000)]); return P, col, f, r
