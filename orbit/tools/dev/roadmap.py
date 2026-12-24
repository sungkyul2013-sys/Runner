"""top view of the road network over the shaded land. usage: roadmap.py OUT.jpg x0 z0 x1 z1 px [net.npz]"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from world import SRC
import hgrid as HG
out = sys.argv[1]; x0, z0, x1, z1 = map(float, sys.argv[2:6]); px = float(sys.argv[6]); d = np.load(sys.argv[7] if len(sys.argv) > 7 else f'{SRC}/net.npz'); co, off, h, g, A = d['co'], d['off'], d['h'], d['g'], d['A']; G = np.load(f'{SRC}/hgrid.npz'); H, W = G['H'], G['W']
w, hh = int((x1-x0)/px), int((z1-z0)/px); X, Z = np.meshgrid(x0+(np.arange(w)+.5)*px, z0+(np.arange(hh)+.5)*px); u = ((X-HG.X0)/32).astype(np.float32); v = ((Z-HG.Z0)/32).astype(np.float32); Y = cv2.remap(H.astype(np.float32), u, v, cv2.INTER_LINEAR); q = cv2.remap(W.astype(np.float32), u*2-.5, v*2-.5, cv2.INTER_LINEAR)
gy, gx = np.gradient(Y, px); s = np.clip(.62+(-gx-gy)*.9, .15, 1.15); im = np.stack([s*150, s*168, s*160], -1); im[q < 0] = (120, 84, 44); im = np.clip(im, 0, 255).astype(np.uint8).copy()
C = {0: (60, 60, 230), 1: (40, 130, 240), 2: (30, 200, 240), 3: (180, 240, 250), 4: (235, 235, 235), 5: (205, 205, 205), 6: (185, 185, 185)}; lo = np.minimum.reduceat(co, off[:-1]); hi = np.maximum.reduceat(co, off[:-1]); k = np.nonzero((hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > z0) & (lo[:, 1] < z1))[0]; k = k[np.argsort(-A[k, 0]+(A[k, 3] == 1)*20)]
for i in k:
    p = np.round((co[off[i]:off[i+1]]-[x0, z0])/px*8).astype(np.int32); c = (200, 60, 200) if A[i, 3] == 1 else (90, 40, 40) if A[i, 3] == 2 else C[A[i, 0]]; cv2.polylines(im, [p], False, c, max(1, int((6-A[i, 0])*.7*(6/px)**.5)), cv2.LINE_AA, 3)
    if A[i, 3] == 0:
        e = h[off[i]:off[i+1]]-g[off[i]:off[i+1]]
        for t in np.nonzero(np.abs(e) > 6)[0]: cv2.circle(im, tuple((p[t]//8).tolist()), 2, (0, 0, 255) if e[t] > 0 else (255, 0, 0), -1)
cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 88]); print(im.shape, len(k), 'edges', float(Y.min()), float(Y.max()))
