"""The remade scenes. Each one is a function that builds its set, then poses it for any frame.
python scene2.py '{"shot": "...", "out": "/path/%04d.exr", "w": 960, "spp": 48}'"""
import bpy, os, sys, json, math, time, numpy as np, cv2
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, manview, inkman, fluid, props
from actor import G, nodes, mesh_obj, set_co, set_attr

R0 = '/tmp/claude-0/s/673020358756/scratchpad'; A = R0 + '/assets'
ss, rad = S.ss, math.radians


BIG = '--' in sys.argv and sys.argv[sys.argv.index('--') + 1].startswith('{') and json.loads(sys.argv[sys.argv.index('--') + 1]).get('w', 960) > 1000      # finals use the 8k skies


SUNAZ = dict(autumn_field_puresky=-36, belfast_sunset_puresky=-38, citrus_orchard_road_puresky=-29, evening_road_01_puresky=-37, farm_sunset=-37, grasslands_sunset=-36, harvest=-36, hay_bales=-36, hilly_terrain_01_puresky=-36, industrial_sunset_puresky=-36, kloofendal_overcast_puresky=-33, kloppenheim_06_puresky=-38, table_mountain_1_puresky=-49, the_sky_is_on_fire=-60)      # compass angle of each photographed sun before turning (measured by rendering the sky as a panorama)


def sunaz(name): return next((v for k, v in SUNAZ.items() if k.startswith(name) or name.startswith(k)), 0.)


def turned(c): return c.get('turn', sunaz(c['sky']) - c['sun'][0] if c.get('sun') else 0.)      # the photographed sun stands where the scene's sun stands


def hdri(sc, name, strength=1., turn=0., folder=A + '/polyhaven/hdri', low=None, sat=1., tint=(1, 1, 1), tilt=None):
    """A photographed sky. turn: degrees about the vertical. tilt: (degrees, compass angle) raises that side of the horizon."""
    L = [q for q in sorted(os.listdir(folder)) if any(q.startswith(name + e) for e in ('_1k', '_8k', '_puresky_1k', '_puresky_8k')) or q.startswith(name) and name.endswith('k')]; f = f'{folder}/{L[-1 if BIG else 0]}'; w = bpy.data.worlds.new('sky'); w.use_nodes = True; t = w.node_tree; t.nodes.clear(); g = G(t); out = t.nodes.new('ShaderNodeOutputWorld'); tc = g.new('TexCoord'); mp = g.new('Mapping'); g.set(mp, 'Vector', tc.outputs['Generated'])
    if tilt: vr = g.new('VectorRotate', {'rotation_type': 'AXIS_ANGLE'}); g.set(vr, 'Vector', tc.outputs['Generated']); vr.inputs['Axis'].default_value = (-math.sin(rad(tilt[1])), math.cos(rad(tilt[1])), 0.); vr.inputs['Angle'].default_value = rad(tilt[0]); g.set(mp, 'Vector', vr.outputs[0])
    mp.inputs['Rotation'].default_value = (0, 0, rad(turn)); im = bpy.data.images.load(f, check_existing=True); n = g.new('TexEnvironment', {'image': im}); g.set(n, 'Vector', mp.outputs[0]); hs = g.new('HueSaturation', Saturation=sat); g.set(hs, 'Color', n.outputs[0]); c = g.mix(1., hs.outputs[0], (*tint, 1), 'MULTIPLY'); b = g.new('Background', Strength=strength); g.set(b, 'Color', c); t.links.new(b.outputs[0], out.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; sc.world = w; return w


class Set:
    def __init__(s, c, **sh):
        s.c = c; s.sc = T.fresh(); s.rng = np.random.default_rng(c.get('seed', 1)); s.w = c.get('w', 960); s.sh = S.Sheet(A + '/paper/world', A + '/pulp', **{**sh, **c.get('sheet', {})}); s.men = {}; s.log = lambda *a: print('[set]', *a, flush=True)
    def man(s, take, x, y, yaw, frame=0, dz=0., name='m', **kw):
        """Stand him on the sheet facing `yaw` (degrees, 0 = +x)."""
        if not hasattr(s, 'mm'): s.mm = inkman.Man(R0 + '/paths.json')
        fo = next((f'{R0}/work/{q}/{take}' for q in ('man5', 'man4') if all(os.path.exists(f'{R0}/work/{q}/{take}{e}.npz') for e in ('', '_tunic', '_scarf'))), f'{R0}/work/man4/{take}'); z = np.load(fo + '.npz'); r = z['o'][0][0]; h = float(s.sh.hill(np.array([x]), np.array([y]))[0]); M = Matrix.Translation((x, y, h + dz)) @ Matrix.Rotation(rad(yaw + 90), 4, 'Z') @ Matrix.Translation((-r[0], r[2], 0)); v = manview.View(s.mm, M, **kw); v.X, v.G, v.o = z['X'], z['G'], z['o']; tp = fo + '_tunic.npz'; v.wear(np.load(tp)['X']) if os.path.exists(tp) else None; sp_ = fo + '_scarf.npz'; v.muffle(np.load(sp_)['X'], R0 + '/actors/son/base.npz') if os.path.exists(sp_) else None; s.men[name] = v; s.pose(name, frame); s.ground_feet(v) if take.split('_')[0] != 'fall' else None; return v
    def ground_feet(s, v, press=.004):
        """Soles exactly on the paper as it was really built (hill, fibres, the hollow the pen pressed, the sag of the wet page): neither floating nor sunk."""
        from scipy.spatial import cKDTree
        bpy.context.view_layer.update(); B = []
        for o, W in v.bt: X = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', X); M = np.array(o.matrix_world); P = X.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; B.append(P[P[:, 2] < P[:, 2].min() + .02])
        A = np.concatenate(B); lo, hi = A[:, :2].min(0) - .1, A[:, :2].max(0) + .1; G_ = []
        for o in bpy.data.objects:
            if o.name in ('near', 'floor') and o.type == 'MESH': X = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', X); X = X.reshape(-1, 3); G_.append(X[((X[:, :2] > lo) & (X[:, :2] < hi)).all(1)])
        G_ = np.concatenate(G_) if G_ else np.zeros((0, 3)); hill = lambda q: s.sh.hill(q[:, 0], q[:, 1]) + (s.dent(q[:, 0], q[:, 1]) if getattr(s, 'dent', None) else 0)
        if len(G_) > 50: T_ = cKDTree(G_[:, :2]); hg = lambda q: G_[T_.query(q[:, :2], k=3)[1], 2].mean(1)
        else: hg = hill
        g = [float(np.percentile(P[:, 2] - hg(P), 4)) for P in B]; dz = -min(g) - press; v.M.matrix_world = Matrix.Translation((0, 0, dz)) @ v.M.matrix_world; print('feet', [round(x, 3) for x in g], 'ground points', len(G_), 'paper below the plain hill by', round(float(np.mean(hill(A) - hg(A))), 3), '-> moved', round(dz, 3), flush=True)
    def rim(s, name, lamps):
        """Lamps that only the man receives (a film set would hang black flags so they miss the ground): [azimuth, elevation, distance, w, h, W, colour] seen from him."""
        v = s.men[name]; bpy.context.view_layer.update(); o0 = np.array(v.M.matrix_world.translation) * [1, 1, 0]; q = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and (o.parent == v.M or (o.parent and o.parent.parent == v.M))]; g = np.array([o.matrix_world.translation for o in q if o.name.startswith('cloak')])[0] if q else o0; co = bpy.data.collections.new('only_' + name); [co.objects.link(o) for o in q]; c = np.array([g[0], g[1], g[2] + 1.0])
        for az, el, d, w, h, e, col in lamps: u = np.array([math.cos(rad(el)) * math.cos(rad(az)), math.cos(rad(el)) * math.sin(rad(az)), math.sin(rad(el))]); o = T.key(s.sc, c + u * d, c, w, h, e, tuple(col), 120, 'rim'); o.light_linking.receiver_collection = co; o.data.use_shadow = True
        s.log('rim lamps on', len(q), 'parts of', name, 'at', c.round(2))
    def pose(s, name, f, swing=(0., 0.)): v = s.men[name]; f = int(np.clip(f, 0, len(v.X) - 1)); v.set(v.X[f], v.G[f], v.o[f], swing, f)
    def felt(s, n, eye, rmax, near=2.5, arc=None, k='a', **kw):
        if not hasattr(s, 'fm'): s.fm = S.fibre()
        d = S.loose(s.sh, s.rng, n, eye, rmax, near, arc, k=k, **kw)
        if getattr(s, 'pool', False): q = (s.sh.ink(d[0][..., 0], d[0][..., 1]) < .12).all(1); m = len(q); d = tuple(v[q] if isinstance(v, np.ndarray) and len(v) == m else v for v in d)      # nothing floats on the mirror
        if getattr(s, 'bend', None): P = d[0]; d = (np.stack(s.bend(P[..., 0], P[..., 1], P[..., 2]), -1), *d[1:])
        return S.strands('fuzz', d, s.fm, [('redf', ss(-.05, .10, s.redness(d[0][..., 0], d[0][..., 1])))] if getattr(s, 'redness', None) else ())
    def cam(s, eye, at, lens, fstop=0., focus=None, roll=0.): s.eye, s.at = np.array(eye, float), np.array(at, float); return T.camera(s.sc, eye, at, lens, fstop, focus, roll, clip=6000.)
    def fov(s, lens): return 2 * math.atan(18. / lens)
    def lead_at(s, ld):
        """Where the pencil is when `ld` of the four words has been written."""
        P = s.sh.path; k = s.sh.first_added; n = float(P[-1, 2]); q = P[min(len(P) - 1, int(np.searchsorted(P[:, 2], k + ld * (n - k))))]; x, y = s.sh.w(q[0], q[1]); return float(x), float(y)


def test(c):
    """Look development: him on the last full stop, low sun."""
    s = Set(c); sh = s.sh; sh.calm = ((0, 0, 3.2, .85),); eye = np.array(c.get('eye', [1.5, -8.5, 1.35])); at = np.array(c.get('at', [-.6, 0., .95])); lens = c.get('lens', 40.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); da = s.fov(lens) / s.w * c.get('px', 1.5); eye[2] += float(sh.hill(np.array([eye[0]]), np.array([eye[1]]))[0]); at[2] += float(sh.hill(np.array([0.]), np.array([0.]))[0]); s.log('fan'); S.ground(sh, S.fan(eye, hd, s.fov(lens) * .62, .45, 160., da, eye[2]), S.paper(sh, 'paper', **c.get('paper', {})), 'near'); s.log('ground', len(bpy.data.objects['near'].data.vertices)); s.felt(c.get('fuzz', 9000), eye, 40., 2.2, (hd, s.fov(lens) * .62)); 
    if c.get('man', 'stand'): s.man(c.get('man', 'stand'), 0., 0., c.get('yaw', 60.), c.get('frame', 30), lantern=c.get('hand', 'right'), power=c.get('power', 1.), fuzz=c.get('nap', 0))
    hdri(s.sc, c.get('sky', 'kloppenheim_06'), c.get('sky_e', .8), c.get('turn', 0.)); su = c.get('sun', [150, 11, 4., [1., .78, .55], .6])
    if su: T.sun(s.sc, *su)
    s.cam(eye, at, lens, c.get('fstop', 0.), c.get('focus')); return s, lambda f: None


def figure(c):
    """He alone, for judging the clothes."""
    s = Set(c); sh = s.sh; sh.H = sh.H * 0; S.ground(sh, S.square(0, 0, 9, 9, .03), S.paper(sh), 'near'); s.man(c.get('man', 'stand'), 0., 0., 90., c.get('frame', 30), lantern=c.get('hand', 'right'), power=c.get('power', .3), fuzz=c.get('nap', 0)); a, r, h = rad(c.get('az', 0)), c.get('r', 4.2), c.get('h', 1.5); hdri(s.sc, c.get('sky', 'kloofendal_overcast'), c.get('sky_e', .9)); T.sun(s.sc, *c.get('sun', [150, 28, 3., [1., .85, .7], 1.])); s.cam([r * math.cos(a), r * math.sin(a), h], [0, 0, c.get('look', .95)], c.get('lens', 50.)); return s, (lambda f: s.pose('m', f)) if 'frames' in c else (lambda f: None)


def inside(c):
    """The letter folded in a breast pocket. A low paper cave beside the fold; ruled lines run into the dark, writing hangs overhead."""
    s = Set(c, crumple=.8, fold=.25); sh = s.sh; fy = -(98. - sh.o[1]) * S.K; mx, my = c.get('stand', [56., 107.]); x0, y0 = sh.w(mx, my); sh.calm = ((x0, y0, 2.4, .8),); h0 = float(sh.hill(np.array([x0]), np.array([y0]))[0]); G0, Lc = c.get('gap', 3.3), c.get('crease', 2.6)
    gap = lambda x, y: G0 * (1 - np.exp(-(np.maximum(fy - y, 0) / Lc) ** .85)) * (1 + .10 * np.sin(x * .21 + .6)) + .02
    low = lambda x, y: -.55 * np.exp(-np.maximum(fy - y, 0) / 1.9) * 0
    def over(X, Y, z): y = 2 * fy - Y; rel = z - sh.hill(X, Y) * 0; f = sh.hill(X, y); b = np.maximum(fy - y, 0); q = 1 - np.exp(-b / 1.4); return X, y, f * (1 - .0) + gap(X, y) - (z - f0(X)) * q * .8 - 0 * rel
    fl = np.interp(np.arange(0, 148.5, .5), np.arange(0, 148.5, .5), sh.map(sh.H, *sh.w(np.arange(0, 148.5, .5), np.full(297, 98.)).T) * S.K); f0 = lambda X: np.interp(sh.mm(X, 0)[0], np.arange(0, 148.5, .5), fl); over.flip = True
    e = np.array(c.get('eye', [-8.2, -1.6, .85])); a = np.array(c.get('at', [0., .4, 1.0])); eye, at = np.array([x0, y0, h0]) + e, np.array([x0, y0, h0]) + a; eye[2] = float(sh.hill(eye[:1], eye[1:2])[0]) + e[2]; lens = c.get('lens', 30.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = s.fov(lens) * .64; da = s.fov(lens) / s.w * c.get('px', 1.5); tl = c.get('tile', 'c'); m = S.paper(sh, 'paper', tl, through=c.get('through', .32), sss=c.get('sss', 0.))
    F = S.fan(eye, hd, half, .4, 75., da, .9); S.ground(sh, tuple(q for q in F), m, 'floor', tl, lift=lambda x, y: np.where(y > fy, -60., 0.)); X, Y, st = S.fan(eye, hd, half, .5, 75., da, 1.4); S.ground(sh, (X, np.maximum(2 * fy - Y, fy), st), m, 'roof', tl, place=over)
    bpy.data.objects['floor'].data.materials[0] = m; s.log('paper', len(bpy.data.objects['roof'].data.vertices)); s.felt(c.get('fuzz', 1600), eye, 26., 1.6, (hd, half), lift=.22, k=tl); v = s.man(c.get('man', 'kneel_0'), x0, y0, c.get('yaw', 196.), 0, lantern='left', power=c.get('power', 1.6), fuzz=c.get('nap', 22000))
    # threads of pulp hanging from the roof, dust in the light
    rng = s.rng; n = c.get('roots', 420); r = 1.5 * np.sqrt(np.expm1(rng.random(n) * np.log1p((22 / 1.5) ** 2))); an = hd + rng.uniform(-half, half, n); x, y = eye[0] + r * np.cos(an), eye[1] + r * np.sin(an); k = y < fy - .8; x, y = x[k], y[k]; n = len(x); t = np.linspace(0, 1, 14); L = np.clip(.34 * np.exp(rng.normal(0, .6, n)), .06, 1.3); th = rng.uniform(0, 6.28, n); w = rng.normal(0, 1.5, (2, n)); top = over(x, 2 * fy - y, sh.z(x, 2 * fy - y))[2]; H = th[:, None] + w[0][:, None] * t; el = 1.35 - (rng.random(n) * 1.25)[:, None] * t ** .6 + .5 * np.sin(w[1][:, None] * 2 * t); d = np.stack([np.cos(H) * np.cos(el), np.sin(H) * np.cos(el), -np.sin(el)], -1) * (L / 13)[:, None, None]; P = np.stack([x, y, top + .01], -1)[:, None] + np.cumsum(d, 1); R = np.clip(4.8 * np.exp(rng.normal(0, .35, n)), 2.4, 11)[:, None] * S.UM * np.clip(np.minimum(t * 10 + .6, (1 - t) * 5 + .3), 0, 1)[None]; S.strands('roots', (P, R, rng.random(n), np.zeros(P.shape[:2])), s.fm)
    n = c.get('dust', 900); C = np.array([x0, y0, h0 + 1.0]) + rng.normal(0, 1, (n, 3)) * [3.4, 2.6, .9]; k = (C[:, 1] < fy - .5) & (np.hypot(C[:, 0] - eye[0], C[:, 1] - eye[1]) > 1.2); C = C[k]; n = len(C); t = np.linspace(-.5, .5, 5); th, el = rng.uniform(0, 6.28, n), rng.normal(0, .8, n); L = np.clip(.020 * np.exp(rng.normal(0, .8, n)), .004, .12); d = np.stack([np.cos(th) * np.cos(el), np.sin(th) * np.cos(el), np.sin(el)], -1); b = rng.normal(0, .25, (n, 3)) * L[:, None]; P = C[:, None] + d[:, None] * (L[:, None] * t)[..., None] + b[:, None] * (t ** 2 * 4)[None, :, None]; S.strands('dust', (P, np.clip(.0022 * np.exp(rng.normal(0, .5, n)), .0008, .006)[:, None] * np.ones(5), rng.random(n), np.zeros((n, 5))), s.fm)
    sc = s.sc; w = bpy.data.worlds.new('dark'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*c.get('air', [.010, .016, .030]), 1); sc.world = w
    q = c.get('slit', [1100., [.50, .66, 1.]]); T.key(sc, (x0 + 46, y0 - 8, h0 + 1.9), (x0, y0 - 1, h0 + 1.2), 16., 2.6, q[0], q[1], 120, 'slit'); q = c.get('rim', [26., [.55, .70, 1.]]); T.key(sc, (x0 + 4.6, y0 - 2.4, h0 + 2.3), (x0, y0, h0 + 1.0), 1.2, .8, q[0], q[1], 80, 'rim')
    s.cam(eye, at, lens, c.get('fstop', 0.), c.get('focus', float(np.linalg.norm(np.array([x0, y0, h0 + .6]) - eye)))); return s, lambda f: None


def open_land(c, **sh):
    """The open letter under a sky. c: men, eye, at, lens, sky, sun, lid, plus whatever the shot adds."""
    s = Set(c, **sh); q = s.sh; men = c.get('men', []); q.calm = tuple((m['at'][0], m['at'][1], m.get('calm', 2.6), .85) for m in men) + tuple(tuple(k) for k in c.get('calm', [])); H = lambda x, y: float(q.hill(np.array([float(x)]), np.array([float(y)]))[0]); s.H = H
    if c.get('spill'):       # ink that has run out past the strokes: x, y, radius, raggedness
        x_, y_, r_, k_ = c['spill']; i0 = q.ink; ph = np.random.default_rng(5).uniform(0, 6.28, 9); am = np.random.default_rng(6).uniform(.4, 1., 9) / np.arange(2, 11) ** .8
        def spilt(x, y): a = np.arctan2(np.asarray(y) - y_, np.asarray(x) - x_); return np.maximum(i0(x, y), (r_ * (1 + k_ * sum(m_ * np.sin(j * a + p_) for j, m_, p_ in zip(range(2, 11), am, ph))) - np.hypot(np.asarray(x) - x_, np.asarray(y) - y_)) / S.K)
        q.ink = spilt; s.pool = True
    if c.get('dent'): s.dent = lambda x, y: sum(-d * np.exp(-((np.hypot(x - a, y - b) / r) ** 2)) + .32 * d * np.exp(-((np.hypot(x - a, y - b) - 1.5 * r) / (.45 * r)) ** 2) for a, b, r, d in c['dent'])
    else: s.dent = None
    s.curl = None
    if c.get('curl'): y0_, y1_, h_ = c['curl']; s.curl = lambda x, y: h_ * np.clip((y0_ - np.asarray(y, float)) / (y0_ - y1_), 0, 1.2) ** 2; s.bend = lambda X, Y, Z: (X, Y, Z + s.curl(X, Y))      # the edge of the page rolls up towards the readers
    e, a = list(c['eye']), list(c['at']); e[2] += H(e[0], e[1]); a[2] += H(a[0], a[1]); eye, at = np.array(e, float), np.array(a, float); lens = c.get('lens', 35.); fv = s.fov(lens); da = fv / s.w * c.get('px', 1.5); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = fv * .64; k = c.get('tile', 'c'); red = c.get('soak', False); m = s.mat = S.paper(q, 'paper', k, soak=red, through=c.get('through', .25), sss=c.get('sss', 0.), halo=c.get('halo', 0.), **c.get('paper', {})); ex = list(getattr(s, 'extra', []))
    if red: s.pool(c); ex += [('red', s.redness), ('room', s.stain.roomy)]
    s.extra = ex; lid = c.get('lid'); hy = -(98. - q.o[1]) * S.K; cut = (lambda x, y: np.where(y > hy + .02, np.nan, 0.)) if lid is not None else None
    def lay(pts, name, kk=k):
        lf = [f for f in (s.dent, s.curl) if f]; o = S.ground(q, pts, m, name, kk, ex, lift=(lambda x, y: sum(f(x, y) for f in lf)) if lf else None, vecs=[('redg', s.redgrad)] if red else ()); return o
    if c.get('above'):
        W = c['above']; hh = W / c.get('aspect', 2.388); st = W / s.w * c.get('px', 1.5); X, Y, sp = S.square(at[0], at[1], W * 1.12, hh * c.get('deep', 1.25), st); th = rad(c.get('twist', 0.)); X, Y = at[0] + (X - at[0]) * math.cos(th) - (Y - at[1]) * math.sin(th), at[1] + (X - at[0]) * math.sin(th) + (Y - at[1]) * math.cos(th); lay((X, Y, sp), 'near')
    else:
        r0 = c.get('r0', .5); X, Y, st = S.fan(eye, hd, half, r0, c.get('far', 170.), da, max(eye[2] - H(eye[0], eye[1]), .5))
        if lid is not None: Y = np.minimum(Y, hy)
        lay((X, Y, st), 'near')
    if lid is not None: s.lid(lid, eye, hd, half, da, m, k, c)
    s.log('ground', len(bpy.data.objects['near'].data.vertices)); n = c.get('fuzz', 900)
    if n: s.felt(n, eye if not c.get('above') else at, c.get('frmax', 40.), c.get('fnear', 2.2), None if c.get('above') else (hd, half), k=k)
    if c.get('crumbs'): S.crumbs(q, s.rng, c['crumbs'], at if c.get('above') else eye, c.get('frmax', 40.), s.fm, c.get('fnear', 2.2), k=k)
    for i, d in enumerate(men): v = s.man(d['take'], d['at'][0], d['at'][1], d.get('yaw', 90.), d.get('frame', 0), dz=d.get('dz', 0.), name=d.get('name', f'm{i}'), lantern=d.get('hand', 'left'), power=d.get('power', 1.), fuzz=d.get('nap', 0), clean=d.get('clean', bool(c.get('above'))), dust=None if not d.get('dust') else s.dusting(d['dust']))
    for i, d in enumerate(men): s.rim(d.get('name', f'm{i}'), d['rim']) if d.get('rim') else None
    if c.get('under', True): s.beyond(c)
    s.skin_of(c)
    aim = (hd, half)
    for d in c.get('reeds', []):
        if not hasattr(s, 'fm'): s.fm = S.fibre()
        d = dict(d); n = d.pop('n'); r0, r1 = d.pop('range', [2.5, 130.]); S.strands('reeds', props.reeds(q, s.rng, n, eye, aim, r0, r1, k=k, **d), s.fm)
    if c.get('veil'): s.veil(c['veil'], eye, hd)
    for i, d in enumerate(c.get('shade', [])): shade(s, d, c['sun'], i)
    for i, d in enumerate(c.get('giant', [])): giant(s, d, i)
    if c.get('roof') or c.get('scribe') or c.get('faces'):
        import colossus
        for i, d in enumerate(c.get('roof', [])): colossus.roof(s, d, i)
        for i, d in enumerate(c.get('scribe', [])): colossus.scribe(s, d, i)
        for i, d in enumerate(c.get('faces', [])): colossus.face(s, d, i)
    if c.get('popup'): import popup; popup.field(s, c['popup'], eye)      # the lie, folded up out of the page
    if c.get('war'):      # the hill comes through the page: burnt trunks, wire and smoke of the same evening
        import scene3; d = c['war']
        for x, y, h, r, i, ln in d.get('trunks', []): o = mesh_obj('trunk', *scene3.stump_mesh(i, h, r), scene3.charred()); o.matrix_world = Matrix.Translation((x, y, H(x, y) - .15)) @ Matrix.Rotation(rad(ln), 4, 'Y') @ Matrix.Rotation(i * 1.7, 4, 'Z')
        for i, w_ in enumerate(d.get('wire', [])): scene3.wire(s, w_, seed=3 + 5 * i)
        for k_ in d.get('clouds', []): x, y = k_['at']; scene3.card(k_['name'], (x, y, H(x, y) + k_.get('dz', -.5)), k_['h'], eye, tuple(k_.get('sun', [1., .72, .45])), tuple(k_.get('sky', [.2, .21, .24])), tuple(k_.get('albedo', [.5, .47, .44])), k_.get('k', 1.), k_.get('flip', False))
    if c.get('pencil'): d = dict(c['pencil']); x, y = d.pop('at'); s.pen = props.pencil((x, y, H(x, y) + d.pop('dz', -.02)), **d)
    if c.get('earth'): s.earth(c['earth'], eye)
    if c.get('flare'): s.flare(**c['flare'])
    if c.get('lead') is not None:
        for nn in m.node_tree.nodes:
            if nn.name == 'lead_now': nn.outputs[0].default_value = c['lead']
    if c.get('sky'): hdri(s.sc, c['sky'], c.get('sky_e', 1.), turned(c), sat=c.get('sky_sat', 1.), tint=c.get('sky_tint', (1, 1, 1)))
    else: T.sky(s.sc, **c.get('grad', {}))
    if c.get('sun'): T.sun(s.sc, *c['sun'])
    for l in c.get('lamps', []): T.key(s.sc, *l)
    fo = c.get('focus'); fo = float(np.linalg.norm(np.array([men[fo]['at'][0], men[fo]['at'][1], H(*men[fo]['at']) + 1.]) - eye)) if isinstance(fo, int) else fo; s.cam(eye, at, lens, c.get('fstop', 0.), fo, c.get('roll', 0.)); return s, lambda f: None


def veil(s, d, eye, hd):
    """The paper sky: a wide curved screen of glowing pulp far behind the land."""
    R, h0, h1, wide = d.get('dist', 240.), d.get('low', -12.), d.get('high', 130.), rad(d.get('wide', 120.)); a = np.linspace(hd + wide / 2, hd - wide / 2, 97); v = np.linspace(0, 1, 33); over = d.get('over', .35); V = np.array([[eye[0] + R * (1 - over * t * t) * math.cos(q), eye[1] + R * (1 - over * t * t) * math.sin(q), h0 + (h1 - h0) * t] for t in v for q in a]); i = np.arange(33 * 97).reshape(33, 97); Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); U, W = np.meshgrid(np.linspace(0, 1, 97), v); m, t, out = nodes('veil'); g = G(t); uv = g.new('CombineXYZ'); g.set(uv, 0, g.attr('uu').outputs['Fac']); g.set(uv, 1, g.attr('vv').outputs['Fac']); n = g.img(d['image'] if d['image'].startswith('/') else R0 + '/work/' + d['image'], True, 'Cubic', 'EXTEND', uv.outputs[0]); e = g.new('Emission', Strength=d.get('e', 1.)); g.set(e, 'Color', n.outputs[0]); t.links.new(e.outputs[0], out.inputs[0]); o = mesh_obj('veil', V, Q, m); set_attr(o, 'uu', U.ravel()); set_attr(o, 'vv', W.ravel()); return o


def shade(s, d, sun, i=0):
    """Somebody stands between the sun and the raised half of the page: his shadow comes through the paper. Nothing is painted: a black cut-out hangs behind the sheet, out of the camera's sight.
    mask: white = body. at = (x, height above the fold) of the middle of the picture on the sheet; h: its height there; far: metres between him and the paper (more = softer)."""
    im = cv2.imread(d['mask'] if d['mask'].startswith('/') else R0 + '/work/' + d['mask'], 0).astype(np.float32) / 255; im = im[:, ::-1] if d.get('flip') else im; hh, ww = im.shape; h = d['h']; w = h * ww / hh; a, e = rad(sun[0]), rad(sun[1]); v = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); fy = -(98. - s.sh.o[1]) * S.K; zf = s.H(0., fy)
    x, z = d['at']; r = rad(d.get('turn', 0.)); up, rt = np.array([-math.sin(r), 0, math.cos(r)]), np.array([math.cos(r), 0, math.sin(r)]); c = np.array([x, fy + d.get('dy', 0.), zf + z]) + v / max(v[1], .05) * d.get('far', 12.); P = [c + rt * (u - .5) * w + up * (t - .5) * h for u, t in ((0, 0), (1, 0), (1, 1), (0, 1))]
    m, t, out = nodes(f'shade{i}'); g = G(t); g_im = bpy.data.images.new(f'shade{i}', ww, hh, float_buffer=True, is_data=True); q = np.ones((hh, ww, 4), np.float32); q[..., :3] = im[::-1, :, None]; g_im.pixels.foreach_set(q.ravel()); g_im.pack(); n = g.new('TexImage'); n.image = g_im; n.extension = 'EXTEND' if d.get('extend') else 'CLIP'; uv = g.new('CombineXYZ'); g.set(uv, 0, g.attr('uu').outputs['Fac']); g.set(uv, 1, g.attr('vv').outputs['Fac']); g.set(n, 'Vector', uv.outputs[0]); b = g.new('BsdfDiffuse'); g.set(b, 'Color', (.004, .004, .004, 1)); tr = g.new('BsdfTransparent'); mx = g.new('MixShader'); g.set(mx, 0, g.m('MULTIPLY', n.outputs[0], d.get('k', .93))); g.set(mx, 1, tr.outputs[0]); g.set(mx, 2, b.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); o = mesh_obj(f'shade{i}', np.array(P), np.array([[0, 1, 2, 3]]), m, smooth=False); set_attr(o, "uu", np.array([0, 1, 1, 0.])); set_attr(o, 'vv', np.array([0, 0, 1, 1.])); o.visible_camera = o.visible_glossy = False; return o


def giant(s, d, i=0):
    """A real hand, 800 times life size, laid against the back of the raised half of the page. Its shadow comes through the paper, sharp where a finger touches and soft where it stands off.
    at = (x, metres above the fold along the sheet) of the middle of the finger tips; turn: 0 = fingers point up the sheet, 180 = down to the fold; gap: metres between skin and paper."""
    import scanhand; h = scanhand.Hand(d.get('scan', 'open')); X = h.pose({**dict(index=[8, 3, 12, 8], middle=[8, 0, 12, 8], ring=[8, -3, 14, 8], little=[10, -8, 16, 10], thumb=[0, 6, 0, 6]), **d.get('pose', {})}); fr = h.frame; tip = X[h.tips[1:4]].mean(0); Q = (X - tip) @ fr.T * d.get('size', 1.) * S.K / .001; F_ = h.F; sg = np.sign(np.linalg.det(fr))
    if d.get('mirror'): Q[:, 0] *= -1; sg = -sg; F_ = F_[:, ::-1]
    hy = -(98. - s.sh.o[1]) * S.K; zf = float(np.median(s.sh.hill(np.linspace(-50, 60, 60), np.full(60, hy)))); f = lambda u, v: np.array([float(np.ravel(q)[0]) for q in s.lid_at(np.array([float(u)]), np.array([hy + float(v)]), np.array([zf]))]); u, v = d['at']; p0 = f(u, v); tv = f(u, v + .5) - f(u, v - .5); tv /= np.linalg.norm(tv); tu = np.array([1., 0, 0]); nb = np.cross(tv, tu); a = rad(d.get('turn', 180.)); fw = math.cos(a) * tv + math.sin(a) * tu; up = -nb; lt = rad(d.get('lean', 0.)); fw, up = math.cos(lt) * fw + math.sin(lt) * up, math.cos(lt) * up - math.sin(lt) * fw; lat = sg * np.cross(fw, up)
    P = p0 + Q[:, :1] * lat + Q[:, 1:2] * fw + Q[:, 2:3] * up; k = np.linalg.norm(P - p0, axis=1) < d.get('reach', 26.); g = ((P - p0) @ nb)[k]; P = P + nb * (d.get('gap', .25) - np.percentile(g, .3))
    if d.get('skin'): import handskin; m = handskin.skin(h, **d['skin']) if hasattr(handskin, 'skin') else None
    else: m, t, out = nodes(f'giant{i}'); g_ = G(t); b = g_.new('BsdfDiffuse'); g_.set(b, 'Color', (.16, .055, .035, 1)); t.links.new(b.outputs[0], out.inputs[0])
    o = mesh_obj(f'giant{i}', P, F_, m); o.visible_camera = bool(d.get('seen')); print('giant hand', P.min(0).round(1), P.max(0).round(1), flush=True); return o


def earth(s, d, eye):
    """Trench earth coming down on the page: lumps, crumbs, streaking grains and the dust they drag behind them."""
    E = props.Earth(props.soil('soil', d.get('tex', 'brown_mud_03'), size=d.get('grain', 1.3), dark=d.get('dark', .62), tone=d.get('tone', (1., .92, .84))), d.get('seed', 3)); r = np.random.default_rng(d.get('seed', 3)); H = s.H
    for i, b in enumerate(d.get('big', [])): x, y, z, size = b[:4]; o = E.put((x, y, H(x, y) + z), size, None if len(b) < 5 else [rad(q) for q in b[4:7]], None if len(b) < 8 else int(b[7]))
    c0, sp = np.array(d.get('at', [0, 0, 6.]), float), np.array(d.get('spread', [9., 7., 5.]), float); n = d.get('n', 260); P = c0 + r.normal(0, 1, (n, 3)) * sp; P[:, 2] = np.abs(P[:, 2]); size = np.clip(.10 * np.exp(r.normal(0, .75, n)), .03, .55); k = np.linalg.norm(P - eye, axis=1) > 2.2 + 3 * size; [E.put(p + [0, 0, H(p[0], p[1])], q) for p, q in zip(P[k], size[k])]
    n = d.get('grains', 9000); P = c0 + r.normal(0, 1, (n, 3)) * sp * 1.15; P[:, 2] = np.abs(P[:, 2]); P[:, 2] += [H(x, y) for x, y in P[:, :2]]; v = np.c_[r.normal(0, .7, (n, 2)), -np.sqrt(2 * 9.81 * np.clip(14. - P[:, 2] * .6, 1., 14.))] * d.get('shutter', .010); kick = r.uniform(0, 1, n) < d.get('kick', 0.) * np.exp(-np.maximum(P[:, 2] - 2., 0) / 3.); u = P - (c0 * [1, 1, 0]); u[:, 2] = np.abs(u[:, 2]) * .8 + 1.2; u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.where(kick[:, None], u * r.uniform(4., 13., (n, 1)) * d.get('shutter', .010), v); k = np.linalg.norm(P - eye, axis=1) > 1.6; E.grains(P[k], np.clip(.0055 * np.exp(r.normal(0, .75, n)), .0018, .05)[k], v[k])
    n = d.get('fallen', 1500); a = r.uniform(0, 6.28, n); q = np.abs(r.normal(0, 1, n)) ** .8 * d.get('fall_r', 9.); x, y = c0[0] + q * np.cos(a), c0[1] + q * np.sin(a); size = np.clip(.035 * np.exp(r.normal(0, .8, n)), .008, .30); z = s.sh.z(x, y) + size * .35; big = size > .10; [E.put((x[i], y[i], z[i]), size[i]) for i in np.nonzero(big)[0]]; E.grains(np.c_[x, y, z][~big], size[~big] * .7, name='fallen')
    for i, b in enumerate(d.get('dust', [])): s.puff(b, i)
    for q in d.get('clouds', []):
        import scene3; x, y = q['at']; scene3.card(q['name'], (x, y, H(x, y) + q.get('dz', -.4)), q['h'], eye, tuple(q.get('sun', [1., .72, .45])), tuple(q.get('sky', [.2, .21, .24])), tuple(q.get('albedo', [.34, .27, .20])), q.get('k', 1.), q.get('flip', False))


def flare(s, at, r=.5, e=3000., col=(1., .93, .80), trail=0.):
    """A parachute flare: a point of burning magnesium that the camera and every wet thing can see. The light itself comes from a sun lamp."""
    m, t, out = nodes('flare'); g = G(t); em = g.new('Emission', Strength=e); g.set(em, 'Color', (*col, 1)); t.links.new(em.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=at); o = bpy.context.object; o.name = 'flare'; o.data.materials.append(m); o.visible_diffuse = False; o.visible_shadow = False; return o


def puff(s, b, i=0):
    """A drifting body of dust: x, y, z, radii, density, colour."""
    x, y, z, rx, ry, rz, dens = b[:7]; col = b[7] if len(b) > 7 else (.62, .50, .37); m, t, out = nodes(f'dustcloud{i}'); g = G(t); tc = g.new('TexCoord'); l = g.new('VectorMath', {'operation': 'LENGTH'}); g.set(l, 0, tc.outputs['Object']); f = g.ramp(l.outputs['Value'], 1., .12); mp = g.new('VectorMath', {'operation': 'MULTIPLY'}); g.set(mp, 0, tc.outputs['Object']); mp.inputs[1].default_value = (rx, ry, rz); n = g.new('TexNoise', Scale=.55 + .1 * i, Detail=7., Roughness=.62, Distortion=.6); g.set(n, 'Vector', mp.outputs[0]); q = g.m('MULTIPLY', g.m('POWER', f, 1.3), g.ramp(n.outputs[0], .40, .72)); v = g.new('VolumeScatter', Anisotropy=.35); g.set(v, 'Color', (*col, 1)); g.set(v, 'Density', g.m('MULTIPLY', q, dens)); t.links.new(v.outputs[0], out.inputs['Volume']); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14); o = bpy.context.object; o.name = f'puff{i}'; o.data.materials.append(m); o.matrix_world = Matrix.Translation((x, y, s.H(x, y) + z)) @ Matrix.Diagonal((rx, ry, rz, 1)); return o


def dusting(s, k):
    """Years of dust on hood and shoulders: per vertex of the cloak."""
    m = s.mm if hasattr(s, 'mm') else None
    if m is None: s.mm = m = inkman.Man(R0 + '/paths.json')
    X = m.rest; up = ss(1.18, 1.52, X[:, 1]); import fields as F_; n = F_.fbm(np.ascontiguousarray(X, np.float64), 7., 3, 5, .5); return np.clip(up * k + .35 * k * n * up, 0, 1)


def beyond(s, c):
    """What the letter lies on, far below and out of focus: trodden summer mud."""
    m, t, out = nodes('mud'); g = G(t); tc = g.new('TexCoord'); n = g.new('TexNoise', Scale=.035, Detail=7., Roughness=.62); g.set(n, 'Vector', tc.outputs['Object']); d = g.new('BsdfPrincipled', Roughness=.8); g.set(d, 'Base Color', g.mix(g.ramp(n.outputs[0], .35, .68), (*c.get('mud', [.030, .022, .015]), 1), (*[x * 3.2 for x in c.get('mud', [.030, .022, .015])], 1))); t.links.new(d.outputs[0], out.inputs[0]); r = 3000.; z = c.get('mud_z', -26.); mesh_obj('beyond', np.array([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], float), np.array([(0, 1, 2, 3)]), m)


def lid(s, ang, eye, hd, half, da, m, k, c):
    """The other half of the sheet, swinging on the fold. ang: 0 = lying on this half, 180 = open flat. It bends like paper."""
    q = s.sh; hy = -(98. - q.o[1]) * S.K; bend = c.get('bend', 18.); W, L = 118.4, 78.4; st = c.get('lid_step', .055); X, Y = np.meshgrid(np.arange(-53.4, 64.95, st), np.arange(hy, hy + L, st)); X, Y = X.astype(np.float32), Y.astype(np.float32); zf = float(np.median(q.hill(np.linspace(-50, 60, 60), np.full(60, hy))))
    def place(X, Y, z):
        u = Y - hy; n = 400; uu = np.linspace(0, L, n); th = np.radians(180. - ang + bend * (uu / L) ** 1.2 * np.sign(90 - 0) * 1.); cy = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * np.diff(uu))]); cz = np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * np.diff(uu))]); y0, z0, t0 = np.interp(u, uu, cy), np.interp(u, uu, cz), np.interp(u, uu, th); r = z - zf; return X, hy + y0 - np.sin(t0) * r, zf + z0 + np.cos(t0) * r
    place.flip = ang > 90; s.lid_at = place; o = S.ground(q, (X, Y, np.full(X.shape, st, np.float32)), m, 'lid', k, s.extra, place=place); return o


def pool(s, c):
    """Blood on the letter, exactly where the simulated splash left it."""
    b = dict(c['blood']); s.stain = fluid.Stain(R0 + '/work/blood/' + b.pop('npz'), b.pop('at'), **b) if 'npz' in b else fluid.Flood(b.pop('at'), **b); s.redness = s.stain.red
    def grad(x, y): e = .10; d = lambda a, b: s.stain.at(s.stain.d, a, b, -40.); g = np.stack([d(x + e, y) - d(x - e, y), d(x, y + e) - d(x, y - e), np.zeros_like(x)], -1); return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
    s.redgrad = grad


def skin_of(s, c):
    if c.get('soak'): s.stain.mesh(s.sh, fluid.blood_film(**c.get('film', {})), dent=s.dent)
    for i, a in enumerate(c.get('air', [])): a = dict(a); z = a.pop('at'); fluid.cloud(f'air{i}', R0 + '/work/blood/' + a.pop('npz'), (z[0], z[1], s.H(z[0], z[1]) + z[2]), **a)
    if c.get('wet'):      # fresh ink standing in the strokes inside a disc
        x, y, r = c['wet'][:3]; q = s.sh; h = c['wet'][3] if len(c['wet']) > 3 else .05; fl = fluid.Film((x - r, x + r, y - r, y + r), c.get('wet_step', .02), lambda X, Y: np.where(np.hypot(X - x, Y - y) < r, q.ink(X, Y) - .015, -1.), h, lc=.5); fl.mesh(q, S.liquid('inkfilm', 'ink'), 'inkfilm', dent=s.dent); s.inkfilm = fl


Set.dusting, Set.beyond, Set.lid, Set.pool, Set.skin_of, Set.veil, Set.earth, Set.puff, Set.flare = dusting, beyond, lid, pool, skin_of, veil, earth, puff, flare
def canyon(c):
    """The letter half folded like a book. He walks along the crease between two rising pages; ink has run down and stands at the bottom."""
    s = Set(c, crumple=c.get('crumple', .8)); q = s.sh; fx = (74. - q.o[0]) * S.K; ang, rho, lean = c.get('vee', [54., 2.1, 16.]); r = np.concatenate([np.linspace(0, 8, 400), np.linspace(8.02, 64, 700)]); th = rad(ang) * (1 - np.exp(-(r / rho) ** 1.35)) + rad(lean) * (r / 60.) ** 1.2; d = np.gradient(r); cx, cz = np.cumsum(np.cos(th) * d), np.cumsum(np.sin(th) * d); cx -= cx[0]; cz -= cz[0]
    yy = np.arange(-42., 122., .25); from scipy.ndimage import gaussian_filter1d; floor = gaussian_filter1d(q.hill(np.full(yy.shape, fx), yy), 9.); floor = floor * 0 + float(floor.mean()) if c.get('still', 1) else floor; zf = lambda y: np.interp(y, yy, floor); q.calm = ()
    old = q.hill; q.hill = lambda x, y: zf(y) + (old(x, y) - zf(y)) * (.12 + .88 * ss(.5, 4.5, np.abs(np.asarray(x) - fx)))
    rn = np.random.default_rng(7); wide = gaussian_filter1d(rn.normal(0, 1, yy.size), 5.) * 4. + c.get('ragged', .9) * gaussian_filter1d(rn.normal(0, 1, yy.size), 1.5) * 1.4; half = lambda y: np.clip(c.get('stream', .70) + .26 * np.interp(y, yy, wide), .18, 1.7); ink0 = q.ink; q.ink = lambda x, y: np.maximum(ink0(x, y), (half(y) + .10 - np.abs(np.asarray(x) - fx)) / S.K)
    def place(X, Y, z): u = X - fx; a = np.abs(u); t = np.interp(a, r, th); h = z - zf(Y); return fx + np.sign(u) * (np.interp(a, r, cx) - np.sin(t) * h), Y, zf(Y) + np.interp(a, r, cz) + np.cos(t) * h
    s.bend = place; s.dent = lambda x, y: np.interp(np.abs(np.asarray(x) - fx), r, cz); s.extra = []; H = lambda x, y: float(place(np.array([float(x)]), np.array([float(y)]), q.hill(np.array([float(x)]), np.array([float(y)])))[2][0]); s.H = H
    e, a = list(c['eye']), list(c['at']); e[0] += fx; a[0] += fx; e[2] += float(zf(e[1])); a[2] += float(zf(a[1])); eye, at = np.array(e, float), np.array(a, float); lens = c.get('lens', 28.); fv = s.fov(lens); da = fv / s.w * c.get('px', 1.5) * 1.15; tw = math.tan(fv / 2) * 1.22; pit = math.atan2(at[2] - eye[2], np.hypot(*(at - eye)[:2])); tu = math.tan(fv / 2 / c.get('aspect', 2.388) * 1.15 + pit)
    D = [.35]
    while D[-1] < c.get('far', 116.): D.append(D[-1] * (1 + da * 1.25))
    D = np.array(D); um = np.array([np.interp(max(dd * tw + abs(e[0] - fx), .6), cx, r) for dd in D]); uv = np.array([np.interp(max(dd * tu + eye[2] - zf(eye[1]), .6) + 1., cz, r) for dd in D]); um = np.minimum(np.minimum(um, uv), 60.5); n = int(2.1 / da * c.get('dense', .62)); w = np.linspace(-1, 1, n); k = np.arcsinh(um / np.maximum(D, .8)); U = np.maximum(D, .8)[:, None] * np.sinh(w[None] * k[:, None]); Y = np.broadcast_to((eye[1] + D)[:, None], U.shape); st = np.maximum(np.gradient(U, axis=1), np.gradient(D)[:, None])
    m = S.paper(q, 'paper', c.get('tile', 'c'), through=c.get('through', .30), **c.get('paper', {})); S.ground(q, ((fx + U).astype(np.float32), Y.astype(np.float32), st.astype(np.float32)), m, 'canyon', c.get('tile', 'c'), place=place); s.log('canyon', U.shape)
    if c.get('walls', 1):
        ru = np.r_[np.linspace(0, 6, 13), np.linspace(7.5, 60.5, 32)]; ry = np.r_[np.linspace(-40, eye[1] - 1, 16), np.arange(eye[1], 121., 2.4)]; UU, YY = np.meshgrid(np.r_[-ru[:0:-1], ru], ry); lim = np.interp(YY - eye[1], D, um, left=0., right=um[-1]); X_, Y_, Z_ = place(fx + UU, YY, zf(YY) - .12); o = S.surface('walls', X_.astype(np.float32), Y_.astype(np.float32), Z_.astype(np.float32), S.liquid('pagewall', 'paper') if False else m, [(n_, np.full(UU.shape, v_, np.float32)) for n_, v_ in (('ink', -9.), ('crease', 0.), ('stain', 0.), ('tide', 0.), ('lod', 9.), ('lead', -9.), ('leadt', 9.))], np.abs(UU) < lim * .97 - .3); S.vec(o, 'inkg', np.stack([np.ones_like(UU), 0 * UU, 0 * UU], -1)); S.vec(o, 'at', np.stack([fx + UU, YY, 0 * UU], -1)); o.visible_camera = False; s.log('walls', UU.shape)
    # the ink itself: a level strip that the two pages cut off at the banks
    X2, Y2 = np.meshgrid(np.linspace(-2.2, 2.2, 90), eye[1] + np.geomspace(.3, 116., 900)); lev = zf(Y2) + np.interp(half(Y2), r, cz) + .0; X2 = X2 + fx; S.surface('stream', X2.astype(np.float32), Y2.astype(np.float32), lev.astype(np.float32), S.liquid('inkstream', 'ink'), [('deep', np.full(X2.shape, .3))]); s.level = lambda y: float(zf(y) + np.interp(half(y), r, cz))
    if c.get('fuzz', 2600): s.felt(c.get('fuzz', 2600), eye, c.get('frmax', 34.), 2., (math.atan2(at[1] - eye[1], at[0] - eye[0]), fv * .62))
    for i, b in enumerate(c.get('men', [])): s.man(b['take'], fx + b['at'][0], b['at'][1], b.get('yaw', -90.), b.get('frame', 0), dz=b.get('dz', 0.), name=f'm{i}', lantern=b.get('hand', 'left'), power=b.get('power', 1.), fuzz=b.get('nap', 0), dust=None if not b.get('dust') else s.dusting(b['dust']))
    for i, b in enumerate(c.get('men', [])): s.rim(f'm{i}', b['rim']) if b.get('rim') else None
    s.beyond(c)
    if c.get('sky'): hdri(s.sc, c['sky'], c.get('sky_e', 1.), turned(c), sat=c.get('sky_sat', 1.), tint=c.get('sky_tint', (1, 1, 1)))
    else: T.sky(s.sc, **c.get('grad', {}))
    if c.get('sun'): T.sun(s.sc, *c['sun'])
    for l in c.get('lamps', []): T.key(s.sc, *l)
    fo = float(np.linalg.norm(np.array([fx + c['men'][0]['at'][0], c['men'][0]['at'][1], eye[2]]) - eye)) if c.get('men') else None; s.cam(eye, at, lens, c.get('fstop', 0.), fo, c.get('roll', 0.)); return s, lambda f: None


SHOTS = dict(canyon=canyon, test=test, figure=figure, inside=inside, land=open_land)


if __name__ == '__main__':
    c = json.loads(sys.argv[-1]); c = json.load(open(c['file'])) | c if 'file' in c else c; t = time.time(); s, pose = SHOTS[c['shot']](c); T.settings(s.sc, s.w, c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 6), threads=c.get('threads', 0))
    for k, v in c.get('cycles', {}).items(): setattr(s.sc.cycles, k, v)
    if 'border' in c: r = s.sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c['border']
    print('built', round(time.time() - t, 1), 's', flush=True)
    for f in c.get('frames', range(len(c['suns'])) if c.get('suns') else [0]): c.get('suns') and T.aim_sun(*c['suns'][f]); pose(f); bpy.context.view_layer.update(); print('frame', f, round(T.shoot(s.sc, c['out'] % f if '%' in c['out'] else c['out']), 1), 's', flush=True)
