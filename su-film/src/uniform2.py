"""Summer uniforms of 1953, cut from flat patterns (tailor.py): a herringbone fatigue jacket and trousers for the southern soldier,
a cotton tunic and breeches for the northern one. The trousers are draped first, then the jackets over them, then everything once more
on a mesh twice as fine, where the cloth is a little longer than it needs to be, so it breaks into real creases.
python uniform2.py paths.json hug.npz out.npz [H]"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tailor as W, drape, uniform, body
from tailor import line, curve, mirror, ss, nrm, cKDTree, Piece, Garment

SH = np.array([.176, 1.371, -.013]); ARM = nrm(np.array([.707, -.701, .094]))
WEAR = dict(south=dict(hem=.795, chest=.300, low=.300, neck=1.388, shut=1.285, cuff=.548, bicep=.214, wrist=.140, belt=.965, take=.20, gather=.80, fall=.050, stand=.026, inset=.004, out=1., nk=.080),
            north=dict(hem=.740, chest=.305, low=.330, neck=1.404, shut=1.404, cuff=.552, bicep=.220, wrist=.150, belt=.985, take=.27, gather=.70, fall=.040, stand=.030, inset=.002, out=.8, nk=.072))


def jacket(who, H):
    c = WEAR[who]; hem, w, lo = c['hem'], c['chest'], c['low']; nk, tip, pit = (c['nk'], 1.474), (.224, 1.416), (w, 1.232); r = .165; O = SH + ARM * .040
    sh = line(nk, tip); ahB = curve(tip, (.203, 1.345), (.214, 1.268), pit); ahF = curve(tip, (.190, 1.340), (.202, 1.258), pit); side = curve(pit, ((w + lo) / 2 - .004, (1.232 + hem) / 2), (lo, hem + .0)); q_ = c['nk'] / .084; neckB = curve(mirror([nk])[0], (-.045 * q_, 1.4595), (0, 1.456), (.045 * q_, 1.4595), nk); neckF = curve((0, c['neck']), (.034 * q_, c['neck'] + .008), (.068 * q_, c['neck'] + .045), nk)
    S = np.concatenate([W.spread(q, 60) for q in (sh, ahB, ahF, side)]); S = cKDTree(np.r_[S, S * [-1, 1]])
    def lay(sg):
        def f(V): d = S.query(V)[0]; return np.c_[V, sg * np.minimum(np.sqrt(np.clip(d * (2 * r - np.minimum(d, r)), 0, None)), np.interp(V[:, 1], [1.20, 1.32, 1.40, 1.45, 1.48], [.165, .150, .098, .066, .056])) + np.interp(V[:, 1], [1.2, 1.46], [.018, .008])]
        return f
    back = Piece('back', [('neck', neckB), ('shL', sh), ('ahL', ahB), ('sideL', side), ('hem', line((lo, hem), (-lo, hem))), ('sideR', mirror(side)), ('ahR', mirror(ahB)), ('shR', mirror(sh))], lay(-1), -1)
    q = [('neck', neckF), ('sh', sh), ('ah', ahF), ('side', side), ('hem', line((lo, hem), (0, hem))), ('cf', line((0, hem), (0, c['shut'])))] + ([('lapel', line((0, c['shut']), (0, c['neck'])))] if c['shut'] < c['neck'] else []); fl = Piece('frontL', q, lay(1), 1); fr = Piece('frontR', [(n, mirror(P)) for n, P in q[::-1]], lay(1), 1)
    b, cu, h = c['bicep'], c['cuff'], .102; half = lambda v: np.interp(v, [h, .30, cu], [b, (b + c['wrist']) / 2 + .012, c['wrist']])
    def tube(sg):
        d = ARM * [sg, 1, 1]; o = O * [sg, 1, 1]; up = nrm(np.array([.701 * sg, .707, 0]) - d * (np.array([.701 * sg, .707, 0]) @ d)); fw = np.cross(d, up) * sg; fw = fw * np.sign(fw[2])
        def f(V): u, v = V[:, 0], V[:, 1]; w_ = half(v); a = u / w_ * np.pi; R = w_ / np.pi; return o + d * v[:, None] + (up * np.cos(a)[:, None] + fw * np.sin(a)[:, None]) * R[:, None]
        return f
    capF = curve((0, 0), (.070, .010), (.140, .058), (b, h)); capB = curve((0, 0), (.066, .007), (.136, .050), (b, h)); under = curve((b, h), (half(.30), .30), (c['wrist'], cu)); sl = [('capF', capF), ('unF', under), ('cuff', line((c['wrist'], cu), (-c['wrist'], cu))), ('unB', mirror(under)), ('capB', mirror(capB))]; sL, sR = Piece('sleeveL', sl, tube(1), 1), Piece('sleeveR', sl, tube(-1), -1)
    lb, lf = W.length(neckB), W.length(neckF); st, w2 = c['stand'], c['stand'] + c['fall']; a = lb / 2; e = a + lf; cl = [('bR', line((-e, 0), (-a, 0))), ('bB', line((-a, 0), (a, 0))), ('bL', line((a, 0), (e, 0))), ('endL', line((e, 0), (e + .010 * c['out'], w2))), ('top', line((e + .010 * c['out'], w2), (-e - .010 * c['out'], w2))), ('endR', line((-e - .010 * c['out'], w2), (-e, 0)))]
    roll = lambda V: np.c_[V[:, 0] * 0, V[:, 1] + 1.45, V[:, 0] * 0]      # laid round the neck edge once that is sewn, see below
    collar = Piece('collar', cl, roll, -1); P = [back, fl, fr, sL, sR, collar]; seams = [(('back', 'shL'), ('frontL', 'sh'), False), (('back', 'shR'), ('frontR', 'sh'), False), (('back', 'sideL'), ('frontL', 'side'), False), (('back', 'sideR'), ('frontR', 'side'), False), (('frontL', 'cf'), ('frontR', 'cf'), True)]
    seams += [(('frontL', 'ah'), ('sleeveL', 'capF'), False), (('back', 'ahL'), ('sleeveL', 'capB'), True), (('sleeveL', 'unF'), ('sleeveL', 'unB'), True), (('frontR', 'ah'), ('sleeveR', 'capF'), True), (('back', 'ahR'), ('sleeveR', 'capB'), False), (('sleeveR', 'unF'), ('sleeveR', 'unB'), True), (('collar', 'bB'), ('back', 'neck'), True), (('collar', 'bL'), ('frontL', 'neck'), True), (('collar', 'bR'), ('frontR', 'neck'), True)]
    def scale(nm, x, y):
        if nm in ('back', 'frontL', 'frontR'): return 1 - c['take'] * np.exp(-((y - c['belt']) / .022) ** 4), np.ones_like(y)
        if nm.startswith('sleeve'): return 1 - (1 - c['gather']) * ss(cu - .062, cu - .050, y), np.ones_like(y)
        return np.ones_like(y), np.ones_like(y)
    g = Garment(P, seams, H, scale); vb = g.vp == g.names.index('collar'); own = np.zeros(g.n, bool); own[np.unique(g.T[g.pid == g.names.index('collar')])] = True; R = np.concatenate([g.look['collar', k][:-1 if k != 'bL' else None] for k in ('bR', 'bB', 'bL')]); u = np.concatenate([np.linspace(-e, -a, len(g.look['collar', 'bR']))[:-1], np.linspace(-a, a, len(g.look['collar', 'bB']))[:-1], np.linspace(a, e, len(g.look['collar', 'bL']))]); src = {}
    for (n1, e1) in (('back', 'neck'), ('frontL', 'neck'), ('frontR', 'neck')): pass
    # where the neck edge lies before the collar pulled it about: take it from the flat pieces
    Q = np.array([[*g.P[i], 0.] for i in R]); lay3 = {}; pcs = {q.name: q for q in P}
    def edge3(nm, rev): B = W.spread(dict(pcs[nm].edges)['neck'], 80); X = pcs[nm].place(B); return X[::-1] if rev else X
    ring = np.concatenate([edge3('frontR', False)[:-1] if np.linalg.norm(edge3('frontR', False)[-1] - edge3('back', False)[0]) < np.linalg.norm(edge3('frontR', False)[0] - edge3('back', False)[0]) else edge3('frontR', True)[:-1], edge3('back', False)]); last = edge3('frontL', False); last = last if np.linalg.norm(last[0] - ring[-1]) < np.linalg.norm(last[-1] - ring[-1]) else last[::-1]; ring = np.r_[ring, last[1:]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]; l = l / l[-1] * 2 * e - e; at_ = lambda x: np.stack([np.interp(x, l, ring[:, k]) for k in range(3)], 1)
    ids = np.nonzero(own)[0]; f = g.pid == g.names.index('collar'); c2 = np.zeros((g.n, 2)); c2[g.T[f].ravel()] = g.cuv[f].reshape(-1, 2); x, v = c2[ids, 0], c2[ids, 1]; sg = np.sign(at_(np.array([e * .5]))[0, 0]) * np.sign(ring[-1][0] - ring[0][0] + 1e-9); b = at_(x); cen = np.array([0, 0, .012]); o = b - cen; o[:, 1] = 0; o = nrm(o); up = nrm(np.array([0, 1., 0]) - .22 * o); st = c['stand']; f_ = np.maximum(v - st, 0); X = b + up * np.minimum(v, st)[:, None] + o * (.0060 * ss(0, .006, f_) + .42 * f_)[:, None] - np.array([0, 1., 0]) * (f_ * .88)[:, None]; g.X0[ids] = X
    def stiff(nm, x, y):
        if nm == 'collar': return np.where(np.abs(y - c['stand']) < .007, .012, .004)
        if nm.startswith('sleeve'): return np.where(y > c['cuff'] - .052, .03, 1.)
        if nm.startswith('front'): return np.where(np.abs(x) < .040, .10, np.where(y < c['hem'] + .022, .15, 1.))
        return np.where(y < c['hem'] + .022, .15, 1.)
    g.stiff = stiff; return g


LEG = np.array([[.90, .100, .013], [.78, .108, .010], [.68, .108, .017], [.54, .119, .004], [.42, .142, -.026], [.28, .157, -.046], [.12, .168, -.050], [.0, .172, -.050]])[::-1]


def trousers(who, H):
    """Front and back leg, wide at the seat and thigh. The southerner's are bloused into his boots, the northerner's gathered under his puttees."""
    n = who == 'north'; hem = .255 if n else .120; top = 1.030; cr = .800
    fr = [('crotch', curve((.0, top), (.001, .94), (-.002, .865), (-.018, .820), (-.046, cr))), ('in', curve((-.046, cr), (-.016, .640), (.004, .470), (.012 if not n else .006, hem))), ('hem', line((.012 if not n else .006, hem), (.232, hem))), ('side', curve((.232, hem), (.246, .470), (.284, .760), (.282, .880), (.246, .985), (.232, top))), ('waist', line((.232, top), (0, top)))]
    bk = [('crotch', curve((.018, top + .030), (.006, .950), (-.008, .880), (-.044, .826), (-.100, cr - .004))), ('in', curve((-.100, cr - .004), (-.052, .640), (-.028, .470), (-.022 if not n else -.026, hem))), ('hem', line((-.022 if not n else -.026, hem), (.250, hem))), ('side', curve((.250, hem), (.270, .470), (.306, .760), (.304, .880), (.262, .985), (.246, top))), ('waist', line((.246, top), (.018, top + .030)))]
    def wrap(E, z_, sg):
        B = np.concatenate([W.spread(P, 80) for e, P in E if e in ('crotch', 'in')]); A = np.concatenate([W.spread(P, 80) for e, P in E if e == 'side']); A = A[np.argsort(A[:, 1])]; B = B[np.argsort(B[:, 1])]
        def f(V):
            x, y = V[:, 0] * sg, V[:, 1]; xi, xo = np.interp(y, B[:, 1], B[:, 0]), np.interp(y, A[:, 1], A[:, 0]); t = np.clip((x - xi) / (xo - xi), 0, 1); g = np.interp(y, [.0, .28, .47, .80], [.46, .47, .55, .77]); r = g / 2 / np.pi; a = (t - .5) * np.pi; ax, az = np.interp(y, LEG[:, 0], LEG[:, 1]), np.interp(y, LEG[:, 0], LEG[:, 2]); L = np.c_[ax + r * np.sin(a), y, az + z_ * r * np.cos(a)]
            q = np.clip(x / xo, -.1, 1) * np.pi / 2; k = ss(.90, 1.02, y); aa, bb, zc = .208 * (1 - k) + .182 * k, .166 * (1 - k) + .140 * k, .010 * (1 - k) + .045 * k; Pv = np.c_[aa * np.sin(q), y, zc + z_ * bb * np.cos(q)]; m = ss(.795, .87, y)[:, None]; R = L * (1 - m) + Pv * m; return R * [sg, 1, 1]
        return f
    M = lambda E: [(e, mirror(P)) for e, P in E[::-1]]; P = [Piece('fL', fr, wrap(fr, 1, 1), 1), Piece('fR', M(fr), wrap(fr, 1, -1), 1), Piece('bL', bk, wrap(bk, -1, 1), -1), Piece('bR', M(bk), wrap(bk, -1, -1), -1)]
    seams = [(('fL', 'crotch'), ('fR', 'crotch'), True), (('bL', 'crotch'), ('bR', 'crotch'), True)] + [((f'f{q}', e), (f'b{q}', e), False) for q in 'LR' for e in ('in', 'side')]
    def scale(nm, x, y): return 1 - .125 * ss(top - .045, top - .035, y) - (.31 * (1 - ss(.330, .352, y)) if n else .50 * (1 - ss(.158, .176, y))), np.ones_like(y)
    return Garment(P, seams, H, scale)


class Touch(uniform.Skins):
    """Real skin of both men, and any cloth that already lies on them (layers: positions per frame, triangles, whose)."""
    def __init__(s, p, n, m, own=.0050, oth=.0075, layers=()): super().__init__(p, n, m); s.own = np.full(len(s.arm), own); s.oth = np.where(s.hand | p.isHead, .0045, oth); s.layers = layers
    def step(s, B, L, a, b):
        s.pose(B[a][0], B[b][0], B[a][1], B[b][1]); s.L = [(x[a], x[b], T) for x, T in L]; s.lid = []
        for o in range(2):                                          # the other's arms, hands and head as a lid over this one's own skin
            ov = np.nonzero(s.arm | s.p.isHead)[0]; V, n_ = s.V1[o], s.N1[o]; P1, P0 = s.V1[1 - o][ov], s.V0[1 - o][ov]; d, i = cKDTree(V).query(P1, distance_upper_bound=.10); q = np.isfinite(d); i = i[q]; P1, P0 = P1[q], P0[q]; h1 = ((P1 - V[i]) * n_[i]).sum(1); h0 = ((P0 - s.V0[o][i]) * s.N0[o][i]).sum(1); k = (h1 > .55 * d[q]) & (h1 > 0); s.lid.append((cKDTree(V[i[k]]), h0[k], h1[k]) if k.sum() > 8 else None)
    def under(s, a, X, Q, N, M, th):
        """A hand laid on a back presses the cloth against it. It never slips below: the cloth stays between the two skins."""
        q, n_, m_, t_ = np.zeros((len(X), 1, 3)), np.zeros((len(X), 1, 3)), np.zeros((len(X), 1, 3)), np.zeros((len(X), 1))
        for o in range(2):
            if s.lid[o] is None: continue
            r = np.nonzero(s.first == (o == 0))[0]; k = np.array([2 * o, 2 * o + 1]); d = np.where(th[r][:, k] > 0, np.linalg.norm(X[r, None] - Q[r][:, k], axis=2), 9.); c = k[d.argmin(1)]; ok = d.min(1) < .054; r, c = r[ok], c[ok]; f, n = Q[r, c], N[r, c]; tr, h0, h1 = s.lid[o]; e, j = tr.query(f, k=10, distance_upper_bound=.0095, workers=2); g = np.isfinite(e); hh = np.where(g, np.append(h0 * (1 - a) + h1 * a, 9.)[np.where(g, j, len(h0))], 9.); lo = hh.min(1); x = ((X[r] - f) * n).sum(1); ok = (lo < .085) & (x < lo + .034) & (x > 0); r, c, f, n, lo = r[ok], c[ok], f[ok], n[ok], lo[ok]; q[r, 0] = f + n * lo[:, None]; n_[r, 0] = -n; m_[r, 0] = M[r, c]; t_[r, 0] = np.clip(lo - .0040, .0004, .0046); z = 2 * (1 - o); th[r, z] = 0; th[r, z + 1] = np.where(np.linalg.norm(X[r] - Q[r, z + 1], axis=1) < .03, 0, th[r, z + 1])
        return np.concatenate([Q, q], 1), np.concatenate([N, n_], 1), np.concatenate([M, m_], 1), np.concatenate([th, t_], 1)
    def __call__(s, a, X):
        Q, N, M, th = super().__call__(a, X); Q, N, M, th = s.under(a, X, Q, N, M, th)
        for x0, x1, T in s.L:
            V = x0 * (1 - a) + x1 * a; f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); nn = nrm(np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), minlength=len(V)) for k in range(3)], 1)); d, i = cKDTree(V).query(X, distance_upper_bound=.045, workers=2); ok = np.nonzero(np.isfinite(d))[0]; j = i[ok]; q, n_, m_, t_ = np.zeros((len(X), 1, 3)), np.zeros((len(X), 1, 3)), np.zeros((len(X), 1, 3)), np.zeros((len(X), 1)); q[ok, 0] = V[j]; n_[ok, 0] = nn[j]; m_[ok, 0] = x1[j] - x0[j]; t_[ok, 0] = .0040; Q, N, M, th = np.concatenate([Q, q], 1), np.concatenate([N, n_], 1), np.concatenate([M, m_], 1), np.concatenate([th, t_], 1)
        return Q, N, M, th


class Ground:
    """The mud they kneel in, as a height over the pair's common frame: it meets every knee and every toe where the pose puts them."""
    def __init__(s, p, H):
        from scipy.interpolate import RBFInterpolator as R
        P = []; own = p.own; lg = np.array([any(t in n for t in ('leg', 'knee', 'foot', 'toe')) for n in own]); s.legs = np.concatenate([H[k + '_V'][lg] for k in ('south', 'north')])
        for k in ('south', 'north'):
            V = H[k + '_V']
            for sd in ('left', 'right'):
                kn, ft, tb = p.wc[p.j(sd + '_knee')] + p.wc[p.j(sd + '_leg')] > .5, p.wc[p.j(sd + '_foot')] > .5, p.wc[p.j(sd + '_toe_base')] > .4
                heel = (p.own == sd + '_foot') & (p.V[:, 1] < .05); up = V[kn][:, 1].min() - V[tb][:, 1].min() > .2
                for q in ((heel, tb) if up else (kn, tb)): v = V[q]; i = v[:, 1].argmin(); P.append(v[i])                       # standing: heels and toes; kneeling: knees and toes
        s.at = np.array(P); c = s.at.mean(0); out = [[c[0] + 1.3 * np.cos(a), np.nan, c[2] + 1.3 * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]; o = np.array(out); A = np.c_[s.at[:, [0, 2]], np.ones(len(s.at))]; w = np.linalg.lstsq(np.r_[A, .8 * np.diag([1, 1, 0.])], np.r_[s.at[:, 1], 0, 0, 0], rcond=None)[0]; o[:, 1] = o[:, [0, 2]] @ w[:2] + w[2]; q = np.r_[s.at, o]; s.f = R(q[:, [0, 2]], q[:, 1], kernel='thin_plate_spline', smoothing=1e-5)
    def __call__(s, x, z): x, z = np.asarray(x, float), np.asarray(z, float); return s.f(np.c_[x.ravel(), z.ravel()]).reshape(x.shape)
    def grid(s, drop=.012, lo=-1.6, step=.02, n=161):
        g = lo + step * np.arange(n); X, Z_ = np.meshgrid(g, g); G = s(X, Z_); V = s.legs; i = np.round((V[:, [0, 2]] - lo) / step).astype(int); low = np.full(G.shape, 9.)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): np.minimum.at(low, (i[:, 1] + a, i[:, 0] + b), V[:, 1])
        return np.minimum(G, low) - drop, lo, lo, step


TURN = np.diag([-1., 1., -1.]); FLOOR = (np.full((2, 2), 0.), -50., -50., 100.); E6, E2 = np.zeros((0, 6)), np.zeros((0, 2))


def drape_pair(p, B, G, X, layers=(), sub=30, pre=16, rest=24, log=print, own=.005, bend=5., floor=FLOOR, settle=(35, 50), belt=None, seq=None, **kw):
    """Both men's garments of one kind through the whole movement; returns the positions of every frame."""
    c = W.Sewn(X, G, bend=bend, **kw); K = Touch(p, G[0].n, G[1].n, own); t0 = time.time(); film = []; lay = [(x, T) for x, T in layers]
    K.step(B, lay, 0, 0)
    up = None
    if belt is not None: up = np.concatenate([b + a for b, a in zip(belt, c.at[:-1])]); y0 = c.X[up][:, 1].copy()                       # someone holds the waistband up until the belt is closed
    def hold():
        if up is None: return None
        q = c.X[up].copy(); q[:, 1] = y0; return up, q, 40.
    for k in range(pre): c.frame(E6, E6, E2, sub=sub, drag=6. if k < pre * .6 else 2.5, floor=FLOOR, selfc=k > pre * .5, skin=K, goal=hold())
    film.append(c.X.astype(np.float32).copy()); held = lambda k: None
    if belt is not None:
        ids = np.concatenate([b + a for b, a in zip(belt, c.at[:-1])]); who = np.repeat([0, 1], [len(b) for b in belt]); hip = p.j('hips'); fr = [[seq[w][k][0][hip] for w in ('south', 'north')] for k in range(len(B))]; og = [[seq[w][k][1][hip] for w in ('south', 'north')] for k in range(len(B))]; loc = np.stack([(c.X[i] - og[0][w]) @ fr[0][w] for i, w in zip(ids, who)]); held = lambda k: (ids, np.stack([og[k][w] + fr[k][w] @ l for l, w in zip(loc, who)]), 40.)
    sink = lambda k: (floor[0] - .5 * (1 - float(ss(settle[0], settle[1], k))), *floor[1:])
    for k in range(1, len(B)): K.step(B, lay, k - 1, k); c.frame(E6, E6, E2, sub=sub, drag=1.6, floor=sink(k), skin=K, goal=held(k)); film.append(c.X.astype(np.float32).copy())
    K.step(B, lay, len(B) - 1, len(B) - 1)
    for k in range(rest): c.frame(E6, E6, E2, sub=sub, drag=1.6 if k < rest * .6 else 4., floor=floor, skin=K, goal=held(len(B) - 1))
    log(f'{c.at[-1]} vertices, {len(B) + pre + rest} frames, {time.time() - t0:.0f} s'); film[-1] = c.X.astype(np.float32).copy(); return c.X, film


def refine(p, B, G, X, layers=(), frames=30, sub=30, log=print, rough=.012, own=.005, bend=3., thick=.0026, floor=FLOOR, belt=None, **kw):
    """The same garments on a mesh twice as fine, bodies at rest."""
    F = [g.finer() for g in G]; at = np.cumsum([0] + [g.n for g in G]); Y = np.concatenate([f.lift(X[at[k]:at[k + 1]]) for k, f in enumerate(F)]); at = np.cumsum([0] + [f.n for f in F]); c = W.Sewn(Y, F, bend=bend, thick=thick, rough=rough, **kw); K = Touch(p, F[0].n, F[1].n, own); e = len(B) - 1; K.step(B, [(x, T) for x, T in layers], e, e); t0 = time.time(); goal = None
    if belt is not None: i = np.concatenate([waist(f) + a for f, a in zip(F, at)]); goal = (i, Y[i].copy(), 40.)
    for k in range(frames): c.frame(E6, E6, E2, sub=sub, drag=3. if k < frames * .7 else 8., floor=floor, skin=K, look=15, goal=goal)
    log(f'fine: {c.at[-1]} vertices, {frames} frames, {time.time() - t0:.0f} s'); return c.X, F


def waist(g, top=1.030):
    """Vertices of the trousers' waistband."""
    y = np.where(np.isin(g.vp, [g.names.index('bL'), g.names.index('bR')]), g.P[:, 1] - .030 * np.clip(1 - np.abs(g.P[:, 0]) / .24, 0, 1), g.P[:, 1]); return np.nonzero(y > top - .030)[0]


def stretch(g, x): (e, l), _ = g.rest(); q = np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1) / l; return np.percentile(q, [1, 50, 99]).round(3).tolist()


if __name__ == '__main__':
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[2]); h = float(sys.argv[4]) if len(sys.argv) > 4 else .0115; two = object.__new__(uniform.Two); two.p = p; two.J = {'south': 0, 'north': 0}; seq = two.moves(H); B = two.bodies(seq); say('bodies', len(B)); start = lambda g, k: (g.X0 + [0, 0, -.30]) @ (TURN if k else np.eye(3)); T = [trousers(k, h) for k in ('south', 'north')]; J = [jacket(k, h) for k in ('south', 'north')]; say('cut', [(g.n, len(g.T)) for g in T + J]); gr = Ground(p, H); fl = gr.grid(); say('ground at knees and toes', gr.at.round(3).tolist())
    import pickle; old = pickle.load(open(sys.argv[5], 'rb')) if len(sys.argv) > 5 else None                            # trousers of an earlier run
    X, ft = (old['X'], old['ft']) if old else drape_pair(p, B, T, np.r_[start(T[0], 0), start(T[1], 1)], log=say, floor=fl, belt=[waist(g) for g in T], seq=seq); n = T[0].n; say('trousers stretch', stretch(T[0], X[:n]), stretch(T[1], X[n:])); lay = [([f[:n] for f in ft], T[0].T), ([f[n:] for f in ft], T[1].T)]; np.savez(sys.argv[3].replace('.npz', '_t.npz'), X=X)
    Y, fj = drape_pair(p, B, J, np.r_[start(J[0], 0), start(J[1], 1)], lay, log=say, floor=fl); m = J[0].n; say('jackets stretch', stretch(J[0], Y[:m]), stretch(J[1], Y[m:])); pickle.dump(dict(X=X, Y=Y, T=T and [(g.T, g.cuv, g.pid, g.names) for g in T], J=[(g.T, g.cuv, g.pid, g.names) for g in J], n=n, m=m, seqG={k: np.array([r[0] for r in seq[k]], np.float32) for k in seq}, seqo={k: np.array([r[1] for r in seq[k]], np.float32) for k in seq}, ft=[f for f in ft], fj=[f for f in fj]), open(sys.argv[3].replace('.npz', '_coarse.pkl'), 'wb')); say('done coarse')
