"""The embrace in the shell hole, taken from two real people holding each other (duet.py) and brought down onto their knees.
python hold.py paths.json recording.pkl frame out.npz [preview.jpg]   SOLVE=n closes the contact between the real skins in n rounds"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, duet, hug, pair, headmesh as hm
from body import rot, ex, ey, ez, rodr
from acts import leg, place
TURN = pair.TURN
# the elder (north) is upright on his knees, the boy (south) has sunk lower; their knees alternate: his, the other's, his, the other's
CFG = dict(north=1, tilt=22., low=.10, turn=0., close=0., curl=dict(north=(12, 14, 16, 20), south=(26, 28, 30, 34)), knees=dict(north=(.275, -.090), south=(.275, -.090)), tuck=dict(north=(1, 1), south=(1, 0)),
           bow=dict(north=((16, 8, 0), (18, 10, 0)), south=((4, 0, 0), (4, 0, 0))), spine=dict(north=11., south=11.), aside=.0,
           hands=dict(north=dict(right=('head', .015, -.070, [.88, .47, 0], [-.44, -.16, -.02], .046), left=('spine_3', .055, -.040, [-.93, -.30, 0], [.40, .04, -.02], .036)), south=dict(left=('spine_3', .050, -.035, [-.93, .30, 0], [.42, -.16, .02], .036), right=('spine_2', -.030, .0, [.92, .38, 0], [-.42, -.18, .0], .036))),
           stiff=1., grid=.020, neck=(6., 7.), torso=(3., 3., 3.), ease=2.5, aim=dict(north=None, south=None))
EASE = dict(bend=(-6., 26.), side=(-13., 13.), turn=(-32., 32.))          # head on chest, degrees: comfortable, not merely possible


def carriage(M):
    """Head on chest -> (bent forward, tipped toward the left shoulder, turned to the left), radians."""
    u = M[:, 1]; r = body.between(ey, u).T @ M; return np.array([np.arctan2(u[2], u[1]), np.arctan2(u[0], np.hypot(u[1], u[2])), np.arctan2(r[0, 2], r[0, 0])])


def cfg(): c = {k: (dict(v) if isinstance(v, dict) else v) for k, v in CFG.items()}; [c[k].update(v) if isinstance(c.get(k), dict) else c.__setitem__(k, v) for k, v in json.loads(os.environ.get('HOLD', '{}')).items()]; return c


def relaxed(p, R, a, close=.80, thumb=26.):
    """Fingers of a hand that holds somebody: closed next to each other, bent a little more toward the small finger."""
    J = p.J; R = dict(R)
    for sd in ('left', 'right'):
        sg = 1. if sd == 'left' else -1.; j = lambda f, k: J[p.j(f'{sd}_hand_{f}_{k}')]; m = j('middle', 2) - j('middle', 1); m = m / np.linalg.norm(m); ac = j('index', 1) - j('pinky', 1); n = np.cross(m, ac); n /= np.linalg.norm(n)
        for f, q in zip(hug.FING, a):
            d = j(f, 2) - j(f, 1); d = d - n * (d @ n); d /= np.linalg.norm(d); t = j('middle', 1) - j(f, 1); w = np.degrees(np.arctan2(np.cross(d, m) @ n, d @ m)) * close + dict(index=5.5, middle=0., ring=5., pinky=8.5)[f] * np.sign(np.cross(d, t) @ n)
            for k, v in ((1, .8), (2, 1.), (3, .6)): R[f'{sd}_hand_{f}_{k}'] = rot(np.array([.70, 0, .71 * sg]), q * v + 1e-6) @ (rot(n, w + 1e-6) if k == 1 else np.eye(3))
        t = p.J[p.j(f'{sd}_hand_thumb_2')] - p.J[p.j(f'{sd}_hand_thumb_1')]; t = t / np.linalg.norm(t); ax = np.cross(t, m); ax /= np.linalg.norm(ax); R[f'{sd}_hand_thumb_1'] = rot(ax, thumb)
    return R


def legs(p, R, root, who, c, ground=.055):
    """Knees planted on the ground wherever the hips are: thigh from the hip to the ground, shin straight back from there."""
    J = p.J; j = p.j; L = np.linalg.norm(J[j('left_leg')] - J[j('left_knee')]); Ls = np.linalg.norm(J[j('left_knee')] - J[j('left_foot')]); G, o = p.fk(R, root); out = dict(R)
    for i, sd in enumerate(('left', 'right')):
        h = o[j(sd + '_leg')]; dx = np.clip(c['knees'][who][i] - h[0], -.21, .21); K = np.array([h[0] + dx, ground, h[2] + np.sqrt(max(L ** 2 - (h[1] - ground) ** 2 - dx ** 2, 1e-5))]); t = c['tuck'][who][i]; ay = .155 if t else .085; d = np.array([.10 * np.sign(dx + 1e-9), 0, -1.]); d /= np.linalg.norm(d); A = K + d * np.sqrt(Ls ** 2 - (ay - ground) ** 2); A[1] = ay
        out = leg(p, out, root, sd, A, K + (K - (h + A) / 2) * 2, np.array([.05 * np.sign(dx + 1e-9), -1., .10] if t else [.10 * np.sign(dx + 1e-9), -.28, -1.]))
    return out


def start(p, D, f, c):
    """Both men in their own frames: local rotations and root. The recording keeps spine, arms and heads; the legs fold under them."""
    who = dict(north=c['north'], south=1 - c['north']); P = {k: D.pose(w, f) for k, w in who.items()}; a, b = P['south'][1], P['north'][1]; u = (b - a) * [1, 0, 1]; Y = rot(ey, -np.degrees(np.arctan2(u[0], u[2])) + c['turn'] + 1e-6); m = (a + b) / 2; out = {}; J = p.J; L = np.linalg.norm(J[p.j('left_leg')] - J[p.j('left_knee')]); top = .055 + L * np.cos(np.radians(c['tilt'])) + J[0][1] - (J[p.j('left_leg')][1] + J[p.j('right_leg')][1]) / 2
    for k in P:
        R, x = P[k]; R = dict(R); w = Y @ (x - m); w[1] = top - (c['low'] if k == 'south' else 0.); w[2] += (-1 if k == 'north' else 1) * c['close']; w[0] += (-1 if k == 'north' else 1) * c['aside']; R['hips'] = Y @ R['hips']
        if k == 'north': w = w @ TURN; R['hips'] = TURN @ R['hips']
        for q in ('left_leg', 'right_leg', 'left_knee', 'right_knee', 'left_foot', 'right_foot', 'left_toe_base', 'right_toe_base'): R.pop(q, None)
        root = w - J[0]
        R = relaxed(p, R, c['curl'][k])
        for q, a_ in zip(('neck', 'head'), c['bow'][k]): R[q] = R[q] @ rot(ex, a_[0] + 1e-6) @ rot(ez, a_[1] + 1e-6) @ rot(ey, a_[2] + 1e-6)
        for q in ('spine_1', 'spine_2', 'spine_3'): R[q] = R[q] @ rot(ex, c['spine'][k] / 3 + 1e-6)
        out[k] = (legs(p, R, root, k, c), root)
    return out


def world(p, k, R, root): G, o = p.fk(R, root); V = p.verts(G, o); return (V @ TURN, o @ TURN) if k == 'north' else (V, o)


def targets(p, P, c):
    """Where the four hands belong on the other man as he is now: wrist, elbow, direction of the fingers, back of the hand (each in the hand owner's frame)."""
    W_ = {k: world(p, k, *P[k]) for k in P}; own = np.array(p.names)[p.w.argmax(0)]; arm = np.array([any(q in n for q in ('arm', 'elbow', 'hand')) for n in own]); hd = p.isHead; out = {}
    for k, o in (('south', 'north'), ('north', 'south')):
        T = TURN if k == 'north' else np.eye(3); V, J = W_[o][0] @ T, W_[o][1] @ T; me = W_[k][1] @ T; back = V[~hd & ~arm]; h = V[hd & (V[:, 1] > V[hd][:, 1].max() - .20)]; cx = J[p.j('spine_3')][0]; out[k] = {}
        for sd, (part, dx, dy, f, el, th) in c['hands'][k].items():
            P_, n = pair.touch(h, h[:, 0].mean() + dx, h[:, 1].mean() + dy, .04) if part == 'head' else pair.touch(back, cx + dx, J[p.j(part)][1] + dy)
            f = np.array(f, float); f = f - n * (f @ n); f /= np.linalg.norm(f); w = P_ + n * th - f * .085; e = J[p.j('head' if part == 'head' else 'spine_3')] + np.array(el, float); out[k][sd] = (w, e, f, n)
    return out


def separate(p, P, c, s, log=print):
    """Two bodies recorded without our girth stand inside each other: slide them apart until chests, heads and thighs only just touch."""
    keep = [k for k in ('trunk', 'head', 'leg')]; g = np.concatenate([np.arange(s.seg[k].start, s.seg[k].stop) for k in keep]); cl = np.concatenate([np.full(s.seg[k].stop - s.seg[k].start, dict(trunk=.017, head=.010, leg=.010)[k]) for k in keep]); B = {k: P[k] for k in P}
    def at(x): return {k: (legs(p, B[k][0], B[k][1] + [q[0], 0, q[1]], k, c), B[k][1] + [q[0], 0, q[1]]) for k, q in (('south', x[:2]), ('north', x[2:]))}
    tr = np.nonzero(s.part != 'hand')[0]; x = np.zeros(4)
    for r in range(3):
        Q = at(x); F = {}; body_ = np.isin(s.part, ('trunk', 'head', 'leg'))
        for k in Q: V = s.world(k, *Q[k], sub=False)[0]; N = hm.normals(V, p.quads); F[k] = (hug.Field(V[body_], N[body_], s.LO, s.HI, c['grid']), Q[k][1].copy())
        def res(y):
            Q = at(y); out = [y / np.array([.012, .06, .012, .06]) * .5]
            for k, o in (('south', 'north'), ('north', 'south')): V = s.world(k, *Q[k])[0][g]; d = Q[o][1] - F[o][1]; d = d @ TURN if o == 'north' else d; e = F[o][0](V - d); out.append(np.maximum(cl - e, 0) / .004); t = np.sort(e[:s.seg['trunk'].stop - s.seg['trunk'].start])[:40]; out.append(np.maximum(t - .02, 0) / .02)
            return np.concatenate(out)
        x = hug.least_squares(res, x, x_scale=np.full(4, .03), diff_step=1e-3, max_nfev=12).x
    log('sideways', {k: round(float((B[k][1] + p.J[0])[0]), 3) for k in B}); log('slid apart (own frames, m): south', x[:2].round(3), 'north', x[2:].round(3), 'residual', round(float(np.abs(res(x)[4:]).max()), 2)); return at(x)


def hands(p, P, c):
    H = targets(p, P, c); out = {}
    for k in P:
        R, root = P[k]; R = dict(R)
        for sd, q in H[k].items(): R = place(p, R, root, sd, *q, local=False)
        out[k] = (R, root)
    return out


class Hold(hug.Solver):
    """Contact between the real skins, starting from the recorded pose instead of a drawn one."""
    def __init__(s, p, c):
        super().__init__(p); s.c = c; rng = np.random.default_rng(1); n = np.nonzero(s.part == 'leg')[0]; n = n[p.V[n, 1] > .42]; s.sets['leg'] = np.sort(rng.permutation(n)[:520]); s.ids = np.concatenate(list(s.sets.values())); s.seg = {}; a = 0
        for k, v in s.sets.items(): s.seg[k] = slice(a, a + len(v)); a += len(v)
        s.w = p.w[:, s.ids].astype(np.float64); s.V = p.V[s.ids]; s.feet = None; J = p.J; s.pn = {}
        for sd, sg in (('left', 1.), ('right', -1.)): q = np.cross(J[p.j(sd + '_hand_middle_1')] - J[p.j(sd + '_hand')], J[p.j(sd + '_hand_index_1')] - J[p.j(sd + '_hand_pinky_1')]) * sg; s.pn[sd] = q / np.linalg.norm(q)
    def build(s, who, R0, r0, x):
        root = r0 + x[:3]; R = dict(R0); q = x[3:3 + 3 * len(hug.JOINTS)].reshape(-1, 3)
        for j, w in zip(hug.JOINTS, q): R[j] = R0.get(j, np.eye(3)) @ rodr(w + 1e-12)
        for i, sd in enumerate(('left', 'right')):
            for f, a in zip(hug.FING, x[3 + 3 * len(hug.JOINTS) + 4 * i:][:4]):
                for k, w in ((1, .85), (2, 1.), (3, .6)): R[f'{sd}_hand_{f}_{k}'] = R0[f'{sd}_hand_{f}_{k}'] @ rot(np.array([.70, 0, .71 * (1 if sd == 'left' else -1)]), np.degrees(a) * w + 1e-6)
        return legs(s.p, R, root, who, s.c), root
    def shell(s, k):
        """A steel helmet stands off the skull: metres added along the normal of every point it covers."""
        h = s.c.get('helmet', {}).get(k); y = s.p.V[:, 1] - s.p.V[s.p.isHead][:, 1].max(); return np.zeros(len(y)) if not h else np.where(s.p.isHead, h * np.clip((y + .128) / .012, 0, 1), 0.)
    def solve(s, B, rounds=3, log=print, press=.018):
        p = s.p; B = {k: (anat(p, *B[k])[0], B[k][1]) for k in B}; J = hug.JOINTS; nq = 3 + 3 * len(J) + 8; X = {k: np.zeros(nq) for k in B}; P = {k: s.build(k, *B[k], X[k]) for k in B}; CL = dict(hand=.011, forearm=.021, upper=.017, trunk=.017, head=.010, leg=.012); CL.update(s.c.get('room', {})); W = dict(hand=1 / .0012, forearm=1 / .0015, upper=1 / .002, trunk=1 / .002, head=1 / .002, leg=1 / .004); sig0 = np.radians([*s.c['torso'], *s.c['neck']] + [7, 16, 16, 16] * 2) / s.c['stiff']; sig = np.r_[[.03, .02, .03], np.repeat(sig0, 3), np.full(8, np.radians(18))]
        for r in range(rounds):
            if r and r == rounds - 1: B = {k: (anat(p, *P[k])[0], P[k][1]) for k in B}; X = {k: np.zeros(nq) for k in B}; P = {k: s.build(k, *B[k], X[k]) for k in B}
            for k, q in (('south', 'north'), ('north', 'south')):
                t0 = time.time(); Vo, Go, oo = s.world(q, *P[q], sub=False); Nq = hm.normals(Vo, p.quads); Vo = Vo + Nq * s.shell(q)[:, None]; E = hug.Field(Vo, Nq, s.LO, s.HI); Vm = s.world(k, *P[k], sub=False)[0]; tr = (s.part == 'trunk') | (s.part == 'leg'); own = hug.Field(Vm[tr], hm.normals(Vm, p.quads)[tr], s.LO, s.HI, .012); T = TURN if k == 'north' else np.eye(3); goal = {sd: (h[0] @ T, h[2] @ T) for sd, h in targets(p, P, s.c)[k].items()}
                def res(x):
                    R, root = s.build(k, *B[k], x); V, G, o = s.world(k, R, root); d = E(V); out = [x / sig * .55]
                    for a, g in s.seg.items(): out.append(np.maximum(CL[a] - d[g], 0) * W[a] * .30)
                    a = np.degrees(carriage(G[p.j('spine_3')].T @ G[p.j('head')])); lo, hi = np.array([EASE[n] for n in ('bend', 'side', 'turn')]).T; out.append((np.maximum(a - hi, 0) + np.maximum(lo - a, 0)) / s.c['ease'] * 1.5)
                    if s.c['aim'].get(k) is not None: out.append((a - s.c['aim'][k]) / 7.)
                    dh = d[s.seg['hand']]; L = V[s.seg['forearm']]; out.append(np.maximum(.018 - own(L), 0) / .004 * .25); out.append(np.maximum(.012 - own(V[s.seg['hand']][::3]), 0) / .004 * .2)
                    t = np.sort(d[s.seg['trunk']])[:60]; out.append(np.maximum(t - press, 0) / .010 * .5); fa = np.sort(d[s.seg['forearm']])[:40]; out.append(np.maximum(fa - .030, 0) / .02 * .3); t = np.sort(d[s.seg['head']])[:30]; out.append(np.maximum(t - .014, 0) / .010 * .4)
                    if s.c.get('apart') and k == 'north': out.append([(o[p.j('head')][0] - oo[p.j('head')][0] + s.c['apart']) / .012, (o[p.j('head')][1] - oo[p.j('head')][1] - s.c.get('above', 0.)) / .015])
                    for sd in ('left', 'right'):
                        e = dh[s.palm[sd]] - CL['hand']; out.append(np.clip(e, 0, .05) / .008 * (9. / np.sqrt(len(e)))); a = o[p.j(sd + '_hand')]; out.append((a - goal[sd][0]) / .035); f = o[p.j(sd + '_hand_middle_1')] - a; f = f / np.linalg.norm(f); out.append((f - goal[sd][1]) / .24); h = a - o[p.j(sd + '_elbow')]; h = h / np.linalg.norm(h); out.append([max(np.arccos(np.clip(f @ h, -1, 1)) - np.radians(42), 0) / np.radians(5)])
                    for sd, sg in (('left', 1.), ('right', -1.)):          # the forearm turns only so far
                        a, b, w = (o[p.j(sd + q)] for q in ('_arm', '_elbow', '_hand')); u, f = b - a, w - b; f = f / np.linalg.norm(f); hh = np.cross(u, f); hh = hh / max(np.linalg.norm(hh), 1e-6); pn = G[p.j(sd + '_hand')] @ s.pn[sd]; pn = pn - f * (pn @ f); up = -(u - f * (u @ f)); up = up / max(np.linalg.norm(up), 1e-6); t = np.arctan2(pn @ up, pn @ hh * sg); out.append([max(abs(t - np.radians(8)) - np.radians(82), 0) / np.radians(9)])
                    out.append(np.maximum(-np.radians(12) - x[-8:], 0) / .1); return np.concatenate(out)
                S = hug.least_squares(res, X[k], method='trf', x_scale=sig, max_nfev=11, diff_step=1e-4); X[k] = S.x; P[k] = s.build(k, *B[k], S.x); V = s.world(k, *P[k])[0]; d = E(V); log(f'round {r} {k:5s} cost {S.cost:8.1f}  deepest mm: ' + '  '.join(f'{a} {max(0, -d[g].min()) * 1000:.1f}' for a, g in s.seg.items()) + '   palm gap mm ' + ' '.join(f'{np.median(d[s.seg["hand"]][s.palm[sd]]) * 1000:.0f}' for sd in ('left', 'right')) + f'   chest gap {np.sort(d[s.seg["trunk"]])[:60].mean() * 1000:.0f}   {time.time() - t0:.0f} s')
        return P, X


def frame(a, h): a = a / np.linalg.norm(a); h = h - a * (h @ a); h = h / np.linalg.norm(h); return np.stack([a, h, np.cross(a, h)], 1)


def twist(M, ax): v = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]); return 2 * np.arctan2(v @ ax / 2, 1 + np.trace(M)) if 1 + np.trace(M) > 1e-9 else np.pi


def anat(p, R, root, share=.5):
    """Same joints, same hands, but arms that turn the way arms do: the elbow is a hinge, and the forearm shares the turn of the hand along its length."""
    R = dict(R); G, o = p.fk(R, root); J = p.J; info = {}
    for sd in ('left', 'right'):
        a, b, c = (p.j(sd + q) for q in ('_arm', '_elbow', '_hand')); u, f = o[b] - o[a], o[c] - o[b]; u0, f0 = J[b] - J[a], J[c] - J[b]; sg = 1. if sd == 'left' else -1.; h0 = np.array([0, -.78 * sg, .62 * sg]); h = np.cross(u / np.linalg.norm(u), f / np.linalg.norm(f)); w = np.clip((np.linalg.norm(h) - .12) / .25, 0, 1); old = G[a] @ h0; h = h / max(np.linalg.norm(h), 1e-9) * w + old * (1 - w); gu = frame(u, h) @ frame(u0, h0).T; gf = frame(f, h) @ frame(f0, h0).T; ax = f0 / np.linalg.norm(f0); Rh = gf.T @ G[c]; t = twist(Rh, ax); g = gf @ rodr(ax * t * share + 1e-12); R[sd + '_arm'] = G[p.par[a]].T @ gu; R[sd + '_elbow'] = gu.T @ g; R[sd + '_hand'] = g.T @ G[c]
        m = J[p.j(sd + '_hand_middle_1')] - J[c]; i = J[p.j(sd + '_hand_index_1')] - J[p.j(sd + '_hand_pinky_1')]; pn = np.cross(m, i) * sg; pn = G[c] @ (pn / np.linalg.norm(pn)); fu = f / np.linalg.norm(f); q = pn - fu * (pn @ fu); hh = h - fu * (h @ fu); up = -(u - fu * (u @ fu)); info[sd] = dict(turn=round(np.degrees(np.arctan2(q @ up / max(np.linalg.norm(up), 1e-9), q @ hh / np.linalg.norm(hh) * sg))), bend=round(np.degrees(np.arccos(np.clip((G[c] @ m) @ fu / np.linalg.norm(m), -1, 1)))), shared=round(np.degrees(t * share)))
    return R, info


def angles(p, P):
    """How far every joint is turned, degrees: a check that nobody is bent further than a person bends."""
    deg = lambda M: np.degrees(np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))); out = {}
    for k, (R, root) in P.items():
        G, o = p.fk(R, root); q = lambda n: o[p.j(n)]; u = lambda a, b: (q(b) - q(a)) / np.linalg.norm(q(b) - q(a)); out[k] = dict(head_on_chest=tuple(np.degrees(carriage(G[p.j('spine_3')].T @ G[p.j('head')])).round().astype(int).tolist()), neck_head=round(deg(G[p.j('spine_3')].T @ G[p.j('head')])), spine=round(deg(G[p.j('hips')].T @ G[p.j('spine_3')])), **{f'elbow_{sd[0]}': round(180 - np.degrees(np.arccos(np.clip(u(sd + '_arm', sd + '_elbow') @ u(sd + '_elbow', sd + '_hand'), -1, 1)))) for sd in ('left', 'right')}, hands=anat(p, R, root)[1], **{f'knee_{sd[0]}': round(180 - np.degrees(np.arccos(np.clip(u(sd + '_leg', sd + '_knee') @ u(sd + '_knee', sd + '_foot'), -1, 1)))) for sd in ('left', 'right')})
    return out


def picture(path, W_, p, views=((0, 6), (180, 6), (90, 6), (-90, 6), (55, 30), (-55, 30)), size=(330, 400), span=1.15, at=(0, .62, 0)):
    sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import clothview as cv, cv2
    q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; V = np.r_[W_['south'][0], W_['north'][0]]; T = np.r_[F, F + len(p.V)]; C = np.r_[np.tile([.30, .52, .36], (len(F), 1)), np.tile([.30, .46, .62], (len(F), 1))]; I = [(np.clip(cv.shade(V, T, C, a, e, W=size[0], H=size[1], c=at, span=span), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8) for a, e in views]; n = (len(I) + 1) // 2; cv2.imwrite(path, np.vstack([np.hstack(I[:n]), np.hstack(I[n:])]), [1, 88])


if __name__ == '__main__':
    sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import ihload
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = cfg(); D = duet.Duet(p, ihload.load(sys.argv[2])); s = Hold(p, c); t = time.time(); B = hands(p, separate(p, start(p, D, int(sys.argv[3]), c), c, s, say), c); P = B
    if os.environ.get('SOLVE'): P, X = s.solve(B, int(os.environ['SOLVE']), say)
    W_ = s.report(P, say); out = {}
    for k in P: out |= {k + '_R': np.array([P[k][0].get(n, np.eye(3)) for n in p.names]), k + '_root': P[k][1], k + '_V': W_[k][0], k + '_G': W_[k][1], k + '_o': W_[k][2]}
    np.savez(sys.argv[4], **out); say('angles', angles(p, P)); say('lowest', {k: round(float(W_[k][0][:, 1].min()), 3) for k in W_}, round(time.time() - t), 's')
    if len(sys.argv) > 5: picture(sys.argv[5], W_, p)
