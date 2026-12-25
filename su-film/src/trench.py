"""The broken trench beside the shell hole: two clay walls higher than a man, sandbags, duckboards, what a company left standing about,
an overcast noon. Two soldiers stand in it and hold each other. python trench.py -- '{"shot": ...}'
World: metres, z up. The trench runs along its own axis t (s is across, to the right); the camera stands in it looking along +y."""
import bpy, os, sys, json, math, time, glob, numba, numpy as np, cv2
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, fields as F, earth as E
from actor import G, nodes, mesh_obj, set_attr
from scene2 import Set, hdri, sunaz, A, R0, ss, rad, SUNAZ
from scene3 import prop, photo, grey, stump_mesh, charred, card, wire
TEX = A + '/polyhaven/tex'
E.SIZE.update(excavated_soil_wall=2.0, brown_mud_leaves_01=2.0)
fbm = lambda P, w, o=4, s=0, g=.5: E.fbm(P, w, o, s, g)
n1 = lambda t, w, s=0, o=3: E.fbm(np.c_[np.ravel(t), np.zeros(np.size(t)), np.zeros(np.size(t))], w, o, s).reshape(np.shape(t))


@numba.njit(cache=True, fastmath=True, parallel=True)
def _clods(x, y, size, seed, round_, out):
    """Broken clay: every clod is a tilted facet at its own depth, neighbours meet in a crack. Height in units of the clod size."""
    def h(i, j, k): q = np.sin(i * 127.1 + j * 311.7 + k * 74.7 + seed * 19.19) * 43758.5453; return q - np.floor(q)
    for n in numba.prange(x.size):
        u, v = x[n] / size, y[n] / size; iu, iv = int(np.floor(u)), int(np.floor(v)); d1 = d2 = 9e9; a1 = a2 = 0.
        for i in range(iu - 1, iu + 2):
            for j in range(iv - 1, iv + 2):
                su, sv = i + .1 + .8 * h(i, j, 1), j + .1 + .8 * h(i, j, 2); du, dv = u - su, v - sv; w = .55 + .9 * h(i, j, 6); d = (du * du + dv * dv) * w; z = (h(i, j, 3) - .5) * .9 + du * (h(i, j, 4) - .5) * 1.5 + dv * (h(i, j, 5) - .5) * 1.5
                if d < d1: d2, a2 = d1, a1; d1, a1 = d, z
                elif d < d2: d2, a2 = d, z
        e = np.sqrt(d2) - np.sqrt(d1); b = min(1., e / round_); b = b * b * (3 - 2 * b); out[n] = a1 * (.5 + .5 * b) + a2 * (.5 - .5 * b) - .30 * (1 - b)
    return out


def clods(x, y, size, seed=0, round_=.16): x, y = np.ascontiguousarray(x, np.float64), np.ascontiguousarray(y, np.float64); return _clods(x, y, float(size), float(seed), float(round_), np.empty(len(x)))


class Trench:
    """Cross-section as a function of (u, t): u runs over the old surface on the left, down the wall, over the floor, up the right wall and out."""
    AX = 6.7

    def __init__(s, c):
        s.c = c; s.a = rad(c.get('axis', s.AX)); s.depth = c.get('depth', 1.74); s.end = c.get('end', 6.6); s.K = np.array([0., 5.2, 5.45, 7.15, 7.35, 9.35, 9.55, 11.25, 11.5, 16.7])          # knots along u: outer left, lip, wall, corner, floor, corner, wall, lip, outer right
        s.wl, s.wr, s.batter = c.get('left', 1.02), c.get('right', 1.10), c.get('batter', .20)
    def world(s, x, t): return x * math.cos(s.a) + t * math.sin(s.a), -x * math.sin(s.a) + t * math.cos(s.a)
    def local(s, X, Y): return X * math.cos(s.a) - Y * math.sin(s.a), X * math.sin(s.a) + Y * math.cos(s.a)
    def floor(s, x, t):
        x, t = np.asarray(x, float), np.asarray(t, float); P = np.c_[x.ravel(), t.ravel(), 0 * x.ravel()]; return (.055 * fbm(P, .85, 4, 11) + .022 * fbm(P, .23, 3, 12)).reshape(x.shape) + .05 * (np.abs(x) / 1.1) ** 3 - .02
    def section(s, u, t):
        """Position (across, height) for arrays u, t."""
        u, t = np.asarray(u, float), np.asarray(t, float); d = s.depth; L = -s.wl + .10 * n1(t, 1.7, 1) - .05 * n1(t, .55, 2); R = s.wr + .11 * n1(t, 1.9, 3) + .05 * n1(t, .5, 4); near = ss(-.2, -1.6, t); L, R = L - .16 * near, R + .16 * near
        dl, dr = d + .06 * n1(t, 1.1, 5), d - .05 + .08 * n1(t, 1.3, 6); sl = s.c.get('slump', [2.9, 1.1, .42]); g = np.exp(-((t - sl[0]) / sl[1]) ** 2) * sl[2]; dr = dr * (1 - g); bl, br = s.batter * (1 + .5 * n1(t, 1.4, 7)), s.batter * (1.15 + .5 * n1(t, 1.2, 8)) + g * .9; k = s.K; z = np.zeros(u.shape); x = np.zeros(u.shape)
        def seg(a, b): return (u >= k[a]) & (u <= k[b]), (u - k[a]) / (k[b] - k[a])
        lipx, lipz = L - bl, dl; m, q = seg(0, 1); x = np.where(m, lipx - .10 - (1 - q) * 5.2, x); z = np.where(m, dl + .02 + .10 * np.exp(-(1 - q) * 5.2 / .8), z); m, q = seg(1, 2); a = q * np.pi / 2; x = np.where(m, lipx - .10 * (1 - np.sin(a)), x); z = np.where(m, dl + .12 - .10 * (1 - np.cos(a)) , z)
        m, q = seg(2, 3); x = np.where(m, lipx + bl * q ** 1.1, x); z = np.where(m, (dl + .02) * (1 - q) + .10 * q, z); m, q = seg(3, 4); a = q * np.pi / 2; x = np.where(m, L + .14 * (1 - np.cos(a)), x); z = np.where(m, .10 * (1 - np.sin(a)), z); m, q = seg(4, 5); x = np.where(m, (L + .14) * (1 - q) + (R - .14) * q, x)
        m, q = seg(5, 6); a = q * np.pi / 2; x = np.where(m, R - .14 + .14 * np.sin(a), x); z = np.where(m, .10 * (1 - np.cos(a)), z); m, q = seg(6, 7); x = np.where(m, R + br * q ** .9, x); z = np.where(m, .10 * (1 - q) + (dr + .02) * q, z); m, q = seg(7, 8); a = q * np.pi / 2; x = np.where(m, R + br + .10 * (1 - np.cos(a)), x); z = np.where(m, dr + .02 + .10 * np.sin(a), z); m, q = seg(8, 9); x = np.where(m, R + br + .10 + q * 5.2, x); z = np.where(m, dr + .02 + .10 * np.exp(-q * 5.2 / .8), z)
        for a, b, sg in ((2, 3, 1.), (6, 7, -1.)):
            m = (u >= k[a] - .15) & (u <= k[b] + .15)
            if m.any(): q = np.clip((u[m] - k[a]) / (k[b] - k[a]), 0, 1); hi = q if sg < 0 else 1 - q; x[m] += sg * s.rough(t[m], z[m], hi, sg) * ss(-.02, .10, q) * ss(1.02, .90, q)
        on = ss(k[3], k[4] + .1, u) * ss(k[6], k[5] - .1, u); z = z + s.floor(x, t) * on; out = 1 - ss(k[1] - .6, k[1] + .1, u) * ss(k[8] + .6, k[8] - .1, u); z = z + out * (.10 * n1(t + 3. * x, 1.9, 9) + .05 * n1(t - 2. * x, .8, 10)); return x, z
    def rough(s, t, z, hi, sd):
        """How far the wall stands out: slumped bulges, ledges between the layers, spade cuts, runnels, a mat of roots that overhangs at the top. hi: 0 foot .. 1 lip."""
        P = np.c_[t, z, np.full(len(t), 37. * sd)]; a = fbm(P, .95, 3, 21); m = fbm(P, .45, 4, 22); wa = s.c.get('warp', .016); w = wa * fbm(P, .16, 3, 26); w2 = wa * fbm(P + 9., .16, 3, 27); led = np.abs(fbm(P * [.30, 1, 1], .36, 3, 24)); T_, Z_ = t + w + 50. * sd, z * 1.25 + w2; brk = ss(-.35, .45, m); c1, c2, c3 = clods(T_, Z_, .20, 1 + sd), clods(T_ + .4 * w, Z_, .078, 3 + sd), clods(T_, Z_ - .4 * w2, .030, 5 + sd); cut = np.abs(fbm(P * [1, .45, 1], .26, 2, 25))
        led = np.sqrt(led ** 2 + s.c.get('soften', .05)); return .040 * a + .022 * m + s.c.get('ledges', .026) * (.45 - led) + s.c.get('clods', .16) * (.050 * c1 + .024 * c2 * (.4 + .6 * brk) + .0095 * c3) * (.35 + .75 * brk) - s.c.get('runnels', .004) * np.exp(-(cut / .09) ** 2) * ss(.1, .5, hi) + .050 * ss(.80, .93, hi) * (.75 + .9 * m) - .030 * np.exp(-((hi - .74) / .08) ** 2)
    def top(s, side, t):
        """Lip of the wall: (across, height)."""
        u = np.full(np.shape(t), s.K[1] if side < 0 else s.K[8]); return s.section(u, np.asarray(t, float))
    def P(s, u, t): x, z = s.section(u, t); X, Y = s.world(x, t); return np.stack([X, Y, z], -1)


class Place(Set):
    def __init__(s, c): s.c = c; s.sc = T.fresh(); s.w = c.get('w', 960); s.t0 = time.time(); s.tr = Trench(c)
    def log(s, *a): print(*a, round(time.time() - s.t0, 1), 's', flush=True)


def view(eye, at, lens, aspect):
    f = np.asarray(at, float) - eye; f /= np.linalg.norm(f); rt = np.cross(f, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, f); tw = 18. / lens; th = tw / aspect
    def sees(P, m=.06, pad=.20): q = P - eye; d = q @ f; return (d > .05) & (np.abs(q @ rt) < d * tw * (1 + m) + pad) & (np.abs(q @ up) < d * th * (1 + m) + pad)
    return sees, 2 * tw


def grid_faces(shape, flip=False): i = np.arange(shape[0] * shape[1]).reshape(shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return q[:, ::-1] if flip else q


def earthwork(s, eye, at, lens, w, aspect, px=1.6, seed=5):
    """Walls, floor and old surface: real relief as fine as the picture needs, coarse where it only keeps light out."""
    tr = s.tr; rf = s.c.get('relief', 1.); sees, ang = view(np.asarray(eye, float), at, lens, aspect); ang /= w; wall = E.soil('wall', wall=s.c.get('dug', 'excavated_soil_wall'), top=s.c.get('crust', 'brown_mud_dry'), tint=tuple(s.c.get('clay', (.49, .61, .81))), toptint=tuple(s.c.get('crust_tint', (.60, .58, .56))), bump=.22, wet=1.25, dust=.35, crisp=s.c.get('crisp', .85), amp=(.030 * rf, .012 * rf)); mud = E.soil('mud', wall='brown_mud_03', top='brown_mud_rocks_01', tint=(1.05, .84, .66), toptint=(.95, .80, .66), bump=.7, wet=1.15, dust=.12, amp=(.030, .014)); s.wallmat, s.mudmat = wall, mud; parts = []; tot = 0
    def normals(P): a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n
    def dress(P, N, u, t, least, floor):
        k = tr.K; z = P[:, 2]; a, b = fbm(P, .55, 4, 91), fbm(P, 2.1, 3, 92); rel = z / tr.depth
        if floor: Q, A_ = E.skin(P, N, seed + 3, wall='brown_mud_03', top='brown_mud_rocks_01', amp=(.030, .014), mix=ss(-.1, .7, a) * .8, k=.42, least=least, mid=.35, honest=True); A_['damp'] = np.clip(.95 - 5. * np.maximum(P[:, 2] - .02, 0) + .25 * a, .25, 1.15); A_['humus'] = .25 * ss(.1, .8, b); return Q, A_
        lipu = np.minimum(np.abs(u - k[2]), np.abs(u - k[7])); outer = ss(k[2] + .25, k[1] - .1, u) + ss(k[7] - .25, k[8] + .1, u); foot = ss(.45, .0, rel); Q, A_ = E.skin(P, N, seed, wall=s.c.get('dug', 'excavated_soil_wall'), top=s.c.get('crust', 'brown_mud_dry'), amp=(.030 * rf, .012 * rf), mix=np.clip(outer + .95 * foot + .85 * ss(.15, .60, b), 0, 1), k=.05 + .50 * foot + .10 * np.clip(b, 0, 1), least=least, mid=.30, cut=np.array([0., 1., 0.]), cuts=s.c.get('spade', .8), honest=True, lean=np.stack([np.ones(len(P)), np.full(len(P), .35), .22 + .78 * np.clip(outer, 0, 1)], 1) if s.c.get('lean') else None, squash=[1., s.c['squash'], 1.] if s.c.get('squash') else None); A_['humus'] = np.clip(ss(.80, .95, rel + .10 * a) * (1 - outer) * .85 + .25 * ss(.35, .9, b), 0, 1); A_['damp'] = np.clip(ss(.55, .0, rel + .16 * a) * .95 + .45 * ss(.25, .8, b) * (1 - outer), 0, 1.1); A_['soot'] = .45 * ss(.45, .95, a + .5 * b); return Q, A_
    cuts = [q for q in (-1.9, -1.35, -.8, -.25, .35, 1.0, 1.8, 2.8, 4.0, 5.4, 7.2) if q < s.tr.end + .1] + [s.tr.end + .4]; K = tr.K; regions = [(K[0], K[1] + .02, 0), (K[1], K[4] + .10, 0), (K[4], K[5], 1), (K[5] - .10, K[8], 0), (K[8] - .02, K[9], 0)]
    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        for ua, ub, fl in regions:
            if fl: ua, ub = ua - .12, ub + .12
            g, h = np.meshgrid(np.linspace(ua, ub, 24), np.linspace(t0, t1, 10), indexing='ij'); q = tr.P(g, h).reshape(-1, 3); v = sees(q, .08, .22)
            if not v.any(): continue
            d = max(.0016, float(np.percentile(np.linalg.norm(q[v] - eye, axis=1), 10)) * ang * px); nu, nt = int((ub - ua) / d) + 2, int((t1 - t0) / d) + 2; uu = np.linspace(ua, ub, nu); tt = np.arange(-2, nt + 2) * (t1 - t0) / (nt - 1) + t0; U, V = np.meshgrid(uu, tt, indexing='ij'); P = tr.P(U, V); N = normals(P); N = N * np.sign(N[..., 2].mean() if fl or ua < K[1] - 1 or ub > K[8] + 1 else (N[..., 0].mean() * (1 if ub < K[5] else -1)) + .3 * N[..., 2].mean()); v = sees(P.reshape(-1, 3), .04, .12); q = grid_faces(P.shape[:2]); q = q[v[q].any(1)]
            if not len(q): continue
            use = np.zeros(U.size, bool); use[q.ravel()] = True; new = np.cumsum(use) - 1; q = new[q]; P0, N0 = P.reshape(-1, 3)[use], N.reshape(-1, 3)[use]; Q, A_ = dress(P0, N0, U.ravel()[use], V.ravel()[use], 2.2 * d, fl); e = np.cross(Q[q[:200000:37, 1]] - Q[q[:200000:37, 0]], Q[q[:200000:37, 3]] - Q[q[:200000:37, 0]]); q = q[:, ::-1] if (e * N0[q[:200000:37, 0]]).sum(1).mean() < 0 else q; o = mesh_obj('mud' if fl else 'wall', Q, q, mud if fl else wall); E.attach(o, A_); parts.append((Q, N0, np.full(len(Q), d * d), np.full(len(Q), fl), U.ravel()[use], V.ravel()[use])); tot += len(Q)
    # what is out of the picture still keeps the light out
    for ua, ub, fl in ((K[0], K[9], 0),): U, V = np.meshgrid(np.linspace(ua, ub, 300), np.linspace(-6.5, tr.end + 3., 190), indexing='ij'); P = tr.P(U, V); p_ = P.reshape(-1, 3); v = sees(p_, -.02, -.02) & (p_[:, 1] < 7.5); q = grid_faces(P.shape[:2]); q = q[~v[q].all(1)]; N = normals(P); N *= np.sign(N[..., 2].mean()); o = mesh_obj('dark', p_ - N.reshape(-1, 3) * .05, q, wall); E.attach(o, dict(p0=p_, tw=E.tri_w(N.reshape(-1, 3))))
    s.P, s.N, s.Aw, s.isfloor, s.u, s.t = (np.concatenate([p[i] for p in parts]) for i in range(6)); from scipy.spatial import cKDTree; s.tree = cKDTree(s.P[:, :2]); s.eye_ = np.asarray(eye, float); s.log('earth', tot)


def height(s, X, Y, r=.05):
    i = s.tree.query_ball_point([X, Y], r); return float(np.percentile(s.P[i, 2], 75)) if len(i) > 4 else float(s.P[s.tree.query([X, Y])[1], 2])


def litter(s, n=(52000, 12000, 900, 46, 260, 260), seed=6):
    """Clods fallen from the walls, stones, torn roots hanging out of the upper earth."""
    r = np.random.default_rng(seed); P, N = s.P, s.N.astype(float); K = s.tr.K; d = np.linalg.norm(P - s.eye_, axis=1); ok = (d > .5) * s.Aw; fl = s.isfloor > 0; x, t = s.tr.local(P[:, 0], P[:, 1]); foot = np.exp(-((np.abs(np.abs(x) - 1.0)) / .20) ** 2) * (P[:, 2] < .4); slump = np.exp(-((t - 2.9) / 1.) ** 2) * (x > .55) * (P[:, 2] < 1.1); out_ = (P[:, 2] > 1.4) & ((s.u < K[1]) | (s.u > K[8])); wall = ~fl & ~out_; patch = np.clip(.55 + 1.2 * fbm(P, .7, 3, 77), .06, 2.)
    def pick(m, f): f = np.maximum(f, 0); c = np.cumsum(f); return np.searchsorted(c, r.random(m) * c[-1])
    L = lambda size, lv, k, sd, m: [(E.lump(sd + j, size, lv, m, name=f'l{lv}', wall=s.c.get('dug', 'excavated_soil_wall'), top=s.c.get('crust', 'brown_mud_dry'), mix=.9), size) for j in range(k)]; sz = lambda m, a, sg, lo, hi: np.clip(np.exp(r.normal(math.log(a), sg, m)), lo, hi); W = s.wallmat
    j = pick(n[0], ok * patch * (.10 * wall + .25 * fl + 1.2 * foot + .8 * slump + .25 * out_)); E.strew(L(.007, 3, 6, 40, W), P[j], N[j], sz(len(j), .0056, .38, .002, .014), 1, name='tiny')
    j = pick(n[1], ok * patch * (.05 * wall + .16 * fl + 1.3 * foot + 1. * slump + .2 * out_)); E.strew(L(.02, 4, 8, 60, W), P[j], N[j], sz(len(j), .0145, .42, .006, .045), 2, name='small')
    j = pick(n[2], ok * patch * (.02 * wall + .07 * fl + 1.3 * foot + 1.3 * slump + .15 * out_)); E.strew(L(.06, 5, 8, 80, W), P[j], N[j], sz(len(j), .045, .40, .018, .12), 3, sink=.26, name='mid')
    j = pick(n[3], ok * (.9 * foot + 1.6 * slump)); E.strew(L(.17, 6, 6, 100, W), P[j], N[j], sz(len(j), .135, .30, .08, .28), 4, sink=.28, name='big')
    j = pick(n[4], ok * (.35 * wall + .5 * foot + .3 * fl + .8 * slump)); E.strew(E.stones(tone=(.50, .45, .39)), P[j], N[j], sz(len(j), .034, .55, .010, .13), 5, sink=.42, name='stone')
    f = ok * wall * ss(.70, .93, P[:, 2] / s.tr.depth); j = pick(n[5], f); E.roots(P[j], N[j], 7, length=(.05, .42)); s.log('litter')


# ---- burlap ----------------------------------------------------------------------------------------------------------

def burlap():
    """Jute sacking: photographed weave at its true size, bleached on top, rotten and dark where water stood, clay trodden into it."""
    m, t, out = nodes('burlap'); g = G(t); uv = g.new('UVMap').outputs[0]; r = g.attr('rnd').outputs['Fac']; low = g.attr('low').outputs['Fac']; ob = g.attr('at').outputs['Vector']; mp = g.new('Mapping'); g.set(mp, 'Vector', uv); mp.inputs['Scale'].default_value = (1 / .2688, 1 / .2672, 1)
    I = lambda k, d: g.img(f'{TEX}/hessian_230/{k}.jpg', d, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]; J = lambda k, d: g.img(f'{TEX}/hessian_380/{k}.jpg', d, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]
    def nz(w, det=5., ro=.6, o=0.): v = g.new('VectorMath', {'operation': 'ADD'}); g.set(v, 0, ob); v.inputs[1].default_value = (o, o * .7, o * .3); n = g.new('TexNoise', Scale=1. / w, Detail=det, Roughness=ro); g.set(n, 'Vector', v.outputs[0]); return n.outputs[0]
    c = g.mix(.35, I('Diffuse', False), J('Diffuse', False)); c = g.mix(1., c, g.mix(r, (.33, .290, .222, 1), (.80, .705, .545, 1)), 'MULTIPLY'); a, b, e = nz(.21, 6., .65), nz(.055, 5., .6, 3.), nz(.62, 3., .5, 7.); c = g.mix(1., c, g.mix(g.ramp(a, .30, .70), (.50, .475, .44, 1), (1.12, 1.12, 1.10, 1)), 'MULTIPLY')
    geo = g.new('NewGeometry'); up = g.new('SeparateXYZ'); g.set(up, 0, geo.outputs['Normal']); w = g.ramp(g.m('ADD', g.m('ADD', g.m('MULTIPLY', low, .75), g.m('MULTIPLY', a, .55)), g.m('MULTIPLY', e, .35)), .42, .86); c = g.mix(w, c, g.mix(1., c, (.36, .32, .28, 1), 'MULTIPLY')); d = g.ramp(g.m('ADD', g.m('ADD', b, g.m('MULTIPLY', a, .55)), g.m('ADD', g.m('MULTIPLY', low, .30), g.m('MULTIPLY', up.outputs[2], .10))), .74, 1.02); c = g.mix(g.m('MULTIPLY', d, .88), c, (.070, .052, .036, 1))
    n = g.new('NormalMap', Strength=1.1); g.set(n, 'Color', I('nor_gl', True)); bp = g.new('Bump', Distance=.0016, Strength=.8); g.set(bp, 'Height', g.m('ADD', grey(g, I('Displacement', True)), g.m('MULTIPLY', d, .8))); g.set(bp, 'Normal', n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=.95); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', .96, g.m('MULTIPLY', w, .22))); g.set(p, 'Specular IOR Level', .22); g.set(p, 'Sheen Weight', .12) if 'Sheen Weight' in p.inputs else None; g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def finer(V, F, uv, seam):
    """One round of Catmull-Clark on quads, corner data carried along (numpy)."""
    n, m = len(V), len(F); e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2); es = np.sort(e, 1); key, inv = np.unique(es[:, 0].astype(np.int64) * n + es[:, 1], return_inverse=True); ne = len(key); a, b = key // n, key % n; fc = V[F].mean(1); cnt = np.bincount(inv, minlength=ne)[:, None]; fe = np.stack([np.bincount(inv, np.repeat(fc[:, k], 4), minlength=ne) for k in range(3)], 1); ep = np.where(cnt == 2, (V[a] + V[b] + fe) / 4, (V[a] + V[b]) / 2); va = np.bincount(F.ravel(), minlength=n)[:, None].astype(float); Q = np.stack([np.bincount(F.ravel(), np.repeat(fc[:, k], 4), minlength=n) for k in range(3)], 1) / va; mid = (V[a] + V[b]) / 2; ve = np.bincount(np.r_[a, b], minlength=n)[:, None]; R = np.stack([np.bincount(np.r_[a, b], np.r_[mid[:, k], mid[:, k]], minlength=n) for k in range(3)], 1) / ve; nv = (Q + 2 * R + (va - 3) * V) / va; E_ = inv.reshape(-1, 4) + n; C = np.arange(m) + n + ne; P = np.r_[nv, ep, fc]; q = np.stack([np.stack([F[:, k], E_[:, k], C, E_[:, (k - 1) % 4]], 1) for k in range(4)], 1).reshape(-1, 4); u = uv.reshape(-1, 4, 2); um = (u + np.roll(u, -1, 1)) / 2; uc = u.mean(1); U = np.stack([np.stack([u[:, k], um[:, k], uc, um[:, (k - 1) % 4]], 1) for k in range(4)], 1).reshape(-1, 2); sm = np.r_[seam, (seam[a] + seam[b]) / 2, seam[F].mean(1)]; return P, q, U, sm


class Bags:
    """Courses of sandbags. Every bag settles on what already lies there: its underside takes the shape of the ones below, its back sinks with it."""
    H = .009; SHAPE = np.array([.80, .84, 1.18])          # a bag for one man to carry: 55 x 31 x 13 cm

    def __init__(s, place, box, seed=2, level=1):
        s.p = place; s.r = np.random.default_rng(seed); s.src = []; s.lo = np.array(box[:2], float); s.n = np.ceil((np.array(box[2:], float) - s.lo) / s.H).astype(int); s.top = np.full(s.n, -9., np.float32); s.out = []; s.level = level
        for f in sorted(glob.glob(R0 + '/work/bags/*.npz')):
            z = np.load(f); V, F, uv, sm = z['V'].astype(float), z['F'], z['uv'].astype(float), z['seam'].astype(float)
            for _ in range(level): V, F, uv, sm = finer(V, F, uv, sm)
            V = V - [(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()]; s.src.append((V * s.SHAPE, F, uv * .82, sm))
    def raster(s, xy, z, fn=np.maximum, bad=-9.):
        I = np.full(s.n, bad, np.float32); i = ((xy - s.lo) / s.H).astype(int); k = ((i >= 0) & (i < s.n)).all(1); fn.at(I, (i[k, 0], i[k, 1]), z[k].astype(np.float32)); K = np.ones((5, 5), np.uint8); return cv2.morphologyEx(I, cv2.MORPH_CLOSE, K) if fn is np.maximum else cv2.morphologyEx(I, cv2.MORPH_OPEN, K)
    def ground(s, X, Y, Z): s.top = np.maximum(s.top, s.raster(np.c_[X, Y], Z))
    def lay(s, x, y, yaw, tilt=0., size=1., z=None, sag=.55, on=None):
        V, F, uv, sm = s.src[s.r.integers(len(s.src))]; V = V * size * np.array([1, s.r.choice([-1, 1]), 1]) if False else V * size; a = rad(yaw) + (np.pi if s.r.random() < .5 else 0); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, np.cos(rad(tilt)), -np.sin(rad(tilt))], [0, np.sin(rad(tilt)), np.cos(rad(tilt))]]); R = R if on is None else on @ R; P = V @ R.T + [x, y, 0]; i = ((P[:, :2] - s.lo) / s.H).astype(int).clip(0, s.n - 1); lo_, hi_ = s.raster(P[:, :2], P[:, 2], np.minimum, 9.), s.raster(P[:, :2], P[:, 2]); m = (lo_ < 8) & (hi_ > -8); g = s.top; lift = np.where(m & (g > -8), g - lo_, np.nan); core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; v = lift[core & np.isfinite(lift)]
        if not len(v): return
        dz = float(np.percentile(v, 62)) if z is None else z; e = np.where(np.isfinite(lift), lift - dz, 0.).astype(np.float32); e = np.where(e < 0, np.maximum(e * sag, -.034), np.minimum(e, .075)); w = m.astype(np.float32); bl = lambda q, k: cv2.GaussianBlur(q * w, (0, 0), k) / np.maximum(cv2.GaussianBlur(w, (0, 0), k), 1e-3); e1 = np.maximum(bl(e, 2.2), np.where(e > 0, e, -9.)); e2 = bl(e, 6.); lo_, hi_ = np.where(m, lo_, 0), np.where(m, hi_, 1); ii = tuple(i.T); tau = np.clip((P[:, 2] - lo_[ii]) / np.maximum(hi_[ii] - lo_[ii], .02), 0, 1); P[:, 2] += dz + e1[ii] * (1 - tau) ** 1.2 + .70 * e2[ii] * tau; s.top = np.maximum(s.top, s.raster(P[:, :2], P[:, 2])); s.out.append((P, F, uv, sm, float(s.r.random()), 1 - tau)); return P
    def row(s, f, t0, t1, n_off=0., yaw=0., size=1., gap=.47, jit=.012, tilt=0., drop=()):
        """Stretchers along a line f(t) -> (x, y, heading in degrees)."""
        t = t0 + n_off; k = 0
        while t < t1:
            x, y, h = f(t)
            if k not in drop: s.lay(x + s.r.normal(0, jit), y + s.r.normal(0, jit), h + yaw + s.r.normal(0, 3.), tilt + s.r.normal(0, 2.5), size * s.r.uniform(.94, 1.04))
            t += gap * s.r.uniform(.95, 1.05); k += 1
    def build(s, mat):
        n0 = 0; V, Q, U, at, rn, lw = [], [], [], [], [], []
        for P, F_, uv, sm, r_, low in s.out: V.append(P); Q.append(F_ + n0); U.append(uv + r_ * 7.3); at.append(P + r_ * 40.); rn.append(np.full(len(P), r_)); lw.append(low); n0 += len(P)
        o = mesh_obj('sandbags', np.concatenate(V), np.concatenate(Q), mat, np.concatenate(U)); a = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate(at).astype(np.float32).ravel()); set_attr(o, 'rnd', np.concatenate(rn)); set_attr(o, 'low', np.concatenate(lw)); s.p.log('bags', len(s.out), n0); return o


# ---- timber ----------------------------------------------------------------------------------------------------------

def timber(name='timber', tex='weathered_brown_planks', size=1.8, wet=.55, tone=(.50, .48, .455), splash=1.):
    """Sawn boards that have stood in the rain for two years. UV: metres along the grain, metres across, inside one photographed plank."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap').outputs[0]; mp = g.new('Mapping'); g.set(mp, 'Vector', uv); mp.inputs['Scale'].default_value = (1 / size, 1 / size, 1); I = lambda k, d: g.img(f'{TEX}/{tex}/{k}.jpg', d, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]; at, r, end = g.attr('at').outputs['Vector'], g.attr('rnd').outputs['Fac'], g.attr('end').outputs['Fac']
    def nz(w, det=5., ro=.6): n = g.new('TexNoise', Scale=1. / w, Detail=det, Roughness=ro); g.set(n, 'Vector', at); return n.outputs[0]
    c = g.mix(1., I('Diffuse', False), (*tone, 1), 'MULTIPLY'); c = g.mix(1., c, g.mix(r, (.66, .64, .61, 1), (1.22, 1.20, 1.16, 1)), 'MULTIPLY'); c = g.mix(end, c, (.050, .036, .025, 1)); a, b = nz(.16), nz(.035, 6., .65); geo = g.new('NewGeometry'); up = g.new('SeparateXYZ'); g.set(up, 0, geo.outputs['Normal']); d = g.ramp(g.m('ADD', g.m('ADD', b, g.m('MULTIPLY', a, .8)), g.m('MULTIPLY', up.outputs[2], .24)), .98, 1.32); c = g.mix(g.m('MULTIPLY', d, .85), c, (.085, .058, .036, 1)); w = g.m('MULTIPLY', g.ramp(g.m('ADD', a, g.m('MULTIPLY', up.outputs[2], .30)), .52, .85), wet); c = g.mix(w, c, g.mix(1., c, (.45, .40, .35, 1), 'MULTIPLY'))
    zz = g.new('SeparateXYZ'); g.set(zz, 0, geo.outputs['Position']); sp = g.m('MULTIPLY', g.ramp(g.m('ADD', g.m('ADD', g.m('MULTIPLY', zz.outputs[2], -1.25), g.m('MULTIPLY', a, 1.1)), g.m('MULTIPLY', b, .9)), .52, .95), splash); c = g.mix(g.m('MULTIPLY', sp, .88), c, (.066, .049, .034, 1)); d = g.m('MAXIMUM', d, sp)
    n = g.new('NormalMap', Strength=1.2); g.set(n, 'Color', I('nor_gl', True)); bp = g.new('Bump', Distance=.004, Strength=.8); g.set(bp, 'Height', g.m('ADD', grey(g, I('Displacement', True)), g.m('MULTIPLY', d, .5))); g.set(bp, 'Normal', n.outputs[0]); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', .90, g.m('MULTIPLY', w, .62))); g.set(p, 'Specular IOR Level', .35); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


class Wood:
    """Boards and beams, each cut from a different place of the photographed planks, edges worn round, slightly bent and never quite square."""
    ROWS = 14; SIZE = 1.8

    def __init__(s, seed=3): s.r = np.random.default_rng(seed); s.V, s.Q, s.U, s.at, s.rn, s.en, s.n = [], [], [], [], [], [], 0
    def board(s, a, b, up, w=.14, t=.028, d=.012, wear=.35, bend=.004, chew=.0):
        """From a to b (centre line), 'up' = direction of the face, w wide, t thick."""
        r = s.r; a, b = np.asarray(a, float), np.asarray(b, float); X = b - a; L = np.linalg.norm(X); X /= L; Z = np.asarray(up, float); Z = Z - X * (Z @ X); Z /= np.linalg.norm(Z); Y = np.cross(Z, X); rad_ = min(w, t) * .5 * wear; nl = max(6, int(L / d)); per = []                                                   # outline of the section, with rounded corners
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)): q = np.radians(a0 + np.array([0, 30, 60, 90.])); per.append(np.c_[sx * (w / 2 - rad_) + rad_ * np.cos(q), sy * (t / 2 - rad_) + rad_ * np.sin(q)])
        per = np.concatenate(per); nx = np.roll(per, -1, 0); O = []
        for p, q in zip(per, nx): m = max(1, int(np.linalg.norm(q - p) / d)); O.append(p + (q - p) * (np.arange(m) / m)[:, None])
        O = np.concatenate(O); k = len(O); u = np.linspace(0, 1, nl); P = np.empty((nl, k, 3)); off = r.uniform(-50, 50, 3); c = (r.normal(0, bend, 2)[:, None] * np.sin(np.pi * u)[None] + r.normal(0, bend * .4, 2)[:, None] * np.sin(2 * np.pi * u)[None]); tw = r.normal(0, .02) * (u - .5); wob = E.fbm(np.c_[u * L, 0 * u, 0 * u] + off, .22, 3, 5)
        for i in range(2): pass
        x_, y_ = O[:, 0][None] * (1 + .035 * wob[:, None]), O[:, 1][None] + 0 * u[:, None]; ct, st = np.cos(tw)[:, None], np.sin(tw)[:, None]; px, py = x_ * ct - y_ * st, x_ * st + y_ * ct; P = a + X * (u * L)[:, None, None] + Y * (px + c[0][:, None])[..., None] + Z * (py + c[1][:, None])[..., None]; f = E.fbm((P.reshape(-1, 3) - a) * [1, 1, 1] + off, .03, 3, 8).reshape(nl, k); nrm_ = P - (a + X * (u * L)[:, None, None]); nrm_ /= np.maximum(np.linalg.norm(nrm_, axis=-1, keepdims=True), 1e-9); P = P + nrm_ * (.0014 * f)[..., None]
        for e, s_ in ((0, 1), (-1, -1)): P[e] = P[e] + X * s_ * (np.abs(E.fbm(np.c_[O * 9, 0 * O[:, 0]] + off + e, .12, 3, 9)) * (.004 + chew))[:, None]
        i = np.arange(nl * k).reshape(nl, k); j = np.roll(i, -1, 1); Q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[O, O[:1]], axis=0), axis=1))]; row = r.integers(s.ROWS); ph = s.SIZE / s.ROWS; u0 = r.uniform(0, 9); v0 = row * ph + ph * .10; vv = v0 + np.abs(((arc / max(w + t, 1e-3)) % 2) - 1) * min(ph * .80, (w + t) * 1.); U0, U1 = np.repeat(u * L + u0, k).reshape(nl, k), np.tile(vv[:-1], (nl, 1)); nxv = np.tile(vv[1:], (nl, 1)); uv = np.stack([np.stack([U0[:-1], U1[:-1]], -1), np.stack([U0[:-1], nxv[:-1]], -1), np.stack([U0[1:], nxv[1:]], -1), np.stack([U0[1:], U1[1:]], -1)], 2).reshape(-1, 2)
        V = P.reshape(-1, 3); en = np.zeros(len(V))
        for e in (0, nl - 1): c0 = P[e].mean(0); ring = [P[e] * (1 - f_) + c0 * f_ for f_ in (.0, .35, .7)]; m0 = len(V); V = np.r_[V, np.concatenate(ring), c0[None]]; g_ = np.arange(3 * k).reshape(3, k) + m0; h_ = np.roll(g_, -1, 1); q = np.stack([g_[:-1], h_[:-1], h_[1:], g_[1:]], -1).reshape(-1, 4); cap = np.stack([g_[2], h_[2], np.full(k, m0 + 3 * k), np.full(k, m0 + 3 * k)], -1); q = np.r_[q, cap]; q = q if e else q[:, ::-1]; q = q[:, ::-1] if False else q; Q = np.r_[Q, q]; uv = np.r_[uv, np.tile([[u0, v0], [u0 + .01, v0], [u0 + .01, v0 + .01], [u0, v0 + .01]], (len(q), 1))]; en = np.r_[en, np.full(3 * k + 1, 1.)]
        s.V.append(V); s.Q.append(Q + s.n); s.U.append(uv); s.at.append(V + off); s.rn.append(np.full(len(V), r.random())); s.en.append(en); s.n += len(V)
    def nails(s, pts, n): pass
    def build(s, mat, name='wood'):
        Q = np.concatenate(s.Q); tri = Q[:, 2] == Q[:, 3]; V = np.concatenate(s.V); me = bpy.data.meshes.new(name); faces = [tuple(q) if not t_ else tuple(q[:3]) for q, t_ in zip(Q.tolist(), tri)]; me.from_pydata(V.tolist(), [], faces); uv = np.concatenate(s.U).reshape(-1, 4, 2); lay = me.uv_layers.new(name='uv'); keep = np.ones((len(Q), 4), bool); keep[tri, 3] = False; lay.data.foreach_set('uv', uv[keep].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.materials.append(mat); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); a = me.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate(s.at).astype(np.float32).ravel()); set_attr(o, 'rnd', np.concatenate(s.rn)); set_attr(o, 'end', np.concatenate(s.en)); return o


# ---- what the company built and left -----------------------------------------------------------------------------------

def plane(s, X, Y, r=.22):
    """Rotation that lays something on the slope found at (X, Y)."""
    i = s.tree.query_ball_point([X, Y], r)
    if len(i) < 12: return np.eye(3)
    q = s.P[i]; n = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][2]; n = n * np.sign(n[2] + 1e-9); a = np.cross([0, 0, 1.], n); m = np.linalg.norm(a); return np.array(Matrix.Rotation(math.asin(min(m, 1.)), 3, Vector(a / max(m, 1e-9)))) if m > 1e-4 else np.eye(3)


def courses(s, left=4, right=3, back=3, seed=2, level=1, roof=None):
    """Parapets of sandbags on both lips and over the dugout; where the shell came in, the right one lies about on the slope."""
    tr = s.tr; B = Bags(s, (-3.6, -2.4, 4.6, tr.end + 3.2), seed, level); B.ground(*s.P.T); head = 90. - tr.c.get('axis', tr.AX); r = B.r; sl = s.c.get('slump', [2.9, 1.1, .42])
    for k in range(s.c.get('jamb', 7)):
        for x0, x1 in ((-1.24, -.60), (.72, 1.36)): B.row(lambda q: (*tr.world(q, tr.end - .20 + .014 * k), head - 90.), x0, x1 + .02, (k % 2) * .14 - .07, gap=.50, jit=.012, size=.94)
    if roof is not None: B.ground(*roof.T)
    def line(side, off):
        def f(t): x, z = tr.top(side, np.array([t])); return (*tr.world(float(x[0]) + side * off, t), head)
        return f
    for k in range(left): B.row(line(-1, .13 + .045 * k), -2.3, tr.end - .25, (k % 2) * .25, gap=.50, jit=.014, tilt=2. * k, drop=(5, 9) if k == left - 1 else ())
    for k in range(right):
        gone = tuple(j for j in range(40) if abs(-2.3 + (k % 2) * .25 + .50 * j - sl[0]) < sl[1] * (.55 + .16 * k)); B.row(line(1, .13 + .045 * k), -2.3, tr.end - .25, (k % 2) * .25, gap=.50, jit=.018, tilt=-2. * k, drop=gone + ((3,) if k == right - 1 else ()))
    if roof is not None:
        for k in range(back): B.row(lambda q: (*tr.world(q, tr.end + .10 + .05 * k), head - 90.), -1.45, 1.75, (k % 2) * .25, gap=.50, jit=.014, tilt=2. * k, drop=(4,) if k == back - 1 else ())
        for k in range(max(back - 1, 1)): B.row(lambda q: (*tr.world(q, tr.end + .52 + .04 * k), head - 90.), -1.45, 1.75, (1 - k % 2) * .25, gap=.50, jit=.02)
    for t, x, yaw in s.c.get('fallen', [[2.35, 1.02, 20], [2.75, 1.32, 75], [3.15, .92, -35], [3.45, 1.45, 50], [2.05, 1.55, 95], [3.0, 1.75, 10]]): X, Y = tr.world(x, t); B.lay(X, Y, head + yaw, 0., r.uniform(.94, 1.02), on=plane(s, X, Y))
    return B


nrm3 = lambda v: v / np.linalg.norm(v)


def carpentry(s, seed=3):
    """Slatted fire step on the left, planks and stakes that hold the right wall, the timbered mouth of the dugout at the end."""
    tr = s.tr; W, D, C = Wood(seed), Wood(seed + 9), Wood(seed + 5); C.ROWS = 1; C.SIZE = 1.6; r = W.r; w3 = lambda x, t, z: np.array([*tr.world(x, t), z]); ax = np.array([*tr.world(0, 1.), 0.]); ac = np.array([*tr.world(1., 0), 0.]); up = np.array([0, 0, 1.]); fs = s.c.get('step', dict(s0=-1.16, s1=-.60, z=.47, t0=-1.55, t1=3.3))
    if fs:
        t = fs['t0']; k = 0
        while t < fs['t1']:
            if k not in fs.get('gone', (9, 21)): a, b = w3(fs['s0'] + r.normal(0, .010), t + r.normal(0, .004), fs['z'] + r.normal(0, .003)), w3(fs['s1'] + r.normal(0, .014), t + r.normal(0, .010), fs['z'] + r.normal(0, .004)); W.board(a, b, up, r.uniform(.088, .100), .022, d=.011, wear=.30, bend=.0025, chew=.003)
            t += r.uniform(.118, .128); k += 1
        for q in (fs['s0'] + .09, fs['s1'] - .08): W.board(w3(q, fs['t0'] - .06, fs['z'] - .046), w3(q, fs['t1'] + .05, fs['z'] - .046), up, .050, .070, d=.02, bend=.004)
        for t in np.arange(fs['t0'] + .1, fs['t1'], 1.05): W.board(w3(fs['s1'] - .075, t, -.15), w3(fs['s1'] - .08, t + .01, fs['z'] - .02), ax, .075, .070, d=.016, bend=.003)
        W.board(w3(fs['s1'] - .035, fs['t0'], fs['z'] - .17), w3(fs['s1'] - .035, fs['t1'], fs['z'] - .17), ac, .145, .024, d=.013, bend=.005); W.board(w3(fs['s1'] - .035, fs['t0'], fs['z'] - .325), w3(fs['s1'] - .035, fs['t1'] - .5, fs['z'] - .33), ac, .150, .024, d=.013, bend=.006)
    pn = s.c.get('panel', dict(t0=1.70, t1=2.62, x=-.97, z0=.48, z1=1.62, lean=.20))
    if pn:
        face = nrm3(ac + np.array([0, 0, pn['lean'] / (pn['z1'] - pn['z0'])])); L_ = lambda t, q, o=0.: w3(pn['x'] - pn['lean'] * q, t, pn['z0'] + (pn['z1'] - pn['z0']) * q) + face * o
        for t in (pn['t0'] + .13, pn['t1'] - .12): W.board(L_(t, -.02, .034), L_(t + r.normal(0, .03), 1.06 + r.uniform(0, .05), .034), face, .098, .052, d=.014, wear=.4, bend=.006, chew=.012)
        for q in np.arange(.09, .99, .122): W.board(L_(pn['t0'] - r.uniform(0, .06), q + r.normal(0, .006)), L_(pn['t1'] + r.uniform(0, .07), q + r.normal(0, .010)), face, .118, .022, d=.012, bend=.006, chew=.010)
    fr = s.c.get('frame', dict(t0=1.98, t1=2.78, x=.80, z1=1.62, lean=.46))
    if fr:
        face = nrm3(-ac + np.array([0, 0, fr['lean'] / fr['z1']])); L_ = lambda t, z, o=0.: w3(fr['x'] + fr['lean'] * z / fr['z1'], t, z) + face * o
        for t, e_ in ((fr['t0'], .10), (fr['t1'], -.05)): W.board(L_(t, -.12), L_(t + e_ * .4, fr['z1'] + e_), face, .112, .092, d=.014, wear=.35, bend=.008, chew=.02)
        for z in (.38, .80, 1.20): W.board(L_(fr['t0'] - .10, z + r.normal(0, .02), .060), L_(fr['t1'] + .10, z + r.normal(0, .02), .060), face, .118, .028, d=.012, bend=.005, chew=.012)
    # revetment on the right, nearer than the breach
    R0_ = s.c.get('revet', [.55, 1.85]); xr = lambda t, z: tr.wr + .11 * float(n1(np.array([t]), 1.9, 3)[0]) - .02 + .13 * z
    for z in (.30, .47, .645, .80, .97): W.board(w3(xr(R0_[0], z) + r.normal(0, .008), R0_[0] - r.uniform(0, .12), z), w3(xr(R0_[1], z) + r.normal(0, .008), R0_[1] + r.uniform(0, .16), z + r.normal(0, .012)), ac * -1, .150, .026, d=.012, bend=.006, chew=.006)
    for t in (R0_[0] + .15, R0_[1] - .12): W.board(w3(xr(t, 0) - .055, t, -.2), w3(xr(t, 1.2) - .07 + r.normal(0, .02), t + r.normal(0, .02), 1.27), ac * -1, .070, .066, d=.014, bend=.006)
    # revetment on the left, beside the camera: rough boards held against the earth by driven stakes
    rl = s.c.get('revetl')
    if rl:
        uu = np.linspace(tr.K[2], tr.K[3], 120); t0, t1 = rl.get('t', [-1.7, .80])
        def xl(t, z): x_, z_ = tr.section(uu, np.full(120, float(t))); o = np.argsort(z_); return float(np.interp(z, z_[o], x_[o]))
        lay = lambda ta, tb, z: float(np.percentile([xl(t, z + e_) for t in np.linspace(ta, tb, 9) for e_ in (-.05, 0., .05)], 88)) + .014; tm = (t0 + t1) / 2; top = 0.
        for z in rl.get('z', [.55, .71, .87, 1.03, 1.17]): A_, B_ = lay(t0, tm, z), lay(tm, t1, z); top = max(top, z); W.board(w3(A_ + r.normal(0, .006), t0 - r.uniform(0, .1), z + r.normal(0, .006)), w3(B_ + r.normal(0, .006), t1 + r.uniform(-.10, .16), z + r.normal(0, .010)), ac, r.uniform(.140, .152), .026, d=.012, bend=.007, chew=.007)
        for t in rl.get('posts', [t0 + .45, tm + .12, t1 - .14]): lo_, hi_ = lay(t - .1, t + .1, .60), lay(t - .1, t + .1, top); W.board(w3(max(lo_, hi_) + .058 + .02, t, .20), w3(max(lo_, hi_) + .052 - .015, t + r.normal(0, .02), top + r.uniform(.10, .17)), ac, .078, .070, d=.015, bend=.007, chew=.010)
    # the dugout
    e = tr.end; a, b, h = -.50, .42, 1.30
    for x in (a, b): W.board(w3(x, e - .02, -.2), w3(x + .01, e, h), ax * -1, .155, .150, d=.014, wear=.22, bend=.004)
    W.board(w3(-1.30, e - .015, h + .075), w3(1.42, e + .02, h + .085), ax * -1, .165, .160, d=.014, wear=.22, bend=.005)
    W.board(w3(-1.40, e + .125, h + .185), w3(1.50, e + .130, h + .180), ax * -1, .25, .030, d=.013, bend=.004)                     # closes the chink between lintel and roof
    for x0, x1 in ((-1.42, a - .06), (b + .06, 1.55)):
        z = .10
        while z < h - .02: hgt = r.uniform(.135, .165); W.board(w3(x0, e + .055, z + hgt / 2), w3(x1, e + .05, z + hgt / 2 + r.normal(0, .006)), ax * -1, hgt - .006, .028, d=.013, bend=.004, chew=.004); z += hgt
    for k, t in enumerate(np.arange(e - .20, e + 1.55, .165)): W.board(w3(-1.35, t, h + .185), w3(1.55, t + r.normal(0, .01), h + .185 + r.normal(0, .004)), up, .158, .034, d=.03, bend=.005)
    for sd, x in ((-1, a - .07), (1, b + .07)):
        for z in np.arange(.08, h, .16): D.board(w3(x, e + .05, z), w3(x + .02 * sd, e + 1.9, z), ac * -sd, .152, .026, d=.04)
    for x in np.arange(a - .05, b + .15, .16): D.board(w3(x, e + 1.72, -.1), w3(x, e + 1.72, h + .1), ax * -1, .152, .026, d=.04)
    for t in np.arange(e + .1, e + 1.8, .16): D.board(w3(a - .2, t, h - .01), w3(b + .2, t, h - .01), up * -1, .152, .026, d=.05)
    dk = bpy.data.materials.new('dark'); dk.use_nodes = True; dk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.030, .022, .015, 1); dk.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.
    def quad(*q): mesh_obj('dark', np.array(q), np.array([[0, 1, 2, 3]]), dk, smooth=False)
    quad(w3(-1.7, e + .10, -.3), w3(a - .02, e + .10, -.3), w3(a - .02, e + .10, h + .16), w3(-1.7, e + .10, h + .16)); quad(w3(b + .02, e + .10, -.3), w3(1.8, e + .10, -.3), w3(1.8, e + .10, h + .16), w3(b + .02, e + .10, h + .16)); quad(w3(a - .12, e + .06, -.3), w3(a - .12, e + 2.1, -.3), w3(a - .12, e + 2.1, h + .2), w3(a - .12, e + .06, h + .2)); quad(w3(b + .12, e + .06, -.3), w3(b + .12, e + 2.1, -.3), w3(b + .12, e + 2.1, h + .2), w3(b + .12, e + .06, h + .2)); quad(w3(-.8, e + 1.8, -.3), w3(.8, e + 1.8, -.3), w3(.8, e + 1.8, h + .2), w3(-.8, e + 1.8, h + .2)); quad(w3(-1.7, e + .06, h + .165), w3(1.8, e + .06, h + .165), w3(1.8, e + 2.2, h + .165), w3(-1.7, e + 2.2, h + .165)); quad(w3(-1.75, e + .16, h + .16), w3(1.85, e + .16, h + .16), w3(1.85, e + .16, h + .36), w3(-1.75, e + .16, h + .36)); quad(w3(-.8, e + .3, -.02), w3(.8, e + .3, -.02), w3(.8, e + 2.0, -.02), w3(-.8, e + 2.0, -.02))
    # a knife rest and stakes against the sky
    for x, t in s.c.get('cross', [[-1.95, 3.9], [-.9, e + 2.0], [.55, e + 2.25], [2.25, 3.1]]):
        z0 = height(s, *tr.world(np.clip(x, -2.4, 2.6), min(t, e - .1))) if t < e else h + .55
        for sg in (-1, 1): q = r.uniform(.30, .42); C.board(w3(x - sg * q, t + .058 * sg, z0 - .16), w3(x + sg * q * .85, t - .058 * sg, z0 + r.uniform(.66, .92) + .06 * sg), ax * -1, .112, .108, d=.02, bend=.016, wear=.96, chew=.03)
    W.build(timber('timber'), 'timber'); C.build(timber('stake', tex='rough_wood', size=1.6, tone=(.30, .27, .24), splash=0.), 'stake'); D.build(timber('inside', tone=(.62, .56, .48)), 'inside'); u, t = np.meshgrid(np.linspace(-1.35, 1.55, 340), np.linspace(e - .28, e + 1.5, 210), indexing='ij'); X, Y = tr.world(u.ravel(), t.ravel()); s.log('wood', len(W.V), len(D.V)); return np.c_[X, Y, np.full(len(X), h + .203)]


def gltf(uid, M, size=None, dark=1., turn=(0, 0, 0), name=None, keep=None):
    """A scan from Objaverse, its centre on the origin of M, its largest side `size` metres."""
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{A}/objaverse/{uid}.glb'); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); ms = [o for o in new if o.type == 'MESH' and (keep in (None, 'one') or any(k in o.name for k in keep))]
    if keep == 'one': ms = [max((o for o in new if o.type == 'MESH'), key=lambda o: max(o.dimensions))]
    for o in new:
        if o.type == 'MESH' and o not in ms: o.hide_render = True
    P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in ms]); lo, hi = P.min(0), P.max(0); k = size / float((hi - lo).max()) if size else 1.; E = bpy.data.objects.new(name or uid[:6], None); bpy.context.scene.collection.objects.link(E); R = Matrix.Rotation(rad(turn[2]), 4, 'Z') @ Matrix.Rotation(rad(turn[1]), 4, 'Y') @ Matrix.Rotation(rad(turn[0]), 4, 'X'); Q = (P - (lo + hi) / 2) * k @ np.array(R.to_3x3()).T; E.matrix_world = M @ Matrix.Translation((0, 0, -float(Q[:, 2].min()))) @ R @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((lo + hi) / 2))
    for o in new:
        if o.parent is None and o is not E: o.parent = E
    if dark != 1.:
        for o in ms:
            for m in o.data.materials:
                if m and m.use_nodes and not m.get('dk'):
                    m['dk'] = 1; g = G(m.node_tree)
                    for q in list(m.node_tree.nodes):
                        if q.type == 'BSDF_PRINCIPLED':
                            i = q.inputs['Base Color']
                            if i.is_linked: g.set(q, 'Base Color', g.mix(1., i.links[0].from_socket, (dark, dark * .95, dark * .88, 1), 'MULTIPLY'))
                            else: i.default_value = [v * dark for v in i.default_value[:3]] + [1]
    return E, ms


def things(s):
    """Rifles, ammunition, packs, a ladder: put down by men who thought they would be back in a minute."""
    tr = s.tr
    for k in s.c.get('things', []):
        x, t, z, yaw, tx, ty, sc_ = k[1:8]; X, Y = tr.world(x, t); z0 = height(s, X, Y) if z is None or k[8:9] == ['g'] else 0.; M = Matrix.Translation((X, Y, z0 + (z or 0.))) @ Matrix.Rotation(rad(yaw - s.c.get('axis', tr.AX)), 4, 'Z') @ Matrix.Rotation(rad(tx), 4, 'X') @ Matrix.Rotation(rad(ty), 4, 'Y'); dk = k[9] if len(k) > 9 else .8
        if len(k[0]) == 32: gltf(k[0], M, sc_, dk, tuple(k[10]) if len(k) > 10 else (0, 0, 0), keep=k[11] if len(k) > 11 else None)
        else: prop(k[0], M @ Matrix.Scale(sc_, 4), None, dark=dk)
    s.log('things', len(s.c.get('things', [])))


def green(s, seed=6):
    """Tufts that still hang on at the lip and in the slide."""
    r = np.random.default_rng(seed); tr = s.tr; n = s.c.get('tufts', 26); L = []
    for k in range(n):
        sd = -1 if r.random() < .5 else 1; t = r.uniform(-1.2, tr.end - .3); lip = r.random() < .6; hi = r.uniform(.93, 1.0) if lip else r.uniform(.35, .85); K = tr.K; u = K[2] + (1 - hi) * (K[3] - K[2]) if sd < 0 else K[6] + hi * (K[7] - K[6]); p = tr.P(np.array([[u]]), np.array([[t]]))[0, 0]; q = tr.P(np.array([[u + .06, u - .06]]), np.array([[t, t]]))[0]; w = tr.P(np.array([[u, u]]), np.array([[t + .06, t - .06]]))[0]; m = np.cross(q[0] - q[1], w[0] - w[1]); m /= np.linalg.norm(m); inw = np.array([*tr.world(-sd, 0), 0.]); m = m if m @ (inw + [0, 0, .6]) > 0 else -m; ax = m * .75 + np.array([0, 0, .55]); ax /= np.linalg.norm(ax); L.append((p - m * .015, ax, r.uniform(.45, .95) * (1. if lip else .7)))
    src = {}
    for nm in ('grass_medium_01', 'grass_medium_02'):
        E_, ob = prop(nm, Matrix.Translation((0, 0, -50)), None, dark=1.); src[nm] = [o for o in ob if o.type == 'MESH']
        for m in {m for o in src[nm] for m in o.data.materials if m and m.use_nodes and not m.get('dry')}:
            m['dry'] = 1; g = G(m.node_tree)                                                                          # half dead: straw and olive instead of lawn
            for q in list(m.node_tree.nodes):
                if q.type == 'BSDF_PRINCIPLED' and q.inputs['Base Color'].is_linked: src_ = q.inputs['Base Color'].links[0].from_socket; h = g.new('HueSaturation', Saturation=.55, Value=.95); g.set(h, 'Color', src_); g.set(q, 'Base Color', g.mix(1., h.outputs[0], (1.02, .78, .50, 1), 'MULTIPLY'))
    for p, ax, k in L:
        nm = ('grass_medium_01', 'grass_medium_02')[r.integers(2)]; o = src[nm][r.integers(len(src[nm]))].copy(); bpy.context.scene.collection.objects.link(o); o.parent = None; o.matrix_world = Matrix.Translation(p) @ Vector(ax).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.3), 4, 'Z') @ Matrix.Scale(k * .75, 4)
    s.log('tufts', n)


def coil(s, pts, r0=.30, pitch=.20, seed=9):
    """Barbed wire thrown down in coils along the parapet: loops of uneven size that lean and catch in each other. pts: (across, along, height of the axis)."""
    r = np.random.default_rng(seed); A_ = np.array([[*s.tr.world(x, t), z] for x, t, z in pts]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A_, axis=0), axis=1))]; n = int(l[-1] / pitch * 110); u = np.linspace(0, l[-1], n); c = np.stack([np.interp(u, l, A_[:, k]) for k in range(3)], 1); T_ = np.gradient(c, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; S_ = np.cross(T_, [0, 0, 1.]); S_ /= np.linalg.norm(S_, axis=1)[:, None]; U_ = np.cross(S_, T_); ph = 2 * np.pi * u / pitch; k = u / pitch; w = lambda f, q: n1(k, f, q).ravel()
    rad_ = r0 * (1 + .30 * w(2.1, 41) + .16 * w(.35, 42)); X = c + S_ * (np.cos(ph) * rad_)[:, None] + U_ * (np.sin(ph) * rad_ * (1 + .2 * w(3., 43)))[:, None] + T_ * (.55 * pitch * w(.8, 44) + .10 * np.sin(ph + 1.) * w(2.5, 45))[:, None]; X[:, 2] = np.maximum(X[:, 2], c[:, 2] - r0 * .8); C, R = [], []; D = np.gradient(X, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; a = np.cross(D, [.3, .2, .9]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(D, a); tw = np.arange(n) * .9
    for q in (0, np.pi): C.append(X + .0021 * (np.cos(tw + q)[:, None] * a + np.sin(tw + q)[:, None] * b)); R.append(np.full(n, .0013))
    step = max(6, int(.085 / max(np.linalg.norm(np.diff(X, axis=0), axis=1).mean(), 1e-4)))
    for i in range(5, n - 5, step):
        for q in range(2): e = r.normal(0, 1, 3); e -= D[i] * (e @ D[i]); e /= np.linalg.norm(e); v = np.linspace(-1, 1, 6)[:, None]; C.append(X[i] + e * v * .015 + D[i] * (.004 * np.sin(v * 3) + (q - .5) * .006)); R.append(np.r_[.0003, np.full(4, .0011), .0003])
    m, t, out = nodes('coil'); g = G(t); nn = g.new('TexNoise', Scale=60., Detail=3.); g.set(nn, 'Vector', g.new('TexCoord').outputs['Object']); p = g.new('BsdfPrincipled', Roughness=.60, Metallic=.6); g.set(p, 'Base Color', g.mix(nn.outputs[0], (.040, .023, .015, 1), (.115, .080, .058, 1))); t.links.new(p.outputs[0], out.inputs[0]); cu = bpy.data.hair_curves.new('coil'); cu.add_curves([len(q) for q in C]); cu.position_data.foreach_set('vector', np.concatenate(C).astype(np.float32).ravel()); at = cu.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.concatenate(R).astype(np.float32)); cu.materials.append(m); o = bpy.data.objects.new('coil', cu); bpy.context.scene.collection.objects.link(o); return o


def pools(s, seed=4):
    """Rain water in the low places of the floor."""
    from scene3 import water
    m = water(); lv = s.c.get('water', .012)
    if lv is None: return
    u, t = np.meshgrid(np.linspace(-1.05, 1.1, 90), np.linspace(-2., s.tr.end - .05, 260), indexing='ij'); X, Y = s.tr.world(u, t); mesh_obj('pool', np.stack([X, Y, np.full_like(X, lv)], -1).reshape(-1, 3), grid_faces(X.shape), m)


def light(s, c):
    c.get('flag') and flag(s, **c['flag'])
    for k in c.get('keys', []): T.key(s.sc, *k)
    su = c.get('sun'); k = c.get('sky', 'kloofendal_overcast'); tn = c['turn'] if 'turn' in c else (sunaz(k) - su[0]) if su and c.get('sky_sun') else 0.; hdri(s.sc, k, c.get('sky_e', 1.), tn, tint=tuple(c.get('sky_tint', [1, 1, 1])), sat=c.get('sky_sat', 1.)); su and T.sun(s.sc, *su)


def flag(s, t0=-2.6, t1=2.2, keep=.12, gap=.09, soft=1.1):
    """What a gaffer hangs beside a wall: a net that lets only `keep` of the sun through, following the left wall a hand's breadth away; nobody sees it."""
    from actor import G, nodes; tr = s.tr; t = np.linspace(t0, t1, 60); u = np.linspace(tr.K[1] + .06, tr.K[3] - .2, 34); U, T_ = np.meshgrid(u, t); x, z = tr.section(U, T_); X, Y = tr.world(x + gap, T_); i = np.arange(U.size).reshape(U.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); m, tt, out = nodes('net'); g = G(tt); b = g.new('BsdfTransparent'); a = g.new('Attribute'); a.attribute_name = 'pass'; g.set(b, 'Color', a.outputs['Color']); tt.links.new(b.outputs[0], out.inputs[0])
    o = mesh_obj('flag', np.stack([X, Y, z + gap * .15], -1).reshape(-1, 3), q, m); set_attr(o, 'pass', (keep + (1 - keep) * ss(t1 - soft, t1, T_)).ravel()); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False


def shade(s, c, i):
    import air; t = time.time(); air.sunmap(s.sc, c['sun'][0], c['sun'][1], (c['out'] % i)[:-4], centre=(0., s.tr.end * .5 + .6, 1.2)); print('sun picture', round(time.time() - t, 1), 's', flush=True)


def trench(c):
    if c.get('quick'): c.update(wire=False, wire3=[], coils=[], glow=0, tufts=0, litter=[300, 100, 20, 4, 6, 6], things=[], water=None)      # looking at the men only
    s = Place(c); tr = s.tr; eye, at, lens = np.array(c.get('eye', [.06, -2.62, 1.47]), float), np.array(c.get('at', [.13, 0., 1.315]), float), c.get('lens', 35.); asp = c.get('aspect', 2.388); s.H = lambda x, y: height(s, x, y); earthwork(s, eye, at, lens, s.w, asp, px=c.get('px', 1.6)); roof = carpentry(s); B = courses(s, **c.get('bags', {}), roof=roof); B.build(burlap()); c.get('litter') is not False and litter(s, *([tuple(c['litter'])] if c.get('litter') else [])); things(s); pools(s); c.get('tufts') != 0 and green(s)
    if c.get('wire') is not False:
        P = [tr.world(x, t) for x, t in c.get('wire', [[-2.15, .6], [-2.05, 2.2], [-2.2, 3.9], [-1.7, tr.end + .9]])]; wire(s, [(x, y, .4 * i) for i, (x, y) in enumerate(P)], seed=5); P = [tr.world(x, t) for x, t in c.get('wire2', [[2.3, tr.end + .3], [2.25, 3.9], [2.35, 2.0], [2.2, .5]])]; wire(s, [(x, y, 2.2 + .5 * i) for i, (x, y) in enumerate(P)], seed=8)
    if not c.get('quick'): P = [tr.world(x, t) for x, t in c.get('wire3', [[-1.7, tr.end + 2.3], [-.2, tr.end + 2.6], [1.2, tr.end + 2.4], [2.4, tr.end + 2.2]])]; wire(s, [(x, y, 1.1 + .7 * i) for i, (x, y) in enumerate(P)], seed=12)
    for i, k in enumerate(c.get('coils', [[[-2.0, .2, 1.98], [-1.95, 2.0, 1.95], [-1.9, 4.4, 1.92]], [[2.35, .4, 1.80], [2.3, 2.6, 1.70], [2.0, 4.6, 1.84]], [[-1.6, tr.end + 1.3, 2.02], [.2, tr.end + 1.5, 1.98], [2.0, tr.end + 1.3, 2.0]]])): coil(s, k, seed=9 + i)
    if c.get('glow', 1.): X, Y = tr.world(.12, tr.end + 1.15); T.lamp(s.sc, (X, Y, .72), 5. * c.get('glow', 1.), (1, .52, .20), .03)
    for k in c.get('clouds', []): X, Y = tr.world(*k['at']); card(k['name'], (X, Y, k.get('z', 1.)), k['h'], eye, tuple(k.get('sun', [.30, .30, .30])), tuple(k.get('sky', [.62, .63, .65])), tuple(k.get('albedo', [.62, .61, .60])), k.get('k', 1.), k.get('flip', False), dens=k.get('dens', 1.), feather=True)
    if c.get('pair'):
        import soldiers2; [setattr(soldiers2, k_, tuple(v_) if isinstance(v_, list) else v_) for k_, v_ in {**dict(OLIVE=(.070, .061, .034), KHAKI=(.148, .110, .062), BLEACH=.45, GRIME=.55), **c.get('cloth', {})}.items()]; X, Y = c.get('men', [.15, 0.]); fl_ = s.P[s.isfloor > 0]; f = fl_[np.argsort(np.linalg.norm(fl_[:, :2] - [X, Y], axis=1))[:400], 2]; print('ground under the men', np.percentile(f, [5, 50, 95]).round(3), 'nearest floor point', np.linalg.norm(fl_[:, :2] - [X, Y], axis=1).min().round(2), flush=True); M = Matrix.Translation((X, Y, float(np.median(f)) + c.get('lift', 0.))) @ Matrix.Rotation(rad(180. + c.get('yaw', 0.)), 4, 'Z'); s.men2 = soldiers2.pair_of(R0 + '/work/pair/' + c['pair'], M, fine=c.get('fine', 1))[0]; s.log('men')
    light(s, c); k = c.get('cam', {}); eye, at, lens = np.array(k.get('eye', eye), float), np.array(k.get('at', at), float), k.get('lens', lens); T.camera(s.sc, eye, at, lens, c.get('fstop', 0.), float(np.linalg.norm(np.array(c['focus'], float) - eye)) if c.get('focus') else None, c.get('cam_roll', 0.), clip=6000.); return s, lambda f: None


if __name__ == '__main__':
    c = json.loads(sys.argv[sys.argv.index('--') + 1]); t0 = time.time(); s, pose = trench(c); print('built', round(time.time() - t0, 1), 's', flush=True); T.settings(s.sc, c.get('w', 960), c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 5), threads=c.get('threads', 0))
    if 'border' in c: r = s.sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c['border']
    if not c.get('alts'): print('frame', round(T.shoot(s.sc, c['out'] % 0), 1), 's', flush=True); c.get('air') and c.get('sun') and shade(s, c, 0)
    for i, a in enumerate(c.get('alts', [])):                                         # the same set under other light: sun, sky, lamps
        for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and (o.data.type == 'SUN' or o.name.startswith('key'))]: bpy.data.objects.remove(o)
        light(s, {**c, **a}); print('frame', i, round(T.shoot(s.sc, c['out'] % i), 1), 's', flush=True); c.get('air') and shade(s, {**c, **a}, i)
