"""Bridges over water as plain spans for the far picture: spans.json. usage: spans_pack.py OUT (after tools/lines.ts)"""
import sys, zlib, base64, struct, numpy as np
from world import SRC
import buildings_pack as BP, hgrid as HG
from roads_pack import half
OUT = sys.argv[1]; co, off, A, hd, hg = BP.lines(); W = np.load(f'{SRC}/hgrid.npz')['W']; S = []
def water(x, z): u = np.clip(((x-HG.X0)/16).astype(int), 0, W.shape[1]-1); v = np.clip(((z-HG.Z0)/16).astype(int), 0, W.shape[0]-1); return W[v, u]
for i in np.nonzero(A[:, 3] == 1)[0]:
    p = co[off[i]:off[i+1]]; y = hd[off[i]:off[i+1]]; g = hg[off[i]:off[i+1]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = s[-1]
    if L < 2 or water(p[:, 0], p[:, 1]).min() > -2: continue
    n = max(1, int(round(L/40))); t = np.linspace(0, L, n+1); x = np.interp(t, s, p[:, 0]); z = np.interp(t, s, p[:, 1]); h = np.interp(t, s, y); q = np.interp((t[1:]+t[:-1])/2, s, g); m = water((x[1:]+x[:-1])/2, (z[1:]+z[:-1])/2)
    for k in range(n):
        if m[k] < -2: S.append((x[k], h[k], z[k], x[k+1], h[k+1], z[k+1], half(int(A[i, 0]), int(A[i, 2]), bool(A[i, 1])), q[k]))
S = np.array(S, np.float32); S = S[np.lexsort((S[:, 2]//4096, S[:, 0]//4096))]; raw = struct.pack('<IIII', len(S), 0, 0, 1)+zlib.compress(S.T.astype('<f4').tobytes(), 9)[2:-4]; open(f'{OUT}/spans.json', 'w').write('"'+base64.b64encode(raw).decode()+'"'); print('spans', len(S), 'km', round(float(np.hypot(S[:, 3]-S[:, 0], S[:, 5]-S[:, 2]).sum())/1000, 1), 'KB', len(raw)//1024)
