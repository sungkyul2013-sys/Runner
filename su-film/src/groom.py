"""Procedural hairstyles. Strands are combed over the skull with a flow field, gravity and collision. mm, y-up."""
import math, numpy as np, numba as nb
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree
import fields as F

C0 = np.array([0., 310., 15.])
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
az = lambda d: np.degrees(np.arctan2(d[..., 0], d[..., 2])); el = lambda d: np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))
sph = lambda a, e: np.stack([np.sin(np.radians(a)) * np.cos(np.radians(e)), np.sin(np.radians(e)) * np.ones_like(np.asarray(a, float)), np.cos(np.radians(a)) * np.cos(np.radians(e))], -1)


@nb.njit(cache=True)
def tab(T, d):
    """Skull radius along direction d (1 degree table, bilinear)."""
    a = (math.degrees(math.atan2(d[0], d[2])) + 180.) % 360.; e = math.degrees(math.asin(min(1., max(-1., d[1])))) + 90.; e = min(max(e, 0.), 179.999); i, j = int(a), int(e); u, v = a - i, e - j; i2 = (i + 1) % 360; i = i % 360; j2 = min(j + 1, 180)
    return (T[i, j] * (1 - u) + T[i2, j] * u) * (1 - v) + (T[i, j2] * (1 - u) + T[i2, j2] * u) * v


def skull_table(S, keep):
    d = S[keep] - C0; r = np.linalg.norm(d, axis=1); d = d / r[:, None]; i = np.floor(az(d) + 180).astype(int) % 360; j = np.clip(np.floor(el(d) + 90).astype(int), 0, 180); T = np.zeros((360, 181)); np.maximum.at(T, (i, j), r); T3 = np.tile(T, (3, 1)); _, (a, b) = distance_transform_edt(T3 == 0, return_indices=True); T3 = gaussian_filter(T3[a, b], 1.2, mode='nearest'); return T3[360:720]


@nb.njit(cache=True, parallel=True)
def comb(p0, t0, L, K, T, flow, grav, stiff, off, curl, C, g_on, xon):
    """March each strand: heading relaxes toward flow + gravity, position stays outside skull + offset."""
    n = p0.shape[0]; P = np.zeros((n, K, 3))
    for i in nb.prange(n):
        p = p0[i].copy(); t = t0[i].copy(); ds = L[i] / (K - 1); P[i, 0] = p; q = np.zeros(3); d = np.zeros(3); s = 0.
        for k in range(1, K):
            s += ds; r = 0.
            for c in range(3): d[c] = p[c] - C[c]; r += d[c] ** 2
            r = math.sqrt(r); d /= r; a = (math.degrees(math.atan2(d[0], d[2])) + 180.) % 360.; e = min(max(math.degrees(math.asin(min(1., max(-1., d[1])))) + 90., 0.), 179.999); f = flow[i, 0] if flow.shape[0] == n and flow.ndim == 3 else flow[int(a) % 360, int(e)]
            on = 1. / (1. + math.exp(-(s - g_on[i]) / max(.18 * L[i], 1e-6))); w = 1. - math.exp(-ds / stiff[i]); m = 0.
            if xon[i] > 0: on = max(on, 1. / (1. + math.exp(-(abs(p[0]) - xon[i]) / 2.5)))      # hang once past the temple
            for c in range(3): q[c] = f[c] * (1. - on) + curl[i, c] * (k / (K - 1.)) ** 2
            q[1] -= grav[i] * on
            m = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2) + 1e-9
            for c in range(3): t[c] = t[c] * (1 - w) + q[c] / m * w
            m = math.sqrt(t[0] ** 2 + t[1] ** 2 + t[2] ** 2) + 1e-9; t /= m
            for c in range(3): p[c] += t[c] * ds
            r = 0.
            for c in range(3): d[c] = p[c] - C[c]; r += d[c] ** 2
            r = math.sqrt(r); d /= r; lo = tab(T, d) + off[i] * min(1., s / 14.)
            if r < lo:
                for c in range(3): p[c] = C[c] + d[c] * lo
                m = 0.
                for c in range(3): t[c] = .5 * t[c] + .5 * (p[c] - P[i, k - 1, c]) / ds; m += t[c] ** 2
                t /= math.sqrt(m) + 1e-9
            P[i, k] = p
    return P


@nb.njit(cache=True, parallel=True)
def push_out(P, T, off, C):
    n, K = P.shape[:2]
    for i in nb.prange(n):
        for k in range(1, K):
            d = P[i, k] - C; r = math.sqrt((d ** 2).sum()); d = d / r; lo = tab(T, d) + off[i] * min(1., k * 6. / K)
            if r < lo: P[i, k] = C + d * lo


def clump(P, rng, levels, key=None):
    """levels: (guides, pull, power, wander mm). Neighbouring strands gather into locks that share a wave."""
    n, K = P.shape[:2]; u = np.linspace(0, 1, K); key = P[:, 0] if key is None else key; arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(0), axis=0), axis=1))]
    for cnt, pull, pw, amp in levels:
        g = rng.choice(n, min(cnt, max(n // 3, 1)), replace=False); _, k = cKDTree(key[g]).query(key, workers=4); f = (u ** pw)[None, :, None]; pl = pull * rng.uniform(.6, 1.25, len(g))[k][:, None, None]; Q = P[g][k]; P = P + (Q - P) * np.clip(pl * f, 0, .97)
        fr, ph = rng.uniform(.6, 1.5, (len(g), 3, 3)), rng.uniform(0, 6.28, (len(g), 3, 3)); w = sum(np.sin(arc[None, :, None] / 38. * fr[:, j][:, None] * (j + 1) + ph[:, j][:, None]) / (j + 1) for j in range(3)); w -= w[:, :1]; P = P + w[k] * amp * (u ** .8)[None, :, None]
    return P


def resample(P, end):
    """Keep only the first `end` (0..1) of each strand's length."""
    n, K = P.shape[:2]; x = np.linspace(0, 1, K)[None] * end[:, None] * (K - 1); i = np.minimum(x.astype(int), K - 2); f = (x - i)[..., None]; r = np.arange(n)[:, None]; return P[r, i] * (1 - f) + P[r, i + 1] * f


class Scalp:
    """Rest head prepared for grooming. canon: same mesh with the reference face, used for hand-placed curves."""
    def __init__(s, S0, N0, canon, tri, ear, sock, line):
        s.S0, s.N0, s.tri, s.canon = S0, N0, tri, canon; s.T3 = S0[tri]; ct = canon[tri].mean(1); d = nrm(ct - C0); s.az, s.el = az(d), el(d); s.edge = s.el - line(np.abs(s.az)); s.ok = (~ear) & (ct[:, 1] > 215) & ~sock
        vd = nrm(canon - C0); ve = el(vd) - line(np.abs(az(vd))); s.vdens = np.where(canon[:, 1] > 215, ss(-1.0, 3.5, ve), 0.) ; k = S0[:, 1] > 60; ev = np.zeros(len(S0), bool); ev[tri[ear].ravel()] = True; s.full = skull_table(S0, k); s.bare = skull_table(S0, k & ~ev); s.line = line; s.kd = cKDTree(canon)
    def warp(s, p):
        """Move points placed around the reference face onto this face."""
        d, i = s.kd.query(p, k=12); w = 1 / (d + 1.) ** 2; w /= w.sum(-1, keepdims=True); return p + ((s.S0 - s.canon)[i] * w[..., None]).sum(-2)
    def roots(s, w, n, rng):
        ar = (np.linalg.norm(np.cross(s.T3[:, 1] - s.T3[:, 0], s.T3[:, 2] - s.T3[:, 0]), axis=1) / 2 * w).sum(); p, ti, _ = F.blue_points(s.T3, w.astype(np.float64), math.sqrt(ar / n) * 1.02, rng, 3.); return p, s.N0[s.tri[ti, 0]], s.az[ti], s.el[ti], s.edge[ti]


def tangent(p, v): d = nrm(p - C0); return nrm(v - d * (v * d).sum(-1, keepdims=True))


def baby_hairs(s, rng, near, flow, count=1500, lo=3, hi=30):
    w = np.where(s.ok, np.exp(-((s.edge - .6) / 2.6) ** 2), 0) * (np.abs(s.az) < 82); p, n, *_ = s.roots(w, count, rng); m = len(p); i = cKDTree(near).query(p)[1]; f = nrm(flow[i] + rng.normal(0, .30, (m, 3))); f = nrm(f - n * ((f * n).sum(1)[:, None] - .16)); ln = rng.gamma(2.4, 4.2, m).clip(lo, hi); u = np.linspace(0, 1, 10); side = np.cross(n, f); b = rng.normal(0, .55, m)
    return p[:, None] + f[:, None] * (u[None, :, None] * ln[:, None, None]) + side[:, None] * ((u ** 2)[None] * (b * ln)[:, None] * .45)[..., None] + n[:, None] * ((u * (1 - .4 * u))[None] * (ln * rng.uniform(.03, .20, m))[:, None])[..., None], rng.uniform(.016, .030, m)


def lowtie(s, cfg, rng):
    """Her: off-centre part, soft volume, hair gathered low at the nape, layered strands framing the face."""
    D = cfg.get('density', 1.); K = 30; u = np.linspace(0, 1, K); w = np.where(s.ok, ss(-.6, 2.2, s.edge), 0.) * (1 + 1.2 * np.exp(-((s.edge - 4) / 6) ** 2)); p, nn, a0, e0, hl = s.roots(w, int(cfg.get('scalp', 70000) * D), rng); n = len(p); d0 = nrm(p - C0)
    px = cfg.get('part', 13.) * ss(30, 110, p[:, 2] + 0 * p[:, 0]) + 1.2 * np.sin(p[:, 2] / 5.5) + rng.normal(0, 1.1, n); sg = np.where(p[:, 0] > px, 1., -1.); back = ss(80, 140, np.abs(a0))[:, None]; T = nrm(np.array([[0, -.40, -.92]])); tie = T[0]
    w1 = nrm(np.c_[sg * .95, np.full(n, .34), np.full(n, .10)]); w2 = nrm(np.c_[sg * .80, np.full(n, -.10), np.full(n, -.58)]); low = ss(14, -12, e0)[:, None] * (1 - back); d1 = nrm(d0 * (1.0 - .5 * low) + w1 * (.50 - .08 * back) * (1 - .55 * low) + np.array([0, .16, 0]) * low); d2 = nrm(d0 * .22 + w2 * (1 - .72 * back) + T * .72 * back)
    b = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3], 1); dr = nrm(b[None, :, 0:1] * d0[:, None] + b[None, :, 1:2] * d1[:, None] + b[None, :, 2:3] * d2[:, None] + b[None, :, 3:4] * T[:, None]); dv = dr.reshape(-1, 3); R = radius(s.full, dv).reshape(n, K)
    # hair rooted higher lies on top of hair rooted lower
    top = ss(-10, 60, e0)[:, None]; layer = (.5 + rng.random(n) ** .7)[:, None]; vol = cfg.get('volume', 1.); lift = vol * (3.5 + 10.5 * top) * layer * np.sin(np.pi * np.clip(u, 0, 1) ** .62)[None] ** .9 * (1 - .35 * u[None]) + 1.0; lift *= ss(0, .09, u)[None]; P = C0 + dr * (R + lift)[..., None]; P[:, 0] = p - nn * .5
    P = clump(P, rng, ((130, .34, .7, 2.6), (800, .42, .9, 1.1), (5000, .45, 1.1, .5))); P[:, 0] = p - nn * .5; push_out(P, s.full, np.full(n, .8), C0); near = ss(7, 0, hl); out = [('scalp', P, rng.uniform(.038, .052, n) * (1 - .30 * near), .35)]
    fl = nrm(P[:, 5] - P[:, 0]); B, r = baby_hairs(s, rng, p, fl, int(1700 * D)); out.append(('baby', B, r, .85))
    # face-framing layers: rooted behind the front hairline, swept over the temple, falling beside the cheek
    for side in (1, -1):
        for a, e, dl, cnt, wide, fwd in ((cfg.get('part_az', 7), 11, 158, 760, 5., 9.), (22, 10, 186, 980, 6., 5.), (36, 9, 212, 900, 6., 1.), (47, 6, 176, 380, 4., 3.)):
            m = int(cnt * D); aa = a * side + (7 if side < 0 and a < 15 else 0) + rng.normal(0, 4.6, m); ee = s.line(np.abs(aa)) + np.abs(rng.normal(0, 1, m)) * e * .75 + .5; dd = sph(aa, ee); q = C0 + dd * radius(s.bare, dd)[:, None]; ng = max(m // 45, 6); gi = rng.integers(0, ng, m); jl = rng.uniform(.80, 1.08, ng)[gi] * rng.uniform(.86, 1.04, m); L = dl * jl * cfg.get('bang_len', 1.)
            lift = rng.uniform(.62, .95, ng)[gi][:, None]; sx = np.interp(a, [7, 22, 36, 47], [1.02, .82, .60, .45]) * rng.uniform(.8, 1.15, ng)[gi]; t0 = nrm(dd * lift + tangent(q, np.c_[side * (sx + .25), np.full(m, .10 - .5 * (a > 30)), np.full(m, .12)]) + rng.normal(0, .05, (m, 3))); fl = nrm(np.c_[side * sx, np.full(m, -.80), np.full(m, -.03 + .012 * fwd)] + rng.normal(0, .05, (ng, 3))[gi])[:, None]; crl = np.c_[np.full(m, -side * .42), np.zeros(m), np.full(m, .06)] * rng.uniform(.2, 1.5, ng)[gi][:, None]
            Q = comb(q, t0, L, 34, s.full, fl, np.full(m, 1.), np.full(m, 17.), 2.5 + wide * rng.random(m) + 3 * rng.random(ng)[gi], crl, C0, np.full(m, 400.), np.interp(a, [7, 22, 36, 47], [63, 67, 71, 73]) + rng.normal(0, 3.2, ng)[gi] + rng.normal(0, 1.2, m)); Q = clump(Q, rng, ((ng, .55, .8, 3.0), (ng * 5, .45, .8, 1.0)), key=np.c_[q, gi * 3.]); push_out(Q, s.full, np.full(m, 1.8), C0); Q[:, 0] = q - dd * .5; out.append((f'bang{side}_{a}', Q, rng.uniform(.034, .048, m), .7))
        m = int(60 * D); aa = side * rng.uniform(20, 58, m); dd = sph(aa, s.line(np.abs(aa)) + rng.uniform(.5, 5, m)); q = C0 + dd * radius(s.bare, dd)[:, None]; t0 = nrm(dd * .8 + tangent(q, np.array([[side * 1., .2, .35]])) + rng.normal(0, .2, (m, 3))); xn = rng.uniform(50, 74, m); fl = nrm(np.c_[np.full(m, side * .75), np.full(m, -.6), np.full(m, .15)] + rng.normal(0, .22, (m, 3)))[:, None]
        Q = comb(q, t0, rng.uniform(60, 190, m), 30, s.full, fl, np.full(m, 1.), rng.uniform(18, 40, m), rng.uniform(2, 13, m), rng.normal(0, .55, (m, 3)), C0, np.full(m, 400.), xn); out.append((f'wisp{side}', Q, rng.uniform(.026, .038, m), .75))
    i = rng.choice(np.nonzero(hl > 3)[0], int(520 * D)); m = len(i); Pf = P[i].copy(); amp = rng.gamma(1.6, 3.2, m).clip(1, 24); nd = nrm(rng.normal(0, 1, (m, 3)) + d0[i] * 1.8); wob = np.sin(np.outer(rng.uniform(1.5, 4.5, m), u) + rng.uniform(0, 6, (m, 1))); Pf += nd[:, None] * (amp[:, None] * np.sin(np.pi * u ** .8)[None] * (.75 + .35 * wob))[..., None]; Pf[:, 0] = P[i][:, 0]; out.append(('fly', Pf, rng.uniform(.022, .034, m), .7))
    # tail below the tie
    m = int(5200 * D); q = C0 + tie * (radius(s.full, tie[None])[0] + 9) + rng.normal(0, 1, (m, 3)) * np.array([7, 5, 4]); fl = nrm(np.array([[0, -1., -.12]]) + rng.normal(0, .05, (m, 3)))[:, None]; Q = comb(q, nrm(np.array([[0, -.5, -.9]]) + rng.normal(0, .10, (m, 3))), rng.uniform(150, 235, m), 30, s.full, fl, np.full(m, 1.), np.full(m, 30.), 3 + 12 * rng.random(m), rng.normal(0, .12, (m, 3)), C0, np.full(m, 30.), np.full(m, -1.)); Q = clump(Q, rng, ((40, .45, .8, 3.), (300, .4, .8, 1.2))); out.append(('tail', Q, rng.uniform(.036, .050, m), .6)); return out


def radius(T, d):
    d = np.asarray(d); return _rad(T, d.reshape(-1, 3)).reshape(d.shape[:-1])


@nb.njit(cache=True, parallel=True)
def _rad(T, d):
    o = np.zeros(d.shape[0])
    for i in nb.prange(d.shape[0]): o[i] = tab(T, d[i])
    return o


def cover(s, cfg, rng):
    """Him: soft two-block cut, textured fringe over the forehead, short sides."""
    D = cfg.get('density', 1.); w = np.where(s.ok, ss(-.6, 2.0, s.edge), 0.); p, nn, a0, e0, hl = s.roots(w, int(cfg.get('scalp', 60000) * D), rng); n = len(p); d0 = nrm(p - C0); K = 26; wh = sph(np.array(cfg.get('whorl', 168.)), np.array(60.)); aw = np.degrees(np.arccos(np.clip(d0 @ wh, -1, 1)))
    away = d0 - wh * (d0 @ wh)[:, None]; spin = np.cross(wh, away) * .35; fl0 = tangent(p, nrm(away + spin)); top = ss(20, 42, e0); front = ss(95, 40, np.abs(a0)); fwd = tangent(p, np.c_[-.16 * np.ones(n) + .22 * np.sign(p[:, 0] - 8) * ss(0, 55, np.abs(p[:, 0] - 8)), np.full(n, .02), np.ones(n)]); down = tangent(p, np.array([[0., -1., 0.]]) + np.c_[np.zeros((n, 2)), .25 * front]); k = np.clip(top * front * 1.2, 0, 1)[:, None]; g = ss(8, 40, e0)[:, None]; fl = nrm(fl0 * (1 - k) * g + fwd * k * g + down * (1 - g) * 1.1)
    L = cfg.get('top_len', 92.) * top + (1 - top) * np.interp(e0, [-40, -20, 0, 20, 42], [9, 13, 24, 44, 78]); L = L * (1 - .22 * ss(35, 0, aw)); lock = rng.integers(0, max(int(950 * D), 20), n); jl = rng.uniform(.86, 1.10, lock.max() + 1); up = np.interp(e0, [-40, -10, 15, 40, 90], [.24, .24, .26, .46, .85])[:, None]; t0 = nrm(d0 * up + fl * 1. + rng.normal(0, .07, (n, 3)))
    # layers: hair from the crown lies over hair from the front
    off = 1.0 + np.interp(e0, [-40, -10, 10, 35, 60, 90], [.5, 1.2, 3.2, 6.5, 9.5, 11.]) * (.25 + .95 * rng.random(n)) * cfg.get('volume', 1.); P = comb(p, t0, L * 1.35, K * 2, s.full, fl[:, None], np.full(n, 1.), np.interp(e0, [-40, 0, 40], [9, 11, 19]), off, np.zeros((n, 3)), C0, np.interp(e0, [-40, 0, 25, 60], [4, 9, 24, 70]) * rng.uniform(.9, 1.1, n), np.full(n, -1.))
    d = nrm(P - C0); a = az(d); ab = np.abs(a); jit = cfg.get('jag', 6.) * (np.abs(rng.normal(0, 1, lock.max() + 1))[lock] - .7) + rng.normal(0, 1.6, n); ycut = np.interp(ab, [0, 22, 45, 60, 74, 88, 105, 130, 180], np.array([320, 318, 312, 303, 291, 284, 272, 246, 236]) + cfg.get('fringe', 0.)); cut = (P[..., 1] < ycut + jit[:, None]); cut[:, :4] = False; first = np.where(cut.any(1), cut.argmax(1), 2 * K - 1); arc = first / (2 * K - 1); P = resample(P, np.minimum(arc, 1 / 1.35 * jl[lock] * rng.uniform(.9, 1.05, n)))[:, np.linspace(0, 2 * K - 1, K).round().astype(int)]
    P = clump(P, rng, ((170, .30, 1.0, 3.6), (900, .50, 1.1, 1.8), (5200, .42, 1.2, .6))); P[:, 0] = p - nn * .5; push_out(P, s.full, np.full(n, .7), C0); near = ss(6, 0, hl); out = [('scalp', P, rng.uniform(.040, .054, n) * (1 - .25 * near), .55)]; fl2 = nrm(P[:, 4] - P[:, 0]); B, r = baby_hairs(s, rng, p, fl2, int(900 * D), 3, 16); out.append(('baby', B, r, .85))
    u = np.linspace(0, 1, K); i = rng.choice(np.nonzero(e0 > 15)[0], int(620 * D)); m = len(i); Pf = P[i].copy(); nd = nrm(rng.normal(0, 1, (m, 3)) + d0[i] * 1.3); Pf += nd[:, None] * (rng.gamma(1.8, 3.0, m).clip(1, 20)[:, None] * u[None] ** 1.3)[..., None]; push_out(Pf, s.full, np.full(m, 1.5), C0); Pf[:, 0] = P[i][:, 0]; out.append(('fly', Pf, rng.uniform(.026, .038, m), .8)); return out


LINES = dict(lowtie=PchipInterpolator([0, 20, 35, 48, 60, 70, 78, 86, 100, 115, 135, 180], [27, 25, 21, 14, 3, -13, -15, -4, -4, -20, -33, -40]), cover=PchipInterpolator([0, 18, 32, 44, 55, 66, 76, 86, 100, 115, 135, 180], [29, 28, 27, 21, 9, -10, -14, -3, -4, -20, -32, -38]))
STYLES = dict(lowtie=lowtie, cover=cover)
