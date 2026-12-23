"""peek.py out.jpg npz...   quick shaded views of liquid particle clouds (side view), for choosing a frame"""
import sys, numpy as np, cv2
out, fs = sys.argv[1], sys.argv[2:]; T = []
for f in fs:
    z = np.load(f); X, d = z['X'], float(z['d']); s = d * .45; row = []
    for ax in ((0, 2, 1), (1, 2, 0)):
        P = X[:, ax]; lo = np.percentile(P, .05, axis=0) - 1; hi = np.percentile(P, 99.95, axis=0) + 1; c = (lo + hi) / 2; W, H = 420, 640; sc = min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1])); D = np.full((H, W), -1e9, np.float32); u = ((P[:, 0] - c[0]) * sc + W / 2); v = (H / 2 - (P[:, 1] - c[1]) * sc); r = max(1, int(d * sc * .9)); 
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                q = dx * dx + dy * dy
                if q > r * r: continue
                a, b = (u + dx).astype(int), (v + dy).astype(int); k = (a >= 0) & (a < W) & (b >= 0) & (b < H); np.maximum.at(D, (b[k], a[k]), (P[k, 2] * -1 * (1 if ax[2] == 1 else -1) + np.sqrt(max(r * r - q, 0)) / sc).astype(np.float32))
        m = D > -1e8; E = np.where(m, D, np.nan); g = np.where(m, D, D[m].min() if m.any() else 0); g = cv2.bilateralFilter(g.astype(np.float32), 7, .25, 2.5); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) * sc / 8, cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) * sc / 8; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = np.clip(n @ np.array([-.5, .6, .62]), 0, 1); Hh = np.clip(n @ np.array([-.28, .35, .89]), 0, 1) ** 60; im = np.stack([.05 + .10 * L, .04 + .08 * L, .20 + .60 * L], -1) + Hh[..., None] * .8; row.append(np.where(m[..., None], im, .86))
    a = (np.clip(np.hstack(row), 0, 1) * 255).astype(np.uint8).copy(); cv2.putText(a, f"{f.split('/')[-2]} {f.split('/')[-1][:3]}  t={float(z['t']):.1f}ms n={len(X)}", (8, 20), 0, .55, (0, 0, 0), 1, cv2.LINE_AA); T.append(a)
n = min(len(T), 4); T += [np.full_like(T[0], 220)] * (-len(T) % n); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]), [1, 88])
