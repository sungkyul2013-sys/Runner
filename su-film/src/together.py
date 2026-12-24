"""Two people standing in each other's arms, built from what a body can do.
Every joint of the arm is an anatomical angle with its real range (collar bone, upper arm, elbow hinge, turn of the forearm, wrist);
nothing can leave that range, so shoulders stay shoulders. Within it each arm looks for: palm flat on the other's back, elbow close
against a body, nothing inside anything. python together.py paths.json out.npz [picture.jpg]      HUG='{json}' changes the numbers below"""
import os, sys, json, time, multiprocessing as mp, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, hug, pair, hold, stand, headmesh as hm
from scipy.optimize import least_squares
from body import rot, ex, ey, ez, rodr, between
from acts import hand_rest
TURN = pair.TURN; BOTH = ('south', 'north'); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v); rad, deg = np.radians, np.degrees

CFG = dict(stand.CFG, apart=.60, aside=.022, sig=[.012, .010, 1., 1., 1.5, 1.6, 2., 2., 7., 6., 9., 6., 6., 9.], gap=.008, feet=dict(north=((.150, -.045), (-.105, -.075)), south=((.125, -.060), (-.090, -.020))), toe=dict(north=(20, -10), south=(16, -8)), order=('north',),
           body=dict(south=dict(yaw=6., lean=2., hipside=-3., bow=9., side=-12., twist=8.), north=dict(yaw=6., lean=2.5, hipside=-3., bow=9., side=-10., twist=8.)),
           bow=dict(south=0., north=0.), neckp=dict(south=8., north=10.), bend=dict(south=.006, north=.006), rise=dict(south=0., north=.035),
           face=dict(south=(13., 10., 4.), north=(20., -2., 0.)), drop=.105, way=dict(north=dict(left='under', right='over'), south=dict(left='under', right='around')),
           # where the knuckles of each hand lie on the other's back, as somebody behind him sees it: bone, right, up, direction of the fingers (right, up)
           lie=dict(north=dict(right=('spine_3', -.060, .085, (.80, -.60)), left=('spine_2', .055, .045, (-.96, .28))), south=dict(right=('spine_3', -.140, .065, (.97, -.20)), left=('spine_2', .055, .045, (-.94, .34)))),
           palm=.0115, fore=.017, upper=.015, elbow=.019)


class Limb:
    """One arm. x = collar bone up, forward; upper arm raised from hanging, its plane (0 sideways, 90 forward, more = across the chest), its turn inward; elbow bend; forearm turn; wrist bend, wrist sideways; knuckles, middle joints. Degrees."""
    KEYS = ('collar up', 'collar fwd', 'raise', 'plane', 'turn', 'elbow', 'forearm', 'wrist', 'side', 'curl1', 'curl2')
    LO = np.array([-7., -8., 8., 0., -45., 12., -70., -60., -18., 0., 2.]); HI = np.array([24., 22., 128., 138., 90., 138., 72., 48., 20., 40., 50.])

    def __init__(s, p, sd, skip=1):
        s.p, s.sd, s.q = p, sd, 1. if sd == 'left' else -1.; J = lambda n: p.J[p.j(sd + n)]; s.u0, s.f0 = unit(J('_elbow') - J('_arm')), unit(J('_hand') - J('_elbow')); s.h0 = unit(np.cross(s.u0, s.f0)); s.t0 = deg(np.arccos(s.u0 @ s.f0)); B = hand_rest(p, sd); s.B = B; s.dev = unit(B[:, 1] - s.f0 * (B[:, 1] @ s.f0)); s.flex = unit(np.cross(s.f0, s.dev)); s.curl = np.array([.70, 0, .71 * s.q])
        own = p.own; s.N0 = hm.normals(p.V, p.quads); st = lambda m, k: np.nonzero(m)[0][::k * skip]; s.hand = st(np.array([o.startswith(sd + '_hand') for o in own]), 3); s.fore = st(own == sd + '_elbow', 3); s.up = st(own == sd + '_arm', 3); al = np.isin(own, [sd + '_elbow', sd + '_arm']) & (np.linalg.norm(p.V - J('_elbow'), axis=1) < .058); s.elb = st(al, 2); s.ids = np.concatenate([s.hand, s.fore, s.up, s.elb]); s.cut = np.cumsum([len(s.hand), len(s.fore), len(s.up)]); s.w = p.w[:, s.ids].astype(float); s.nz = np.nonzero(s.w.sum(1) > 1e-6)[0]; s.V = p.V[s.ids]; soft = s.N0[s.hand] @ -B[:, 1]; b = own[s.hand]; s.palm = (b == sd + '_hand') & (soft > .55); s.pads = [(b == f'{sd}_hand_{f}_{j}') & (soft > .35) for f in hug.FING for j in (1, 2, 3)]
    def set(s, R, x):
        up, fw, al, be, ga, el, pr, wr, si, c1, c2 = x; q = s.q; a, b = rad(al), rad(be); C = rot(ez, q * up + 1e-9) @ rot(ey, -q * fw + 1e-9); d = np.array([q * np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)]); A = rodr(d * rad(ga) * q + 1e-12) @ between(s.u0, d); R = dict(R); n = s.sd
        R[n + '_shoulder'], R[n + '_arm'], R[n + '_elbow'], R[n + '_hand'] = C, C.T @ A, rodr(s.h0 * rad(el - s.t0) + 1e-12), rodr(s.f0 * rad(pr) + 1e-12) @ rodr(s.flex * rad(wr) + 1e-12) @ rodr(s.dev * rad(si) + 1e-12)
        for i, f in enumerate(hug.FING): k = (.86, 1., 1.06, 1.12)[i]; R[f'{n}_hand_{f}_1'], R[f'{n}_hand_{f}_2'], R[f'{n}_hand_{f}_3'] = rot(s.curl, c1 * k + 1e-9), rot(s.curl, c2 * k + 1e-9), rot(s.curl, .6 * c2 * k + 1e-9)
        return R
    def guess(s, G3, P, W, Gh, pole, up=6., fw=10.):
        """Angles that bring the wrist to W with the elbow toward `pole` and the hand turned as Gh. G3: chest frame, P: shoulder joint."""
        p, q = s.p, s.q; J = lambda n: p.J[p.j(s.sd + n)]; Lu, Lf = np.linalg.norm(J('_elbow') - J('_arm')), np.linalg.norm(J('_hand') - J('_elbow')); t = W - P; D = min(np.linalg.norm(t), .985 * (Lu + Lf)); t = unit(t); ca = np.clip((Lu ** 2 + D ** 2 - Lf ** 2) / (2 * Lu * D), -1, 1); e = unit(pole - t * (pole @ t)); E = P + t * Lu * ca + e * Lu * np.sqrt(1 - ca ** 2); u, f = G3.T @ unit(E - P), G3.T @ unit(P + t * D - E); fr = lambda a, h: np.stack([a, h, np.cross(a, h)], 1); A = fr(u, unit(np.cross(u, f))) @ fr(s.u0, s.h0).T
        ga = deg(body.twist(A @ between(s.u0, u).T, u)) * q; al, be, el = deg(np.arccos(-u[1])), deg(np.arctan2(u[2], q * u[0])), deg(np.arccos(np.clip(u @ f, -1, 1))); H = (A @ rodr(s.h0 * rad(el - s.t0) + 1e-12)).T @ G3.T @ Gh; pr = body.twist(H, s.f0); X = rodr(s.f0 * pr + 1e-12).T @ H; v = np.array([X[2, 1] - X[1, 2], X[0, 2] - X[2, 0], X[1, 0] - X[0, 1]]) / 2; wrap = lambda a: (a + 180) % 360 - 180
        return np.array([up, fw, al, be, wrap(ga), el, wrap(deg(pr)), deg(np.arcsin(np.clip(v @ s.flex, -1, 1))), deg(np.arcsin(np.clip(v @ s.dev, -1, 1))), 10., 16.]), E
    def points(s, G, o): j = s.nz; return np.einsum('jv,jab,vb->va', s.w[j], G[j], s.V, optimize=True) + s.w[j].T @ (o[j] - np.einsum('jab,jb->ja', G[j], s.p.J[j]))


def begin(p, c):
    """Both upright, a step from each other, each a little to his own left so that the heads pass."""
    P = {}
    for k in BOTH:
        b = c['body'][k]; R = {'hips': rot(ey, b['yaw'] + 1e-9) @ rot(ex, b['lean'] + 1e-9) @ rot(ez, b['hipside'] + 1e-9)}; q = rot(ex, b['bow'] / 3 + 1e-9) @ rot(ez, b['side'] / 3 + 1e-9) @ rot(ey, b['twist'] / 3 + 1e-9)
        for n in ('spine_1', 'spine_2', 'spine_3'): R[n] = q
        root = np.array([c['aside'] / 2, -c['bend'][k] + c['rise'][k], -c['apart'] / 2 - .02]); R = stand.stance(p, R, root, k, c); R = stand.heads(p, R, root, c['face'][k]); P[k] = (hold.relaxed(p, R, c['curl'][k]), root)
    return P


def meet(p, P, c, log=print):
    """The teacher steps in until the two chests touch through their clothes."""
    own = p.own; m = np.isin(own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'neck', 'left_leg', 'right_leg', 'left_knee', 'right_knee', 'left_shoulder', 'right_shoulder']) & ~p.isHead; Vs = hold.world(p, 'south', *P['south'])[0]; Ns = hm.normals(Vs, p.quads)[m]; Vs = Vs[m]; Vn = hold.world(p, 'north', *P['north'])[0][m][::5]; a, b = -.06, .45
    for _ in range(11): z = (a + b) / 2; d = hug.Field.exact(Vs, Ns, Vn - [0, 0, z]).min(); a, b = (z, b) if d > c['gap'] else (a, z)
    i = hug.Field.exact(Vs, Ns, Vn - [0, 0, a]).argmin(); P = dict(P); P['north'] = (P['north'][0], P['north'][1] + [0, 0, a]); log('chests meet after', round(a * 100, 1), 'cm, first touch at', (Vn[i] - [0, 0, a]).round(2), 'hips', round(c['apart'] + .04 - a, 3), 'm apart'); return P


class Arms:
    def __init__(s, p, c, log=print): s.p, s.c, s.log = p, c, log; s.L = {sd: Limb(p, sd) for sd in ('left', 'right')}; s.Lc = {sd: Limb(p, sd, 3) for sd in ('left', 'right')}; s.kept = {}; s.x = {}; s.own = p.own; s.isarm = {sd: np.array([o.startswith(sd) and any(t in o for t in ('_arm', 'elbow', 'hand')) for o in p.own]) for sd in ('left', 'right')}
    def spot(s, P, k, sd):
        """World place and frame for the knuckles on the other's back."""
        p = s.p; o_ = 'south' if k == 'north' else 'north'; n, r, u, d = s.c['lie'][k][sd]; G, o = p.fk(*P[o_]); j = p.j(n); V = p.verts(G, o); N = hm.normals(V, p.quads); A = G[j]; back = np.isin(s.own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'left_shoulder', 'right_shoulder']) & (N @ A[:, 2] < -.25); L = (V - o[j]) @ A; i = np.nonzero(back)[0]; q = i[np.argsort((L[i, 0] + r) ** 2 + (L[i, 1] - u) ** 2)[:14]]          # seen from behind, right is his own right = -x
        c = V[q].mean(0); m = unit(N[q].mean(0)); f = A @ np.array([-d[0], d[1], 0.]); f = unit(f - m * (f @ m)); T = TURN if o_ == 'north' else np.eye(3); return c @ T, m @ T, f @ T
    def field(s, P, k, sd, placed, h=.0105):
        """What this arm must stay out of: the other's trunk, legs and head, and those of his arms that already lie where they belong."""
        p = s.p; o_ = 'south' if k == 'north' else 'north'; V, G, o = hold.world(p, o_, *P[o_])[0], None, None; N = hm.normals(V, p.quads); V = V + N * stand.shell(p, o_, s.c)[:, None]; m = np.ones(len(V), bool)
        for q in ('left', 'right'):
            if (o_, q) not in placed: m &= ~s.isarm[q]
        T = TURN if k == 'north' else np.eye(3); V, N = V[m] @ T, N[m] @ T; G, o = p.fk(*P[k]); a = o[p.j(sd + '_arm')]; w = s.spot(P, k, sd)[0] @ T; lo, hi = np.minimum(a, w) - .22, np.maximum(a, w) + .22; near = np.all((V > lo - .06) & (V < hi + .06), 1); return hug.Field(V[near], N[near], lo, hi, h)
    def mine(s, P, k, sd):
        p = s.p; V = p.verts(*p.fk(*P[k])); N = hm.normals(V, p.quads); m = np.isin(s.own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'left_leg', 'right_leg']); V, N = V[m], N[m]; q = s.L[sd].q; lo, hi = V.min(0) - .10, V.max(0) + .10; lo[1], hi[1] = .84, 1.50; return hug.Field(V, N, lo, hi, .016)
    def solve(s, P, k, sd, placed=(), n=30, starts=None, tight=.4):
        p, c = s.p, s.c; L = s.L[sd] if tight > 1.5 else s.Lc[sd]; gridh = .0105 if tight > 1.5 else .014; LO, HI = L.LO.copy(), L.HI.copy(); w_ = c['way'][k][sd]; HI[0] = dict(over=22., around=9., under=4.)[w_]; LO[0] = dict(over=3., around=-6., under=-7.)[w_]; LO[1] = c.get('fwd', {}).get(w_, LO[1]); jel = p.j(sd + '_elbow'); o_ = 'south' if k == 'north' else 'north'; ys = p.fk(*P[o_])[1][p.j('left_arm')][1]; T = TURN if k == 'north' else np.eye(3); F = s.field(P, k, sd, placed, gridh); O = s.kept.setdefault((k, float(P[k][1].sum())), None) or s.mine(P, k, sd); s.kept[k, float(P[k][1].sum())] = O; w0, m0, f0 = (v @ T for v in s.spot(P, k, sd)); R0, root = P[k]; w0 = w0 + m0 * (c['palm'] + .013); jm, jh = p.j(sd + '_hand_middle_1'), p.j(sd + '_hand'); way = c['way'][k][sd]; over = way == 'over'; B0 = L.B; mu, sg = dict(over=((50, 96, 55, 90, 0, -18), (30, 16, 40, 40, 38, 18)), around=((18, 78, 10, 82, 20, 0), (26, 14, 40, 40, 45, 22)), under=((82, 56, 42, 50, -20, -20), (24, 12, 22, 30, 34, 18)))[way]; pl, ra, tu, el_, pr_, wr_ = mu; spl, sra, stu, sel, spr, swr = sg
        def res(x, full=False):
            R = L.set(R0, x); G, o = p.fk(R, root); Y = L.points(G, o); d = np.split(F(Y), L.cut); h, f, u, e = d; y = np.split(O(Y), L.cut); g = G[jh] @ B0[:, 2]; nb = G[jh] @ B0[:, 1]; al, be = x[2], x[3]
            if full: return dict(R=R, G=G, o=o, h=h, f=f, u=u, e=e, y=y, miss=np.linalg.norm(o[jm] - w0), ang=deg(np.arccos(np.clip(g @ f0, -1, 1))), flat=deg(np.arccos(np.clip(nb @ m0, -1, 1))))
            nk = max(len(e) // 12, 4); eh, eo = np.sort(e)[:nk].mean(), np.sort(y[3])[:nk].mean(); bar = lambda v, lim: np.maximum(lim - v, 0) / .002 * 6. / np.sqrt(len(v)) * tight; ps = np.sort(h[L.palm])[: L.palm.sum() * 2 // 3]
            pad = np.array([np.sort(h[q])[: max(q.sum() // 2, 3)].mean() for q in L.pads])
            blocks = [(o[jm] - w0) / (.024 if way == 'under' else .034), (g - f0) / .30, (nb - m0) / .22, np.maximum(np.abs(ps - c['palm'] - .002) - .003, 0) / .006 * 4. / np.sqrt(len(ps)), (pad - c['palm']) / .006 * .40, bar(h, c['palm'] - .003), np.r_[bar(f, c['fore']), bar(y[1], .008)], bar(u, c['upper']), [max(eh - (.045 if way == 'under' else c['elbow']), 0) / (.024 if way == 'under' else .012) * (c.get('close', 1.5) * (c.get('tuck', 1.) if over else 1.)), max(eo - .030, 0) / .024 * c.get('close', 1.5) if way == 'under' else 0., max(o[jel][1] - ys - c['drop'], 0) / .012 if over else 0.],
                [(x[0] - np.clip(.16 * (al - 40), -7, 20)) / (12. if over else 5.), (x[1] - np.clip(.13 * al * np.sin(rad(be)), 0, 15)) / 5., (be - pl) / spl, (al - ra) / sra, (x[4] - tu) / stu, (x[5] - el_) / sel, (x[6] - pr_) / spr, (x[7] - wr_) / swr, x[8] / 9., (x[9] - 10) / 6., (x[10] - 15) / 7.]]; return blocks if full is None else np.concatenate(blocks)
        if starts is not None: X0 = starts
        else:
            X0 = []; G, o = p.fk(L.set(R0, [14. if over else 2., 12., 60, 80, 30, 90, 0, 0, 0, 10, 16]), root); G3 = G[p.j('spine_3')]; q = L.q; fr = np.stack([np.cross(m0, f0), m0, f0], 1); Gh = fr @ B0.T; reach = np.linalg.norm(p.J[jm] - p.J[jh]); Wr = w0 - f0 * reach + m0 * .030
            for pole, up in dict(over=(([.9 * q, -.2, -.3], 18.), ([1. * q, .1, -.2], 12.), ([.6 * q, .7, .1], 14.)), around=(([1. * q, -.4, -.5], 2.), ([1. * q, -.9, -.2], 0.), ([1. * q, 0., 0.], 4.)), under=(([.5 * q, -1., -.6], 0.), ([1. * q, -.6, .1], 0.), ([.2 * q, -1., 0.], 0.)))[way]: x0, E = L.guess(G3, o[p.j(sd + '_arm')], Wr, Gh, unit(np.array(pole)), up, 12.); X0.append(x0)
            if s.c.get('talk'):
                for x in X0: r = res(np.clip(x, L.LO + .5, L.HI - .5), True); s.log('   start', np.round(x).astype(int).tolist(), 'cost by part (spot, fingers, palm turn, palm, pads, hand, forearm, upper arm, elbow, ease)', [round(float((np.asarray(b) ** 2).sum() / 2), 1) for b in res(np.clip(x, L.LO + .5, L.HI - .5), None)], 'knuckles', r['o'][jm].round(3), 'wanted', w0.round(3), 'nearest mm', [round(float(r[q].min()) * 1000) for q in 'hfue'])
        best = None; go = lambda x0, m: least_squares(res, np.clip(x0, LO + .5, HI - .5), bounds=(LO, HI), method='trf', x_scale=np.array([5, 5, 12, 14, 14, 14, 16, 9, 6, 8, 8.]), max_nfev=m, diff_step=2e-3)
        for x0 in X0:
            S = go(x0, 10 if len(X0) > 1 else n)
            if best is None or S.cost < best.cost: best = S
        best = go(best.x, n) if len(X0) > 1 else best
        r = res(best.x, True); s.x[k, sd] = best.x; mm = lambda v: round(float(v.min()) * 1000, 1); s.log(f"{k:5s} {sd:5s} {way:6s} cost {best.cost:6.1f}", ' '.join(f'{a} {b:.0f}' for a, b in zip(L.KEYS, best.x)), f"| nearest mm: hand {mm(r['h'])} forearm {mm(r['f'])} upper arm {mm(r['u'])} ELBOW to him {mm(r['e'])} to own body {mm(r['y'][3])} height over his shoulder joint {(r['o'][jel][1] - ys) * 100:.1f} cm | off the spot {r['miss'] * 100:.1f} cm, fingers {r['ang']:.0f} deg, palm {r['flat']:.0f} deg"); P = dict(P); P[k] = (r['R'], root); return P


def check(p, P, c, log=print):
    """Exact: every skin point of one against the skin of the other, the four elbows apart."""
    W = {k: hold.world(p, k, *P[k]) for k in P}; own = p.own; grp = np.array(['head' if h else 'hand' if 'hand' in o else 'forearm' if 'elbow' in o else 'upper arm' if '_arm' in o else 'legs' if any(t in o for t in ('leg', 'knee', 'foot', 'toe')) else 'trunk' for o, h in zip(own, p.isHead)]); J = p.J; out = {}
    for k in P:
        o_ = 'south' if k == 'north' else 'north'; Vo = W[o_][0]; d = hug.Field.exact(Vo, hm.normals(Vo, p.quads), W[k][0]) * 1000; out[k] = d; log(k, 'against the other, mm (below 0 = inside):', {g: round(float(d[grp == g].min()), 1) for g in ('hand', 'forearm', 'upper arm', 'trunk', 'head', 'legs')}, 'points inside', int((d < -1).sum()))
        for sd in ('left', 'right'): m = np.isin(own, [sd + '_elbow', sd + '_arm']) & (np.linalg.norm(p.V - J[p.j(sd + '_elbow')], axis=1) < .055); log('   ', sd, 'elbow: skin of the other', round(float(d[m].min()), 0), 'mm away')
    return W, out


JOB = {}


def one(a):
    P, k, sd, done, n, st, tight = a; A = JOB['A']; txt = []; A.log = lambda *q: txt.append(' '.join(str(v) for v in q)); Q = A.solve(P, k, sd, done, n, st, tight); return Q[k][0], A.x[k, sd], '\n'.join(txt)


def main(paths, out, pic=None):
    say = lambda *a: print(*a, flush=True); Q = json.load(open(paths)); t = time.time(); os.environ.setdefault('BUILD', 'soldier'); os.environ.setdefault('TWIST', '1'); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = {k: (json.loads(json.dumps(v)) if isinstance(v, dict) else v) for k, v in CFG.items()}
    def merge(a, b):
        for k, v in b.items(): merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else a.__setitem__(k, v)
    merge(c, json.loads(os.environ.get('HUG', '{}'))); t = time.time(); P = meet(p, begin(p, c), c, say); rest = stand.Rest(p, c)
    for me in c['order']: P = rest.solve(P, me, say)
    P = meet(p, P, c, say)
    say(round(time.time() - t), 's'); A = Arms(p, c, say); done = []
    if os.environ.get('ARMS', '1') == '1':
        ROUNDS = int(os.environ.get('ROUNDS', 4)); F0 = {tuple(k.split()): np.array(v) for k, v in json.load(open(os.environ['FROM'])).items()} if 'FROM' in os.environ else {}
        for rnd in range(ROUNDS):
            for two in ((('south', 'left'), ('north', 'left')), (('north', 'right'), ('south', 'right'))):
                JOB['A'] = A; last = rnd == ROUNDS - 1; a = [(P, k, sd, list(done), (30, 14, 14)[min(rnd, 2)], [A.x[k, sd]] if rnd else [F0[k, sd]] if (k, sd) in F0 else None, 2.5 if last else (.4, 1.)[min(rnd, 1)]) for k, sd in two]
                with mp.get_context('fork').Pool(2) as pool: r = pool.map(one, a)
                for (k, sd), (R, x, txt) in zip(two, r): P = dict(P); P[k] = ({**P[k][0], **{n: v for n, v in R.items() if n.startswith(sd) and not any(t in n for t in ('leg', 'knee', 'foot', 'toe', 'eye'))}}, P[k][1]); A.x[k, sd] = x; say(txt); done.append((k, sd)) if (k, sd) not in done else None
            say(round(time.time() - t), 's')
    say(round(time.time() - t), 's'); W, d = check(p, P, c, say); say('angles', hold.angles(p, P)); stand.save(p, P, out); json.dump({f'{a} {b}': v.tolist() for (a, b), v in A.x.items()}, open(out.replace('.npz', '_x.json'), 'w'))
    if pic: hold.picture(pic, {k: (W[k][0],) for k in P}, p, views=((180, 2), (150, 6), (210, 6), (90, 6), (270, 6), (0, 4)), at=(0, 1.12, 0), span=1.42, size=(420, 560))
    say('FINISHED', round(time.time() - t), 's')


if __name__ == '__main__': main(*sys.argv[1:4])
