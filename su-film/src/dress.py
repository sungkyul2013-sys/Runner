"""What he wears under the cloak: loose wool trousers pushed into the boots and a belted tunic with a skirt.
Built around the posed joints every frame, so it needs no simulation. His frame: metres, y up, facing +z."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fields as F

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def grid_faces(nv, nu):
    i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 1); return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)


def frames(C, fwd):
    """Side and front vectors along a curve of centres, turned so that 'front' stays close to fwd."""
    t = nrm(np.gradient(C, axis=0)); f = nrm(fwd - t * (t @ fwd)[:, None]); return np.cross(f, t), f, t


class Dress:
    NU, NV, NS, NK = 72, 90, 200, 56

    def __init__(s, p, seed=4):
        s.p = p; s.tuck = None; a = np.linspace(0, 2 * np.pi, s.NU, endpoint=False); v = np.linspace(0, 1, s.NV); s.a, s.v = a, v; A, V = np.meshgrid(a, v); s.fold = []
        for sd in (0, 1):      # long pulls down the thigh, rings above the boot, a crumple behind the knee
            q = np.stack([np.cos(A) * .9, np.sin(A) * .9, V * 1.1], -1).reshape(-1, 3); n1 = F.fbm(q * [1, 1, 1.6], 1.5, 4, seed + sd, .5).reshape(A.shape); q2 = np.stack([np.cos(A) * .35, np.sin(A) * .35, V * 5.2 + .25 * np.sin(A * 2 + sd)], -1).reshape(-1, 3); n2 = F.fbm(q2, 1.5, 3, seed + 10 + sd, .5).reshape(A.shape); s.fold.append((n1, n2))
        b = np.linspace(0, 2 * np.pi, s.NS, endpoint=False); w = np.linspace(0, 1, s.NK); B, W = np.meshgrid(b, w); s.b, s.w = b, w; q = np.stack([np.cos(B) * 2.6, np.sin(B) * 2.6, W * .5], -1).reshape(-1, 3); s.pleat = F.fbm(q, 1.3, 3, seed + 20, .5).reshape(B.shape); s.ripple = F.fbm(np.stack([np.cos(B) * 7, np.sin(B) * 7, W * 1.2], -1).reshape(-1, 3), 1.0, 2, seed + 21).reshape(B.shape); s.F = np.concatenate([grid_faces(s.NV, s.NU), grid_faces(s.NV, s.NU) + s.NV * s.NU, grid_faces(s.NK, s.NS)[:, ::-1] + 2 * s.NV * s.NU])

    def leg(s, G, o, sd, k):
        p = s.p; h, kn, ft = (o[p.j(f'{sd}_{x}')] for x in ('leg', 'knee', 'foot')); f = G[p.j(sd + '_leg')] @ np.array([0, 0, 1.]); f2 = G[p.j(sd + '_knee')] @ np.array([0, 0, 1.]); top = h + (h - kn) * .10; boot = kn + (ft - kn) * (s.tuck[0] if s.tuck else .52); t = s.v[:, None]; L1, L2 = np.linalg.norm(kn - top), np.linalg.norm(boot - kn); m = L1 / (L1 + L2); u = np.clip(s.v / m, 0, 1)[:, None]; w = np.clip((s.v - m) / (1 - m), 0, 1)[:, None]; C = np.where(s.v[:, None] <= m, top + (kn - top) * u, kn + (boot - kn) * w); ker = np.exp(-np.linspace(-2, 2, 15) ** 2); ker /= ker.sum(); pad = np.r_[2 * C[:1] - C[7:0:-1], C, 2 * C[-1:] - C[-2:-9:-1]]; C = np.stack([np.convolve(pad[:, i], ker, 'valid') for i in range(3)], 1); sdv, fr, tn = frames(C, nrm(f + f2)); bend = np.clip(1 - nrm(kn - top) @ nrm(boot - kn), 0, 1); v = s.v; r = np.interp(v, [0, .18, m, m + .14, .93, 1], [.106, .100, .084, .085, .086, .076]); n1, n2 = s.fold[k]; crum = np.exp(-((v - m) / .10) ** 2)[:, None] * (.25 + bend) * (.45 + .55 * np.cos(s.a - np.pi))[None]; low = ss(.70, .92, v)[:, None]; R = r[:, None] + .016 * n1 * (1 - .5 * low) + n2 * (.007 + .017 * low + .020 * crum); R = R * (1 + .06 * np.cos(s.a)[None]); e = ss(.935, 1., v)[:, None] * (s.tuck is not None); R = R * (1 - e) + (s.tuck[1] if s.tuck else 0.) * e; return C[:, None] + R[..., None] * (np.sin(s.a)[None, :, None] * sdv[:, None] + np.cos(s.a)[None, :, None] * fr[:, None]), C, r

    def __call__(s, G, o):
        p = s.p; L, Cl, rl = s.leg(G, o, 'left', 0); R, Cr, rr = s.leg(G, o, 'right', 1); hp = p.j('hips'); H = G[hp]; c = o[p.j('spine_1')] + H @ np.array([0, .035, .006]); f = H @ np.array([0, 0, 1.]); w = s.w; dirv = np.sin(s.b)[:, None] * (H @ np.array([1., 0, 0])) + np.cos(s.b)[:, None] * f; top = c + dirv * np.array([.158 * abs(x) ** 2 + .124 * (1 - abs(x) ** 2) for x in np.sin(s.b)])[:, None]
        # the hem wraps both thighs: a soft hull of two circles
        out = []
        for t in w:
            if t < .28: out.append((t, None, None)); continue
            q = (t - .28) / .72 * .37 + .04; i = np.array([np.interp(q, s.v, Cl[:, k]) for k in range(3)]); j = np.array([np.interp(q, s.v, Cr[:, k]) for k in range(3)]); rad = np.interp(q, s.v, rl) + .020 + .040 * (t - .28); si, sj = dirv @ (i - c), dirv @ (j - c); k = 1 / (1 + np.exp(-(si - sj) / .035)); out.append((t, i * k[:, None] + j * (1 - k)[:, None] + dirv * rad, None))
        k0 = next(i for i, q in enumerate(out) if q[1] is not None); S = np.zeros((len(w), len(s.b), 3)); hip = out[k0][1]
        for i, (t, P, _) in enumerate(out): e = min(t / .28, 1.); S[i] = P if P is not None else top * (1 - ss(0, 1, e)) + hip * ss(0, 1, e)
        g = ss(.05, 1., w)[:, None]; rip = np.exp(-(w / .10) ** 2)[:, None]; S += dirv[None] * (s.pleat * .040 * g + s.ripple * (.010 * g + .011 * rip) + .012 * rip * 0)[..., None]; S[:, :, 1] -= (.016 * s.pleat * g); return np.concatenate([L.reshape(-1, 3), R.reshape(-1, 3), S.reshape(-1, 3)]), top
