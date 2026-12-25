"""skel2.py out.jpg A.bvh B.bvh [az] [n]  contact sheet of two people moving together, as stick figures"""
import sys, numpy as np, cv2, math
def load(p):
    L = open(p).read().split('\n'); names, par, off, ch = [], [], [], []; st = []; i = 0; end = False
    while 'MOTION' not in L[i]:
        t = L[i].split()
        if t and t[0] in ('ROOT', 'JOINT'): names.append(t[1]); par.append(st[-1] if st else -1); end = False; cur = len(names) - 1
        elif t and t[0] == 'End': end = True
        elif t and t[0] == '{': st.append(cur if not end else -2)
        elif t and t[0] == '}': st.pop()
        elif t and t[0] == 'OFFSET' and not end: off.append([float(x) for x in t[1:4]])
        elif t and t[0] == 'CHANNELS': ch.append(t[2:])
        i += 1
    n = int(L[i + 1].split()[1]); dt = float(L[i + 2].split()[2]); M = np.array([[float(x) for x in l.split()] for l in L[i + 3:i + 3 + n]]); return names, par, np.array(off), ch, M, dt
def R(ax, a): c, s = np.cos(a), np.sin(a); o, z = np.ones_like(a), np.zeros_like(a); m = dict(X=[[o, z, z], [z, c, -s], [z, s, c]], Y=[[c, z, s], [z, o, z], [-s, z, c]], Z=[[c, -s, z], [s, c, z], [z, z, o]])[ax]; return np.moveaxis(np.array(m), -1, 0)
def fk(d):
    names, par, off, ch, M, dt = d; n = len(M); G = np.zeros((n, len(names), 3, 3)); O = np.zeros((n, len(names), 3)); k = 0
    for j in range(len(names)):
        r = np.tile(np.eye(3), (n, 1, 1)); t = np.tile(off[j], (n, 1)).astype(float)
        for c in ch[j]:
            v = M[:, k]; k += 1
            if c.endswith('position'): t[:, 'XYZ'.index(c[0])] = v if par[j] < 0 else t[:, 'XYZ'.index(c[0])] + v
            else: r = r @ R(c[0], np.radians(v))
        if par[j] < 0: G[:, j], O[:, j] = r, t
        else: G[:, j] = G[:, par[j]] @ r; O[:, j] = np.einsum('nij,nj->ni', G[:, par[j]], t) + O[:, par[j]]
    return O
if __name__ == '__main__':
    A, B = load(sys.argv[2]), load(sys.argv[3]); az = float(sys.argv[4]) if len(sys.argv) > 4 else 0; n = int(sys.argv[5]) if len(sys.argv) > 5 else 24; OA, OB = fk(A), fk(B); m = min(len(OA), len(OB)); D = np.linalg.norm(OA[:m, 0] - OB[:m, 0], axis=1) ; print('frames', m, 'dt', A[5], 'units: hips distance min', D.min().round(2), 'at', D.argmin(), 'median', np.median(D).round(2)); f0, f1 = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, m - 1); I = []
    for f in np.linspace(f0, f1, n).astype(int):
        im = np.full((260, 240, 3), 245, np.uint8); c = (OA[f, 0] + OB[f, 0]) / 2; a = math.radians(az); H = max(np.ptp(OA[0, :, 1]), 1e-6); s = 125 / H
        for (nm, par, *_), O, col in ((A, OA, (40, 60, 200)), (B, OB, (180, 90, 20))):
            P = O[f] - c; x = P[:, 0] * math.cos(a) + P[:, 2] * math.sin(a); z = -P[:, 0] * math.sin(a) + P[:, 2] * math.cos(a); q = np.c_[120 + x * s, 215 - (O[f][:, 1]) * s].astype(int)
            for j, p in enumerate(par):
                if p >= 0: cv2.line(im, tuple(int(v) for v in q[j]), tuple(int(v) for v in q[p]), col, 3 if 'Arm' in nm[j] or 'Hand' in nm[j] else 2, cv2.LINE_AA)
                if nm[j] == 'Head': cv2.circle(im, tuple(int(v) for v in q[j]), 9, col, 2, cv2.LINE_AA)
        cv2.putText(im, str(f), (6, 18), 0, .5, (0, 0, 0), 1, cv2.LINE_AA); I.append(im)
    c = 8; I += [np.full_like(I[0], 255)] * (-len(I) % c); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(I[i:i + c]) for i in range(0, len(I), c)]), [1, 88])
