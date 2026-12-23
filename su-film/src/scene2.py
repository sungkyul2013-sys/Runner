"""The remade scenes. Each one is a function that builds its set, then poses it for any frame.
python scene2.py '{"shot": "...", "out": "/path/%04d.exr", "w": 960, "spp": 48}'"""
import bpy, os, sys, json, math, time, numpy as np
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, manview, inkman, fluid
from actor import G, nodes, mesh_obj, set_co, set_attr

R0 = '/tmp/claude-0/s/673020358756/scratchpad'; A = R0 + '/assets'
ss, rad = S.ss, math.radians


def hdri(sc, name, strength=1., turn=0., folder=A + '/polyhaven/hdri', low=None, sat=1., tint=(1, 1, 1)):
    """A photographed sky. turn: degrees about the vertical."""
    f = next(f'{folder}/{q}' for q in sorted(os.listdir(folder)) if q.startswith(name)); w = bpy.data.worlds.new('sky'); w.use_nodes = True; t = w.node_tree; t.nodes.clear(); g = G(t); out = t.nodes.new('ShaderNodeOutputWorld'); tc = g.new('TexCoord'); mp = g.new('Mapping'); g.set(mp, 'Vector', tc.outputs['Generated']); mp.inputs['Rotation'].default_value = (0, 0, rad(turn)); im = bpy.data.images.load(f, check_existing=True); n = g.new('TexEnvironment', {'image': im}); g.set(n, 'Vector', mp.outputs[0]); hs = g.new('HueSaturation', Saturation=sat); g.set(hs, 'Color', n.outputs[0]); c = g.mix(1., hs.outputs[0], (*tint, 1), 'MULTIPLY'); b = g.new('Background', Strength=strength); g.set(b, 'Color', c); t.links.new(b.outputs[0], out.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; sc.world = w; return w


class Set:
    def __init__(s, c, **sh):
        s.c = c; s.sc = T.fresh(); s.rng = np.random.default_rng(c.get('seed', 1)); s.w = c.get('w', 960); s.sh = S.Sheet(A + '/paper/world', A + '/pulp', **{**sh, **c.get('sheet', {})}); s.men = {}; s.log = lambda *a: print('[set]', *a, flush=True)
    def man(s, take, x, y, yaw, frame=0, dz=0., name='m', **kw):
        """Stand him on the sheet facing `yaw` (degrees, 0 = +x)."""
        if not hasattr(s, 'mm'): s.mm = inkman.Man(R0 + '/paths.json')
        z = np.load(f'{R0}/work/man3/{take}.npz'); r = z['o'][0][0]; h = float(s.sh.hill(np.array([x]), np.array([y]))[0]); M = Matrix.Translation((x, y, h + dz)) @ Matrix.Rotation(rad(yaw + 90), 4, 'Z') @ Matrix.Translation((-r[0], r[2], 0)); v = manview.View(s.mm, M, **kw); v.X, v.G, v.o = z['X'], z['G'], z['o']; s.men[name] = v; s.pose(name, frame); s.ground_feet(v) if take.split('_')[0] != 'fall' else None; return v
    def ground_feet(s, v, press=.012):
        """Soles exactly on the paper: neither floating nor sunk."""
        bpy.context.view_layer.update(); g = []
        for o, W in v.bt: X = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', X); M = np.array(o.matrix_world); P = X.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; q = P[P[:, 2] < P[:, 2].min() + .02]; h = s.sh.hill(q[:, 0], q[:, 1]) + (s.dent(q[:, 0], q[:, 1]) if getattr(s, 'dent', None) else 0); g.append(float((q[:, 2] - h).min()))
        dz = -min(g) - press; v.M.matrix_world = Matrix.Translation((0, 0, dz)) @ v.M.matrix_world; print('feet', [round(x, 3) for x in g], '-> moved', round(dz, 3), flush=True)
    def pose(s, name, f, swing=(0., 0.)): v = s.men[name]; f = int(np.clip(f, 0, len(v.X) - 1)); v.set(v.X[f], v.G[f], v.o[f], swing)
    def felt(s, n, eye, rmax, near=2.5, arc=None, k='a', **kw):
        if not hasattr(s, 'fm'): s.fm = S.fibre()
        return S.strands('fuzz', S.loose(s.sh, s.rng, n, eye, rmax, near, arc, k=k, **kw), s.fm)
    def cam(s, eye, at, lens, fstop=0., focus=None, roll=0.): s.eye, s.at = np.array(eye, float), np.array(at, float); return T.camera(s.sc, eye, at, lens, fstop, focus, roll, clip=6000.)
    def fov(s, lens): return 2 * math.atan(18. / lens)


def test(c):
    """Look development: him on the last full stop, low sun."""
    s = Set(c); sh = s.sh; sh.calm = ((0, 0, 3.2, .85),); eye = np.array(c.get('eye', [1.5, -8.5, 1.35])); at = np.array(c.get('at', [-.6, 0., .95])); lens = c.get('lens', 40.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); da = s.fov(lens) / s.w * c.get('px', 1.5); eye[2] += float(sh.hill(np.array([eye[0]]), np.array([eye[1]]))[0]); at[2] += float(sh.hill(np.array([0.]), np.array([0.]))[0]); s.log('fan'); S.ground(sh, S.fan(eye, hd, s.fov(lens) * .62, .45, 160., da, eye[2]), S.paper(sh, 'paper', **c.get('paper', {})), 'near'); s.log('ground', len(bpy.data.objects['near'].data.vertices)); s.felt(c.get('fuzz', 9000), eye, 40., 2.2, (hd, s.fov(lens) * .62)); 
    if c.get('man', 'stand'): s.man(c.get('man', 'stand'), 0., 0., c.get('yaw', 60.), c.get('frame', 30), lantern=c.get('hand', 'right'), power=c.get('power', 1.), fuzz=c.get('nap', 0))
    hdri(s.sc, c.get('sky', 'kloppenheim_06'), c.get('sky_e', .8), c.get('turn', 0.)); su = c.get('sun', [150, 11, 4., [1., .78, .55], .6])
    if su: T.sun(s.sc, *su)
    s.cam(eye, at, lens, c.get('fstop', 0.), c.get('focus')); return s, lambda f: None


def figure(c):
    """He alone, for judging the clothes."""
    s = Set(c); sh = s.sh; sh.H = sh.H * 0; S.ground(sh, S.square(0, 0, 9, 9, .03), S.paper(sh), 'near'); s.man(c.get('man', 'stand'), 0., 0., 90., c.get('frame', 30), lantern=c.get('hand', 'right'), power=c.get('power', .3), fuzz=c.get('nap', 0)); a, r, h = rad(c.get('az', 0)), c.get('r', 4.2), c.get('h', 1.5); hdri(s.sc, c.get('sky', 'kloofendal_overcast'), c.get('sky_e', .9)); T.sun(s.sc, *c.get('sun', [150, 28, 3., [1., .85, .7], 1.])); s.cam([r * math.cos(a), r * math.sin(a), h], [0, 0, c.get('look', .95)], c.get('lens', 50.)); return s, lambda f: None


def inside(c):
    """The letter folded in a breast pocket. A low paper cave beside the fold; ruled lines run into the dark, writing hangs overhead."""
    s = Set(c, crumple=.8, fold=.25); sh = s.sh; fy = -(98. - sh.o[1]) * S.K; mx, my = c.get('stand', [56., 107.]); x0, y0 = sh.w(mx, my); sh.calm = ((x0, y0, 2.4, .8),); h0 = float(sh.hill(np.array([x0]), np.array([y0]))[0]); G0, Lc = c.get('gap', 3.3), c.get('crease', 2.6)
    gap = lambda x, y: G0 * (1 - np.exp(-(np.maximum(fy - y, 0) / Lc) ** .85)) * (1 + .10 * np.sin(x * .21 + .6)) + .02
    low = lambda x, y: -.55 * np.exp(-np.maximum(fy - y, 0) / 1.9) * 0
    def over(X, Y, z): y = 2 * fy - Y; rel = z - sh.hill(X, Y) * 0; f = sh.hill(X, y); b = np.maximum(fy - y, 0); q = 1 - np.exp(-b / 1.4); return X, y, f * (1 - .0) + gap(X, y) - (z - f0(X)) * q * .8 - 0 * rel
    fl = np.interp(np.arange(0, 148.5, .5), np.arange(0, 148.5, .5), sh.map(sh.H, *sh.w(np.arange(0, 148.5, .5), np.full(297, 98.)).T) * S.K); f0 = lambda X: np.interp(sh.mm(X, 0)[0], np.arange(0, 148.5, .5), fl); over.flip = True
    e = np.array(c.get('eye', [-8.2, -1.6, .85])); a = np.array(c.get('at', [0., .4, 1.0])); eye, at = np.array([x0, y0, h0]) + e, np.array([x0, y0, h0]) + a; eye[2] = float(sh.hill(eye[:1], eye[1:2])[0]) + e[2]; lens = c.get('lens', 30.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = s.fov(lens) * .64; da = s.fov(lens) / s.w * c.get('px', 1.5); m = S.paper(sh, 'paper', through=c.get('through', .32), sss=c.get('sss', 0.))
    F = S.fan(eye, hd, half, .4, 75., da, .9); S.ground(sh, tuple(q for q in F), m, 'floor', lift=lambda x, y: np.where(y > fy, -60., 0.)); X, Y, st = S.fan(eye, hd, half, .5, 75., da, 1.4); S.ground(sh, (X, np.maximum(2 * fy - Y, fy), st), m, 'roof', place=over)
    bpy.data.objects['floor'].data.materials[0] = m; s.log('paper', len(bpy.data.objects['roof'].data.vertices)); s.felt(c.get('fuzz', 1600), eye, 26., 1.6, (hd, half), lift=.22); v = s.man(c.get('man', 'kneel_0'), x0, y0, c.get('yaw', 196.), 0, lantern='left', power=c.get('power', 1.6), fuzz=c.get('nap', 22000))
    # threads of pulp hanging from the roof, dust in the light
    rng = s.rng; n = c.get('roots', 420); r = 1.5 * np.sqrt(np.expm1(rng.random(n) * np.log1p((22 / 1.5) ** 2))); an = hd + rng.uniform(-half, half, n); x, y = eye[0] + r * np.cos(an), eye[1] + r * np.sin(an); k = y < fy - .8; x, y = x[k], y[k]; n = len(x); t = np.linspace(0, 1, 14); L = np.clip(.34 * np.exp(rng.normal(0, .6, n)), .06, 1.3); th = rng.uniform(0, 6.28, n); w = rng.normal(0, 1.5, (2, n)); top = over(x, 2 * fy - y, sh.z(x, 2 * fy - y))[2]; H = th[:, None] + w[0][:, None] * t; el = 1.35 - (rng.random(n) * 1.25)[:, None] * t ** .6 + .5 * np.sin(w[1][:, None] * 2 * t); d = np.stack([np.cos(H) * np.cos(el), np.sin(H) * np.cos(el), -np.sin(el)], -1) * (L / 13)[:, None, None]; P = np.stack([x, y, top + .01], -1)[:, None] + np.cumsum(d, 1); R = np.clip(4.8 * np.exp(rng.normal(0, .35, n)), 2.4, 11)[:, None] * S.UM * np.clip(np.minimum(t * 10 + .6, (1 - t) * 5 + .3), 0, 1)[None]; S.strands('roots', (P, R, rng.random(n), np.zeros(P.shape[:2])), s.fm)
    n = c.get('dust', 900); C = np.array([x0, y0, h0 + 1.0]) + rng.normal(0, 1, (n, 3)) * [3.4, 2.6, .9]; k = (C[:, 1] < fy - .5) & (np.hypot(C[:, 0] - eye[0], C[:, 1] - eye[1]) > 1.2); C = C[k]; n = len(C); t = np.linspace(-.5, .5, 5); th, el = rng.uniform(0, 6.28, n), rng.normal(0, .8, n); L = np.clip(.020 * np.exp(rng.normal(0, .8, n)), .004, .12); d = np.stack([np.cos(th) * np.cos(el), np.sin(th) * np.cos(el), np.sin(el)], -1); b = rng.normal(0, .25, (n, 3)) * L[:, None]; P = C[:, None] + d[:, None] * (L[:, None] * t)[..., None] + b[:, None] * (t ** 2 * 4)[None, :, None]; S.strands('dust', (P, np.clip(.0022 * np.exp(rng.normal(0, .5, n)), .0008, .006)[:, None] * np.ones(5), rng.random(n), np.zeros((n, 5))), s.fm)
    sc = s.sc; w = bpy.data.worlds.new('dark'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*c.get('air', [.010, .016, .030]), 1); sc.world = w
    q = c.get('slit', [1100., [.50, .66, 1.]]); T.key(sc, (x0 + 46, y0 - 8, h0 + 1.9), (x0, y0 - 1, h0 + 1.2), 16., 2.6, q[0], q[1], 120, 'slit'); q = c.get('rim', [26., [.55, .70, 1.]]); T.key(sc, (x0 + 4.6, y0 - 2.4, h0 + 2.3), (x0, y0, h0 + 1.0), 1.2, .8, q[0], q[1], 80, 'rim')
    s.cam(eye, at, lens, c.get('fstop', 0.), c.get('focus', float(np.linalg.norm(np.array([x0, y0, h0 + .6]) - eye)))); return s, lambda f: None


def open_land(c, **sh):
    """The open letter under a sky. c: men, eye, at, lens, sky, sun, lid, plus whatever the shot adds."""
    s = Set(c, **sh); q = s.sh; men = c.get('men', []); q.calm = tuple((m['at'][0], m['at'][1], m.get('calm', 2.6), .85) for m in men) + tuple(tuple(k) for k in c.get('calm', [])); H = lambda x, y: float(q.hill(np.array([float(x)]), np.array([float(y)]))[0]); s.H = H
    if c.get('dent'): s.dent = lambda x, y: sum(-d * np.exp(-((np.hypot(x - a, y - b) / r) ** 2)) + .32 * d * np.exp(-((np.hypot(x - a, y - b) - 1.5 * r) / (.45 * r)) ** 2) for a, b, r, d in c['dent'])
    else: s.dent = None
    e, a = list(c['eye']), list(c['at']); e[2] += H(e[0], e[1]); a[2] += H(a[0], a[1]); eye, at = np.array(e, float), np.array(a, float); lens = c.get('lens', 35.); fv = s.fov(lens); da = fv / s.w * c.get('px', 1.5); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = fv * .64; k = c.get('tile', 'a'); red = c.get('soak', False); m = s.mat = S.paper(q, 'paper', k, soak=red, through=c.get('through', .25), sss=c.get('sss', 0.), **c.get('paper', {})); ex = list(getattr(s, 'extra', []))
    if red: s.pool(c); ex.append(('red', s.redness))
    s.extra = ex; lid = c.get('lid'); hy = -(98. - q.o[1]) * S.K; cut = (lambda x, y: np.where(y > hy + .02, np.nan, 0.)) if lid is not None else None
    def lay(pts, name, kk=k):
        lf = [f for f in (s.dent,) if f]; o = S.ground(q, pts, m, name, kk, ex, lift=(lambda x, y: sum(f(x, y) for f in lf)) if lf else None); return o
    if c.get('above'):
        W = c['above']; hh = W / c.get('aspect', 2.388); st = W / s.w * c.get('px', 1.5); X, Y, sp = S.square(at[0], at[1], W * 1.12, hh * 1.25, st); th = rad(c.get('twist', 0.)); X, Y = at[0] + (X - at[0]) * math.cos(th) - (Y - at[1]) * math.sin(th), at[1] + (X - at[0]) * math.sin(th) + (Y - at[1]) * math.cos(th); lay((X, Y, sp), 'near')
    else:
        r0 = c.get('r0', .5); X, Y, st = S.fan(eye, hd, half, r0, c.get('far', 170.), da, max(eye[2] - H(eye[0], eye[1]), .5))
        if lid is not None: Y = np.minimum(Y, hy)
        lay((X, Y, st), 'near')
    if lid is not None: s.lid(lid, eye, hd, half, da, m, k, c)
    s.log('ground', len(bpy.data.objects['near'].data.vertices)); n = c.get('fuzz', 900)
    if n: s.felt(n, eye if not c.get('above') else at, c.get('frmax', 40.), c.get('fnear', 2.2), None if c.get('above') else (hd, half), k=k)
    if c.get('crumbs'): S.crumbs(q, s.rng, c['crumbs'], at if c.get('above') else eye, c.get('frmax', 40.), s.fm, c.get('fnear', 2.2), k=k)
    for i, d in enumerate(men): v = s.man(d['take'], d['at'][0], d['at'][1], d.get('yaw', 90.), d.get('frame', 0), dz=d.get('dz', 0.), name=d.get('name', f'm{i}'), lantern=d.get('hand', 'left'), power=d.get('power', 1.), fuzz=d.get('nap', 0), dust=None if not d.get('dust') else s.dusting(d['dust']))
    if c.get('under', True): s.beyond(c)
    s.skin_of(c)
    if c.get('sky'): hdri(s.sc, c['sky'], c.get('sky_e', 1.), c.get('turn', 0.), sat=c.get('sky_sat', 1.), tint=c.get('sky_tint', (1, 1, 1)))
    else: T.sky(s.sc, **c.get('grad', {}))
    if c.get('sun'): T.sun(s.sc, *c['sun'])
    for l in c.get('lamps', []): T.key(s.sc, *l)
    fo = c.get('focus'); fo = float(np.linalg.norm(np.array([men[fo]['at'][0], men[fo]['at'][1], H(*men[fo]['at']) + 1.]) - eye)) if isinstance(fo, int) else fo; s.cam(eye, at, lens, c.get('fstop', 0.), fo, c.get('roll', 0.)); return s, lambda f: None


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
    """Blood on the letter: a standing film, and the paper that has already drunk some of it."""
    b = c['blood']; L = b['blobs']; f = fluid.blobs(L, b.get('seed', 1), b.get('rough', .10), spikes=b.get('spikes', 0.)); big = [q for q in L]; box = (min(q[0] - 1.5 * q[2] for q in big), max(q[0] + 1.5 * q[2] for q in big), min(q[1] - 1.5 * q[2] for q in big), max(q[1] + 1.5 * q[2] for q in big)); s.film = fluid.Film(box, b.get('step', .03), f, b.get('height', .95)); sp = b.get('spread', .7); s.redness = lambda x, y: s.film.dist(x, y) / S.K + sp


def skin_of(s, c):
    if c.get('soak'): s.film.mesh(s.sh, S.liquid('bloodfilm'), dent=s.dent)
    if c.get('wet'):      # fresh ink standing in the strokes inside a disc
        x, y, r = c['wet'][:3]; q = s.sh; h = c['wet'][3] if len(c['wet']) > 3 else .05; fl = fluid.Film((x - r, x + r, y - r, y + r), c.get('wet_step', .02), lambda X, Y: np.where(np.hypot(X - x, Y - y) < r, q.ink(X, Y) - .015, -1.), h, lc=.5); fl.mesh(q, S.liquid('inkfilm', 'ink'), 'inkfilm', dent=s.dent); s.inkfilm = fl
    if c.get('drop'): x, y, z, r = c['drop'][:4]; fluid.drop('drop', (x, y, s.H(x, y) + z), r); [fluid.drop(f'bead{i}', (a, b, s.H(a, b) + z_), r_, 3 + i, .98) for i, (a, b, z_, r_) in enumerate(c.get('beads', []))]


Set.dusting, Set.beyond, Set.lid, Set.pool, Set.skin_of = dusting, beyond, lid, pool, skin_of
SHOTS = dict(test=test, figure=figure, inside=inside, land=open_land)


if __name__ == '__main__':
    c = json.loads(sys.argv[-1]); c = json.load(open(c['file'])) | c if 'file' in c else c; t = time.time(); s, pose = SHOTS[c['shot']](c); T.settings(s.sc, s.w, c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 6), threads=c.get('threads', 0))
    for k, v in c.get('cycles', {}).items(): setattr(s.sc.cycles, k, v)
    print('built', round(time.time() - t, 1), 's', flush=True)
    for f in c.get('frames', [0]): pose(f); bpy.context.view_layer.update(); print('frame', f, round(T.shoot(s.sc, c['out'] % f if '%' in c['out'] else c['out']), 1), 's', flush=True)
