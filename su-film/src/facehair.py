"""Eyebrows and eyelashes for a soldier's face: single hairs set on the skin of the finished expression, then carried with the head."""
import os, sys, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headmesh as hm
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def brows(F, base, canon, rng, density=1.75, thick=1.22, long=1.0, up=0., reach=1.):
    """F: finished face, head-model frame, metres. Returns strands (n, 8, 3) in millimetres and their radii."""
    t = base['tile'] == 1001; q = base['quads'][t]; A, q, u, _ = hm.subdivide(q, len(F), base['uv'][t]); S0 = A @ F * 1000; C = A @ canon * 1000; N0 = hm.normals(S0, q); fk = np.nonzero((N0[:, 2] > .12) & (S0[:, 2] > 55))[0]; ft = cKDTree(S0[fk][:, :2])
    def surf(xy): d, i = ft.query(xy, k=4); w = 1 / (d + .05); w /= w.sum(1, keepdims=True); return np.c_[xy, (S0[fk[i]][:, :, 2] * w).sum(1)], nrm((N0[fk[i]] * w[..., None]).sum(1))
    bx = np.array([[8.5, 311.6], [17, 315.8], [29.5, 318.6], [42.5, 316.6], [54.5, 309.6]]) + [0, up]; bi = cKDTree(C[fk][:, :2]).query(bx, k=6)[1]; P = []
    for sg in (1, -1):
        at = bx.copy(); D = (S0[fk][bi] - C[fk][bi]).mean(1)[:, :2]; 
        if sg < 0: bj = cKDTree(C[fk][:, :2]).query(bx * [-1, 1], k=6)[1]; D = (S0[fk][bj] - C[fk][bj]).mean(1)[:, :2] * [-1, 1]
        at = at + D; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(at, axis=0), axis=1))]; L /= L[-1]; cx, cy = CubicSpline(L, at[:, 0]), CubicSpline(L, at[:, 1]); half = PchipInterpolator([0, .12, .45, .72, 1], np.array([2.6, 3.9, 3.7, 2.4, .7]) * thick)
        n = int(430 * density); u = np.clip(rng.beta(1.12, 1.18, n), .003, .997) * reach; v = np.clip(rng.normal(0, .47, n), -1.15, 1.15); tx, ty = cx(u, 1), cy(u, 1); tl = np.hypot(tx, ty); tx, ty = tx / tl, ty / tl; x, y = cx(u) - ty * v * half(u), cy(u) + tx * v * half(u)
        ang = np.interp(u, [0, .1, .25, .5, .8, 1], [78, 58, 34, 20, 6, -4]) - v * np.interp(u, [0, .2, .5, 1], [4, 16, 24, 10]) + rng.normal(0, 11, n) + rng.choice([0., 1.], n, p=[.93, .07]) * rng.normal(0, 26, n); ln = np.interp(u, [0, .1, .4, .75, 1], [5.2, 7.2, 8.6, 6.8, 4.2]) * rng.uniform(.46, 1.16, n) * long; a = np.radians(ang) + np.arctan2(ty, tx); bend = rng.normal(-.30, .22, n)
        K = 8; pts = [np.c_[x, y]]
        for k in range(1, K): aa = a + bend * (k / K) * 1.6; pts.append(pts[-1] + np.c_[np.cos(aa), np.sin(aa)] * (ln / (K - 1))[:, None])
        f = np.stack(pts, 1).reshape(-1, 2) * [sg, 1]; sp, nn = surf(f); lift = (np.linspace(0, 1, K) ** .8)[None] * rng.uniform(.35, 1.35, n)[:, None]; sp = (sp + nn * lift.reshape(-1, 1)).reshape(n, K, 3); sp[:, 0] -= nn.reshape(n, K, 3)[:, 0] * .3; P.append(sp)
    P = np.concatenate(P); return P, rng.uniform(.030, .050, len(P))


def lid_chains(base):
    """Vertices along the margins of the lids, from the inner to the outer corner: {side: (upper, lower)}."""
    g = dict(zip(base['names'], base['groups'])); t = base['tile'] == 1001; Q = base['quads'][t]; e = set(); R0 = base['V'].astype(float); out = {}
    for i in range(4): a, b = Q[:, i], Q[:, (i + 1) % 4]; e |= set(map(tuple, np.sort(np.c_[a, b], 1).tolist()))
    for sd, sg in (('left', 1), ('right', -1)): k = (g['eyelid_shrinkwrap'] > .5) & (R0[:, 0] * sg > 0); lp = max(hm.loops([x for x in e if k[x[0]] and k[x[1]]]), key=lambda q: len(q[0]))[0]; i0 = int(np.argmin(R0[lp][:, 0] * sg)); lp = lp[i0:] + lp[:i0]; i1 = int(np.argmax(R0[lp][:, 0] * sg)); A, B = lp[:i1 + 1], [lp[0]] + lp[i1:][::-1]; out[sd] = (A, B) if R0[A][:, 1].mean() > R0[B][:, 1].mean() else (B, A)
    return out


def stubble(F, base, rng, n=5200, length=(.35, .9)):
    """Three days without a razor on a young man's face: thin above the lip and on the chin, almost nothing on the cheeks. Strands in mm."""
    t = base['tile'] == 1001; q = base['quads'][t]; g = dict(zip(base['names'], base['groups'])); S = F * 1000; N = hm.normals(S, q); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; R0 = base['V'] * 1000; c = R0[T].mean(1); lip = np.r_[np.nonzero(g['upper_lip'] > .5)[0], np.nonzero(g['lower_lip'] > .5)[0]]; lip = lip[np.isin(lip, np.unique(q))]; m = R0[lip]; top, bot, hw = m[:, 1].max(), m[:, 1].min(), np.abs(m[:, 0]).max(); bad = (g['mouth_sock'] + g['upper_lip'] + g['lower_lip'] + g['ears']) > .2; x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; ss_ = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    up = ss_(0, 2.5, y - top) * (1 - ss_(9, 13, y - top)) * (1 - ss_(hw * .95, hw * 1.25, x)) * (.45 + .55 * ss_(2, 9, x)); ch = (1 - ss_(-13, -7, y - bot)) * (1 - ss_(16, 30, x)) + .55 * (1 - ss_(3, 7, x)) * ss_(-10, -7, y - bot) * (1 - ss_(-6, -2, y - bot)); jaw = .26 * (1 - ss_(-30, -10, y - bot)) * ss_(20, 34, x) * (1 - ss_(60, 74, x)); d = np.clip(up + ch + jaw, 0, 1) * (z > 5) * ~bad[T].any(1); ar = np.linalg.norm(np.cross(S[T[:, 1]] - S[T[:, 0]], S[T[:, 2]] - S[T[:, 0]]), axis=1) * d; i = rng.choice(len(T), n, p=ar / ar.sum()); w = rng.dirichlet([1, 1, 1], n); P = (S[T[i]] * w[..., None]).sum(1); nn = nrm((N[T[i]] * w[..., None]).sum(1)); dn = np.tile([0., -1., 0.], (n, 1)); tg = nrm(dn - nn * (dn * nn).sum(1)[:, None] + rng.normal(0, .35, P.shape)); ln = rng.uniform(*length, n); u = np.linspace(0, 1, 3); return P[:, None] + (tg[:, None] * u[None, :, None] * .55 + nn[:, None] * (.80 * u)[None, :, None]) * ln[:, None, None], rng.uniform(.028, .042, n)


def lashes(F, base, rng, n_up=118, n_lo=62, wet=.55, scale=1.0, shut=True):
    """Upper and lower lashes from the rims of the lids as they are now; wet ones stick together in points."""
    g = dict(zip(base['names'], base['groups'])); t = base['tile'] == 1001; Q = base['quads'][t]; e = set()
    for i in range(4): a, b = Q[:, i], Q[:, (i + 1) % 4]; e |= set(map(tuple, np.sort(np.c_[a, b], 1).tolist()))
    nb = {}
    for a, b in e: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    V, R0 = F, base['V'].astype(float); out = []; rad = []
    for sd, sg in (('left', 1), ('right', -1)):
        ex = (g[sd + '_eye'] > .5) & (g['eye_exteriors'] > .5) & (g['corneas'] < .5); p = V[ex]; c = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0][:3]
        k = (g['eyelid_shrinkwrap'] > .5) & (R0[:, 0] * sg > 0); lp = max(hm.loops([x for x in e if k[x[0]] and k[x[1]]]), key=lambda q: len(q[0]))[0]; X = R0[lp]; i0 = int(np.argmin(X[:, 0] * sg)); lp = lp[i0:] + lp[:i0]; X = R0[lp]; i1 = int(np.argmax(X[:, 0] * sg)); A, B = lp[:i1 + 1], [lp[0]] + lp[i1:][::-1]; up, lo = (A, B) if R0[A][:, 1].mean() > R0[B][:, 1].mean() else (B, A); ot = {}
        for v in lp: w = [x for x in nb[v] if x not in lp]; ot[v] = max(w, key=lambda x: np.linalg.norm(R0[x] - c)) if w else v
        for nm, ch, n, l0 in (('up', up, n_up, (4.6, 7.6, 8.2, 6.6)), ('lo', lo, n_lo, (2.2, 3.2, 4.2, 3.6))):
            u = np.sort(np.clip((np.arange(n) + rng.uniform(-.5, .5, n)) / n, 0, 1)) * (.93 if nm == 'up' else .84) + (.05 if nm == 'up' else .12); ln = np.interp(u, [0, .35, .72, 1], l0) * rng.uniform(.52, 1.14, n) * scale; cl = np.round(u * (n / 3.1) + rng.uniform(-.45, .45, n)); j = rng.normal(0, 1, (n, 4)); tt = np.linspace(0, 1, len(ch)); f = lambda P_: CubicSpline(tt, P_)(u); I, O = V[np.array(ch)], V[np.array([ot[v] for v in ch])]; inn, ou = f(I), f(O); root = inn + (ou - inn) * (.45 + .45 * rng.uniform(0, 1, n))[:, None]; tang = nrm(CubicSpline(tt, I)(u, 1)); r = nrm(root - c); top = nrm(np.cross(r, tang)); top *= np.sign(top[:, 1:2] + 1e-9); lat = tang * np.sign((tang[:, 0] * sg)[:, None] + 1e-9); spl = (u - .38)[:, None] + .055 * j[:, 2:3]; K = 9; P = [root * 1000]
            for i in range(1, K): w = i / (K - 1); d = r * (.80 - .25 * w) + top * (-.62 + .28 * w) + lat * (spl + .10 * j[:, :1]) if nm == 'lo' else r * (.80 - .10 * w if shut else .96 - .22 * w) + top * ((-1.05 + .80 * w if shut else -.42 + 1.02 * w) + .07 * j[:, 1:2]) + lat * (spl * (1.05 + .35 * w) + .10 * j[:, :1]); P.append(P[-1] + nrm(d) * ln[:, None] / (K - 1))
            P = np.stack(P, 1)
            for q in np.unique(cl):
                m = cl == q
                if m.sum() > 1: P[m] += (P[m].mean(0, keepdims=True) - P[m]) * (wet * np.linspace(0, 1, K) ** 1.3)[None, :, None]
            out.append(P); rad.append(rng.uniform(.046, .064, n) * (1. if nm == 'up' else .7))
    return np.concatenate(out), np.concatenate(rad)


def carry(P, F, Vh, base):
    """The head moves as one piece: fit it on the face and take the hairs (mm) along. Returns metres in the wearer's frame."""
    g = dict(zip(base['names'], base['groups'])); k = np.nonzero((g['forehead_region'] > .5) | (g['nose_region'] > .5))[0]; A, B = F[k], Vh[k]; a, b = A.mean(0), B.mean(0); U, _, Vt = np.linalg.svd((A - a).T @ (B - b)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; return (P * .001 - a) @ R.T + b


def fuzz(F, base, rng, n=9000):
    """Peach fuzz: it is invisible face on and lights up along the edge of a cheek. Strands in mm."""
    t = base['tile'] == 1001; q = base['quads'][t]; g = dict(zip(base['names'], base['groups'])); S = F * 1000; N = hm.normals(S, q); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; R0 = base['V'] * 1000; bad = (g['mouth_sock'] + g['eye_sockets'] + g['ears'] + g['upper_lip'] + g['lower_lip']) > .2; ok = (R0[T].mean(1)[:, 2] > 25) & (R0[T].mean(1)[:, 1] > 185) & ~bad[T].any(1) & (N[T].mean(1)[:, 2] > -.3); T = T[ok]; ar = np.linalg.norm(np.cross(S[T[:, 1]] - S[T[:, 0]], S[T[:, 2]] - S[T[:, 0]]), axis=1); i = rng.choice(len(T), n, p=ar / ar.sum()); w = rng.dirichlet([1, 1, 1], n); P = (S[T[i]] * w[..., None]).sum(1); nn = nrm((N[T[i]] * w[..., None]).sum(1)); d = np.c_[np.sign(P[:, 0]) * .75, -np.ones(n), 0 * P[:, 0]]; hi = P[:, 1] > 318; d[hi] = np.c_[np.sign(P[hi, 0]) * .7, np.full(hi.sum(), .55), 0 * P[hi, 0]]; tg = nrm(d - nn * (d * nn).sum(1)[:, None] + rng.normal(0, .28, P.shape)); ln = rng.uniform(.7, 1.9, n) * (1 + 1.1 * np.clip((np.abs(P[:, 0]) - 40) / 18, 0, 1)); u = np.linspace(0, 1, 4); return P[:, None] + (tg[:, None] * u[None, :, None] * .93 + nn[:, None] * (.42 * u - .16 * u ** 2)[None, :, None]) * ln[:, None, None], rng.uniform(.0045, .0078, n)


class Marks:
    """What a day in a trench leaves on a face. S: fine skin points in the wearer's frame (metres, y up), N normals."""
    def __init__(s, S, N, base_pts, seed=5):
        s.S, s.N, s.B = S, N, base_pts; s.t = cKDTree(S); s.r = np.random.default_rng(seed)

    def run(s, p, length, step=.0010, g=(0, -1., 0)):
        """A drop finds its way downhill over the skin."""
        g = np.array(g, float); P = [p]; v = np.zeros(3)
        for _ in range(int(length / step)):
            d, i = s.t.query(P[-1], k=6); w = 1 / (d + 1e-4); w /= w.sum(); n = nrm((s.N[i] * w[:, None]).sum(0)); h = g - n * (g @ n)
            if np.linalg.norm(h) < .10: break
            v = nrm(.55 * v + .45 * nrm(h) + s.r.normal(0, .07, 3)); q = P[-1] + v * step; d, i = s.t.query(q, k=6); w = 1 / (d + 1e-4); w /= w.sum(); q = q + 0 * q; c = (s.S[i] * w[:, None]).sum(0); n = nrm((s.N[i] * w[:, None]).sum(0)); P.append(q - n * ((q - c) @ n))
        return np.array(P)

    def tear(s, starts, lengths, width=.0013):
        """-> wet film 0..1, height of the film (m), washed skin 0..1"""
        wet = np.zeros(len(s.S)); h = np.zeros(len(s.S)); cl = np.zeros(len(s.S)); s.paths = []
        for p, L in zip(starts, lengths):
            P = s.run(np.asarray(p, float), L); u = np.linspace(0, 1, len(P)); s.paths.append(P); k = s.t.query_ball_point(P.mean(0), np.linalg.norm(P - P.mean(0), axis=1).max() + .012); k = np.array(k, int); d, i = cKDTree(P).query(s.S[k]); wv = width * (1 + .28 * np.sin(u * 23 + s.r.uniform(0, 6)) + .22 * np.sin(u * 61 + s.r.uniform(0, 6))) * np.interp(u, [0, .06, .8, .97, 1], [.7, 1., .85, 1.5, 1.2]); m = np.clip(1 - (d / wv[i]) ** 2, 0, 1); bead = np.interp(u, [0, .90, .975, 1], [.25, .32, 1., .5]); wet[k] = np.maximum(wet[k], np.clip(m * 2.2, 0, 1)); h[k] = np.maximum(h[k], np.sqrt(m) * bead[i] * .00085); c = np.exp(-(d / (width * 2.1)) ** 2); cl[k] = np.maximum(cl[k], c)
        return wet, h, cl

    def smear(s, at, along, size=(.030, .011), k=1., seed=0):
        """Mud wiped across the skin by the back of a hand: broken streaks along one direction."""
        import fields as Fd; o = s.S[s.t.query(at)[1]]; n = s.N[s.t.query(at)[1]]; a = nrm(np.asarray(along, float) - n * (np.asarray(along, float) @ n)); b = np.cross(n, a); q = s.S - o; x, y, z = q @ a, q @ b, q @ n; e = np.exp(-(np.abs(x) / size[0]) ** 3 - (np.abs(y + .16 * x) / size[1]) ** 3) * (np.abs(z) < .03) * (s.N @ n > .1); f = lambda sx, sy, o_, sd: Fd.fbm(np.c_[x / sx, y / sy, 0 * x].astype(np.float32), 1., o_, sd); return k * e * np.clip(.80 + .75 * f(.036, .0042, 3, seed) + .95 * f(.012, .007, 4, seed + 1) + .38 * f(.007, .0010, 2, seed + 2), 0, 1.5)
