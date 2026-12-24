"""The two soldiers' jackets, cut and sewn like the coat in tunic.py but short, then settled on the embracing pair: each man's
arms, chest and back push into the other's cloth. python uniform.py paths.json out.npz"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, drape, tunic, pair
from tunic import bez, nrm, ss
from perf_fit import rodr, rlog

CUT = dict(south=dict(hem=.760, w0=.285, w1=.318, belt=.940, squeeze=.16, sleeve=.071, collar=1.488),          # field jacket, drawn in at the waist by a cord
           north=dict(hem=.700, w0=.290, w1=.345, belt=.985, squeeze=.26, sleeve=.074, collar=1.500))         # quilted tunic with a leather belt


def outline(c):
    S, W = np.array([.176, 1.371]), np.array([.176, 1.371]) + np.array([.70, -.714]) * .548; d = nrm(W - S); n = np.array([-d[1], d[0]]); up, lo = W + n * c['sleeve'], W - n * c['sleeve']; P, seam = [], []
    def add(q, s): q = np.asarray(q, float); P.extend(q[:-1].tolist()); seam.extend([s] * (len(q) - 1))
    k = c['collar']; add([(0, k - .006), (.098, k)], 0); add(bez((.098, k), (.104, 1.446), (.205, 1.428)), 1); add(bez((.205, 1.428), (.290, 1.400), S + d * .16 + n * .112), 1); add([S + d * .16 + n * .112, up], 1)
    add([up, lo], 0); a = np.array([c['w0'] + .012, 1.095]); add([lo, a + (lo - a) * .30], 1); add(bez(a + (lo - a) * .30, a, (c['w0'], 1.02)), 1); h = c['hem']; add([(c['w0'], 1.02), (c['w1'], h + .03)], 1); add(bez((c['w1'], h + .03), (.20, h), (0, h)), 0); P.append([0, h]); return np.array(P), np.array(seam)


class Jacket(tunic.Tunic):
    def __init__(s, p, who): s.c = CUT[who]; s.BELT, s.W = s.c['belt'], .020; keep = tunic.outline; tunic.outline = lambda: outline(s.c); super().__init__(p); tunic.outline = keep

    def lengths(s, E, kind):
        a, b = s.P[E[:, 0]], s.P[E[:, 1]]; d = a - b; y = (a[:, 1] + b[:, 1]) / 2; k = 1 - s.c['squeeze'] * np.exp(-((y - s.BELT) / s.W) ** 4) * (np.abs(a[:, 0]) < .33) - .10 * ss(s.c['collar'] - .025, s.c['collar'], y) * (np.abs(a[:, 0]) < .13); far = np.hypot(a[:, 0] - .176, a[:, 1] - 1.371); cuff = ss(.520, .545, np.hypot(np.abs(a[:, 0]) - .176, a[:, 1] - 1.371)) * (np.abs(a[:, 0]) > .40); n = np.array([.714, .70]); q = np.stack([np.abs(a[:, 0]) - np.abs(b[:, 0]), a[:, 1] - b[:, 1]], 1) @ n; L2 = (d[:, 0] * k) ** 2 + d[:, 1] ** 2 - cuff * q * q * .30; x = s.side[E[:, 0]] * s.side[E[:, 1]] < 0; da, db = s.pat['ds'][E[:, 0]], s.pat['ds'][E[:, 1]]; L = np.sqrt(np.maximum(L2, 1e-7) + np.where(x, 4 * da * db, 0)); return np.maximum(L, .001), np.ones(len(E), bool)



def slerp(A, B, t): return A @ rodr(rlog(A.T @ B) * t + 1e-12)


OPEN = dict(south=dict(left=(.46, .66, .40, .60), right=(.46, .66, .40, .60), lag=.35, hold=.0), north=dict(left=(.50, 1.05, .36, .60), right=(.50, 1.02, .36, .60), lag=.35, hold=.0))


def upright(p, R, root):
    """How much higher the shoulders are than those of the two men on their knees, whose open arms the numbers above describe."""
    G, o = p.fk(R, root); return max(0., float(o[p.j('left_arm')][1] + o[p.j('right_arm')][1]) / 2 - .98) if min(o[p.j('left_knee')][1], o[p.j('right_knee')][1]) > .25 else 0.


def approach(p, who, R1, r1, n=(22, 14, 26), apart=.30, op=None):
    """On his knees, arms open; they come together; the arms reach past the other's body, close, and only then do the hands settle.
    op: wrist (sideways, height, forward) and elbow height of the open arms; lag: how much later the elbows bend than the shoulders."""
    from acts import place; op = op or OPEN[who]; Ro = dict(R1); north = who == 'north'; dy = upright(p, R1, r1)
    for sd in ('left', 'right'): q = 1. if sd == 'left' else -1.; x, y, z, e = op[sd]; Ro = place(p, Ro, r1, sd, np.array([x * q, y + dy, z]), np.array([.95 * q, e + dy, -.10]), np.array([-.10 * q, .20 if north else .05, 1.]), np.array([.9 * q, .3, 0.]), local=False)
    I = {k: np.eye(3) for k in p.names}; ro = r1 + [0, 0, -apart]; r0 = np.array([0, 0, -apart]); out = []; L = op['lag']; ez_ = lambda t, a, b: float(ss(a, b, t)); mixR = lambda A, B, f: {k: slerp(A.get(k, np.eye(3)), B.get(k, np.eye(3)), f(k)) for k in p.names}; late = lambda k: any(q in k for q in ('elbow', 'hand'))
    for t in np.linspace(0, 1, n[0]): out.append((mixR(I, Ro, lambda k: ez_(t, 0, 1)), r0 * (1 - ez_(t, 0, 1)) + ro * ez_(t, 0, 1)))
    for t in np.linspace(0, 1, n[1])[1:]: out.append((Ro, ro * (1 - ez_(t, 0, 1)) + r1 * ez_(t, 0, 1)))
    for t in np.linspace(0, 1, n[2])[1:]: out.append((mixR(Ro, R1, lambda k: ez_(t, L, 1) if late(k) else ez_(t, op['hold'], 1 - L * .6)), r1))
    return out


class Skins:
    """The real skin of both men through a frame, seen from every vertex of both jackets: own arms, own trunk, the other's arms, the other's trunk."""
    def __init__(s, p, n, m):
        own = p.own; s.p = p; s.arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own]) & ~p.isHead; s.hand = np.array(['hand' in q for q in own]); s.ids = np.nonzero(s.arm)[0], np.nonzero(~s.arm)[0]; leg = np.array([any(t in q for t in ('leg', 'knee', 'hips')) for q in own]); s.own = np.where(leg, .012, np.where(s.arm, .0055, .0062)); s.oth = np.where(s.hand | p.isHead, .0045, .0110); s.first = np.arange(n + m) < n; s.gap = 1.
    def pose(s, V0, V1, N0, N1): s.V0, s.V1, s.N0, s.N1 = V0, V1, N0, N1
    def __call__(s, a, X):
        Q, N, M, th = np.zeros((len(X), 4, 3)), np.zeros((len(X), 4, 3)), np.zeros((len(X), 4, 3)), np.zeros((len(X), 4))
        for b in range(2):
            V = s.V0[b] * (1 - a) + s.V1[b] * a; nn = s.N0[b] * (1 - a) + s.N1[b] * a
            for c, ids in enumerate(s.ids):
                d, i = tunic.cKDTree(V[ids]).query(X, distance_upper_bound=.055, workers=2); ok = np.nonzero(np.isfinite(d))[0]; j = ids[i[ok]]; k = 2 * b + c; Q[ok, k] = V[j]; N[ok, k] = nrm(nn[j]); M[ok, k] = s.V1[b][j] - s.V0[b][j]; mine = s.first[ok] == (b == 0); th[ok, k] = np.where(mine, s.own[j], s.oth[j]) * s.gap
        return Q, N, M, th


class Two:
    """Both jackets in one solver: they touch, press and rub on each other as well as on the real skin of both men."""
    def __init__(s, p): s.p = p; s.J = {k: Jacket(p, k) for k in ('south', 'north')}; s.n, s.m = len(s.J['south'].P), len(s.J['north'].P)
    def lengths(s, E, kind):
        a = E[:, 0] < s.n; L = np.empty(len(E)); L[a] = s.J['south'].lengths(E[a], kind)[0]; L[~a] = s.J['north'].lengths(E[~a] - s.n, kind)[0]; return L, np.ones(len(E), bool)
    def moves(s, H, n=(22, 14, 26)):
        """Global rotations and joints of both men, frame by frame, in the common frame."""
        T = np.diag([-1., 1., -1.]); seq = {}
        for k in s.J: q = [s.p.fk(*a) for a in approach(s.p, k, {n_: r for n_, r in zip(s.p.names, H[k + '_R'])}, H[k + '_root'], n, op=json.loads(str(H['open']))[k] if 'open' in H else None)]; seq[k] = [(np.einsum('ij,njk->nik', T, G), o @ T) for G, o in q] if k == 'north' else q
        return seq
    def bodies(s, seq):
        import headmesh as hm; out = []
        for a, b in zip(seq['south'], seq['north']): V = [s.p.verts(*a), s.p.verts(*b)]; out.append((V, [hm.normals(v, s.p.quads) for v in V]))
        return out
    def path(s, B, log=print, step=3):
        """Do the arms pass through the other man on their way round him?"""
        import hug; arm = np.nonzero(Skins(s.p, 1, 1).arm)[0][::4]; worst = []
        for k in range(0, len(B), step):
            V, N = B[k]; r = []
            for a in (0, 1): d = hug.Field.exact(V[1 - a][::2], N[1 - a][::2], V[a][arm]) * 1000; r.append(d.min())
            worst.append((k, round(r[0], 1), round(r[1], 1)))
        log('closest approach of the arms to the other man, mm (frame, south, north):', [w for w in worst if min(w[1:]) < 15]); return worst
    def run(s, B, sub=36, rest=26, start=None, stop=None, log=print, film=None):
        p = s.p; T = np.diag([-1., 1., -1.]); x0 = s.J['south'].X0 + [0, 0, -.30]; x1 = (s.J['north'].X0 + [0, 0, -.30]) @ T; F = np.r_[s.J['south'].T, s.J['north'].T + s.n]; UV = np.r_[s.J['south'].UV, s.J['north'].UV + [0, 0, 10.]]; lg = np.r_[s.J['south'].long, s.J['north'].long + s.n]; c = drape.Cloth(np.r_[x0, x1], F, UV, gsm=430., bend=((1, 1.5),), thick=.005, long_=lg, long_c=70., cut=s.lengths); fl = (np.full((2, 2), 0.), -50., -50., 100.); t0 = time.time(); film = []; E, Z0 = np.zeros((0, 6)), np.zeros((0, 2)); K = Skins(p, s.n, s.m); K.pose(B[0][0], B[0][0], B[0][1], B[0][1])
        for k in range(8): c.frame(E, E, Z0, sub=sub, drag=3., floor=fl, selfc=False, skin=K)
        for k in range(1, len(B)):
            K.pose(B[k - 1][0], B[k][0], B[k - 1][1], B[k][1]); c.frame(E, E, Z0, sub=sub, drag=1.4, floor=fl, skin=K); film.append(c.X.astype(np.float32).copy()); (k % 10 == 0) and log('frame', k, round(time.time() - t0), 's')
        K.pose(B[-1][0], B[-1][0], B[-1][1], B[-1][1])
        for k in range(rest): c.frame(E, E, Z0, sub=sub, drag=1.4 if k < rest * .6 else 3., floor=fl, skin=K); film.append(c.X.astype(np.float32).copy())
        log('settled', round(time.time() - t0), 's'); return c.X, np.array(film)


def against(P, X, T, reach=.03):
    """How far points lie below a cloth surface (mm, positive = pierced)."""
    n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; n = nrm(n); d, i = tunic.cKDTree(X).query(P); h = np.einsum('ij,ij->i', P - X[i], n[i]); return np.where(d < reach, -h * 1000, -99.)


if __name__ == '__main__':
    import hug, headmesh as hm
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[2]); t = Two(p); say('cloth', t.n, '+', t.m, 'vertices'); seq = t.moves(H); B = t.bodies(seq); say('bodies', len(B)); t.path(B, say)
    if sys.argv[3] == 'path': sys.exit()
    X, film = t.run(B, log=say); out = {}; own = p.own; hand = np.array(['hand' in n for n in own]); n = t.n
    for q, (k, o, sl) in enumerate((('south', 'north', slice(0, n)), ('north', 'south', slice(n, None)))):
        J = t.J[k]; x = X[sl]; e = drape.edges_of(J.T); L = np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1) / J.lengths(e, 'edge')[0]; hp = against(H[o + '_V'][hand], x, J.T); bd = hug.Field.exact(H[k + '_V'], hm.normals(H[k + '_V'], p.quads), x) * 1000; say(k, 'stretch 1/50/99%', np.percentile(L, [1, 50, 99]).round(3), f'  own body: {int((bd < 0).sum())} of {len(x)} vertices inside', f"  {o}'s hands: {int((hp > 1).sum())} of {int(hand.sum())} skin points below this cloth, deepest {max(0, hp.max()):.1f} mm"); out |= {k + '_X': x, k + '_film': film[:, sl], k + '_T': J.T, k + '_uv': J.pat['cuv'], k + '_P': J.P, k + '_side': J.side, k + '_V': H[k + '_V'], k + '_G': H[k + '_G'], k + '_o': H[k + '_o'], k + '_seqG': np.array([r[0] for r in seq[k]], np.float32), k + '_seqo': np.array([r[1] for r in seq[k]], np.float32)}
    np.savez(sys.argv[3], **out)
