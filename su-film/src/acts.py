"""What the man does: recorded steps underneath, with his arms placed for the lantern and the salute."""
import os, sys, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body import rot, ex, ey, ez, between
from poses import curl
import mocap

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def chest(p, R, root): G, o = p.fk(R, root); k = p.j('spine_3'); return G[k], o[k] - G[k] @ p.J[k]


def basis(f, u):
    """Hand frame: fingers along f, back of the hand toward u."""
    f = f / np.linalg.norm(f); u = u - f * (u @ f); u /= np.linalg.norm(u); return np.stack([np.cross(u, f), u, f], 1)


def hand_rest(p, side):
    J = p.J; f = J[p.j(side + '_hand_middle_1')] - J[p.j(side + '_hand')]; a = J[p.j(side + '_hand_index_1')] - J[p.j(side + '_hand_pinky_1')]; f /= np.linalg.norm(f); n = np.cross(a, f) * (1 if side == 'left' else -1); return basis(f, n if (n @ np.array([1. if side == 'left' else -1., .6, 0])) > 0 else -n)


def place(p, R, root, side, wrist, pole, fingers, back, local=True):
    """wrist, pole: chest-space positions (standing coordinates). fingers/back: directions in the chest frame."""
    A, a = chest(p, R, root) if local else (np.eye(3), np.zeros(3)); B = basis(A @ np.asarray(fingers, float), A @ np.asarray(back, float)) @ hand_rest(p, side).T; return p.reach(R, side, A @ np.asarray(wrist, float) + a, A @ np.asarray(pole, float) + a, root, B)


def lantern_arm(p, R, root, side='left', out=.445, h=1.20, x=.17, amt=70):
    s = 1 if side == 'left' else -1; R = place(p, R, root, side, [x * s, h, out], [.62 * s, h - .30, -.20], [-.18 * s, -.12, 1.], [.25 * s, 1., .1]); return curl(R, side, (amt, amt + 4, amt + 6, amt + 8))


def hang(p, R, root, side='right', fw=.10, out=.085, amt=28):
    s = 1 if side == 'left' else -1; J = p.J[p.j(side + '_arm')]; R = place(p, R, root, side, [J[0] + s * out, J[1] - .50, J[2] + fw], [J[0] + s * .25, J[1] - .3, -.6], [.05 * s, -1., .22], [1. * s, .05, .2]); return curl(R, side, (amt, amt + 6, amt + 10, amt + 12))


def salute(p, R, root, k, side='right'):
    """k = 0 arm down, 1 fingertips at the hood's brow."""
    s = 1 if side == 'left' else -1; J = p.J[p.j(side + '_arm')]; k = float(k); lo, hi = np.array([J[0] + s * .10, J[1] - .46, J[2] + .20]), np.array([s * .205, 1.600, .175]); mid = np.array([s * .22, 1.25, .34]); w = (1 - k) ** 2 * lo + 2 * k * (1 - k) * mid + k * k * hi; pole = np.array([J[0] + s * .25, J[1] - .3, -.6]) * (1 - k) + np.array([s * .75, 1.30, .10]) * k; f = np.array([.05 * s, -1., .22]) * (1 - k) + np.array([-.62 * s, .80, .02]) * k; b = np.array([1. * s, .05, .2]) * (1 - k) + np.array([.45 * s, .42, .72]) * k; R = place(p, R, root, side, w, pole, f, b); return curl(R, side, tuple(np.array((28, 34, 38, 40)) * (1 - k) + 2))


def walk(p, clip, t0, n, speed=1., lantern='left', other=True, lift=0.):
    """n film frames of a recorded walk turned to face +z on average and centred at the start. Returns poses and the ground path."""
    ts = t0 + np.arange(n) / 24 * speed; q = [clip.at(t) for t in ts]; H = np.array([r for _, r in q]); d = H[-1] - H[0]; yaw = np.degrees(np.arctan2(d[0], d[2])) if np.hypot(d[0], d[2]) > .3 else np.degrees(np.arctan2(*(q[0][0]['hips'] @ np.array([0, 0, 1.]))[[0, 2]])); Y = rot(ey, -yaw); out = []
    for R, r in q:
        R = dict(R); R['hips'] = Y @ R['hips']; h = Y @ (r - [H[0][0], 0, H[0][2]] + p.J[0]) - p.J[0]; h[1] = r[1] + lift
        if lantern: R = lantern_arm(p, R, h, lantern)
        if other: sd = 'right' if lantern == 'left' else 'left'; R = curl(R, sd, (30, 36, 40, 42))
        out.append((R, h))
    return out


def ease_hold(P, hold): return [P[0]] * hold + P


def leg(p, R, root, side, ankle, pole, foot=None):
    """Two-bone reach for a leg. foot: direction of the toes (world), None keeps the foot in line with the shin."""
    a, b, c, t = (p.j(side + k) for k in ('_leg', '_knee', '_foot', '_toe_base')); G, o = p.fk(R, root); J = p.J; P, u0, f0 = o[a], J[b] - J[a], J[c] - J[b]; Lu, Lf = np.linalg.norm(u0), np.linalg.norm(f0); v = np.asarray(ankle, float) - P; D = min(np.linalg.norm(v), (Lu + Lf) * .998); d = v / np.linalg.norm(v); ca = (Lu ** 2 + D ** 2 - Lf ** 2) / (2 * Lu * D); q = np.asarray(pole, float) - P; q = q - d * (q @ d); q /= np.linalg.norm(q); E = P + Lu * (d * ca + q * np.sqrt(max(0, 1 - ca * ca))); W = P + d * D; gu = between(u0, E - P); gf = between(gu @ f0, W - E) @ gu; Gp = G[p.par[a]]; R = dict(R); R[side + '_leg'] = Gp.T @ gu; R[side + '_knee'] = gu.T @ gf
    if foot is not None: k = J[t] - J[c]; R[side + '_foot'] = gf.T @ between(k, np.asarray(foot, float))
    return R


def kneel(p, up=0., bow=1., look=0., lantern=(.10, .325, .66), breathe=0.):
    """On one knee before a lantern that stands on the ground. up: 0 kneeling .. 1 standing; bow: how far the head hangs."""
    u = float(ss(0, 1, up)); J = p.J; H = J[0]; r0, r1 = np.array([.015, -.405, -.02]), np.array([0., -.012, .03]); arc = np.sin(np.pi * u); root = r0 * (1 - u) + r1 * u + np.array([0, .0, .07 * arc]); lean_ = 17 * (1 - u) + 24 * arc + 3 + 1.2 * breathe; R = {}
    for k, f in (('spine_1', .3), ('spine_2', .35), ('spine_3', .35)): R[k] = rot(ex, lean_ * f)
    h = (34 * bow) * (1 - .35 * u) - 6 * look; R['neck'] = rot(ex, h * .45) @ rot(ey, 14 * look + 1e-9); R['head'] = rot(ex, h * .55) @ rot(ey, 10 * look + 1e-9); fl = np.array([.150, .080, .330]) * (1 - u) + np.array([.120, .080, .115]) * u; R = leg(p, R, root, 'left', fl, [.30, .7, 1.6], [.10, -.42, 1.]); ar = np.array([-.125, .115, -.375]) * (1 - u) + np.array([-.115, .080, .035]) * u + np.array([0, .10, 0]) * np.sin(np.pi * np.clip((u - .35) / .65, 0, 1)); R = leg(p, R, root, 'right', ar, [-.16, -.25 + .6 * u, 1.2], np.array([-.04, -1.0, .35]) * (1 - u) + np.array([-.10, -.42, 1.]) * u)
    w0 = np.array(lantern, float); G_, o_ = p.fk(R, root); k = p.j('spine_3'); A, a = G_[k], o_[k] - G_[k] @ J[k]; w1 = A @ np.array([.17, 1.16, .43]) + a; w = w0 * (1 - u) + w1 * u; f = np.array([-.12, -.62, .78]) * (1 - u) + (A @ np.array([-.18, -.12, 1.])) * u; b = np.array([.35, .62, .70]) * (1 - u) + (A @ np.array([.25, 1., .1])) * u; R = place(p, R, root, 'left', w, [.75, .45 + .5 * u, -.1], f, b, local=False); R = curl(R, 'left', (70, 74, 76, 78)); kn = p.fk(R, root)[1][p.j('left_knee')]; rh = (kn + [-.05, .085, .03]) * (1 - u) + (A @ np.array([-.27, .93, .10]) + a) * u; R = place(p, R, root, 'right', rh, [-.62, .55 + .3 * u, -.35], np.array([.85, -.25, .45]) * (1 - u) + np.array([-.05, -1, .2]) * u, np.array([.1, 1., .3]) * (1 - u) + np.array([-1., .05, .2]) * u, local=False); return curl(R, 'right', (28, 34, 38, 42)), root


def cover(p, k, up=0., breathe=0.):
    """From one knee down onto both, folding his whole body over the lantern. k: 0 upright on the knee .. 1 closed over the light; up: looks up first."""
    u = float(ss(0, 1, k)); J = p.J; v = float(ss(.10, .85, k)); root = np.array([.015, -.405, -.02]) * (1 - u) + np.array([.0, -.545, -.13]) * u; R = {'hips': rot(ex, 16 * u)}; ln = (20 + 1.2 * breathe - 8 * up) * (1 - u) + 74 * u
    for q, f in (('spine_1', .34), ('spine_2', .34), ('spine_3', .32)): R[q] = rot(ex, ln * f)
    h = (24 - 62 * up) * (1 - u) + 30 * u; R['neck'] = rot(ex, h * .45); R['head'] = rot(ex, h * .55); fl = np.array([.150, .080, .330]) * (1 - v) + np.array([.135, .110, -.420]) * v + np.array([0, .05 * math.sin(math.pi * v), 0]); R = leg(p, R, root, 'left', fl, np.array([.30, .7, 1.6]) * (1 - v) + np.array([.19, -.25, 1.2]) * v, np.array([.10, -.42, 1.]) * (1 - v) + np.array([.04, -1., .1]) * v); R = leg(p, R, root, 'right', np.array([-.125, .115, -.375]) * (1 - u) + np.array([-.135, .110, -.420]) * u, [-.16, -.25, 1.2], [-.04, -1., .35])
    w = np.array([.10, .325, .66]) * (1 - u) + np.array([.055, .315, .43]) * u; R = place(p, R, root, 'left', w, np.array([.75, .45, -.1]) * (1 - u) + np.array([.85, .25, .15]) * u, np.array([-.12, -.62, .78]) * (1 - u) + np.array([-.45, -.62, .55]) * u, [.35, .62, .70], local=False); R = curl(R, 'left', (70, 74, 76, 78)); kn = p.fk(R, root)[1][p.j('left_knee')]; r = (kn + [-.05, .085, .03]) * (1 - u) + np.array([-.10, .185, .62]) * u; R = place(p, R, root, 'right', r, np.array([-.62, .55, -.35]) * (1 - u) + np.array([-.85, .25, .2]) * u, np.array([.85, -.25, .45]) * (1 - u) + np.array([.92, -.20, -.10]) * u, np.array([.1, 1., .3]) * (1 - u) + np.array([-.1, .75, .75]) * u, local=False); return curl(R, 'right', (28, 34, 38, 42)), root


class Loop:
    """An endless run or walk made from one full stride of a short recording."""
    def __init__(s, clip, t0, lo=.55, hi=1.25, blend=.16):
        from scipy.spatial.transform import Rotation as Rn
        A, a = clip.at(t0); k = [j for j in A if any(q in j for q in ('leg', 'knee', 'foot', 'arm', 'elbow', 'hips', 'spine'))]; best = (1e9, lo)
        for P in np.arange(lo, hi, 1 / 120):
            B, b = clip.at(t0 + P); e = sum(np.linalg.norm(A[j] - B[j]) for j in k); B2, _ = clip.at(t0 + P + .05); A2, _ = clip.at(t0 + .05); e += sum(np.linalg.norm(A2[j] - B2[j]) for j in k); best = min(best, (e, P))
        s.c, s.t0, s.P, s.w = clip, t0, best[1], blend; s.err = best[0]; s.step = clip.at(t0 + s.P)[1] - clip.at(t0)[1]; s.step[1] = 0; s.Rn = Rn
    def at(s, t):
        n = np.floor(t / s.P); f = t - n * s.P; R, r = s.c.at(s.t0 + f); u = (f - (s.P - s.w)) / s.w
        if u > 0:      # lean into the first pose of the next stride before the seam
            Q, q = s.c.at(s.t0 + f - s.P) if s.t0 + f - s.P >= 0 else s.c.at(s.t0); w = float(ss(0, 1, u)); R = {j: s.Rn.from_matrix(R[j]).as_matrix() if j not in Q else (R[j] @ s.Rn.from_rotvec(w * s.Rn.from_matrix(R[j].T @ Q[j]).as_rotvec()).as_matrix()) for j in R}; r = r * (1 - w) + (q + s.step) * w if s.t0 + f - s.P >= 0 else r
        return R, r + n * s.step
