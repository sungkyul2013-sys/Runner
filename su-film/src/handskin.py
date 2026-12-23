"""What the body model lacks on its hands: creases over every knuckle, tendons, nails. Measured once on the resting body and carried as smooth
attributes: kn (metres along the finger from the nearest joint), dors (1 back of the hand, -1 palm), nu, nv (across and along the nail), ten (metres from the nearest tendon), tm (where tendons show)."""
import os, sys, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headmesh as hm
from acts import hand_rest
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def measure(p):
    V, N = p.V.astype(float), hm.normals(p.V, p.quads); own = np.array(p.names)[p.w.argmax(0)]; n = len(V); A = dict(kn=np.full(n, .02), dors=np.zeros(n), nu=np.full(n, 3.), nv=np.full(n, -2.), ten=np.full(n, .02), tm=np.zeros(n), amp=np.zeros(n))
    for sd in ('left', 'right'):
        u0 = hand_rest(p, sd)[:, 1]; W = p.J[p.j(sd + '_hand')]; K = {}
        for f in FINGERS:
            J = [p.J[p.j(f'{sd}_hand_{f}_{k}')] for k in (1, 2, 3)]; m = np.isin(own, [f'{sd}_hand_{f}_{k}' for k in (1, 2, 3)]) & ~p.isHead; ax3 = nrm(J[2] - J[1]); last = own == f'{sd}_hand_{f}_3'; tip = J[2] + ax3 * ((V[last & ~p.isHead] - J[2]) @ ax3).max(); L = [J[0], J[1], J[2], tip]; K[f] = J
            if f == 'thumb': q = p.J[p.j(sd + '_hand_index_2')] - .5 * (J[2] + tip); q = q - ax3 * (q @ ax3); u = -nrm(q)
            else: u = nrm(u0 - ax3 * (u0 @ ax3))
            ids = np.nonzero(m)[0]; P = V[ids]; best = np.full(len(ids), 9.); s = np.zeros(len(ids)); off = np.zeros((len(ids), 3)); c0 = 0.; cum = [0.]
            for a, b in zip(L[:-1], L[1:]):
                d = b - a; l = np.linalg.norm(d); t = np.clip((P - a) @ d / l ** 2, 0 if c0 else -.6, 1 if b is not tip else 1.4); r = P - a - t[:, None] * d; e = np.linalg.norm(r, axis=1); k = e < best; best[k] = e[k]; s[k] = c0 + t[k] * l; off[k] = r[k]; c0 += l; cum.append(c0)
            js = np.array(cum[:3]); i = np.abs(s[:, None] - js).argmin(1); A['kn'][ids] = s - js[i]; A['amp'][ids] = np.array([.25, 1., .75] if f != 'thumb' else [.2, .7, .9])[i]; dd = (N[ids] @ u); A['dors'][ids] = dd; side = nrm(np.cross(ax3, u)); hw = np.percentile(np.abs(off[(s > cum[2] + .3 * (cum[3] - cum[2]))] @ side), 92); ln = (cum[3] - cum[2]); nl = (.0125 if f == 'thumb' else .0105 if f != 'pinky' else .0088); A['nu'][ids] = np.where(dd > -.2, (off @ side) / (hw * .80), 3.); A['nv'][ids] = np.where(dd > -.2, (s - (cum[3] - nl - .0012)) / nl, -2.)
        ids = np.nonzero((own == sd + '_hand') & ~p.isHead)[0]; P = V[ids]; dd = N[ids] @ u0; A['dors'][ids] = dd; best = np.full(len(ids), 9.); sg = np.zeros(len(ids)); t0 = np.zeros(len(ids))
        for f in FINGERS[1:]: a, b = W + (K[f][0] - W) * .12, K[f][0]; d = b - a; l = np.linalg.norm(d); t = np.clip((P - a) @ d / l ** 2, 0, 1); r = P - a - t[:, None] * d; x = r @ nrm(np.cross(d, u0)); k = np.abs(x) < np.abs(best); best[k] = x[k]; t0[k] = t[k]
        A['ten'][ids] = best; A['tm'][ids] = ss(.30, .75, dd) * ss(.02, .30, t0) * ss(1., .80, t0)
    return {k: v.astype(np.float32) for k, v in A.items()}
