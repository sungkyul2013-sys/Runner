"""The broken trench beside the shell hole: two clay walls higher than a man, sandbags, duckboards, what a company left standing about,
an overcast noon. Two soldiers stand in it and hold each other. python trench.py -- '{"shot": ...}'
World: metres, z up. The trench runs along its own axis t (s is across, to the right); the camera stands in it looking along +y."""
import bpy, os, sys, json, math, time, glob, numpy as np, cv2
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, fields as F, earth as E
from actor import G, nodes, mesh_obj, set_attr
from scene2 import Set, hdri, A, R0, ss, rad, SUNAZ
from scene3 import prop, photo, grey, stump_mesh, charred, card, wire
TEX = A + '/polyhaven/tex'
E.SIZE.update(excavated_soil_wall=2.0, brown_mud_leaves_01=2.0)
fbm = lambda P, w, o=4, s=0, g=.5: E.fbm(P, w, o, s, g)
n1 = lambda t, w, s=0, o=3: E.fbm(np.c_[np.ravel(t), np.zeros(np.size(t)), np.zeros(np.size(t))], w, o, s).reshape(np.shape(t))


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
        on = ss(k[3], k[4] + .1, u) * ss(k[6], k[5] - .1, u); z = z + s.floor(x, t) * on; out = 1 - ss(k[1] - .6, k[1] + .1, u) * ss(k[8] + .6, k[8] - .1, u); z = z + out * (.10 * n1(t + 3. * x, 1.9, 9) + .05 * n1(t - 2. * x, .8, 10)); return x, z
    def top(s, side, t):
        """Lip of the wall: (across, height)."""
        u = np.full(np.shape(t), s.K[1] if side < 0 else s.K[8]); return s.section(u, np.asarray(t, float))
    def P(s, u, t): x, z = s.section(u, t); X, Y = s.world(x, t); return np.stack([X, Y, z], -1)


class Place(Set):
    def __init__(s, c): s.c = c; s.sc = T.stage(c); s.w = c.get('w', 960); s.t0 = time.time(); s.tr = Trench(c)
    def log(s, *a): print(*a, round(time.time() - s.t0, 1), 's', flush=True)


def view(eye, at, lens, aspect):
    f = np.asarray(at, float) - eye; f /= np.linalg.norm(f); rt = np.cross(f, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, f); tw = 18. / lens; th = tw / aspect
    def sees(P, m=.06, pad=.20): q = P - eye; d = q @ f; return (d > .05) & (np.abs(q @ rt) < d * tw * (1 + m) + pad) & (np.abs(q @ up) < d * th * (1 + m) + pad)
    return sees, 2 * tw


def grid_faces(shape, flip=False): i = np.arange(shape[0] * shape[1]).reshape(shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return q[:, ::-1] if flip else q


def earthwork(s, eye, at, lens, w, aspect, px=1.6, seed=5):
    """Walls, floor and old surface: real relief as fine as the picture needs, coarse where it only keeps light out."""
    tr = s.tr; sees, ang = view(np.asarray(eye, float), at, lens, aspect); ang /= w; wall = E.soil('wall', wall='excavated_soil_wall', top='burned_ground_01', tint=(.86, .78, .70), toptint=(.60, .55, .48), bump=.62, wet=1., dust=.55); mud = E.soil('mud', wall='brown_mud_03', top='brown_mud_rocks_01', tint=(1.05, .84, .66), toptint=(.95, .80, .66), bump=.7, wet=1.15, dust=.12, amp=(.030, .014)); s.wallmat, s.mudmat = wall, mud; parts = []; tot = 0
    def normals(P): a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n
    def dress(P, N, u, t, least, floor):
        k = tr.K; z = P[:, 2]; a, b = fbm(P, .55, 4, 91), fbm(P, 2.1, 3, 92); rel = z / tr.depth
        if floor: Q, A_ = E.skin(P, N, seed + 3, wall='brown_mud_03', top='brown_mud_rocks_01', amp=(.030, .014), mix=ss(-.1, .7, a) * .8, k=.42, least=least, mid=.35); A_['damp'] = np.clip(.95 - 5. * np.maximum(P[:, 2] - .02, 0) + .25 * a, .25, 1.15); A_['humus'] = .25 * ss(.1, .8, b); return Q, A_
        lipu = np.minimum(np.abs(u - k[2]), np.abs(u - k[7])); outer = ss(k[2] + .25, k[1] - .1, u) + ss(k[7] - .25, k[8] + .1, u); foot = ss(.45, .0, rel); Q, A_ = E.skin(P, N, seed, wall='excavated_soil_wall', top='burned_ground_01', amp=(.034, .011), mix=np.clip(outer, 0, 1), k=.55 + .35 * foot + .25 * np.clip(a, 0, 1), least=least, mid=.85); A_['humus'] = np.clip(ss(.80, .95, rel + .10 * a) * (1 - outer) * .85 + .25 * ss(.35, .9, b), 0, 1); A_['damp'] = np.clip(ss(.55, .0, rel + .16 * a) * .95 + .45 * ss(.25, .8, b) * (1 - outer), 0, 1.1); A_['soot'] = .45 * ss(.45, .95, a + .5 * b); return Q, A_
    cuts = c_ = [-1.9, -1.35, -.8, -.25, .35, 1.0, 1.8, 2.8, 4.0, 5.4, s.tr.end + .4]; K = tr.K; regions = [(K[0], K[1] + .02, 0), (K[1], K[4] + .10, 0), (K[4], K[5], 1), (K[5] - .10, K[8], 0), (K[8] - .02, K[9], 0)]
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
    L = lambda size, lv, k, sd, m: [(E.lump(sd + j, size, lv, m, name=f'l{lv}'), size) for j in range(k)]; sz = lambda m, a, sg, lo, hi: np.clip(np.exp(r.normal(math.log(a), sg, m)), lo, hi); W = s.wallmat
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
    c = g.mix(.35, I('Diffuse', False), J('Diffuse', False)); c = g.mix(1., c, g.mix(r, (.74, .66, .54, 1), (1.12, 1.02, .88, 1)), 'MULTIPLY'); a, b, e = nz(.21, 6., .65), nz(.055, 5., .6, 3.), nz(.62, 3., .5, 7.); c = g.mix(1., c, g.mix(a, (.62, .59, .55, 1), (1.12, 1.12, 1.10, 1)), 'MULTIPLY')
    geo = g.new('NewGeometry'); up = g.new('SeparateXYZ'); g.set(up, 0, geo.outputs['Normal']); w = g.ramp(g.m('ADD', g.m('ADD', g.m('MULTIPLY', low, .75), g.m('MULTIPLY', a, .55)), g.m('MULTIPLY', e, .35)), .62, 1.05); c = g.mix(w, c, g.mix(1., c, (.36, .31, .25, 1), 'MULTIPLY')); d = g.ramp(g.m('ADD', g.m('ADD', b, g.m('MULTIPLY', a, .55)), g.m('ADD', g.m('MULTIPLY', low, .30), g.m('MULTIPLY', up.outputs[2], .10))), .92, 1.22); c = g.mix(g.m('MULTIPLY', d, .80), c, (.105, .072, .043, 1))
    n = g.new('NormalMap', Strength=1.1); g.set(n, 'Color', I('nor_gl', True)); bp = g.new('Bump', Distance=.0016, Strength=.8); g.set(bp, 'Height', g.m('ADD', grey(g, I('Displacement', True)), g.m('MULTIPLY', d, .8))); g.set(bp, 'Normal', n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=.95); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', .96, g.m('MULTIPLY', w, .22))); g.set(p, 'Specular IOR Level', .22); g.set(p, 'Sheen Weight', .12) if 'Sheen Weight' in p.inputs else None; g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def finer(V, F, uv, seam):
    """One round of Catmull-Clark on quads, corner data carried along (numpy)."""
    n, m = len(V), len(F); e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2); es = np.sort(e, 1); key, inv = np.unique(es[:, 0].astype(np.int64) * n + es[:, 1], return_inverse=True); ne = len(key); a, b = key // n, key % n; fc = V[F].mean(1); cnt = np.bincount(inv, minlength=ne)[:, None]; fe = np.stack([np.bincount(inv, np.repeat(fc[:, k], 4), minlength=ne) for k in range(3)], 1); ep = np.where(cnt == 2, (V[a] + V[b] + fe) / 4, (V[a] + V[b]) / 2); va = np.bincount(F.ravel(), minlength=n)[:, None].astype(float); Q = np.stack([np.bincount(F.ravel(), np.repeat(fc[:, k], 4), minlength=n) for k in range(3)], 1) / va; mid = (V[a] + V[b]) / 2; ve = np.bincount(np.r_[a, b], minlength=n)[:, None]; R = np.stack([np.bincount(np.r_[a, b], np.r_[mid[:, k], mid[:, k]], minlength=n) for k in range(3)], 1) / ve; nv = (Q + 2 * R + (va - 3) * V) / va; E_ = inv.reshape(-1, 4) + n; C = np.arange(m) + n + ne; P = np.r_[nv, ep, fc]; q = np.stack([np.stack([F[:, k], E_[:, k], C, E_[:, (k - 1) % 4]], 1) for k in range(4)], 1).reshape(-1, 4); u = uv.reshape(-1, 4, 2); um = (u + np.roll(u, -1, 1)) / 2; uc = u.mean(1); U = np.stack([np.stack([u[:, k], um[:, k], uc, um[:, (k - 1) % 4]], 1) for k in range(4)], 1).reshape(-1, 2); sm = np.r_[seam, (seam[a] + seam[b]) / 2, seam[F].mean(1)]; return P, q, U, sm


class Bags:
    """Courses of sandbags. Every bag settles on what already lies there: its underside takes the shape of the ones below, its back sinks with it."""
    H = .009

    def __init__(s, place, box, seed=2, level=1):
        s.p = place; s.r = np.random.default_rng(seed); s.src = []; s.lo = np.array(box[:2], float); s.n = np.ceil((np.array(box[2:], float) - s.lo) / s.H).astype(int); s.top = np.full(s.n, -9., np.float32); s.out = []; s.level = level
        for f in sorted(glob.glob(R0 + '/work/bags/*.npz')):
            z = np.load(f); V, F, uv, sm = z['V'].astype(float), z['F'], z['uv'].astype(float), z['seam'].astype(float)
            for _ in range(level): V, F, uv, sm = finer(V, F, uv, sm)
            V = V - [(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()]; s.src.append((V, F, uv, sm))
    def raster(s, xy, z, fn=np.maximum, bad=-9.):
        I = np.full(s.n, bad, np.float32); i = ((xy - s.lo) / s.H).astype(int); k = ((i >= 0) & (i < s.n)).all(1); fn.at(I, (i[k, 0], i[k, 1]), z[k].astype(np.float32)); K = np.ones((5, 5), np.uint8); return cv2.morphologyEx(I, cv2.MORPH_CLOSE, K) if fn is np.maximum else cv2.morphologyEx(I, cv2.MORPH_OPEN, K)
    def ground(s, X, Y, Z): s.top = np.maximum(s.top, s.raster(np.c_[X, Y], Z))
    def lay(s, x, y, yaw, tilt=0., size=1., z=None, sag=.55):
        V, F, uv, sm = s.src[s.r.integers(len(s.src))]; V = V * size * np.array([1, s.r.choice([-1, 1]), 1]) if False else V * size; a = rad(yaw) + (np.pi if s.r.random() < .5 else 0); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, np.cos(rad(tilt)), -np.sin(rad(tilt))], [0, np.sin(rad(tilt)), np.cos(rad(tilt))]]); P = V @ R.T + [x, y, 0]; i = ((P[:, :2] - s.lo) / s.H).astype(int).clip(0, s.n - 1); lo_, hi_ = s.raster(P[:, :2], P[:, 2], np.minimum, 9.), s.raster(P[:, :2], P[:, 2]); m = (lo_ < 8) & (hi_ > -8); g = s.top; lift = np.where(m & (g > -8), g - lo_, np.nan); core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; v = lift[core & np.isfinite(lift)]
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

def timber(name='timber', tex='weathered_brown_planks', size=1.8, wet=.35, tone=(1.1, 1., .90)):
    """Sawn boards that have stood in the rain for two years. UV: metres along the grain, metres across, inside one photographed plank."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap').outputs[0]; mp = g.new('Mapping'); g.set(mp, 'Vector', uv); mp.inputs['Scale'].default_value = (1 / size, 1 / size, 1); I = lambda k, d: g.img(f'{TEX}/{tex}/{k}.jpg', d, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]; at, r, end = g.attr('at').outputs['Vector'], g.attr('rnd').outputs['Fac'], g.attr('end').outputs['Fac']
    def nz(w, det=5., ro=.6): n = g.new('TexNoise', Scale=1. / w, Detail=det, Roughness=ro); g.set(n, 'Vector', at); return n.outputs[0]
    c = g.mix(1., I('Diffuse', False), (*tone, 1), 'MULTIPLY'); c = g.mix(1., c, g.mix(r, (.66, .64, .61, 1), (1.22, 1.20, 1.16, 1)), 'MULTIPLY'); c = g.mix(end, c, (.050, .036, .025, 1)); a, b = nz(.16), nz(.035, 6., .65); geo = g.new('NewGeometry'); up = g.new('SeparateXYZ'); g.set(up, 0, geo.outputs['Normal']); d = g.ramp(g.m('ADD', g.m('ADD', b, g.m('MULTIPLY', a, .8)), g.m('MULTIPLY', up.outputs[2], .24)), .98, 1.32); c = g.mix(g.m('MULTIPLY', d, .85), c, (.085, .058, .036, 1)); w = g.m('MULTIPLY', g.ramp(g.m('ADD', a, g.m('MULTIPLY', up.outputs[2], .30)), .52, .85), wet); c = g.mix(w, c, g.mix(1., c, (.45, .40, .35, 1), 'MULTIPLY'))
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
