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
def comb(p0, t0, L, K, T, flow, grav, stiff, off, curl, C, g_on, xon, gv=np.array([0., -1., 0.])):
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
            for c in range(3): q[c] += grav[i] * on * gv[c]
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
        s.S0, s.N0, s.tri, s.canon = S0, N0, tri, canon; s.T3 = S0[tri]; ct = canon[tri].mean(1); d = nrm(ct - C0); s.az, s.el = az(d), el(d); wob = 1.7 * F.fbm(ct.astype(np.float32), 1 / 11., 2, 5) + 1.5 * F.fbm(ct.astype(np.float32), 1 / 3.2, 2, 6); s.edge = s.el - line(np.abs(s.az)) + wob; s.ok = (~ear) & (ct[:, 1] > 215) & ~sock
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


def flick(Q, side, amp, ph, a):
    """The S-curve of blow-dried side bangs: hugs the cheekbone, then turns outward at the ends."""
    u = np.linspace(0, 1, Q.shape[1])[None] + ph[:, None]; k = 15. if a < 30 else 19.; x = 5.5 * np.exp(-((u - .30) / .16) ** 2) - 5.0 * np.exp(-((u - .62) / .17) ** 2) + k * ss(.66, 1.05, u) ** 1.25; z = 3.0 * np.exp(-((u - .35) / .2) ** 2) - 3.5 * ss(.5, .8, u) + 6. * ss(.8, 1.05, u); y = 9. * ss(.80, 1.05, u); A = amp[:, None]; Q = Q.copy(); Q[..., 0] += side * x * A; Q[..., 1] += y * A; Q[..., 2] += z * A; return Q


def framing(s, cfg, gv=(0., -1., 0.)):
    """Strands around her face. Same random numbers every call, so it can be re-hung for each frame's gravity (head frame)."""
    rng = np.random.default_rng(cfg.get('seed', 3) + 77); D = cfg.get('density', 1.); gv = np.asarray(gv, np.float64); gx = np.cross(np.array([0., -1., 0.]), gv); out = []; lean = lambda f: f + (gv - np.array([0., -1., 0.])) * .8
    # face-framing layers: rooted behind the front hairline, swept over the temple, falling beside the cheek
    for side in (1, -1):
        for a, e, dl, cnt, wide, fwd in ((cfg.get('part_az', 7), 11, 132, 560, 5., 9.), (22, 10, 168, 760, 6., 5.), (36, 9, 208, 760, 6., 1.), (47, 6, 158, 320, 4., 3.)):
            m = int(cnt * D); aa = a * side + (7 if side < 0 and a < 15 else 0) + rng.normal(0, 4.6, m); ee = s.line(np.abs(aa)) + np.abs(rng.normal(0, 1, m)) * e * .75 + .5; dd = sph(aa, ee); q = C0 + dd * radius(s.bare, dd)[:, None]; ng = max(m // 45, 6); gi = rng.integers(0, ng, m); jl = rng.uniform(.80, 1.08, ng)[gi] * rng.uniform(.86, 1.04, m); L = dl * jl * cfg.get('bang_len', 1.)
            lift = rng.uniform(.62, .95, ng)[gi][:, None]; sx = np.interp(a, [7, 22, 36, 47], [1.02, .82, .60, .45]) * rng.uniform(.8, 1.15, ng)[gi]; t0 = nrm(dd * lift + tangent(q, np.c_[side * (sx + .25), np.full(m, .10 - .5 * (a > 30)), np.full(m, .12)]) + rng.normal(0, .05, (m, 3))); fl = nrm(lean(np.c_[side * sx, np.full(m, -.80), np.full(m, -.03 + .012 * fwd)] + rng.normal(0, .05, (ng, 3))[gi]))[:, None]; crl = np.c_[np.full(m, -side * .42), np.zeros(m), np.full(m, .06)] * rng.uniform(.2, 1.5, ng)[gi][:, None]
            Q = comb(q, t0, L, 34, s.full, fl, np.full(m, 1.), np.full(m, 17.), 2.5 + wide * rng.random(m) + 3 * rng.random(ng)[gi], crl, C0, np.full(m, 400.), np.interp(a, [7, 22, 36, 47], [63, 67, 71, 73]) + rng.normal(0, 3.2, ng)[gi] + rng.normal(0, 1.2, m), gv); Q = clump(Q, rng, ((ng, .55, .8, 3.0), (ng * 5, .45, .8, 1.0)), key=np.c_[q, gi * 3.]); Q = flick(Q, side, rng.uniform(.55, 1.35, ng)[gi] * rng.uniform(.85, 1.15, m), rng.uniform(-.07, .07, ng)[gi], a); push_out(Q, s.full, np.full(m, 1.8), C0); Q[:, 0] = q - dd * .5; out.append((f'bang{side}_{a}', Q, rng.uniform(.034, .048, m), .7))
        m = int(60 * D); aa = side * rng.uniform(20, 58, m); dd = sph(aa, s.line(np.abs(aa)) + rng.uniform(.5, 5, m)); q = C0 + dd * radius(s.bare, dd)[:, None]; t0 = nrm(dd * .8 + tangent(q, np.array([[side * 1., .2, .35]])) + rng.normal(0, .2, (m, 3))); xn = rng.uniform(50, 74, m); fl = nrm(lean(np.c_[np.full(m, side * .75), np.full(m, -.6), np.full(m, .15)] + rng.normal(0, .22, (m, 3))))[:, None]
        Q = comb(q, t0, rng.uniform(60, 190, m), 30, s.full, fl, np.full(m, 1.), rng.uniform(18, 40, m), rng.uniform(2, 13, m), rng.normal(0, .55, (m, 3)), C0, np.full(m, 400.), xn, gv); out.append((f'wisp{side}', Q, rng.uniform(.026, .038, m), .75))
    return out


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
    out += framing(s, cfg)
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


@nb.njit(cache=True, parallel=True)
def shape_to(P, T, C, S, layer, fill):
    """Soft limit on height above the skull: S is the silhouette (degrees table 360 x 181, mm), layer 0..1 orders strands inside it.
    fill 0..1: how firmly strands rise to their place under the silhouette (root volume)."""
    n, K = P.shape[:2]
    for i in nb.prange(n):
        s = 0.; q = P[i, 0].copy()
        for k in range(1, K):
            s += math.sqrt(((P[i, k] - q) ** 2).sum()); q = P[i, k].copy(); d = P[i, k] - C; r = math.sqrt((d ** 2).sum()); d = d / r; lo = tab(T, d); h = max(r - lo, .3); m = tab(S, d) * layer[i]; h = m * math.tanh(h / m); h += (m * (1. - math.exp(-s / 15.)) - h) * fill[i]; P[i, k] = C + d * (lo + h)


def silhouette(az_, el_, H):
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((np.asarray(az_, float), np.asarray(el_, float)), np.asarray(H, float), method='pchip'); a = np.abs((np.arange(360) - 180.)); A, E = np.meshgrid(a, np.arange(181) - 90., indexing='ij'); return gaussian_filter(f(np.stack([A, np.clip(E, el_[0], el_[-1])], -1)), 3, mode=('wrap', 'nearest'))


def dandy(s, cfg, rng):
    """Him: Korean two-block with a soft perm. Sides pressed flat, height at the crown, light fringe opening just off centre."""
    D = cfg.get('density', 1.); K = 28; w = np.where(s.ok, ss(-.6, 2.0, s.edge), 0.); p, nn, a0, e0, hl = s.roots(w, int(cfg.get('scalp', 66000) * D), rng); n = len(p); d0 = nrm(p - C0); ab = np.abs(a0); px = cfg.get('part', 7.) + 1.2 * np.sin(p[:, 2] / 6.) + rng.normal(0, 1.6, n); sd = np.where(p[:, 0] > px, 1., -1.); ds = np.abs(p[:, 0] - px)
    seam = np.interp(ab, [0, 42, 58, 75, 100, 130, 180], [-90, -40, 26, 31, 30, 22, 14]) + rng.normal(0, 1.5, n); lng = ss(-2.5, 3.5, e0 - seam); wh = sph(np.array(cfg.get('whorl', 166.)), np.array(62.)); aw = np.degrees(np.arccos(np.clip(d0 @ wh, -1, 1))); away = d0 - wh * (d0 @ wh)[:, None]; spin = np.cross(wh, away) * .35
    fr = ss(20, 78, p[:, 2]) * ss(88, 52, ab); near = np.exp(-ds / 10.); sweep = tangent(p, np.c_[sd * (.16 + .62 * near) + .10, .10 * np.ones(n), np.full(n, .85)]); side = tangent(p, np.c_[sd * .30, np.full(n, -1.), np.full(n, .30)]); crown = tangent(p, nrm(away + spin)); sidew = ss(38, 62, ab) * ss(66, 40, e0) * ss(150, 118, ab); fl = nrm(crown * (1 - fr)[:, None] * (1 - sidew)[:, None] + sweep * (fr * (1 - .75 * sidew))[:, None] + side * sidew[:, None]); shrt = tangent(p, np.c_[sd * .1, np.full(n, -1.), np.interp(ab, [60, 95, 180], [.10, -.45, 0.])]); fl = nrm(fl * lng[:, None] + shrt * (1 - lng)[:, None])
    ll = np.interp(aw, [0, 30, 60, 90, 120], [74, 84, 98, 112, 116]); ls = np.interp(e0, [-42, -28, -12, 5, 20, 34], [5, 8, 12, 15, 19, 24]); L = ll * lng + ls * (1 - lng); up = lng * np.interp(e0, [10, 30, 55, 90], [.42, .55, .85, 1.0]) * (1 + .35 * near * fr) + (1 - lng) * .16; t0 = nrm(d0 * up[:, None] + fl + rng.normal(0, .05, (n, 3)))
    nl = max(int(420 * D ** .5), 60); gi = rng.choice(n, nl, replace=False); key = np.c_[p, lng * 60, sd * near * 25]; lock = cKDTree(key[gi]).query(key)[1]; rl = lambda lo, hi: rng.uniform(lo, hi, nl)[lock]
    crl = np.c_[-sd * fr * rl(.25, .85), np.zeros(n), -fr * rl(.15, .75)] * lng[:, None]; gon = np.interp(e0, [-40, 20, 35, 60, 90], [3, 8, 20, 44, 66]) * (1 - .30 * fr) * rl(.85, 1.15) * lng + 4 * (1 - lng); P = comb(p, t0, L * 1.3, 2 * K, s.full, fl[:, None], np.ones(n) * 1.15, np.interp(L, [10, 40, 110], [7, 12, 17]), .6 + 3.5 * lng * rng.random(n), crl, C0, gon, np.full(n, -1.))
    tip = nrm(P - C0); ta, te = np.abs(az(tip)), el(tip); yc = np.interp(ta, [0, 9, 20, 34, 48, 62, 76, 92, 112, 140, 180], np.array([322, 318, 312, 309, 305, 300, 302, 303, 288, 258, 244]) + cfg.get('fringe', 0.)); jl = rng.normal(0, 1, nl)[lock]; thin = np.abs(rng.normal(0, 1, n)) * np.interp(ab, [30, 60], [6.5, 3.5]); cut = (P[..., 1] < (yc + (jl * 4.2 + thin)[:, None])) & (lng[:, None] > .5); cut[:, :5] = False; end = np.where(cut.any(1), cut.argmax(1), 2 * K - 1) / (2 * K - 1); P = resample(P, np.minimum(end, np.clip(1 / 1.3 * rl(.9, 1.06) * rng.uniform(.88, 1.04, n), 0, 1)))[:, np.linspace(0, 2 * K - 1, K).round().astype(int)]
    # perm: every lock carries its own soft S-wave, then hairs gather toward the tips
    u = np.linspace(0, 1, K); arc = np.linalg.norm(np.diff(P, axis=1), axis=2).cumsum(1); arc = np.c_[np.zeros(n), arc]; tg = nrm(np.gradient(P, axis=1)); out_ = nrm(P - C0); lat = nrm(np.cross(out_, tg)); wl, ph, am = rl(46, 70), rl(0, 6.28), rl(.5, 1.25) * cfg.get('wave', 3.4) * lng; env = np.clip(arc / 34., 0, 1) ** 1.3; P = P + lat * (np.sin(arc / wl[:, None] * 6.28 + ph[:, None]) * env * am[:, None])[..., None] + out_ * (np.sin(arc / wl[:, None] * 6.28 + ph[:, None] + 1.4) * env * am[:, None] * .55)[..., None]
    lm = lng > .5; f = (u ** 1.15)[None, :, None]; G = P[gi][lock]; pull = np.where(lm, rng.uniform(.52, .86, nl)[lock], .15)[:, None, None]; P = P + (G - P) * np.clip(pull * f, 0, .93); P = clump(P, rng, ((int(2600 * D), .42, 1.1, .7), (int(9000 * D), .35, 1.2, .3)), key=key)
    sil = silhouette([0, 25, 50, 75, 100, 130, 180], [-90, -40, -15, 0, 12, 25, 40, 60, 90], [[10, 10, 10, 10, 13, 18, 26, 33, 34], [10, 10, 10, 10, 13, 18, 26, 33, 34], [8, 8, 8, 8, 10, 15, 24, 32, 34], [4, 4, 4, 5, 8, 14, 23, 32, 34], [4, 4, 4, 5, 8, 14, 24, 32, 34], [4, 4, 5, 7, 11, 18, 27, 34, 34], [4, 4, 6, 9, 15, 23, 31, 35, 34]]) * cfg.get('volume', 1.)
    layer = np.clip(.26 + .56 * rng.random(n) + .22 * ss(35, 75, e0), .2, 1.) * (lng + (1 - lng) * .8); shape_to(P, s.full, C0, sil, layer, .72 * lng); P[:, 0] = p - nn * .5; push_out(P, s.full, np.full(n, .5), C0); nr = ss(6, 0, hl); out = [('scalp', P, rng.uniform(.038, .052, n) * (1 - .25 * nr), .6)]; B, r = baby_hairs(s, rng, p, nrm(P[:, 4] - P[:, 0]), int(900 * D), 3, 15); out.append(('baby', B, r, .85))
    i = rng.choice(np.nonzero((lng > .8) & (e0 > 25))[0], int(700 * D)); m = len(i); Pf = P[i].copy(); nd = nrm(rng.normal(0, 1, (m, 3)) + d0[i] * 1.1); Pf += nd[:, None] * (rng.gamma(1.7, 2.3, m).clip(.5, 15)[:, None] * u[None] ** 1.2)[..., None]; push_out(Pf, s.full, np.full(m, 1.2), C0); Pf[:, 0] = P[i][:, 0]; out.append(('fly', Pf, rng.uniform(.024, .036, m), .8)); return out


LINES['dandy'] = PchipInterpolator([0, 18, 32, 44, 55, 66, 76, 86, 100, 115, 135, 180], [30, 30, 28.5, 22, 10, -8, -13, -2, -3, -19, -32, -38]); STYLES['dandy'] = dandy


def kboy(s, cfg, rng):
    """Him: Korean teenager's two-block. Every long strand is drawn on the head sphere from root to a chosen tip,
    so the fringe opens softly off centre, the top stands up and the sides stay close to the head."""
    D = cfg.get('density', 1.); K = 30; u = np.linspace(0, 1, K); w = np.where(s.ok, ss(-.6, 2.0, s.edge), 0.); p, nn, a0, e0, hl = s.roots(w, int(cfg.get('scalp', 78000) * D), rng); n = len(p); ab = np.abs(a0); seam = np.interp(ab, [0, 42, 58, 75, 100, 130, 180], [-90, -40, 24, 29, 28, 20, 12]) + rng.normal(0, 1.6, n); long = e0 > seam; out = []
    # ---- short sides and nape, pressed flat
    q, qn, qa, qe = p[~long], nn[~long], a0[~long], e0[~long]; m = len(q); d = nrm(q - C0); sg = np.sign(q[:, 0]); L = np.interp(qe, [-42, -28, -12, 5, 20, 34], [5, 9, 14, 18, 23, 26]) * rng.uniform(.8, 1.12, m); fl = nrm(tangent(q, np.c_[sg * .05, np.full(m, -1.), np.interp(np.abs(qa), [60, 95, 180], [.16, -.42, 0.])]) + rng.normal(0, .06, (m, 3))); S_ = comb(q, nrm(d * .22 + fl), L, 12, s.full, fl[:, None], np.ones(m), np.full(m, 9.), .4 + 2.0 * rng.random(m), rng.normal(0, .08, (m, 3)), C0, np.full(m, 5.), np.full(m, -1.)); S_[:, 0] = q - qn * .5; S_ = clump(S_, rng, ((int(1500 * D) + 9, .30, 1., .25),)); S_[:, 0] = q - qn * .5; out.append(('side', S_, rng.uniform(.036, .050, m) * (1 - .3 * ss(6, 0, hl[~long])), .6))
    # ---- long top
    p, nn, a0, e0, hl = (x[long] for x in (p, nn, a0, e0, hl)); n = len(p); ab = np.abs(a0); d0 = nrm(p - C0); px = cfg.get('part', 8.) + 2.2 * np.sin(p[:, 2] / 13.) + rng.normal(0, 2.0, n); sd = np.where(p[:, 0] > px, 1., -1.); ds = np.abs(p[:, 0] - px); b = np.clip(97 - p[:, 2], 0, 120); wF = ((p[:, 2] - 15 + rng.normal(0, 4., n) > -36) & (ab + rng.normal(0, 3., n) < 104)).astype(float); a3 = 4. + sd * np.minimum(6. + 1.02 * ds + .27 * b, 100.); yt = np.interp(np.abs(a3), [0, 12, 25, 40, 55, 70, 85, 100], np.array([317, 314, 309, 305, 302, 300, 303, 301]) + cfg.get('fringe', 0.)) + .045 * b; e3 = np.degrees(np.arcsin(np.clip((yt - 310) / 103., -.9, .9)))
    ba, be = a0 + 9. * np.where(ab > 90, 1., 0.) * np.sign(a0) * 0, np.interp(ab, [60, 95, 120, 150, 180], [0, -1, -11, -19, -21]); tF, tB = sph(a3, e3), sph(ba, be); T = nrm(tF * wF[:, None] + tB * (1 - wF)[:, None]); cF, cB = sph(a3 + sd * 7., e3 + 25 + .12 * ds), sph(ba, be + 27); Q2 = nrm(cF * wF[:, None] + cB * (1 - wF)[:, None]); near = np.exp(-ds / 12.); lt = tangent(p, np.c_[sd * (.55 + .5 * near), np.full(n, .05), np.full(n, .70)]); bk = tangent(p, np.c_[np.sign(p[:, 0]) * .25, np.full(n, -.4), np.full(n, -.8)]); Q1 = nrm(d0 + (lt * wF[:, None] + bk * (1 - wF)[:, None]) * .34)
    nl = max(int(cfg.get('locks', 330) * D ** .4), 60); key = np.c_[p, sd * near * 30]; gi = rng.choice(n, 5000 if n > 5000 else n, replace=False); g = [gi[0]]; dm = np.full(len(gi), 1e9)          # evenly spread locks
    for _ in range(nl - 1): dm = np.minimum(dm, np.linalg.norm(key[gi] - key[g[-1]], axis=1)); g.append(gi[int(np.argmax(dm))])
    g = np.array(g); lock = cKDTree(key[g]).query(key + rng.normal(0, 1.1, key.shape))[1]; r = lambda lo, hi: rng.uniform(lo, hi, nl)[lock]; N_ = lambda sc: rng.normal(0, sc, nl)[lock]
    ja, je = N_(4.2) * 1.0, N_(3.0); spin = lambda V, da, de: sph(az(V) + da, np.clip(el(V) + de, -80, 89)); tight = r(.16, .42)[:, None]; T = nrm(spin(T[g][lock], ja, je) + (T - T[g][lock]) * tight); Q2 = nrm(spin(Q2[g][lock], ja * .8 + N_(3.), je * .5) + (Q2 - Q2[g][lock]) * (.35 + tight)); Bz = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3], 1); dr = nrm(np.einsum('kj,njc->nkc', Bz, np.stack([d0, Q1, Q2, T], 1)))
    sil = silhouette([0, 25, 50, 75, 100, 130, 180], [-90, -40, -10, 5, 18, 32, 48, 66, 90], np.array([[7, 7, 8, 10, 15, 22, 28, 35, 38], [7, 7, 8, 10, 15, 22, 28, 35, 38], [6, 6, 7, 9, 13, 19, 27, 34, 38], [4, 4, 5, 8, 12, 18, 26, 34, 38], [4, 4, 5, 8, 13, 19, 27, 35, 38], [4, 5, 7, 11, 17, 24, 31, 37, 38], [4, 5, 9, 14, 20, 27, 34, 38, 38]])) * cfg.get('volume', 1.)
    dv = dr.reshape(-1, 3); R0, H0 = radius(s.full, dv).reshape(n, K), radius(sil, dv).reshape(n, K); arc = np.linalg.norm(np.diff(dr, axis=1), axis=2).sum(1) * 100; layer = np.clip(.16 + .0072 * arc + .42 * rng.random(n) ** .8, .12, 1.) * r(.84, 1.14); rise = 1 - np.exp(-u[None] / (.17 + .0 * layer[:, None])); h = H0 * layer[:, None] * rise * (1 - .42 * ss(.70, 1., u))[None] + .6; P = C0 + dr * (R0 + h)[..., None]
    tg = nrm(np.gradient(P, axis=1)); o_ = nrm(P - C0); lat = nrm(np.cross(o_, tg)); al = np.linalg.norm(np.diff(P, axis=1), axis=2).cumsum(1); al = np.c_[np.zeros(n), al]; wl, ph, am = r(52, 84), r(0, 6.28), r(.45, 1.25) * cfg.get('wave', 4.2); en = np.clip(al / 40., 0, 1) ** 1.4; P = P + lat * (np.sin(al / wl[:, None] * 6.28 + ph[:, None]) * en * am[:, None])[..., None] + o_ * (np.sin(al / wl[:, None] * 6.28 + ph[:, None] + 1.3) * en * am[:, None] * .5)[..., None]
    P = clump(P, rng, ((int(2400 * D) + 9, .50, .9, 1.0), (int(9000 * D) + 9, .40, 1.1, .35)), key=np.c_[p, lock * 7.]); end = np.where(rng.random(n) < .16, rng.uniform(.62, .88, n), rng.uniform(.90, 1., n)); P = resample(P, end); push_out(P, s.full, np.full(n, .8), C0); P[:, 0] = p - nn * .5; nr = ss(6, 0, hl); out.insert(0, ('scalp', P, rng.uniform(.040, .054, n) * (1 - .25 * nr), .62))
    B, rb = baby_hairs(s, rng, p, nrm(P[:, 4] - P[:, 0]), int(1000 * D), 3, 16); out.append(('baby', B, rb, .85)); i = rng.choice(n, int(900 * D)); m = len(i); Pf = P[i].copy(); nd = nrm(rng.normal(0, 1, (m, 3)) + d0[i] * 1.0); Pf += nd[:, None] * (rng.gamma(1.6, 2.6, m).clip(.5, 16)[:, None] * u[None] ** 1.1)[..., None]; push_out(Pf, s.full, np.full(m, 1.2), C0); Pf[:, 0] = P[i][:, 0]; out.append(('fly', Pf, rng.uniform(.024, .036, m), .8)); return out


LINES['kboy'] = LINES['dandy']; STYLES['kboy'] = kboy
