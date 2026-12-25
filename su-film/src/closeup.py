"""Close-ups at true size: the letter in real (photoscanned) hands, with the sleeves of the uniform. Metres; the letter lies in its own
frame (origin = the last full stop, x right, y up the page, z out of the paper) until `Page` bends it and puts it into the world."""
import bpy, os, sys, math, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree
import sheet as S, scanhand as H
from actor import mesh_obj, set_co, set_attr, Z
R0 = H.R0; nrm = H.nrm; ss = H.ss; rad = math.radians


def true_size(): S.K = .001; S.UM = 1e-6


class Page:
    """A folded and refolded sheet held in the air. bend: how it hangs (all angles small, so heights add up)."""
    def __init__(s, sh, M, arch=.010, sag=.006, foldx=9., foldy=11., curl=.004, seed=4):
        s.sh, s.M = sh, np.array(M); x, y = sh.w(np.array([0., S.W_, 74.]), np.array([0., S.H_, 98.])).T; s.x0, s.x1, s.fx = x; s.y1, s.y0, s.fy = y; s.arch, s.sag, s.ax, s.ay, s.curl = arch, sag, math.tan(rad(foldx) / 2), math.tan(rad(foldy) / 2), curl
    def bend(s, x, y):
        u = (x - (s.x0 + s.x1) / 2) / (s.x1 - s.x0) * 2; v = (y - (s.y0 + s.y1) / 2) / (s.y1 - s.y0) * 2; r = .0022; a = np.sqrt((x - s.fx) ** 2 + r * r) - r; b = np.sqrt((y - s.fy) ** 2 + r * r) - r; return s.arch * (1 - u * u) - s.sag * v * v * np.sign(-v) * .5 + s.ax * a * (1 - .35 * ss(0, 1, v)) - s.ay * b + s.curl * (np.clip(np.abs(u) - .55, 0, 1) ** 2 * 4.9 * np.sign(u + .2 * v) * np.abs(v))
    def __call__(s, X, Y, z): P = np.stack([X, Y, z + s.bend(X, Y)], -1); Q = P @ s.M[:3, :3].T + s.M[:3, 3]; return Q[..., 0].astype(np.float32), Q[..., 1].astype(np.float32), Q[..., 2].astype(np.float32)
    def at(s, x, y):
        """World position and frame (right, up, normal) of the paper at a point on the page."""
        e = .004; X = np.array([x, x + e, x - e, x, x]); Y = np.array([y, y, y, y + e, y - e]); P = np.stack(s(X, Y, s.sh.hill(X, Y)), -1).astype(float); dx, dy = nrm(P[1] - P[2]), nrm(P[3] - P[4]); n = nrm(np.cross(dx, dy)); return P[0], np.stack([dx, nrm(np.cross(n, dx)), n], 1)
    def dist(s, Q):
        """Signed distance to the bent sheet (front positive) and its normal there."""
        if not hasattr(s, 'kd'):
            st = .0012; X, Y = np.meshgrid(np.arange(s.x0, s.x1 + st, st), np.arange(s.y0, s.y1 + st, st)); s.g = np.stack(s(X, Y, s.sh.hill(X, Y)), -1).astype(float); a, b = np.gradient(s.g, axis=1), np.gradient(s.g, axis=0); s.gn = nrm(np.cross(a, b)).reshape(-1, 3); s.g = s.g.reshape(-1, 3); s.kd = cKDTree(s.g)
        d, j = s.kd.query(Q); n = s.gn[j]; h = ((Q - s.g[j]) * n).sum(1); lat = np.linalg.norm(Q - s.g[j] - h[:, None] * n, axis=1); return np.where(lat < .0018, h, 9.), n
    def mesh(s, mat, step=.00016, k='a', **kw):
        o = S.ground(s.sh, S.square((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2, s.x1 - s.x0, s.y1 - s.y0, step), mat, 'letter', k, place=s, **kw); me = o.data; c = s.at((s.x0 + s.x1) / 2, s.y0 + (s.fy - s.y0) * .5); n = len(me.polygons); v = np.zeros(n * 3, np.float32); me.polygons.foreach_get('center', v); i = int(np.argmin(np.linalg.norm(v.reshape(-1, 3) - c[0], axis=1))); front = float(np.dot(me.polygons[i].normal, c[1][:, 2])) > 0; set_attr(o, 'rear', np.full(len(me.vertices), 0. if front else 1., np.float32)); print('written side is the', 'front' if front else 'back', 'of the mesh', flush=True); return o


class Folding(Page):
    """The same sheet being closed: everything above the middle crease swings up and over by `lift` degrees (180 = shut)."""
    lift, soft, curlup, flip = 90., .0035, 14., False
    def __call__(s, X, Y, z):
        z = z + s.bend(X, Y); u = np.asarray(Y, float) - s.fy; L = s.y1 - s.fy; uu = np.linspace(-.012, L + .002, 700); th = np.radians(s.lift * ss(-s.soft, s.soft, uu) + s.curlup * np.clip(uu / L, 0, 1) ** 1.4); d = uu[1] - uu[0]; cy, cz = np.cumsum(np.cos(th)) * d, np.cumsum(np.sin(th)) * d; k = np.searchsorted(uu, -.0119); cy, cz = cy - cy[0] - .012, cz - cz[0]; on = u > -.0118; y0, z0, t0 = np.interp(u, uu, cy), np.interp(u, uu, cz), np.interp(u, uu, th); yy, zz = np.where(on, y0 - np.sin(t0) * z, u), np.where(on, z0 + np.cos(t0) * z, z); P = np.stack([X, s.fy + yy, zz], -1); Q = P @ s.M[:3, :3].T + s.M[:3, 3]; return Q[..., 0].astype(np.float32), Q[..., 1].astype(np.float32), Q[..., 2].astype(np.float32)


class Held:
    """A scanned hand gripping something thin: `pose` from scanhand; put(point, normal, direction) lays thumb on the front and fingers behind."""
    def __init__(s, which='grip', pose=None, fingers=('thumb', 'index'), gap=.0002, right=False, mud=.35, name='hand', size=1., base=None, seed=0):
        s.h = h = H.Hand(which); s.P = pose or h.pinch(base or {}, fingers=fingers, gap=gap); X = h.pose(s.P); s.flip = bool(right) == bool(h.left); s.X = X * size; F = h.F
        if s.flip: s.X = s.X * [-1, 1, 1]; F = F[:, ::-1]
        s.F = F; s.size = size; N = s.normals = h.normals(X) * ([-1, 1, 1] if s.flip else 1); pd = {f: h.pad(f, X)[2] for f in ('thumb', 'index', 'middle')}; s.pads = {f: (s.X[i].mean(0), nrm(N[i].mean(0))) for f, i in pd.items()}; tj = h.joints[0] * size * ([-1, 1, 1] if s.flip else 1)
        # direction the thumb points in, after the pose: from its end joint to its tip
        k = (h.own == 0) & (np.abs(h.D[0] - h.reach[0][0]) < 2.); s.tdir = nrm(s.X[h.tips[0]] - s.X[k].mean(0)); s.name, s.mud = name, mud
        w = h.wrist * size * ([-1, 1, 1] if s.flip else 1); fw = h.frame[1] * ([-1, 1, 1] if s.flip else 1); up = h.frame[2] * ([-1, 1, 1] if s.flip else 1); s.wrist = (w, fw, up)
    def put(s, p, n, d, tilt=0., roll=0., slide=0., swing=0.):
        """p: point between the pads; n: from the fingers to the thumb; d: where the thumb points along the surface."""
        a, na = s.pads['thumb']; b, nb = s.pads['index']; m = nrm(nb - na); e = nrm(s.tdir - m * (s.tdir @ m)); A = np.stack([e, np.cross(m, e), m], 1); n = nrm(np.asarray(n, float)); d = np.asarray(d, float); d = nrm(d - n * (d @ n)); B = np.stack([d, np.cross(n, d), n], 1); c, q = math.cos(rad(roll)), math.sin(rad(roll)); B = B @ np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); t = rad(tilt); B = B @ np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); g = rad(swing) * (1 if s.flip else -1); B = B @ np.array([[1., 0, 0], [0, math.cos(g), -math.sin(g)], [0, math.sin(g), math.cos(g)]]); R = B @ A.T; s.R, s.t = R, np.asarray(p, float) - R @ ((a + b) / 2) + B[:, 0] * slide; s.W = s.X @ R.T + s.t; return s
    def write(s, tip, u, n, grip=.031, roll=0.):
        """Tripod grip: the pencil (from its tip along u) runs between the three pads and rests in the fork of thumb and index."""
        h = s.h; m = np.array([-1., 1, 1]) if s.flip else np.ones(3); J = h.joints * s.size * m; lat, fw, up = (h.frame[k] * m for k in range(3)); c = np.mean([s.pads[f][0] for f in ('thumb', 'index', 'middle')], 0); w = J[1, 3] + lat * .012 + up * .004; uh = nrm(w - c); ul = J[4, 3] - J[1, 3]; vh = nrm(ul - uh * (ul @ uh)); A = np.stack([uh, vh, np.cross(uh, vh)], 1); u = nrm(np.asarray(u, float)); v = nrm(-n + u * (n @ u)); a = rad(roll); v = v * math.cos(a) + np.cross(u, v) * math.sin(a); B = np.stack([u, v, np.cross(u, v)], 1); s.R = B @ A.T; s.t = np.asarray(tip, float) + u * grip - s.R @ c; s.W = s.X @ s.R.T + s.t; return s
    def grasp(s, tip, u, n, roll=0., grip=.030):
        """The same with the solved school grip (scanhand.tripod): s.trip = point on the shaft 30 mm behind the tip, and the shaft's direction, in the scan's own frame."""
        h = s.h; m = np.array([-1., 1, 1]) if s.flip else np.ones(3); J = h.joints * s.size * m; C, uh = s.trip[0] * m * s.size, nrm(s.trip[1] * m); ul = J[4, 3] - J[1, 3]; vh = nrm(ul - uh * (ul @ uh)); A = np.stack([uh, vh, np.cross(uh, vh)], 1); u = nrm(np.asarray(u, float)); v = nrm(-n + u * (n @ u)); a = rad(roll); v = v * math.cos(a) + np.cross(u, v) * math.sin(a); B = np.stack([u, v, np.cross(u, v)], 1); s.R = B @ A.T; s.t = np.asarray(tip, float) + u * grip - s.R @ C; s.W = s.X @ s.R.T + s.t; return s
    def settle(s, tip, u, B, want=-52., rolls=np.arange(-90, 91, 3.), grips=(.027, .030, .033, .036)):
        """Turn the hand about the pencil until its heel rests on the paper and the wrist lies where a writer's wrist lies. B: right, up, normal of the page."""
        N = B[:, 2]; best = None
        for roll in rolls:
            for g in grips:
                s.grasp(tip, u, N, roll, g); z = (s.W[::7] - tip) @ N; f = np.percentile(z, .08) * 1000; w = s.R @ s.wrist[0] + s.t - tip; wr = float(w @ N) * 1000; an = math.degrees(math.atan2(w @ B[:, 1], w @ B[:, 0])); da = (an - want + 180) % 360 - 180; e = max(0, -f) * 2.5 + max(0, f - .5) * .8 + max(0, 16 - wr) + max(0, wr - 34) * .6 + max(0, abs(da) - 12) * .35 + abs(g - .030) * 260; best = min(best or (1e9,), (e, roll, g, f, wr, an))
        s.grasp(tip, u, N, best[1], best[2]); print('writing hand: cost, roll, grip, lowest point mm, wrist height mm, wrist direction', np.round(best, 3).tolist(), flush=True); return s
    def press(s, surf, front=.0004, stiff=.0022):
        """Skin gives way at the paper: whatever lies beyond the sheet on the thumb's side or on the fingers' side is flattened against it."""
        own = s.h.own; d, up = surf(s.W); near = np.abs(d) < .012; th = own == 0; k = near & th & (d < front) & (d > -.006); s.W[k] += up[k] * (front - d[k])[:, None]; k = near & ~th & (d > -front) & (d < .006); s.W[k] -= up[k] * (d[k] + front)[:, None]; return s
    def build(s, base=(.385, .222, .150), red=.55, sub=0):
        import soldiers2; h = s.h; n = len(s.W); o = mesh_obj(s.name, s.W, s.F, soldiers2.skin(s.name + 'skin', base, s.mud, red, True, net=.12)); N = h.normals(h.smooth(h.pose(s.P), 10)); fw, up = h.frame[1], h.frame[2]; dors = -(N @ up); r = (np.abs(h.nuv[:, 0]) ** 4 + np.abs(h.nuv[:, 1] * 2 - 1) ** 3.4) ** .27
        for k, v in dict(kn=np.full(n, .05), dors=dors, nu=np.where(h.nail > 0, h.nuv[:, 0], 9.), nv=np.where(h.nail > 0, h.nuv[:, 1], 9.), ten=np.full(n, .05), tm=np.zeros(n), amp=np.zeros(n), low=.42 * ss(.012, .11, h.cav) * (r > 1.02) + .16 * ss(.25, 1.1, h.cav2)).items(): set_attr(o, k, v.astype(np.float32))
        if sub: m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = sub
        s.o = o; return o


def writer(c):
    """The writing hand with the solved three-finger grip; ring and little finger folded in under it."""
    z = json.load(open(R0 + '/work/tripod.json')); h = Held('grip', pose={**z['P'], 'ring': c.get('ring', [8., 0., 52., 24.]), 'little': c.get('little', [6., 0., 44., 20.])}, right=True, name='handR', mud=c.get('mud', .30)); h.trip = (np.array(z['C']), np.array(z['u'])); return h


def cloth(hand, name, who='north', side='left', fine=1, soil=.12, **kw):
    """A dressed sleeve with the pattern, seams and dirt of the uniform."""
    import soldiers2, stitch, subdiv; X, F, uv, piece = sleeve(hand, who=who, side=side, **kw); D = type('D', (), {})(); D.who = who; D.south = who == 'south'; g, mp = soldiers2.Soldier.maps(D, 'jacket'); d = np.load(R0 + '/work/uni3/a3.npz'); names = [str(q) for q in d[who + '_jacket_names']]; pid = np.full(len(F), names.index(piece)); at = stitch.Atlas.uv(D.atlas, uv.astype(float), pid); sh = subdiv.Shell(F.astype(np.int64), at, len(X), fine); sh.th = np.full(sh.n, .0012); Y, mid, N = sh(X.astype(float)); col = soldiers2.OLIVE if who == 'south' else soldiers2.KHAKI; o = mesh_obj(name, Y, sh.F, soldiers2.cotton(name, tuple(col), mp, D.size), sh.uv.reshape(-1, 2)); set_attr(o, 'low', np.full(len(Y), soil, np.float32)); return o


def sleeve(hand, src='uni3/a3.npz', who='north', side='left', over=.018, length=.34, turn=0., wide=1., mat=None, name='sleeve'):
    """The end of a real sleeve (from the dressed man in the crater), put over the cut of the scanned wrist."""
    import soldiers2, body, uniform2; Q = json.load(open(R0 + '/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); d = np.load(R0 + '/work/' + src if os.path.exists(R0 + '/work/' + src) else src); X, T, uv, pid, names = (d[f'{who}_jacket_{k}'] for k in ('X', 'T', 'uv', 'pid', 'names')); o = d[who + '_o']; e, w = o[p.j(side + '_elbow')].astype(float), o[p.j(side + '_hand')].astype(float); L = np.linalg.norm(w - e); ax = (w - e) / L; pi = [i for i, q in enumerate(names) if 'sleeve' in str(q)]; pi = min(pi, key=lambda i: np.linalg.norm(X[np.unique(T[pid == i])] - (e + w) / 2, axis=1).mean()); f = T[pid == pi].astype(int); u = uv[pid == pi]; c = f.ravel(); q = u.reshape(-1, 2).astype(float); t = (X[c] - e) @ ax; g = (t > -.02) & (t < L * .9); a = np.linalg.lstsq(np.c_[q[g], np.ones(g.sum())], t[g], rcond=None)[0][:2]; m = int(np.abs(a).argmax()); sg = np.sign(a[m]); hem = np.full(len(X), 9.); np.minimum.at(hem, c, (q[:, m] * sg).max() - q[:, m] * sg); k = hem[f].max(1) < length; f, u = f[k], u[k]; ids = np.unique(f); inv = np.full(len(X), -1); inv[ids] = np.arange(len(ids)); P = X[ids].astype(float); hd = hem[ids]; b = P[hd < .012].mean(0); up = nrm(np.cross(ax, [0, 1., 0])); A = np.stack([up, np.cross(ax, up), ax], 1); q = (P - b) @ A
    # straighten what is left of the bend at the elbow so the cloth runs along the forearm
    zs = np.linspace(q[:, 2].min(), 0, 24); cs = np.array([q[np.abs(q[:, 2] - z) < .018].mean(0)[:2] if (np.abs(q[:, 2] - z) < .018).sum() > 6 else [0, 0] for z in zs]); q[:, 0] -= np.interp(q[:, 2], zs, cs[:, 0]); q[:, 1] -= np.interp(q[:, 2], zs, cs[:, 1]); q[:, :2] *= wide
    wp, fw, upv = hand.wrist; fw = hand.R @ fw; upv = hand.R @ upv; wp = hand.R @ wp + hand.t; rt = nrm(np.cross(fw, upv)); c_, s_ = math.cos(rad(turn)), math.sin(rad(turn)); B = np.stack([rt * c_ + upv * s_, -rt * s_ + upv * c_, fw], 1); return q @ B.T + wp + fw * over, inv[f], u, str(names[pi])


def frame(center, tau, yaw=0., roll=0., sh=None):
    """The page leaning back by tau degrees (0 = lying flat, 90 = upright), its middle at `center`."""
    t, y, r = map(rad, (tau, yaw, roll)); Rx = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); Rz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]]); A = np.eye(4); A[:3, :3] = Rz(y) @ Rx @ Rz(r); a, b = sh.w(np.array([0., S.W_]), np.array([0., S.H_])).T; A[:3, 3] = np.array(center) - A[:3, :3] @ np.array([a.mean(), b.mean(), 0]); return A


def soiled(m, prints, seed=0):
    """Mud from the fingers and drops of dirty water, rubbed into the page. `soil` is an attribute: how likely earth is here."""
    from actor import G; t = m.node_tree; g = G(t); p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); at = g.attr('at').outputs['Vector']; so = g.attr('soil').outputs['Fac']; mp = lambda sc_: (lambda v: (g.set(v, 0, at), setattr(v.inputs[1], 'default_value', (sc_,) * 3), v)[2])(g.new('VectorMath', {'operation': 'MULTIPLY'})).outputs[0]; a, b, f = (g.new('TexNoise', Scale=1., Detail=d, Roughness=.62) for d in (6., 5., 3.)); g.set(a, 'Vector', mp(60.)); g.set(b, 'Vector', mp(420.)); g.set(f, 'Vector', mp(2600.)); e = g.m('ADD', so, g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', a.outputs[0], .5), 1.1), g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', b.outputs[0], .5), .8), g.m('MULTIPLY', g.m('SUBTRACT', f.outputs[0], .5), .55)))); thin, thick = g.ramp(e, .20, .85), g.ramp(e, .70, .95)
    old = p.inputs['Base Color'].links[0].from_socket; c = g.mix(g.m('MULTIPLY', thin, .62), old, (.60, .44, .30, 1), 'MULTIPLY'); c = g.mix(g.m('MULTIPLY', thick, .9), c, g.mix(b.outputs[0], (.060, .040, .026, 1), (.150, .102, .066, 1))); t.links.new(c, p.inputs['Base Color']); return m


def hold(sh, pg, right, y=.060, inset=.015, ang=25., swing=18., tilt=0., who='north', mud=.35, size=1., turn=0., over=.018, length=.34, base=None, sub=0, fine=1):
    """One hand at the edge of the page: thumb on the writing side, the other fingers behind it."""
    n = 'R' if right else 'L'; h = Held('grip', right=right, name='hand' + n, mud=mud, size=size, base=base or dict(middle=[-6, 0, -4, 0], ring=[-16, 0, -16, -8], little=[-22, 0, -18, -12])); x = pg.x1 - inset if right else pg.x0 + inset; p, B = pg.at(x, pg.y0 + y); a = rad(180 - ang if right else ang); h.put(p, B[:, 2], B[:, 0] * math.cos(a) + B[:, 1] * math.sin(a), tilt=tilt, swing=swing); h.press(pg.dist); h.at = (x, pg.y0 + y); h.build(sub=sub); cloth(h, 'sleeve' + n, who=who, over=over, length=length, turn=turn, fine=fine); return h


def reading(c):
    """The letter in two hands, as the one who reads it sees it."""
    import stage as T; from scene2 import hdri, sunaz; true_size(); sc = T.fresh(); A = R0 + '/assets'; sh = S.Sheet(A + '/paper/world', A + '/pulp', **{**dict(crumple=1., pencil=False), **c.get('sheet', {})}); C0 = np.array(c.get('center', [0, 0, 1.])); pg = (Folding if c.get('lift') is not None else Page)(sh, frame(C0, c.get('tau', 52.), c.get('page_yaw', 0.), c.get('roll', 3.), sh), **c.get('page', {})); pg.lift = c.get('lift', 0.); hs = [hold(sh, pg, r, **{**dict(y=.070 if r else .058), **c.get('hold', {}), **c.get('right' if r else 'left', {})}) for r in (False, True) if not c.get('only') or c['only'] == ('right' if r else 'left')]
    def soil(X, Y):
        q = np.full(X.shape, -.42, np.float32); u = np.minimum(np.minimum(X - pg.x0, pg.x1 - X), np.minimum(Y - pg.y0, pg.y1 - Y)); q += .42 * np.exp(-u / .010)
        for h in hs:
            for dx, dy, r, k in ((0, 0, .013, .85), (.012 * (1 if h.at[0] < 0 else -1), .022, .009, .55), (.020 * (1 if h.at[0] < 0 else -1), -.016, .010, .40)): q += k * np.exp(-((X - h.at[0] - dx) ** 2 + ((Y - h.at[1] - dy) * .8) ** 2) / r ** 2)
        return q.astype(np.float32)
    m = soiled(S.paper(sh, sss=c.get('sss', .0), through=c.get('through', .34), halo=c.get('halo', 0.), **{**dict(back=.30), **c.get('paper', {})}), hs); pg.mesh(m, c.get('step', .00016), extra=[('soil', soil)]); n = pg.at(0, 0); print('page normal', n[1][:, 2].round(2), 'last stop at', n[0].round(3), flush=True)
    # what is under the hands: trampled mud, far out of focus
    from actor import G, nodes; gm, t, out = nodes('mud'); g = G(t); tx = f"{A}/polyhaven/tex/{c.get('ground', 'brown_mud_03')}/"; ob = g.new('TexCoord').outputs['Object']; mp = g.new('Mapping'); g.set(mp, 'Vector', ob); mp.inputs['Scale'].default_value = (.62,) * 3; f = lambda k, d: g.img(tx + k + '.jpg', d, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]; p = g.new('BsdfPrincipled'); g.set(p, 'Roughness', f('Rough', True)); g.set(p, 'Base Color', g.mix(1., f('Diffuse', False), (*c.get('ground_tint', [.62, .55, .50]), 1), 'MULTIPLY')); h = g.new('RGBToBW'); g.set(h, 0, f('Displacement', True)); bp = g.new('Bump', Strength=1., Distance=.05); g.set(bp, 'Height', h.outputs[0]); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); r = 6.; z = c.get('floor', .30); mesh_obj('mud', np.array([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], float), np.array([[0, 1, 2, 3]]), gm)
    su = c.get('sun', [150, 14, 5., [1., .62, .34], 1.]); k = c.get('sky', 'belfast_sunset_puresky'); hdri(sc, k, c.get('sky_e', .5), sunaz(k) - su[0]); su[2] and T.sun(sc, *su); [T.key(sc, *q) for q in c.get('keys', [])]
    if c.get('man'): import colossus; colossus.tiny(sh, pg, c['man'])
    for i, a_ in enumerate(c.get('drops', [])): import fluid; a_ = dict(a_); q_, b_ = pg.at(*a_.pop('at')); fluid.cloud(f'drop{i}', R0 + '/work/blood/' + a_.pop('npz'), tuple(q_ + np.array([0, 0, 1.]) * a_.pop('above', .012)), scale=.001, **a_)
    N, U = n[1][:, 2], n[1][:, 1]; R = n[1][:, 0]; foc, _ = pg.at(*c.get('focus', [0., 0.])); eye = C0 + N * c.get('dist', .37) + U * c.get('rise', .02) + R * c.get('side', 0.) if 'eye' not in c else np.array(c['eye'], float); at = pg.at(*c.get('look', [-.002, .024]))[0]
    if c.get('macro'): p_, B_ = pg.at(*c.get('spot', [0., 0.])); eye = p_ + B_ @ np.array(c['macro'], float); at = p_ + B_ @ np.array(c.get('aim', [0., .002, .001]), float); foc = p_ + B_ @ np.array(c.get('sharp', [0., 0., .0012]), float)      # nose to the paper
    cam = T.camera(sc, eye, at, c.get('lens', 55.), c.get('fstop', 3.2), focus=float(np.linalg.norm(foc - eye)), roll=c.get('cam_roll', 0.), clip=200.); cam.data.clip_start = .004; return sc, lambda f: None


def board(name, tex, M, w=.62, d=.42, size=.55, tint=(.62, .56, .50)):
    """Planks under the letter."""
    from actor import G, nodes; m, t, out = nodes(name); g = G(t); p_ = f"{R0}/assets/polyhaven/tex/{tex}/"; ob = g.new('TexCoord').outputs['Object']; mp = g.new('Mapping'); g.set(mp, 'Vector', ob); mp.inputs['Scale'].default_value = (1 / size,) * 3; f = lambda k, q: g.img(p_ + k + '.jpg', q, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]; p = g.new('BsdfPrincipled'); g.set(p, 'Roughness', f('Rough', True)); n = g.new('TexNoise', Scale=14., Detail=6.); g.set(n, 'Vector', ob); g.set(p, 'Base Color', g.mix(g.m('MULTIPLY', g.ramp(n.outputs[0], .45, .70), .7), g.mix(1., f('Diffuse', False), (*tint, 1), 'MULTIPLY'), (.060, .043, .030, 1))); h = g.new('RGBToBW'); g.set(h, 0, f('Displacement', True)); b = g.new('Bump', Strength=.9, Distance=.004); g.set(b, 'Height', h.outputs[0]); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); o = mesh_obj(name, np.array([(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)], float), np.array([[0, 1, 2, 3]]), m); o.matrix_world = M; return o


def writing(c):
    """The four words being pencilled in after the last full stop. lead: how much of them is on the paper (0 .. 1)."""
    import stage as T, props; from scene2 import hdri, sunaz; true_size(); sc = T.fresh(); A = R0 + '/assets'; sh = S.Sheet(A + '/paper/world', A + '/pulp', **{**dict(crumple=.8, pencil=True), **c.get('sheet', {})}); F = frame(c.get('center', [0, 0, 1.]), c.get('tau', 9.), 0., c.get('roll', 0.), sh); pg = Page(sh, F, **{**dict(arch=.002, sag=.0, foldx=5., foldy=6., curl=.003), **c.get('page', {})}); ld = c.get('lead', .97); m = soiled(S.paper(sh, through=.2, **c.get('paper', {})), []); pg.mesh(m, c.get('step', .00014), extra=[('soil', lambda X, Y: (-.42 + .50 * np.exp(-np.minimum(np.minimum(X - pg.x0, pg.x1 - X), np.minimum(Y - pg.y0, pg.y1 - Y)) / .010)).astype(np.float32))])
    for nn in m.node_tree.nodes:
        if nn.name == 'lead_now': nn.outputs[0].default_value = ld
    P = sh.path; k = sh.first_added; n_ = float(P[-1, 2]); q = P[min(len(P) - 1, int(np.searchsorted(P[:, 2], k + ld * (n_ - k))))] if 'at' not in c else None; x, y = sh.w(q[0], q[1]) if q is not None else c['at']; tip, B = pg.at(float(x), float(y)); N = B[:, 2]; ln, tl = rad(c.get('lean', -44.)), rad(c.get('tilt', 27.)); u = nrm((B[:, 0] * math.cos(ln) + B[:, 1] * math.sin(ln)) * math.sin(tl) + N * math.cos(tl)); tip = tip + N * .00004
    h = writer(c); h.settle(tip, u, B, c.get('wrist_at', -52.)); d, up = pg.dist(h.W); lo = np.abs(d) < .008; k_ = lo & (d < .0002); h.W[k_] += up[k_] * (.0002 - d[k_])[:, None]
    # skin yields where the pencil lies in it
    r = h.W - tip; al = r @ u; rd = r - np.outer(al, u); q_ = np.linalg.norm(rd, axis=1); k_ = (q_ < .00375) & (al > .006); h.W[k_] += (rd[k_] / np.maximum(q_[k_], 1e-6)[:, None]) * (.00375 - q_[k_])[:, None]; print('skin points under the pencil', int(k_.sum())); h.build(); cloth(h, 'sleeveR', who='north', over=c.get('over', .016), turn=c.get('turn', 0.))
    Pn = props.pencil((0, 0, 0), 0., 0., 0., k=.001, length=c.get('pencil_mm', 104.), nt=600, ns=1500); e1 = nrm(np.cross(u, N)); Mx = Matrix(np.block([[np.stack([np.cross(e1, u), e1, u], 1), tip[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist()) @ Matrix.Rotation(rad(c.get('pencil_roll', 25.)), 4, 'Z'); Pn.matrix_world = Mx; board('board', c.get('board', 'rough_wood'), Matrix(F.tolist()) @ Matrix.Translation((.0, .06, -.0045)) @ Matrix.Rotation(rad(4), 4, 'Z'))
    su = c.get('sun', [150, 14, 4., [1., .62, .34], 1.]); k = c.get('sky', 'belfast_sunset_puresky'); hdri(sc, k, c.get('sky_e', .4), sunaz(k) - su[0]); su[2] and T.sun(sc, *su); [T.key(sc, *q) for q in c.get('keys', [])]
    if c.get('man'): import colossus; colossus.tiny(sh, pg, c['man'])
    e = c.get('eye', [-.050, -.135, .070]); eye = tip + B @ np.array(e, float); at = tip + B @ np.array(c.get('look', [-.004, .004, .012]), float); foc = tip + B @ np.array(c.get('focus', [-.003, 0, 0]), float); lens, stop = c.get('lens', 60.), c.get('fstop', 5.6)
    if c.get('push'):
        # one move from the hand to the man on the full stop: every second the same factor closer, ending in the camera of the letter world (scene 14)
        p_, B_ = pg.at(0., 0.); k = 1. / 800; e2, a2 = p_ + B_ @ (np.array(c.get('end_eye', [-13., -5.4, 2.]), float) * k), p_ + B_ @ (np.array(c.get('end_at', [14., 1.2, 7.6]), float) * k); K = c.get('push_k', 4.2); w = (math.exp(-K * c['push']) - math.exp(-K)) / (1 - math.exp(-K)); mm = p_ + B_[:, 2] * .0012; d0 = np.linalg.norm(foc - eye); eye, at = e2 + (eye - e2) * w, a2 + (at - a2) * w; q = w ** .5; l1 = c.get('end_lens', 18.); foc = mm + (foc - mm) * w; lens1 = l1 * (lens / l1) ** q; d1 = np.linalg.norm(mm - e2); hole = (lens / stop / d0) ** q * (c.get('end_hole', .00090) * 1000.) ** (1 - q) * np.linalg.norm(foc - eye); lens, stop = lens1, lens1 / hole; dn = rad(c.get('push_tilt', 11.) * math.sin(math.pi * min(c['push'], 1.))); D_ = at - eye; r_ = np.cross(D_, [0., 0., 1.]); r_ /= np.linalg.norm(r_); D_ = D_ * math.cos(dn) + np.cross(r_, D_) * math.sin(-dn); at = eye + D_; print('push', c['push'], 'camera to man mm', round(1000 * float(np.linalg.norm(mm - eye)), 1), 'lens', round(lens, 1), 'f/', round(stop, 1), flush=True)
    cam = T.camera(sc, eye, at, lens, stop, focus=float(np.linalg.norm(foc - eye)), clip=100.); cam.data.clip_start = .0015 if c.get('push') else .004; return sc, lambda f: None


SHOTS = dict(reading=reading, writing=writing)

if __name__ == '__main__':
    import time, stage as T; c = json.loads(sys.argv[sys.argv.index('--') + 1]); t0 = time.time(); sc, pose = SHOTS[c['shot']](c); print('built', round(time.time() - t0, 1), 's', flush=True); T.settings(sc, c.get('w', 960), c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 6), threads=c.get('threads', 0))
    if 'border' in c: r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c['border']
    for f in c.get('frames', [0]): pose(f); print('frame', f, round(T.shoot(sc, c['out'] % f), 1), 's', flush=True)
