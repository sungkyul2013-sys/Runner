"""Tears: a rim of water on the lower lid and tracks that run down the cheek. Rides on the performer's skin. Metres."""
import bpy, os, sys, numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm
from actor import Z, mesh_obj, set_co, wet_material

nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Rim:
    """Meniscus between lower lid margin and eyeball. fill 0..1: from a healthy tear line to a brimming eye."""
    def __init__(s, H, lash, coll):
        s.H, s.L = H, [l for l in lash if l['kind'] == 'lo']; s.n, s.k = 72, 7; q = np.array([[i * s.k + j, (i + 1) * s.k + j, (i + 1) * s.k + j + 1, i * s.k + j + 1] for i in range(s.n - 1) for j in range(s.k - 1)]); m = bpy.data.materials.get('tear') or wet_material('tear', 1.336); s.o = [mesh_obj('rim_' + l['sd'], np.zeros((s.n * s.k, 3)), q, m, None, coll) for l in s.L]
    def pose(s, S, fill=.1):
        for l, o in zip(s.L, s.o):
            H = s.H; e = H.eyes[l['sd']]; c = e['pos']; I = S[H.back[l['ch']]]; t = np.linspace(0, 1, len(I)); u = np.linspace(.02, .985, s.n); M = CubicSpline(t, I)(u); gz = e['M'][:, 2]
            up = np.array([0, 1., 0]); d = nrm(M - c); r = np.linalg.norm(M - c, axis=1); R = np.minimum(r - .00012, .01466 + 0 * r); tn = nrm(np.gradient(M, axis=0)); w = nrm(np.cross(tn, d)); w *= np.sign((w * up).sum(1, keepdims=True)); env = np.clip(np.minimum(u, 1 - u) / .10, 0, 1) ** .6; hgt = (.00030 + .00125 * fill * (1 + .25 * np.sin(u * 7. + 1.))) * env; dep = (.00022 + .00070 * fill) * env
            f = np.linspace(0, 1, s.k)[None, :, None]; base = M + d * (dep * .30)[:, None]; topd = nrm(d + w * (hgt / .0147)[:, None]); top = c + topd * (R + .00003)[:, None]; mid = (base + top) / 2 + nrm(d + .6 * w) * (dep * (.10 + .55 * fill))[:, None] - w * (hgt * .10)[:, None]; P = base[:, None] * (1 - f) ** 2 + mid[:, None] * 2 * f * (1 - f) + top[:, None] * f ** 2; set_co(o, Z(P.reshape(-1, 3)))


class Track:
    """One tear. path: points on the reference head (metres), drawn from the lid down; it is tied to the skin and moves with it."""
    def __init__(s, H, path, coll, seed=1, width=.0017, n=150, k=11):
        s.H = H; s.n, s.k = n, k; P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, 1, n); X = CubicSpline(L / L[-1], P)(u); rng = np.random.default_rng(seed); s.len = L[-1]; wob = np.cumsum(rng.normal(0, 1, n)); wob = np.convolve(np.pad(wob - np.linspace(wob[0], wob[-1], n), 8, 'edge'), np.ones(17) / 17, 'valid'); X[:, 0] += wob * .00016
        fr = np.nonzero(H.N0[:, 2] > -.1)[0]; kd = cKDTree(H.S0[fr]); s.u = u; tg = nrm(np.gradient(X, axis=0)); _, i0 = kd.query(X); N = H.N0[fr[i0]]; sd = nrm(np.cross(N, tg)); s.x = np.linspace(-1, 1, k); G = X[:, None] + sd[:, None] * (s.x[None, :, None] * width); d, i = kd.query(G.reshape(-1, 3), k=5); w = 1 / (d + .0002) ** 2; s.w = w / w.sum(1, keepdims=True); s.i = fr[i]; s.G = G.reshape(-1, 3); s.off = np.zeros(len(s.G)); s.wj = np.convolve(np.pad(rng.normal(0, 1, n), 6, 'edge'), np.ones(13) / 13, 'valid') * 1.6
        s.width = width; q = np.array([[a * k + b, (a + 1) * k + b, (a + 1) * k + b + 1, a * k + b + 1] for a in range(n - 1) for b in range(k - 1)]); s.o = mesh_obj('tear_track', np.zeros((n * k, 3)), q, bpy.data.materials.get('tear') or wet_material('tear', 1.336), None, coll); s.kd0 = cKDTree(X)
    def pose(s, S, N, head, wet=None, trail=1.):
        """head 0..1: how far the drop has run. Returns skin wetness."""
        B = (S[s.i] * s.w[..., None]).sum(1); D = (s.G - (s.H.S0[s.i] * s.w[..., None]).sum(1)); Nn = nrm((N[s.i] * s.w[..., None]).sum(1)); n, k = s.n, s.k; L = s.len; sL = s.u * L; h0 = head * L; ahead = h0 - sL; drop = np.where(ahead < 0, np.clip(1 + ahead / .0011, 0, 1) ** .5 * (ahead > -.0011), np.exp(-(ahead / .0030) ** 2)); thin = np.clip(ahead / .002, 0, 1) * (.00010 + .00005 * s.wj) * trail; H_ = np.maximum(thin, 0) + drop * .00085 * np.clip(head * 30, 0, 1); W = np.where(ahead < 0, np.clip(1 + ahead / .0013, 0, 1) ** .5, .50 + .12 * s.wj + .55 * np.exp(-(ahead / .0035) ** 2)); W = np.clip(W, .02, 1.25)
        g = B.reshape(n, k, 3); c = g[:, k // 2: k // 2 + 1]; g = c + (g - c) * W[:, None, None]; prof = np.clip(1 - s.x[None] ** 2, 0, 1) ** .75; z = H_[:, None] * prof - .00005 * (1 - prof) - .00012 * (H_[:, None] < 1e-6); P = g + Nn.reshape(n, k, 3) * z[..., None] + D.reshape(n, k, 3) * 0; set_co(s.o, Z(P.reshape(-1, 3))); wt = np.zeros(len(S)) if wet is None else wet; d, i = s.kd0.query(s.H.S0, distance_upper_bound=.006); m = np.isfinite(d); a = np.zeros(len(S)); a[m] = np.exp(-(d[m] / .0021) ** 2) * (s.u[i[m]] <= head) * .85 * trail; return np.maximum(wt, a)


def cheek_path(H, lash, side='left', at=.52, drift=(0, .6, 1.8, 2.2, .4, -3.2, -7.5), drop=(0, 6, 14, 24, 36, 48, 62)):
    """Path from the lower lid margin (at = 0 inner .. 1 outer) down the cheek; drift/drop in mm, + is outward."""
    l = [x for x in lash if x['sd'] == side and x['kind'] == 'lo'][0]; I = H.S0[H.back[l['ch']]]; O = H.S0[H.back[l['out']]]; t = np.linspace(0, 1, len(I)); a, b = (np.array([np.interp(at, t, A[:, j]) for j in range(3)]) for A in (I, O)); st = a + (b - a) * .75; sg = 1 if st[0] > 0 else -1; fr = np.nonzero((H.N0[:, 2] > .05) & (H.S0[:, 2] > .04))[0]; kd = cKDTree(H.S0[fr][:, :2]); P = [a, st]
    for dx, dy in list(zip(drift, drop))[1:]: xy = st[:2] + np.array([sg * dx, -dy]) * .001; d, i = kd.query(xy, k=6); w = 1 / (d + .0003); w /= w.sum(); P.append(np.r_[xy, (H.S0[fr[i], 2] * w).sum()])
    return np.array(P)
