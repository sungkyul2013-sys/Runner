"""Part one, the field. Each shot is a function that builds its set once and then poses it for any frame.
python p1.py <config.json>   config: {shot, frames, out, w, spp, ...}"""
import bpy, os, sys, json, math, time, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paperworld as W, stage as T, manview, inkman, acts, mocap
from actor import G, nodes, mesh_obj, set_co, set_attr
import pillar as PL

ss, rad = W.ss, math.radians


class Set:
    def __init__(s, cfg):
        s.c = cfg; s.sc = T.fresh(); s.paths = json.load(open(cfg['paths'])); s.land = W.Land(cfg['paper'], **cfg.get('land', {})); s.rng = np.random.default_rng(cfg.get('seed', 1)); s.w = cfg.get('w', 960); s.k = cfg.get('density', 1.); s.men = {}; s.red = bool(cfg.get('red')); s.grits = []; s.log = lambda *a: print('[set]', *a, flush=True)
    def h(s, x, y): return float(s.land.hill(np.array([x]), np.array([y]))[0])
    def z(s, x, y): return float(s.land.z(np.array([x]), np.array([y]))[0])
    def ground(s, cx, cy, R=26., step=.09, far=420., fstep=1.2, sink=.05, white=(.70, .675, .62)):
        s.gm = W.ground_material(white=white, red=s.red); s.fm = W.ground_material('far', white=white, far=True, red=s.red); s.near = W.grid(s.land, cx - R, cx + R, cy - R, cy + R, step, 'near', s.gm)
        if far: s.far = W.grid(s.land, -far, far, -far, far, fstep, 'far', s.fm, detail=False, hole=(cx - R + fstep, cx + R - fstep, cy - R + fstep, cy + R - fstep), sink=sink)
    def felt(s, eye, n, rmax, near=14., arc=None, fuzz=0, frmax=None, clear=(), flen=5.5, tube=11., eyes=None, grit=5000, land=None, **kw):
        """Fibres around the viewer. eyes: camera positions over the shot; whatever comes within `tube` metres of them becomes a real mesh."""
        L = land or s.land; s.fb = W.fibre_material(red=s.red); s.st = W.straw_material(red=s.red); E = np.atleast_2d(np.asarray(eyes if eyes is not None else [eye], float))[:, :2]; s.curves = []
        for nm, d in (('felt', W.mat_fibres(L, s.rng, int(n * s.k), eye, rmax, near, arc, **kw)),) + ((('fuzz', W.fuzz(L, s.rng, int(fuzz * s.k), eye, frmax or rmax * .4, 8., arc, clear=clear, length=(flen, .5))),) if fuzz else ()):
            P, r, i, t = d; q = np.min([np.hypot(P[..., 0] - x, P[..., 1] - y).min(1) for x, y in E], 0) < tube
            if (~q).any(): s.curves.append((W.Curves(nm, P[~q], r[~q], s.fb, i[~q], t[~q]), P[~q]))
            if q.any(): s.curves.append((W.Tubes(nm + 'T', P[q], r[q], s.st, i[q], t[q], seed=len(s.curves)), P[q])); s.grits.append(W.grit(L, s.rng, int(grit * .6), E[0], tube, W.grit_material(), on=(P[q], r[q]))) if grit else None
        if grit: s.grits.append(W.grit(L, s.rng, grit, E[0], tube * 1.6, W.grit_material(), arc=arc))
    def movers(s):
        if not hasattr(s, 'mv'):
            s.mv = []
            for o in [s.near] + ([s.far] if hasattr(s, 'far') else []) + s.grits: V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', V); s.mv.append((o, V.reshape(-1, 3)))
        return s.mv
    def warp(s, fn):
        """Move the whole country: fn takes and returns (n, 3) positions."""
        for o, V in s.movers(): set_co(o, fn(V))
        for c, P in s.curves: c.set(fn(P.reshape(-1, 3)).reshape(P.shape))
    def soak(s, fn, vein=.55):
        """When the red reaches every point. fn(x, y) gives seconds; single fibres carry it ahead like veins."""
        for o, V in s.movers(): set_attr(o, 'early', 100 - fn(V[:, 0], V[:, 1]) * (1.12 + .30 * s.land.noise(V[:, 0], V[:, 1], 2.2, 3, 41)))
        for c, P in s.curves:
            n, m = P.shape[:2]; k = 1.05 - vein * np.random.default_rng(9).random(n) ** 1.6; e = 100 - fn(P[..., 0], P[..., 1]) * k[:, None]
            if isinstance(c, W.Curves): c.put('early', e)
            else: set_attr(c.o, 'early', np.repeat(W.resample(e, c.m).reshape(-1), c.k))
    def mark(s, seconds=3.6):
        """The comma's tail: graphite that appears along the stroke. Returns the stroke in the world: (x, y, radius)."""
        from scipy.spatial import cKDTree
        t = s.land.tail; w = np.array([s.land.w(a, b) for a, b in t[:, :2]]); r = t[:, 2] * W.K; tr = cKDTree(w); rng = np.random.default_rng(6)
        def f(x, y, k): d, i = tr.query(np.c_[x, y]); e = r[i] - d; n = s.land.noise(x, y, .5, 3, 51); rough = ss(-.10, .22, e + .20 * n) * (e + .9 + 1.5 * k + .9 * n > .55); return np.where(rough > .5, 100 - i / len(w) * seconds, 0.)
        for o, V in s.movers(): set_attr(o, 'mark', f(V[:, 0], V[:, 1], .25 * s.land.noise(V[:, 0], V[:, 1], 1.4, 2, 52)))
        for c, P in s.curves:
            n, m = P.shape[:2]; e = f(P[..., 0].ravel(), P[..., 1].ravel(), np.repeat(rng.random(n), m)).reshape(n, m)
            if isinstance(c, W.Curves): c.put('mark', e)
            else: set_attr(c.o, 'mark', np.repeat(e[:, np.clip(np.round(np.linspace(0, m - 1, c.m)).astype(int), 0, m - 1)].reshape(-1), c.k))
        return np.c_[w, r]
    def lid(s, cx, cy, gap=2.7, R=22., n=9000, roots=700, tube=7., hinge=True, white=(.70, .675, .62)):
        """The folded half above: fine near (cx, cy), coarse elsewhere, hung on the fold so it can open like a door."""
        L = s.up = W.Lid(s.land, gap); fy = s.land.fold[1]; s.door = bpy.data.objects.new('door', None); s.sc.collection.objects.link(s.door); hz = s.h(cx, fy) + gap / 2; s.door.location = (0, fy, hz); o = [W.grid(L, cx - R, cx + R, cy - R, cy + R, .10, 'lid', s.gm, flip=True), W.grid(L, -330, 360, fy + 1, 591., 1.4, 'lidfar', s.fm, detail=False, hole=(cx - R + 1.4, cx + R - 1.4, cy - R + 1.4, cy + R - 1.4), sink=.05, flip=True)]; neg = np.array([1, 1, -1.])
        for nm, d in (('lidfelt', W.mat_fibres(L, s.rng, int(n * s.k), (cx, cy), 60., 10.)), ('roots', W.fuzz(L, s.rng, int(roots * s.k), (cx, cy), 26., 7., length=(2.6, .5), curl=.8, clear=[(cx, cy, 1.1)]))):
            P, r, i, t = d; P = P * neg; q = np.hypot(P[..., 0] - cx, P[..., 1] - cy).min(1) < tube
            if (~q).any(): o.append(W.Curves(nm, P[~q], r[~q], s.fb, i[~q], t[~q]).o)
            if q.any(): o.append(W.Tubes(nm + 'T', P[q], r[q], s.st, i[q], t[q], seed=77).o)
        for x in o: x.parent = s.door; x.matrix_parent_inverse = Matrix.Translation((0, -fy, -hz))
    def man(s, name, npz, x, y, yaw, dz=0., **kw):
        """yaw: compass angle he faces (degrees from +x)."""
        if not hasattr(s, 'mm'): s.mm = inkman.Man(s.paths)
        z = np.load(npz) if isinstance(npz, str) else npz; r = z['o'][0][0]; M = Matrix.Translation((x, y, s.z(x, y) + dz)) @ Matrix.Rotation(rad(yaw + 90), 4, 'Z') @ Matrix.Translation((-r[0], r[2], 0)); v = manview.View(s.mm, M, **kw); v.X, v.G, v.o = z['X'], z['G'], z['o']; s.men[name] = v; return v
    def pose(s, name, f, swing=(0., 0.)): v = s.men[name]; f = int(np.clip(f, 0, len(v.X) - 1)); v.set(v.X[f], v.G[f], v.o[f], swing)


# ---- shots -------------------------------------------------------------------------------------------------------

def look(s):
    """Free look: used to tune the land and the light."""
    c = s.c; L = s.land; ex, ey, eh = c['eye']; ax, ay, ah = c['at']; eye = np.array([ex, ey, L.hill(np.array([ex]), np.array([ey]))[0] + eh]); at = np.array([ax, ay, L.hill(np.array([ax]), np.array([ay]))[0] + ah]); cx, cy = c.get('centre', [ax, ay]); s.ground(cx, cy, c.get('near', 24.), c.get('step', .09), far=c.get('far', 420.)); hd = np.arctan2(ay - ey, ax - ex); s.felt((ex, ey), c.get('n', 70000), c.get('rmax', 170.), c.get('dense', 12.), (hd, rad(c.get('half', 42))), c.get('fuzz', 5000), clear=[(ex, ey, c.get('clear', 5.))] + [(m['at'][0], m['at'][1], 1.3) for m in c.get('men', [])], flen=c.get('flen', 5.)); s.log('land')
    for i, m in enumerate(c.get('men', [])): s.man(f'm{i}', m['npz'], *m['at'], m.get('yaw', 0.), dz=m.get('dz', 0.), sub=m.get('sub', 1), power=m.get('power', 1.), lantern=m.get('lantern', 'left'), fuzz=m.get('fuzz', 0)); s.pose(f'm{i}', m.get('f', -1))
    T.sky(s.sc, **c.get('sky', {})); T.sun(s.sc, *c.get('sun', [120, 20, 4.2])); T.camera(s.sc, eye, at, c.get('lens', 28.), c.get('fstop', 0.), c.get('focus')); return lambda f: None


def tip(s):
    """9. The pillar comes down on him."""
    c = s.c; L = s.land; e0 = c.get('eye', [-7.5, -9.0, 1.0]); a0 = c.get('at', [0, 0, 4.2]); eye = np.array([e0[0], e0[1], s.h(e0[0], e0[1]) + e0[2]]); g0 = s.z(0, 0); at = np.array([a0[0], a0[1], g0 + a0[2]]); s.ground(0, 0, c.get('near', 24.), c.get('step', .08)); hd = np.arctan2(at[1] - eye[1], at[0] - eye[0]); s.felt(eye[:2], c.get('n', 60000), 180., 10., (hd, rad(c.get('half', 55))), c.get('fuzz', 500), clear=[(eye[0], eye[1], 5.), (0, 0, 4.4)] + [(eye[0] * k, eye[1] * k, 3.4) for k in (.25, .45, .65)], tube=c.get('tube', 10.), grit=c.get('grit', 4000)); s.man('m', c['npz'], 0, 0, c.get('yaw', 200.), fuzz=c.get('nap', 40000), power=c.get('power', 1.5)); s.log('land'); W.pool(L, 4, level=.38) if c.get('land', {}).get('last') else 0
    s.pl = PL.build(**c.get('pencil', {})); rng = np.random.default_rng(4); f = s.men['m']; mid = (eye[:2] + at[:2]) / 2; s.fl = PL.flakes(rng, c.get('flakes', 2600), ((mid[0] - 11, mid[1] - 11, g0), (mid[0] + 11, mid[1] + 11, g0 + 17))); T.sky(s.sc, **c.get('sky', {})); T.sun(s.sc, *c.get('sun', [150, 24, 2.2, [.75, .85, 1.], 4.])); T.camera(s.sc, eye, at, c.get('lens', 18.), c.get('fstop', 0.), c.get('focus'))
    def fr(i):
        t = i / 24; h = c.get('gap', 2.05) + (0 if i > 0 else 0); jit = .05 * np.array([math.sin(t * 39), math.sin(t * 47 + 1), .6 * math.sin(t * 43 + 2)]); s.pl.location = (.05 + jit[0], jit[1], g0 + h + jit[2]); s.pl.rotation_euler = (rad(c.get('tilt', [14, 9])[0]), rad(c.get('tilt', [14, 9])[1]), 0); s.pose('m', i); PL.fall(s.fl, t)
    return fr


S0 = (125., 411.)                          # where he waits, on the blank paper to the right of the first line


def pulse(t, beats):
    """Light of a heartbeat: a sharp rise, a double knock, a slow fade."""
    v = 0.
    for b, k in beats:
        u = t - b
        if u > 0: v += k * (math.exp(-u / .20) * min(1, u / .05) + .55 * math.exp(-max(u - .30, 0) / .26) * float(ss(.28, .34, u)))
    return v


def flicker(t, seed=0.): return 1 + .07 * math.sin(t * 11.3 + seed) + .05 * math.sin(t * 17.9 + 2 * seed) + .04 * math.sin(t * 29.7)


def dust_mask(s, X, k=1.):
    """Where years of dust have settled on the cloak: whatever faces the sky, thickest on hood and shoulders."""
    import subdiv; T_ = s.mm.T; N = subdiv.normals(X, T_); q = X * 1.; import fields as F; n = F.fbm(np.ascontiguousarray(q, np.float64), 9., 3, 5); m = F.fbm(np.ascontiguousarray(q, np.float64), 2.4, 2, 6); return np.clip(ss(.30, .98, N[:, 1] + .16 * n) * (.52 + .45 * m) * ss(.2, .7, X[:, 1]) * k + .12 * ss(.1, .7, N[:, 1]), 0, 1.)


def lerp(t, *k):
    """Smooth keyed value: lerp(t, (t0, v0), (t1, v1), ...)."""
    T_ = np.array([q[0] for q in k], float); V = np.array([np.atleast_1d(q[1]) for q in k], float); from scipy.interpolate import PchipInterpolator; v = PchipInterpolator(T_, V)(np.clip(t, T_[0], T_[-1])); return float(v[0]) if v.size == 1 else v


def shake(t, a=1., seed=0.): return a * np.array([math.sin(t * 1.9 + seed) + .5 * math.sin(t * 4.3 + 2 * seed), math.sin(t * 2.3 + 1 + seed) + .5 * math.sin(t * 5.1 + seed), math.sin(t * 2.7 + 2 + seed) + .4 * math.sin(t * 6.1)]) * .012


BEATS = [(.9, .8), (2.25, 1.), (3.6, 1.15), (5.4, .75), (7.2, .75), (9.0, .85)]


def wake(s):
    """1. The sleeping world: a heartbeat under the floor, dust, a flame, a man who has waited a very long time."""
    c = s.c; x, y = S0; L = s.land; L.calm = ((x, y, 15., .92),); hd = c.get('from', 112.); D = c.get('dist', [6.2, 4.7]); H = c.get('height', [.66, .82]); A = lambda d: np.array([x + d * math.cos(rad(hd)), y + d * math.sin(rad(hd))]); L.press = [(x, y, 2.6, .93)] + [(*A(d), 1.9, .93) for d in np.linspace(1.5, D[0] + .4, 6)]; s.ground(x, y, 20., .07); E = [A(d) for d in D]
    s.felt((x, y), c.get('n', 26000), 80., 9., None, c.get('fuzz', 260), clear=[(*E[0], 2.2), (*E[1], 2.2), (x, y, 1.5)] + [(*A(d), 1.2) for d in (2.2, 3.2, 4.2)], tube=9., eyes=[E[0], E[1], (x, y)], flen=3.2, grit=c.get('grit', 6000)); s.lid(x, y, c.get('gap', 2.9)); m = s.man('m', c['npz'], x, y, c.get('yaw', 90.), dz=.10, fuzz=c.get('nap', 70000), sub=c.get('sub', 1)); m.dust = dust_mask(s, m.X[0]); s.log('land'); s.du = W.Dust(L, np.random.default_rng(3), c.get('dust', 9000), S0, 8., air=2200); g0 = s.h(x, y)
    T.sky(s.sc, top=(0, 0, 0), low=(0, 0, 0), ground=(0, 0, 0), strength=0.) if not c.get('dbg') else T.sky(s.sc, strength=1.); BE = BEATS; W.set_heart((x, y, g0)); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 27.), c.get('fstop', .20)); p0 = m.lamp.data.energy; bk = np.array([x, y, g0]) + [2.6 * math.cos(rad(hd + 152)), 2.6 * math.sin(rad(hd + 152)), 2.15]; s.rim = T.key(s.sc, bk, (x, y, g0 + .95), .7, .7, 1., (.42, .58, 1.), 55, 'rim'); rc = bpy.data.collections.new('rim'); [rc.objects.link(o) for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and not o.name.startswith(('lid', 'roots'))]; s.rim.light_linking.receiver_collection = rc; s.bg = T.key(s.sc, np.array([x, y, g0]) + [5.5 * math.cos(rad(hd + 200)), 5.5 * math.sin(rad(hd + 200)), .5], np.array([x, y, g0]) + [9 * math.cos(rad(hd + 180)), 9 * math.sin(rad(hd + 180)), 2.], 2., 1., 1., (.40, .55, 1.), 120, 'bg')
    def fr(i):
        t = i / 24; k = float(ss(0, 264, i)); d = D[0] * (1 - k) + D[1] * k; e = A(d); eye = np.array([*e, g0 + H[0] * (1 - k) + H[1] * k]) + shake(t, .5); at = np.array([x, y, g0 + c.get('aim', .92)]) + np.array([-math.sin(rad(hd)), math.cos(rad(hd)), 0]) * c.get('side', -.75); T.aim(s.cam, eye, at); s.cam.data.dof.focus_distance = float(np.linalg.norm(eye - [x, y, g0 + .8])) - .25; on = float(ss(4.35, 4.55, t) * (.35 + .65 * ss(4.6, 6.2, t))) * (1 + .8 * math.exp(-max(t - 4.4, 0) / .12) * (t > 4.4)); m.lamp.data.energy = p0 * on * flicker(t) * c.get('lamp', 1.6); m.flame.scale = (min(1, on * 1.4) + 1e-3,) * 3; m.flame.hide_render = on < .01; s.pose('m', i, (.010 * math.sin(t * 7) * pulse(t, BE), 0)); W.set_value('beat', pulse(t, BE) * c.get('heart', .10) * (1 - .55 * float(ss(4.4, 5.4, t)))); s.du.set(t, BE); q = .2 * float(ss(.5, 3., t)) + .8 * float(ss(4.4, 6, t)); s.rim.data.energy = c.get('rim', 26.) * q; s.bg.data.energy = c.get('bg', 5.) * q
    return fr


def opens(s):
    """2. The sky lifts like a door. Black rivers run on its underside; the light races across the land and passes him."""
    c = s.c; x, y = S0; L = s.land; L.calm = ((x, y, 24., .9),); g0 = s.h(x, y); K_ = c.get('cam', [(0, (-1.6, -7.6, 1.15)), (3.2, (-1.7, -7.7, 1.15)), (7., (-2.6, -9.5, 2.5)), (12., (-4.4, -14.0, 6.2))]); P_ = [np.array([x + q[1][0], y + q[1][1]]) for q in K_]; L.press = [(x, y, 2.6, .93)] + [(*(P_[0] * (1 - k) + np.array([x, y]) * k), 1.9, .93) for k in np.linspace(-.1, .7, 5)] + [(*q, 2.2, .93) for q in P_]; s.ground(x, y + 6, 26., .085); s.felt((x, y - 6), c.get('n', 60000), 175., 11., (math.pi / 2, rad(75)), c.get('fuzz', 700), clear=[(*q, 2.6) for q in P_] + [(x, y, 1.6)] + [(*(P_[0] * (1 - k) + np.array([x, y]) * k), 1.6) for k in (.2, .4, .6)], tube=8., eyes=[P_[0], P_[1], (x, y)], grit=c.get('grit', 6000)); s.lid(x, y, c.get('gap', 2.9), n=7000, roots=420); m = s.man('m', c['npz'], x, y, 90., dz=.10, fuzz=c.get('nap', 60000)); m.dust = dust_mask(s, m.X[0]); s.log('land'); s.du = W.Dust(L, np.random.default_rng(3), c.get('dust', 6000), (x, y - 1), 9., air=5200, ceil=5., size=.012)
    T.sky(s.sc, top=(.16, .24, .38), low=(1.05, 1.08, 1.10), ground=(.9, .9, .9), strength=c.get('skyk', 1.)); T.sun(s.sc, 90 + c.get('az', 7.), c.get('el', 7.), c.get('sun', 13.), (1, .90, .76), 1.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 21.), c.get('fstop', .35)); p0 = m.lamp.data.energy
    def fr(i):
        t = i / 24; e = lerp(t, *K_); eye = np.array([x, y, g0]) + e + shake(t, .7) * (1 + 1.5 * math.exp(-((t - 4.2) / .9) ** 2)); at = np.array([x, y, g0]) + lerp(t, (0, (.4, 6, 1.35)), (3.4, (.4, 6, 1.6)), (6., (.3, 6, 3.4)), (9, (.2, 6, 3.0)), (12, (.0, 6, 2.6))); T.aim(s.cam, eye, at); s.cam.data.dof.focus_distance = float(np.linalg.norm(eye - [x, y, g0 + 1.]))
        th = lerp(t, (0, 0.), (1.4, 0.), (2.1, .10), (2.9, .55), (3.6, 2.4), (4.4, 7.5), (5.6, 21.), (7.4, 47.), (9.6, 74.), (12., 92.)); s.door.rotation_euler = (rad(th), 0, 0); m.lamp.data.energy = p0 * flicker(t) * 1.6; g = float(ss(3.4, 4.6, t)); s.pose('m', i, (.10 * g * math.sin(t * 5.1), .06 * g * math.sin(t * 4.3))); W.set_value('beat', 0.); s.du.set(t, [], wind=(-.6 * 6, -6., .8), gone=float(max(0, t - 3.5) ** 1.5 * .30))
    return fr


def writing(s):
    """2b. The same moment from in front of him: behind his back the sky is a white cliff with black rivers on it, tipping away."""
    c = s.c; x, y = S0; L = s.land; fy = L.fold[1]; L.calm = ((x, y, 24., .9),); g = s.h(x, y); D = c.get('dist', 6.2); az = c.get('from', 78.); e2 = np.array([x + D * math.cos(rad(az)), y + D * math.sin(rad(az))]); L.press = [(x, y, 2.6, .93), (*e2, 2.6, .93), (*(e2 * .5 + np.array([x, y]) * .5), 2.2, .9)]; s.ground(x, y - 4, 26., .085, far=0); s.far = W.grid(L, -330, 360, fy, 470, 1.2, 'far', s.fm, detail=False, hole=(x - 24.8, x + 24.8, y - 28.8, y + 20.8), sink=.05); s.felt(e2, c.get('n', 46000), 210., 9., (rad(az + 180), rad(66)), c.get('fuzz', 600), clear=[(*e2, 3.), (x, y, 1.7), (*(e2 * .5 + np.array([x, y]) * .5), 1.8)], tube=7.5, eyes=[e2], grit=4000); s.up = W.Lid(L, 2.9); s.door = bpy.data.objects.new('door', None); s.sc.collection.objects.link(s.door); hz = s.h(x, fy) + 1.4; s.door.location = (0, fy, hz); o = W.grid(s.up, -330, 360, fy + 1, 591., c.get('fine', .9), 'lidfar', s.fm, detail=False, flip=True); o.parent = s.door; o.matrix_parent_inverse = Matrix.Translation((0, -fy, -hz)); m = s.man('m', c['npz'], x, y, 90., dz=.10, fuzz=c.get('nap', 40000), power=1.6); m.dust = dust_mask(s, m.X[0]); s.log('land'); s.du = W.Dust(L, np.random.default_rng(3), 5000, (x, y - 1), 9., air=5200, ceil=5., size=.012); T.sky(s.sc, **{**dict(top=(.20, .27, .40), low=(.80, .82, .84), ground=(.8, .8, .8), strength=.75), **c.get('sky', {})}); T.sun(s.sc, *c.get('sun', [118, 15, 7.5, [1, .92, .80], 1.])); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 17.), c.get('fstop', .5)); i0 = c.get('i0', 100)
    def fr(i):
        t = (i + i0) / 24; th = lerp(t, (3.6, 2.4), (4.4, 9.), (5.6, 27.), (7.4, 52.), (9.6, 76.), (12., 93.)); s.door.rotation_euler = (rad(th), 0, 0); k = float(np.clip(i / 150, 0, 1)); T.aim(s.cam, np.array([*e2, g + .55 + .5 * k]) + shake(t, 1.), [x + c.get('shift', -5.), y - 6, g + lerp(k, (0, 2.6), (.5, 4.0), (1, 3.6))]); s.cam.data.dof.focus_distance = D; s.pose('m', i + i0, (.10 * math.sin(t * 5.1), .06 * math.sin(t * 4.3))); s.du.set(t, [], wind=(-1., -6., .8), gone=float(max(0, t - 3.5) ** 1.5 * .30)); m.lamp.data.energy = 26. * flicker(t)
    return fr


def prints(s, take, M, mat=None, size=1.):
    """Black footprints where the recorded feet came to rest. Returns (object, frame it appears) pairs."""
    p = s.mm.p; out = []; m, t, o = nodes('print'); g = G(t); tc = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=11., Detail=5.); g.set(n, 'Vector', tc); a = g.attr('ink').outputs['Fac']; d = g.new('BsdfPrincipled', Roughness=.5); g.set(d, 'Base Color', (.008, .009, .014, 1)); tr = g.new('BsdfTransparent'); mx = g.new('MixShader'); g.set(mx, 0, g.ramp(g.m('ADD', a, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), 1.3)), .38, .60)); g.set(mx, 1, tr.outputs[0]); g.set(mx, 2, d.outputs[0]); t.links.new(mx.outputs[0], o.inputs[0]); r = take['o']
    for sd in ('left', 'right'):
        j, tb = p.j(sd + '_foot'), p.j(sd + '_toe_base'); q = r[:, tb]; v = np.r_[np.linalg.norm(np.diff(q[:, [0, 2]], axis=0), axis=1), 0] * 24; down = v < .22; k = 0
        while k < len(q):
            if down[k]:
                e = k
                while e < len(q) and down[e]: e += 1
                if e - k > 3: c = r[k + 1:e, [j, tb]].mean(0); f = c[1] - c[0]; out.append((k, c.mean(0) + f * .12, math.atan2(f[0], f[2])))
                k = e
            else: k += 1
    obs = []
    for k, c, ya in out:
        n_ = 14; u, w = np.meshgrid(np.linspace(-1, 1, n_), np.linspace(-1, 1, n_)); X = u * .085 * size * (1 - .25 * np.exp(-((w + .15) / .3) ** 2)); Y = w * .19 * size; e = 1 - ss(.55, 1.1, np.abs(u) ** 2.4 + np.abs(w) ** 2.6); lx, lz = c[0] + X * math.cos(ya) + Y * math.sin(ya), c[2] - X * math.sin(ya) + Y * math.cos(ya); P = np.array(M) @ np.stack([lx.ravel(), -lz.ravel(), 0 * lx.ravel(), 1 + 0 * lx.ravel()]); P = P[:3].T; P[:, 2] = s.land.z(P[:, 0], P[:, 1]) + .13; i = np.arange(n_ * n_).reshape(n_, n_); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); ob = mesh_obj('print', P, f, m); set_attr(ob, 'ink', e); obs.append((ob, k))
    return obs


FINE = dict(rad=(.030, .42), loft=.07, length=(6.5, .5), wavy=.8)      # felt for views from straight above


def dot(s):
    """3. From very high up: a white sheet and one black dot. The dot begins to walk."""
    c = s.c; x, y = S0; L = s.land; yaw = c.get('yaw', 162.); hgt = c.get('high', 90.); wd = c.get('wide', 76.); L.calm = ((x, y, 40., .75),); dx = np.array([math.cos(rad(yaw)), math.sin(rad(yaw))]); L.press = [(x, y, 90., .85)]; s.ground(x, y, wd * .56, .09, far=0, white=(.80, .79, .76)); s.felt((x, y), c.get('n', 90000), wd * .6, 200., None, c.get('fuzz', 300), clear=[(x + q * dx[0], y + q * dx[1], 1.7) for q in np.arange(0, 9, 1.)], tube=0., flen=1.6, grit=0, **FINE); m = s.man('m', c['npz'], x, y, yaw, dz=.34, fuzz=0); s.pr = prints(s, dict(o=m.o), m.M.matrix_world); s.log('land', len(s.pr), 'prints'); T.sky(s.sc, top=(.55, .62, .74), low=(.8, .84, .9), strength=.62); T.sun(s.sc, c.get('az', 215.), c.get('el', 21.), 7.5, (1, .93, .82), 1.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), 36 * hgt / wd, 0.); hold = c.get('hold', 40)
    def fr(i):
        t = i / 24; k = float(ss(0, 168, i)); h = hgt * (1 - .10 * k); g = s.h(x, y); s.cam.location = (x + 1.2 * k * dx[0], y + 1.2 * k * dx[1], g + h); from mathutils import Quaternion; s.cam.rotation_quaternion = Quaternion((0, 0, 1), rad(c.get('spin', 0.) + 5 * k)); f = max(0, i - hold); s.pose('m', f)
        for ob, a in s.pr: ob.hide_render = a > f or a == 0
    return fr


def duo(s, a, xy, yaw, i, fuzz=0, name='stand'):
    """One of the four, in the middle of his own black pool. a: take, i: which full stop."""
    px, py = s.land.dotw[i]; o = W.pool(s.land, i); m = s.man(name, a, px, py, yaw, dz=o.location.z - s.z(px, py) - .01, fuzz=fuzz, lantern=None); return o, m


def trench(s):
    """4a. Down in the black trench: he comes toward us over broken ink."""
    c = s.c; L = s.land; x, y = c.get('from', [4.35, 463.]); yaw = c.get('yaw', -85.); ex, ey, eh = c.get('eye', [5.65, 449.3, .95]); L.press = [(ex + (x - ex) * k, ey + (y - ey) * k, 2.0, .93) for k in np.linspace(-.1, 1., 14)]; s.ground((x + ex) / 2, (y + ey) / 2, 22., .065); s.felt((ex, ey), c.get('n', 60000), 130., 9., (rad(94), rad(60)), c.get('fuzz', 1500), clear=[(ex, ey, 1.6)] + [(x + (ex - x) * k, y + (ey - y) * k, 1.4) for k in np.linspace(0, .9, 9)], tube=12., eyes=[(ex, ey), (ex, ey + 9)], grit=c.get('grit', 5000), floor=c.get('floor', .12)); m = s.man('m', c['npz'], x, y, yaw, dz=.04, fuzz=c.get('nap', 40000)); s.log('land'); T.sky(s.sc, **c.get('sky', dict(top=(.10, .15, .24), low=(.70, .74, .80), strength=.8))); T.sun(s.sc, *c.get('sun', [93, 11, 11., [1, .86, .68]])); g = s.z(ex, ey); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 32.), c.get('fstop', .22)); s0 = c.get('skip', 0)
    def fr(i):
        t = i / 24; o = m.o[min(i + s0, len(m.o) - 1)][0] - m.o[0][0]; p = np.array(m.M.matrix_world @ Vector((m.o[0][0][0] + o[0], -(m.o[0][0][2] + o[2]), 0))); eye = np.array([ex, ey, g + eh]) + shake(t, .5); T.aim(s.cam, eye, [p[0] * .6 + ex * .4, p[1], g + c.get('aim', 1.25)]); s.cam.data.dof.focus_distance = float(np.hypot(p[0] - ex, p[1] - ey)); s.pose('m', i + s0, (.09 * math.sin(t * 4.4), .04 * math.sin(t * 5.2)))
    return fr


def greet(s):
    """4b. Two identical men, one black mirror between them. One salutes; the other never moves again."""
    c = s.c; L = s.land; k = c.get('dot', 0); px, py = L.dotw[k]; L.calm = ((px, py, 26., 1.),); hd = c.get('from', -96.); dst = c.get('dist', 9.4); eye = np.array([px + dst * math.cos(rad(hd)), py + dst * math.sin(rad(hd))]); side = c.get('side', 180.); mx, my = px + c.get('gap', 4.75) * math.cos(rad(side)), py + c.get('gap', 4.75) * math.sin(rad(side)); L.press = [(px, py, 8.5, .95), (mx, my, 2.2, .93), (*eye, 2.5, .93), (*(eye * .7 + np.array([px, py]) * .3), 2.5, .8)]; s.ground(px, py, 20., .07); s.felt(eye, c.get('n', 60000), 170., 9., (rad(hd + 180), rad(65)), c.get('fuzz', 900), clear=[(*eye, 2.5), (px, py, 5.4)] + [(*(eye * (1 - q) + np.array([px, py]) * q), 1.4) for q in (.2, .35, .5, .65)], tube=8., eyes=[eye], grit=c.get('grit', 5000)); s.po, s.st = duo(s, c['stand'], None, side, k, c.get('nap', 30000)); m = s.man('m', c['npz'], mx, my, side + 180, dz=.24, fuzz=c.get('nap', 30000)); s.pose('stand', 0); s.log('land'); az = hd + 180 + c.get('az', 4.); T.sky(s.sc, **c.get('sky', dict(top=(.13, .17, .25), low=(.62, .60, .58), strength=.7, glow=[(az, 5., 9., 2.2, (1., .80, .58)), (az, 5., 26., .7, (1., .86, .70))]))); T.sun(s.sc, *c.get('sun', [az, 6.5, 9., [1, .82, .62]])); g = s.h(px, py); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 29.), c.get('fstop', .45)); ax = np.array([(px + mx) / 2, (py + my) / 2]) + c.get('shift', 0.) * np.array([math.cos(rad(side)), math.sin(rad(side))])
    def fr(i):
        t = i / 24; e = np.array([*eye, g + c.get('high', 2.1)]) + shake(t, .35) + np.array([math.cos(rad(hd + 90)), math.sin(rad(hd + 90)), 0]) * (.5 - t / 6) * c.get('slide', .6); T.aim(s.cam, e, [*ax, g + c.get('aim', .35)]); s.cam.data.dof.focus_distance = float(np.linalg.norm(e[:2] - ax)); s.pose('m', i + c.get('skip', 0), (.02 * math.sin(t * 3), .02 * math.sin(t * 2.6))); s.pose('stand', i % 60); W.ripple(s.po, [t + 1.1 - 1.5 * j for j in range(5)], .010)
    return fr


def hood(s):
    """4c. He lifts the lantern to look the standing man in the face. Wool, dust, a stitched edge. Behind the edge there is nothing."""
    c = s.c; L = s.land; k = c.get('dot', 1); px, py = L.dotw[k]; L.calm = ((px, py, 26., 1.),); a = c.get('side', 20.); f = np.array([math.cos(rad(a)), math.sin(rad(a))]); r = np.array([-f[1], f[0]]); P0 = np.array([px, py]); W0 = P0 + f * c.get('gap', 1.16); e2 = P0 + f * c.get('back', 1.60) + r * c.get('right', .60); L.press = [(px, py, 8.5, .95)]; s.ground(px, py, 20., .08); s.felt(e2, c.get('n', 20000), 150., 9., (math.atan2(*(P0 - e2)[::-1]), rad(50)), c.get('fuzz', 500), clear=[(px, py, 5.6)], tube=0., grit=0); s.po, s.st = duo(s, c['stand'], None, a, k, c.get('nap', 220000)); s.st.dust = dust_mask(s, s.st.X[0], c.get('dust', 1.5)); m = s.man('m', c['npz'], *W0, a + 180, dz=s.po.location.z - s.z(*W0) - .01, fuzz=c.get('nap2', 30000), power=c.get('power', 2.6)); s.log('land'); T.sky(s.sc, **{**dict(top=(.06, .085, .13), low=(.34, .37, .42), strength=.6), **c.get('sky', {})}); T.sun(s.sc, *c.get('sun', [a + 180 + 38, 10, 2.6, [.66, .80, 1.], 4.])); g = s.po.location.z; s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 44.), c.get('fstop', .055)); s0 = c.get('skip', 0)
    def fr(i):
        t = i / 24; q = float(ss(0, 4.2, t)); e = np.array([*(e2 - f * .16 * q), g + c.get('high', 1.60) - .03 * q]) + shake(t, .22); hd = np.array([*(P0 + f * .10), g + c.get('aim', 1.60)]); T.aim(s.cam, e, hd + np.array([*(-r * c.get('shift', -.10)), 0])); s.cam.data.dof.focus_distance = float(np.linalg.norm(e - hd)) - c.get('pull', .07); s.pose('m', i + s0, (.05 * math.sin(t * 3.1), .05 * math.sin(t * 2.7))); s.pose('stand', i % 60); m.lamp.data.energy = 16. * c.get('power', 2.6) * flicker(t); W.ripple(s.po, [t + 1.6 - 1.7 * j for j in range(4)], .008)
    return fr


def four(s):
    """4d. Through a long lens: the same man, again and again, each in his own black pool, as far as the country goes."""
    c = s.c; L = s.land; ex, ey, eh = c.get('eye', [262., 142., 3.9]); hd = c.get('heading', 116.); u = np.array([math.cos(rad(hd)), math.sin(rad(hd))]); r = np.array([u[1], -u[0]]); e2 = np.array([ex, ey]); D = c.get('dist', 27.); w0 = e2 + u * D + r * c.get('off', -3.4); L.calm = ((165., 290., 330., .97),); L.press = [(*e2, 3., .9)] + [(*(e2 + u * q), 2.6, .8) for q in range(3, 40, 3)] + [(*L.dotw[k], 8.5, .9) for k in (0, 1, 2)]; s.ground(*(e2 + u * 18), 26., .10); s.felt(e2, c.get('n', 60000), 420., 16., (rad(hd), rad(30)), c.get('fuzz', 260), frmax=90., clear=[(*(e2 + u * q), 2.4 + .14 * q) for q in range(0, 26, 2)] + [(*(w0 + u * q), 2.2) for q in range(-6, 12, 2)] + [(*L.dotw[k], 5.4) for k in (0, 1, 2)], tube=8., eyes=[e2], grit=2500); s.pd = []
    for j, (k, ya) in enumerate(((2, -30.), (1, 20.), (0, -60.))): o, v = duo(s, c['stand'], None, ya, k, 0, f'st{j}'); s.pd.append(o); s.pose(f'st{j}', 7 * j)
    m = s.man('m', c['npz'], *w0, hd + c.get('turn', 4.), dz=.10, fuzz=c.get('nap', 20000), power=1.6); s.log('land', [round(float(np.degrees(np.arctan2(L.dotw[k][1] - ey, L.dotw[k][0] - ex))) - hd, 1) for k in (2, 1, 0)]); az = hd + c.get('az', 7.); T.sky(s.sc, **c.get('sky', dict(top=(.13, .17, .25), low=(.62, .60, .58), strength=.7, glow=[(az, 5., 7., 1.8, (1., .80, .58)), (az, 5., 22., .6, (1., .86, .70))]))); T.sun(s.sc, *c.get('sun', [az, 6.5, 9., [1, .82, .62]])); g = s.h(ex, ey); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 62.), c.get('fstop', .9)); zt = s.h(*(e2 + u * 80))
    def fr(i):
        t = i / 24; T.aim(s.cam, np.array([ex, ey, g + eh + .25 * t]) + shake(t, .6), [*(e2 + u * 80), zt + c.get('aim', .6)]); s.cam.data.dof.focus_distance = c.get('focus', 40.); s.pose('m', i + c.get('skip', 0), (.08 * math.sin(t * 4.4), .04 * math.sin(t * 5.2)))
    return fr


def tremble(t, k=1.): return k * np.array([math.sin(t * 61) + math.sin(t * 43 + 1), math.sin(t * 53 + 2) + math.sin(t * 37), .7 * math.sin(t * 67) + .5 * math.sin(t * 47 + 3)])


def GIANTS(t, a=90.):
    """Two men bent over a letter, seen from the letter: heads and shoulders larger than weather, far out of focus. (azimuth, elevation, width, height, density, colour, softness)"""
    k = float(ss(0, 6, t)); p, q = a - 5 + 3.0 * k + .8 * math.sin(t * .9), a + 29 - 3.4 * k + .7 * math.sin(t * .8 + 2); n = .6 * math.sin(t * 1.3); c1, c2 = (.021, .022, .027), (.026, .026, .031)
    return [(p - 7, -3.5, 19, 9.5, .95, c1, .20), (p - 1, 4.4, 4.0, 6, .95, c1, .24), (p, 9.4 + n, 5.0, 5.8, .95, c1, .20), (p + .3, 12.0 + n, 6.9, 4.3, .95, c1, .17), (q + 8, -3.5, 20, 10, .94, c2, .20), (q + 1.5, 4.8, 4.2, 6, .94, c2, .24), (q, 10. - n, 5.2, 6.1, .94, c2, .20), (q - .5, 13.8 - n, 6.0, 2.9, .94, c2, .20)]


def voice(s):
    """5. Something speaks above the sky. The sound crosses the field like wind through barley; two shapes larger than weather lean together."""
    c = s.c; L = s.land; x, y = c.get('at', [112., 272.]); L.calm = ((x, y, 70., .55),); hd = c.get('heading', 90.); u = np.array([math.cos(rad(hd)), math.sin(rad(hd))]); sd = np.array([-u[1], u[0]]); e2 = np.array([x, y]) - u * c.get('back', 7.5) + sd * c.get('side', -2.6); L.press = [(x, y, 2.2, .9), (*e2, 2.4, .9)]; s.ground(x, y + 6, 30., .10); s.felt(e2, c.get('n', 34000), 190., 10., (rad(hd), rad(60)), 0, tube=6., eyes=[e2], grit=2500); s.bar = W.Barley(L, np.random.default_rng(12), c.get('barley', 90000), e2, 190., s.fb, near=11., arc=(rad(hd), rad(52)), height=(1.02, .26), clear=[(*e2, 1.7), (x, y, .55)]); m = s.man('m', c['npz'], x, y, hd, dz=.10, fuzz=c.get('nap', 20000), power=1.5); s.log('land', len(s.bar.b)); g = s.h(x, y); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 22.), c.get('fstop', .5)); az = hd + c.get('az', 13.); T.sun(s.sc, az, c.get('el', 11.), c.get('sun', 10.), (1, .90, .76), 2.); proj = (s.bar.b[:, :2] - [x, y]) @ u; nz = W.F.fbm(np.c_[s.bar.b[:, :2] / 14., np.zeros(len(proj))].astype(np.float64), 1., 3, 8); f0 = c.get('skip', 220)
    def fr(i):
        t = i / 24; w = s.sc.world; T.sky(s.sc, **{**dict(top=(.075, .085, .105), low=(.40, .41, .44), strength=.9, power=.42, blots=GIANTS(t, hd), glow=[(az, 6., 12., .85, (1., .86, .68))]), **c.get('sky', {})}); bpy.data.worlds.remove(w) if w else None
        q = proj - (86 - 27. * t) + 7 * nz; a = 1.18 * (ss(-3.5, 1.5, q) * (1 - ss(2., 19., q)) + .55 * ss(20, 24, q) * (1 - ss(25, 40, q)) + .30 * ss(41, 45, q) * (1 - ss(46, 62, q))); a = a + .05 * np.sin(t * 1.3 + s.bar.ph) + .06 * np.sin(q * .9 + t * 2) * (a > .1); s.bar.bend(a, -u, .10, t); hit = float(np.clip((86 - 27 * t), -99, 99)); k = math.exp(-(hit / 7) ** 2); T.aim(s.cam, np.array([*(e2 + u * .5 * t), g + c.get('high', 2.7)]) + shake(t, .5) * (1 + 3 * k), [x + sd[0] * 1.5, y + 16, g + c.get('aim', 3.7)]); s.cam.data.dof.focus_distance = float(np.hypot(*(e2 - [x, y]))); s.pose('m', f0 + i % 60, (-.35 * k, .1 * k))
    return fr


def quake(s):
    """6. The country is whipped like a carpet. Boulders fall out of the sky; one buries itself at his feet; the dust puts the sun out."""
    import volume, smoke; from mathutils import Euler
    c = s.c; L = s.land; x, y = c.get('at', [150., 268.]); L.calm = ((x, y, 60., .7),); hd = c.get('heading', 82.); u = np.array([math.cos(rad(hd)), math.sin(rad(hd))]); sd = np.array([-u[1], u[0]]); e2 = np.array([x, y]) - u * c.get('back', 7.2) + sd * c.get('side', 2.6); L.press = [(x, y, 2.8, .9), (*e2, 2.6, .93), (*(np.array([x, y]) + u * 5.), 6., .7), (*(e2 * .5 + np.array([x, y]) * .5), 3.2, .95), (*(e2 * .25 + np.array([x, y]) * .75), 3.2, .95)]; s.ground(x + u[0] * 8, y + u[1] * 8, 30., .09); s.felt(e2, c.get('n', 40000), 190., 10., (rad(hd), rad(60)), c.get('fuzz', 700), clear=[(*e2, 3.), (x, y, 1.7), (*(np.array([x, y]) + u * 5.), 4.), (*(e2 * .5 + np.array([x, y]) * .5), 2.2), (*(e2 * .25 + np.array([x, y]) * .75), 2.2)], tube=7., eyes=[e2], grit=3000); m = s.man('m', c['npz'], x, y, hd + c.get('turn', 0.), dz=.10, fuzz=c.get('nap', 0), power=1.6); s.log('land'); g = s.h(x, y); rng = np.random.default_rng(c.get('rseed', 5)); mt = PL.earth(); lib = PL.rocks(c['rocks'], ['moon_rock_01', 'moon_rock_02', 'moon_rock_03', 'moon_rock_04', 'moon_rock_05', 'moon_rock_06', 'moon_rock_07', 'boulder_01'], mt); s.rk = []
    big = c.get('hit', 2.35); R_ = [(c.get('boulder', 4.6), *(np.array([x, y]) + u * 7.4 - sd * 1.2), big, 7)] + [(float(np.clip(rng.lognormal(.55, .55), .6, 6.)), *(np.array([x, y]) + u * rng.uniform(13, 120) + sd * rng.uniform(-70, 70)), float(rng.uniform(1.0, 5.2)), int(rng.integers(8))) for _ in range(c.get('count', 34))]
    for r, rx, ry, tl, k in R_: o = bpy.data.objects.new('rock', lib[k]); s.sc.collection.objects.link(o); s.rk.append((o, r, rx, ry, s.h(rx, ry), tl, rng.uniform(-3, 3, 3), rng.uniform(0, 6, 3)))
    for k, (r, n, sz) in enumerate(((.55, 90, .5), (.10, 700, .8))):      # small stones still in the air around him
        for _ in range(int(n * c.get('crumbs', 1.) / 10)): o = bpy.data.objects.new('stone', lib[int(rng.integers(7))]); s.sc.collection.objects.link(o); p = np.array([x, y]) + u * rng.uniform(-2, 26) + sd * rng.uniform(-14, 14); s.rk.append((o, float(np.clip(r * rng.lognormal(0, sz), .03, 1.4)), p[0], p[1], s.h(*p), float(rng.uniform(1.5, 5.5)), rng.uniform(-8, 8, 3), rng.uniform(0, 6, 3)))
    B = np.load(c['burst'], mmap_mode='r') if c.get('burst') else None; D, h = (B['D'], float(B['h'])) if B else (None, 0); s.vo = []
    if B: 
        N = D.shape[1:]; s.vo.append((volume.Volume('dust', N, h, (R_[0][1] - N[0] * h / 2, R_[0][2] - N[1] * h / 2, g - .1), col=(.40, .31, .235), dens=c.get('dens', .55), aniso=.45), big, 1.))
        for j in sorted(range(1, len(R_)), key=lambda j: -R_[j][0])[:c.get('far_bursts', 3)]: q = R_[j]; f = float(np.clip(q[0] / 2.4, .6, 1.8)); v = volume.Volume('dust', N, h, (q[1] - N[0] * h * f / 2, q[2] - N[1] * h * f / 2, s.h(q[1], q[2]) - .3), col=(.40, .31, .235), dens=c.get('dens', .55) / f, aniso=.45); v.o.scale = (f,) * 3; s.vo.append((v, q[3], f))
    az = hd + c.get('az', -14.); s.sun = T.sun(s.sc, az, c.get('el', 13.), 1., (1, .86, .66), 1.8); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 24.), c.get('fstop', .8)); proj0 = float(np.dot([x, y], u)); t0, cv, A, wd = c.get('t0', .55), 62., c.get('amp', 5.2), 11.
    def lift(px, py, t): q = (px * u[0] + py * u[1] - proj0) + cv * (t - t0); return A * np.exp(-(q / wd) ** 2) - .38 * A * np.exp(-((q - 1.9 * wd) / (1.2 * wd)) ** 2) + .16 * A * np.exp(-((q - 3.9 * wd) / wd) ** 2)
    def fr(i):
        t = i / 24; W_ = s.sc.world; k = float(ss(big + .3, big + 2.6, t)); T.sky(s.sc, top=tuple(np.array((.16, .17, .19)) * (1 - k) + np.array((.012, .010, .009)) * k), low=tuple(np.array((.80, .74, .64)) * (1 - k) + np.array((.060, .042, .030)) * k), ground=(.1, .08, .06), strength=.9, power=.42, glow=[(az, 13., 10., 1.3 * (1 - k) + .25 * k, tuple(np.array((1., .84, .60)) * (1 - k) + np.array((1., .34, .12)) * k))]); bpy.data.worlds.remove(W_) if W_ else None; s.sun.data.energy = c.get('sun', 8.) * (1 - .985 * k); s.sun.data.color = tuple(np.array((1, .86, .66)) * (1 - k) + np.array((1., .42, .18)) * k); m.lamp.data.energy = (26. + c.get('glow', 260.) * k) * flicker(t)
        def f(P): Q = P.copy(); Q[:, 2] += lift(P[:, 0], P[:, 1], t).astype(np.float32); return Q
        s.warp(f); zm = float(lift(np.array([x]), np.array([y]), t)[0]); M0 = m.M.matrix_world.copy() if not hasattr(s, 'M0') else s.M0; s.M0 = M0; fz = c.get('fall0', .62); m.M.matrix_world = Matrix.Translation((0, 0, max(zm, 0) + (.45 * math.sin(math.pi * min(max((t - .62) / .42, 0), 1))))) @ M0; s.pose('m', int(max(0, (t - fz) * 24)), (.5 * math.sin(t * 9) * float(ss(.5, .8, t)) * math.exp(-max(t - 1, 0)), .3 * math.sin(t * 7) * math.exp(-max(t - 1, 0))))
        for o, r, rx, ry, rz, tl, w, e0 in s.rk:
            d = t - tl; z = rz + r * .34; v = 34.; o.scale = (r,) * 3; o.hide_render = d < -2.2
            if d < 0: o.location = (rx - 5.5 * d * .4, ry - 2. * d, z - v * d + float(lift(np.array([rx]), np.array([ry]), t)[0])); o.rotation_euler = Euler(tuple(e0 + w * d))
            else: o.location = (rx, ry, z - r * .10 * (1 - math.exp(-d * 14)) + float(lift(np.array([rx]), np.array([ry]), t)[0])); o.rotation_euler = Euler(tuple(e0))
        for v, tl, f_ in s.vo:
            q = int((t - tl) * 24 / f_ ** .5); v.o.hide_render = q < 0
            if q >= 0: v.set(np.asarray(D[min(q, len(D) - 1)], np.float32), q / 24)
        zc = float(lift(np.array([e2[0]]), np.array([e2[1]]), t)[0]); hit = math.exp(-max(t - big, 0) * 5) * (t > big) + .6 * math.exp(-((t - t0 - .1) / .16) ** 2); T.aim(s.cam, np.array([*e2, g + lerp(t, (0, .75), (1.2, .95), (2.3, 1.75), (4, 1.9)) * c.get('high', 1.) + 1.04 * max(zc, 0) + .25 * min(zc, 0)]) + shake(t, 1.) + .035 * tremble(t) * hit, [x + u[0] * 6, y + u[1] * 6, g + c.get('aim', 1.7) + .62 * max(zc, 0)], 3 * math.sin(t * 2.) * hit); s.cam.data.dof.focus_distance = float(np.hypot(*(e2 - [x, y])))
    return fr


def clock(s):
    """7. A white sun on a parachute. Seen from straight above, his shadow is the hand of a clock: it runs from four to ten, and there the light dies."""
    c = s.c; x, y = c.get('at', [120., 270.]); L = s.land; L.calm = ((x, y, 60., .9),); wd = c.get('wide', 34.); L.press = [(x, y, 90., .85)]; s.ground(x, y, wd * .62, .08, far=0, white=(.80, .79, .76)); s.felt((x, y), c.get('n', 90000), wd * .64, 260., None, c.get('fuzz', 260), clear=[(x, y, 2.2)], tube=0., flen=1.6, grit=0, **FINE); m = s.man('m', c['npz'], x, y, c.get('yaw', 60.), dz=.10, fuzz=0, power=c.get('power', 2.2)); s.log('land'); T.sky(s.sc, top=(.010, .014, .026), low=(.012, .016, .028), ground=(.01, .01, .01), strength=1.); h = c.get('high', 120.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), 36 * h / wd, 0.); g = s.h(x, y); s.fl = T.lamp(s.sc, (0, 0, 0), 1., (.86, .93, 1.), 1.1, 'flare'); N = c.get('len', 168)
    def fr(i):
        t = i / 24; k = float(np.clip(i / (N - 22), 0, 1)); q = k + .012 * math.sin(k * 26); hr = 4.17 + (10. - 4.17) * min(q, 1.); th = rad(90 - 30 * hr); R = 190.; zf = lerp(k, (0, 34.), (.5, 27.), (1, 21.)) + 1.2 * math.sin(t * 2.1); a = th + math.pi + .035 * math.sin(t * 2.6); s.fl.location = (x + R * math.cos(a), y + R * math.sin(a), g + zf); die = 1 - float(ss(N - 22, N - 8, i)); s.fl.data.energy = c.get('flare', 9e6) * (.86 + .10 * math.sin(t * 31) + .08 * math.sin(t * 47 + 1) + .05 * math.sin(t * 19)) * (.03 + .97 * die) * die; from mathutils import Quaternion; s.cam.location = (x, y, g + h); s.cam.rotation_quaternion = Quaternion((0, 0, 1), rad(c.get('spin', 0.))); s.pose('m', c.get('skip', 230) + i % 50); m.lamp.data.energy = 35. * flicker(t)
    return fr


def bead(s):
    """8a. A red moon the size of a house. The whole white world hangs inside it, upside down, with his small light."""
    c = s.c; x, y = c.get('at', [20., 398.]); L = s.land; L.calm = ((x, y, 40., .8),); hd = c.get('from', -96.); D = c.get('dist', 9.0); e2 = np.array([x + D * math.cos(rad(hd)), y + D * math.sin(rad(hd))]); L.press = [(x, y, 2.4, .93), (*e2, 2.6, .93), (*(e2 * .5 + np.array([x, y]) * .5), 2.2, .9)]; s.ground(x, y, 26., .085); s.felt(e2, c.get('n', 46000), 170., 9., (rad(hd + 180), rad(62)), c.get('fuzz', 700), clear=[(*e2, 3.), (x, y, 1.6), (*(e2 * .5 + np.array([x, y]) * .5), 1.8)], tube=8., eyes=[e2], grit=3000); m = s.man('m', c['npz'], x, y, hd + 180 + c.get('turn', 0.), dz=.10, fuzz=c.get('nap', 20000), power=2.4); s.log('land'); g = s.h(x, y); T.sky(s.sc, **{**dict(top=(.012, .018, .036), low=(.46, .47, .52), ground=(.10, .10, .11), strength=1., power=.30), **c.get('sky', {})}); T.sun(s.sc, hd + 180 + c.get('az', 38.), c.get('el', 26.), c.get('sun', 2.6), (.80, .90, 1.), 1.5); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 20.), c.get('fstop', .5)); R = c.get('R', 8.5)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=90, radius=1.); o = s.bd = bpy.context.object; o.data.shade_smooth(); mt, t_, out = nodes('blood drop'); q = G(t_); p = q.new('BsdfPrincipled', Roughness=.0); q.set(p, 'Base Color', (1, .93, .92, 1)); q.set(p, 'Transmission Weight', 1.); q.set(p, 'IOR', 1.34); a = q.new('VolumeAbsorption', Density=c.get('thick', .20)); q.set(a, 'Color', (.94, .035, .028, 1)); t_.links.new(p.outputs[0], out.inputs[0]); t_.links.new(a.outputs[0], out.inputs['Volume']); o.data.materials.append(mt)
    def fr(i):
        t = i / 24; z = lerp(t, (0, 21.), (2.6, 14.2), (4.2, R + 2.05), (5, R + 1.9)); wob = .055 * math.sin(t * 5.2) * math.exp(-t * .12); o.location = (x + 1.2 * math.cos(rad(hd + 180)), y + 1.2 * math.sin(rad(hd + 180)) + 2.4, g + z); o.scale = (R * (1 - wob * .5), R * (1 - wob * .5), R * (1.03 + wob)); T.aim(s.cam, np.array([*e2, g + c.get('high', .62)]) + shake(t, .5), [x, y, g + c.get('aim', 3.5)]); s.cam.data.dof.focus_distance = D; s.pose('m', c.get('skip', 230) + i % 50, (.05 * math.sin(t * 2), .04)); m.lamp.data.energy = 90. * flicker(t)
    return fr


def veins(s):
    """8b. From above: the red runs along single fibres first, like veins, then the ground between them fills. He runs ahead of it."""
    c = s.c; x, y = c.get('at', [20., 398.]); L = s.land; wd = c.get('wide', 50.); L.calm = ((x, y, 60., .8),); s.red = True; s.ground(x, y, wd * .62, .085, far=0); s.felt((x, y), c.get('n', 46000), wd * .64, 260., None, c.get('fuzz', 700), tube=0., flen=2.6, grit=0); sx, sy = x + c.get('src', [-15., 5.])[0], y + c.get('src', [-15., 5.])[1]; v = c.get('speed', 6.2)
    s.soak(lambda a, b: (np.hypot(a - sx, b - sy) / v) ** 1.18 * .72 * (1 - .35 * ss(-.4, .8, L.sd(a, b))), .62); m = s.man('m', c['npz'], x + c.get('man', [-4., .5])[0], y + c.get('man', [-4., .5])[1], c.get('yaw', -8.), dz=.10, fuzz=0, power=2.); s.log('land'); T.sky(s.sc, top=(.16, .19, .25), low=(.22, .25, .30), strength=.8); T.sun(s.sc, c.get('az', 150.), 24, 3.2, (.86, .93, 1.), 1.5); h = 120.; s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), 36 * h / wd, 0.); g = s.h(x, y)
    def fr(i):
        t = i / 24; from mathutils import Quaternion; s.cam.location = (x + .6 * t, y, g + h); s.cam.rotation_quaternion = Quaternion((0, 0, 1), rad(c.get('spin', 0.) + 1.5 * t)); W.set_value('blood', t + c.get('t0', .4)); s.pose('m', i)
    return fr


def toes(s):
    """8c. The red comes to his boots as one swollen glossy lip, and stops a finger's breadth away."""
    c = s.c; x, y = c.get('at', [120., 392.]); L = s.land; L.calm = ((x, y, 24., 1.),); s.red = True; yaw = c.get('yaw', 90.); f = np.array([math.cos(rad(yaw)), math.sin(rad(yaw))]); r = np.array([f[1], -f[0]]); e2 = np.array([x, y]) + f * c.get('front', 1.75) + r * c.get('side', 1.5); L.press = [(x, y, 9., .98), (*e2, 4., .98)]; s.ground(x, y, 12., .035, far=140., fstep=.8); hd = math.atan2(*( -(e2 - [x, y] - f * .5))[::-1]); s.felt(e2, c.get('n', 26000), 60., 5., (hd, rad(70)), 0, clear=[(*e2, 1.4), (x, y, 1.6)] + [(*(e2 * (1 - k) + (np.array([x, y]) + f * .5) * k), .9) for k in (.3, .6, .9)], tube=6., eyes=[e2], grit=5000, length=(5., .5), rad=(.030, .45), loft=.05); m = s.man('m', c['npz'], x, y, yaw, dz=.06, fuzz=c.get('nap', 30000), power=2.); s.log('land'); g = s.h(x, y); T.sky(s.sc, top=(.03, .04, .07), low=(.16, .19, .25), strength=.9, glow=[(math.degrees(hd) + 18, 12, 16, .8, (.75, .86, 1.))]); T.sun(s.sc, math.degrees(hd) + 24, 18, 2.8, (.82, .91, 1.), 2.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 38.), c.get('fstop', .30)); n = 420; gx = np.linspace(-6, 6, n); U, V = np.meshgrid(gx, np.linspace(0, 1, 300) ** 1.6); mt, t_, out = nodes('blood'); q = G(t_); p = q.new('BsdfPrincipled', Roughness=.035); q.set(p, 'Base Color', (.150, .0016, .0014, 1)); q.set(p, 'IOR', 1.36); q.set(p, 'Coat Weight', .5); q.set(p, 'Coat Roughness', .01); t_.links.new(p.outputs[0], out.inputs[0]); i_ = np.arange(U.size).reshape(U.shape); fc = np.stack([i_[:-1, :-1], i_[:-1, 1:], i_[1:, 1:], i_[1:, :-1]], -1).reshape(-1, 4); wob = .16 * W.F.fbm(np.c_[gx * .9, 0 * gx, 0 * gx].astype(np.float64), 1., 3, 3) + .05 * W.F.fbm(np.c_[gx * 4., 0 * gx, 0 * gx].astype(np.float64), 1., 2, 4); s.lip = mesh_obj('lip', np.zeros((U.size, 3)), fc, mt)
    def fr(i):
        t = i / 24; far = lerp(t, (0, 3.6), (1.2, 1.25), (1.9, .46), (2.5, .30), (3.4, .265)); edge = far + wob * float(np.clip(far * 1.1, .10, 1.)) + .05 * np.exp(-(gx / .16) ** 2) * (far < .5); back = 7.; d = V * back; H = c.get('thick', .115) * np.sqrt(np.clip(1 - (1 - np.clip(d / .22, 0, 1)) ** 2, 0, 1)) * (1 + .03 * np.sin(d * 3 - t * 4) * np.exp(-t * .6)); F_ = edge[None] + d; P = np.array([x, y])[None, None] + f * F_[..., None] + r * U[..., None]; X, Y = P[..., 0], P[..., 1]; Z_ = np.maximum(L.z(X.ravel(), Y.ravel()).reshape(X.shape) + .02, g + .02) * 0 + g + .085 + H - .10 * (d < 1e-6); set_co(s.lip, np.stack([X, Y, Z_], -1).reshape(-1, 3)); T.aim(s.cam, np.array([*e2, g + c.get('high', .80)]) + shake(t, .25), [x + f[0] * .40, y + f[1] * .40, g + c.get('aim', .22)]); s.cam.data.dof.focus_distance = float(np.linalg.norm(e2 - [x, y] - f * .12)); s.pose('m', c.get('skip', 230) + i % 50); m.lamp.data.energy = 40 * flicker(t)
    return fr


def fold(s):
    """10. The horizon stands up. Everything he has crossed rises over him and falls. He puts his body over the light."""
    c = s.c; L = s.land; fy = L.fold[1]; K_ = c.get('cam', [(0, (-3.6, -8.5, 1.5)), (7, (-3.0, -7.6, 1.25))]); e = K_[0][1]; L.press = [(0, 0, 2.6, .93), (e[0], e[1], 2.6, .93), (e[0] * .5, e[1] * .5, 2., .9)]; s.ground(0, 6, 28., .09, far=0); s.far = W.grid(L, -330, 330, -200, fy, 1.2, 'far', s.fm, detail=False, hole=(-26.8, 26.8, -20.8, 32.8), sink=.05); s.felt((e[0], e[1]), c.get('n', 50000), 175., 10., (math.pi / 2, rad(62)), c.get('fuzz', 600), clear=[(e[0], e[1], 3.), (0, 0, 1.8), (e[0] * .5, e[1] * .5, 1.6)], tube=8., eyes=[(e[0], e[1])], grit=3000); s.up = W.Lid(L, 2.7); s.door = bpy.data.objects.new('door', None); s.sc.collection.objects.link(s.door); hz = s.h(0, fy) + 1.3; s.door.location = (0, fy, hz); o = W.grid(s.up, -330, 330, -200, fy, .9, 'lidfar', s.fm, detail=False, sink=.0, flip=True) if c.get('fine') else W.grid(s.up, -330, 330, -200, fy, 1.1, 'lidfar', s.fm, detail=False, sink=0., flip=True); o.parent = s.door; o.matrix_parent_inverse = Matrix.Translation((0, -fy, -hz)); m = s.man('m', c['npz'], 0, 0, c.get('yaw', 100.), dz=.10, fuzz=c.get('nap', 20000), power=2.); s.log('land'); g = s.h(0, 0); T.sky(s.sc, **{**dict(top=(.030, .038, .058), low=(.16, .18, .22), strength=.9), **c.get('sky', {})}); s.sun = T.sun(s.sc, *c.get('sun', [-70, 30, 3.0, [.84, .92, 1.], 2.])); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 19.), c.get('fstop', .5)); N = c.get('len', 120)
    def fr(i):
        t = i / 24; i = i + c.get('i0', 0); a = lerp(i / N, (0, 180.), (.10, 179.), (.35, 158.), (.6, 112.), (.8, 62.), (.93, 20.), (1, 4.)); s.door.rotation_euler = (rad(-a), 0, 0); T.aim(s.cam, np.array([0, 0, g]) + lerp(t, *K_) + shake(t, 1.) + .02 * tremble(t, float(ss(1., 3.5, t))), [0, 10, g + lerp(t, (0, 2.6), (2., 4.0), (4., 6.5), (5, 5.))]); s.cam.data.dof.focus_distance = 8.5; s.pose('m', i, (.12 * math.sin(t * 5), .08)); m.lamp.data.energy = 60. * flicker(t)
    return fr


def comma(s):
    """9c. The same height and the same frame as the dot in shot 3. The shadow of the pillar slides away; what is left has a tail."""
    c = s.c; L = s.land; x, y = c.get('at', [-1.5, -8.6]); wd = c.get('wide', 76.); h = 90.; L.calm = ((0, -6, 60., .75),); L.press = [(x, y, 90., .85)]; s.ground(x, y, wd * .56, .09, far=0, white=(.80, .79, .76)); s.felt((x, y), c.get('n', 90000), wd * .6, 200., None, c.get('fuzz', 300), clear=[(0, 0, 2.)], tube=0., flen=1.6, grit=0, **FINE); W.pool(L, 4, level=.38); s.mark(3.); W.set_value('lead', 50.); m = s.man('m', c['npz'], 0, 0, c.get('yaw', 200.), dz=.40, fuzz=0, power=2.); s.log('land'); T.sky(s.sc, top=(.40, .47, .60), low=(.6, .65, .72), strength=.42); T.sun(s.sc, c.get('az', 215.), c.get('el', 21.), 5.5, (.92, .95, 1.), 1.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), 36 * h / wd, 0.); s.pl = PL.build(); [setattr(o, 'visible_camera', False) for o in s.pl.children]; g = s.h(0, 0); cr = W.F
    def fr(i):
        t = i / 24; k = float(ss(.0, 2.4, t)); s.pl.location = (-5.7 - 26 * k, -21. - 10 * k, g + 3 + 95 * k ** 1.3); s.pl.rotation_euler = (rad(26), rad(20), 0); s.cam.location = (x, y, g + h * (1 - .05 * t / 4)); from mathutils import Quaternion; s.cam.rotation_quaternion = Quaternion((0, 0, 1), rad(c.get('spin', 0.))); s.pose('m', c.get('skip', 120) + i % 60)
    return fr


def drag(s):
    """9b. It comes down behind him, pins the hem of his cloak and pulls. What it pulls out of him is a tail."""
    c = s.c; L = s.land; L.calm = ((0, -6, 45., .7),); ex, ey, eh = c.get('eye', [-12.5, 3.5, 2.6]); L.press = [(0, 0, 7., .9), (ex, ey, 2.6, .93), (ex * .5, ey * .5 - 2, 5., .85), (1., -9., 6., .8)]; s.ground(0, -8, 27., .085); hd = math.atan2(-8 - ey, 0 - ex); s.felt((ex, ey), c.get('n', 46000), 170., 9., (hd, rad(66)), c.get('fuzz', 500), clear=[(ex, ey, 3.2), (0, 0, 4.6), (1.4, -6, 4.), (.6, -12, 4.), (-2, -17, 4.), (ex * .55, ey * .55 - 2, 3.5)], tube=7.5, eyes=[(ex, ey)], grit=4000); W.pool(L, 4, level=.38); TD = c.get('stroke', 3.4); w = s.mark(TD); m = s.man('m', c['npz'], 0, 0, c.get('yaw', 150.), dz=.40, fuzz=c.get('nap', 20000), power=2.4); s.log('land'); g = s.h(0, 0); s.pl = PL.build(); rng = np.random.default_rng(4); s.fl = PL.flakes(rng, c.get('flakes', 2200), ((-14, -18, g), (10, 6, g + 16))); T.sky(s.sc, **{**dict(top=(.030, .038, .055), low=(.32, .35, .40), strength=.75), **c.get('sky', {})}); T.sun(s.sc, *c.get('sun', [150, 24, 2.6, [.75, .85, 1.], 4.])); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 21.), c.get('fstop', .9)); t0 = c.get('t0', .5); s.pf = PL.flakes(rng, 500, ((-1.6, -1.6, 0), (1.6, 1.6, .9)), size=(.09, .7))
    def fr(i):
        t = i / 24; k = float(np.clip((t - t0) / TD, 0, 1)); k = k * (1.08 - .08 * k); j = min(k, 1.) * (len(w) - 1); p = np.array([np.interp(j, np.arange(len(w)), w[:, q]) for q in (0, 1)]); on = 0 < k < 1; W.set_value('lead', min(k, 1.) * TD if k > 0 else 0.); jit = .06 * tremble(t, .6 if on else .3); up = lerp(t, (0, 1.2), (t0, .02), (t0 + TD, .02), (t0 + TD + 1.2, 9.)); s.pl.location = (p[0] + jit[0], p[1] + jit[1], g + .15 + up + abs(jit[2]) * .4); s.pl.rotation_euler = (rad(17 + 1.2 * math.sin(t * 3)), rad(13 + math.sin(t * 2.3)), 0); PL.fall(s.fl, t); PL.fall(s.pf, t * .7); s.pf['o'].location = (p[0], p[1], g + .1); T.aim(s.cam, np.array([ex, ey, g + eh]) + shake(t, .7) + .03 * tremble(t) * on, [.0, -6.5, g + c.get('aim', 3.2)]); s.cam.data.dof.focus_distance = float(np.hypot(ex, ey)); s.pose('m', c.get('skip', 120) + i % 60, (.1 * math.sin(t * 6), .05))
    return fr


def seep(s):
    """9a. The last place. He stops. The land under his boots turns black and does not let go of him again."""
    c = s.c; L = s.land; L.calm = ((0, 0, 16., .92),); hd = c.get('from', -118.); D = c.get('dist', 4.7); e2 = D * np.array([math.cos(rad(hd)), math.sin(rad(hd))]); L.press = [(0, 0, 6.4, .82), (*e2, 1.9, .93), (*(e2 * .55), 2.2, .90)]; s.ground(0, 0, 14., .045, far=c.get('far', 300.)); s.felt(e2, c.get('n', 30000), 120., 7., (rad(hd + 180), rad(64)), 0, clear=[(*e2, 1.5)], tube=9., eyes=[e2, (0, 0)], grit=c.get('grit', 6000), rad=(.034, .40), loft=.16, length=(5.5, .5)); m = s.man('m', c['npz'], 0, 0, c.get('yaw', -96.), dz=.10, fuzz=c.get('nap', 30000), power=c.get('power', 1.5)); s.log('land'); g = s.h(0, 0)
    n = 420; R = 5.6; q = np.linspace(-R, R, n); X, Y = np.meshgrid(q, q); r = np.hypot(X, Y); an = np.arctan2(Y, X); G0 = L.z(X.ravel(), Y.ravel()).reshape(n, n); nz = W.F.fbm(np.c_[X.ravel() * 1.1, Y.ravel() * 1.1, np.zeros(n * n)], 1., 4, 31).reshape(n, n); n2 = W.F.fbm(np.c_[X.ravel() * 5., Y.ravel() * 5., np.ones(n * n)], 1., 3, 32).reshape(n, n); feet = np.minimum(np.hypot(X - .13, Y), np.hypot(X + .13, Y)); arr = np.maximum(feet - .10, 0) * (1 + .55 * nz + .22 * n2) + .9 * np.maximum(G0 - np.median(G0[r < 3]), 0) * 3.; id_ = np.arange(n * n).reshape(n, n); fc = np.stack([id_[:-1, :-1], id_[:-1, 1:], id_[1:, 1:], id_[1:, :-1]], -1).reshape(-1, 4); mt, tr, out = nodes('ink creeping'); G_ = G(tr); p = G_.new('BsdfPrincipled', Roughness=.02); G_.set(p, 'Base Color', (.0016, .0019, .0032, 1)); G_.set(p, 'IOR', 1.42); G_.set(p, 'Specular IOR Level', .62); tr.links.new(p.outputs[0], out.inputs[0]); lv = float(np.percentile(G0[r < 4], 85.)) + c.get('level', .20); s.ink = mesh_obj('ink', np.stack([X, Y, 0 * X], -1).reshape(-1, 3), fc, mt)
    T.sky(s.sc, **{**dict(top=(.030, .040, .060), low=(.30, .34, .40), strength=.8, glow=[(hd + 180 + 12, 6., 26., .8, (.62, .74, 1.))]), **c.get('sky', {})}); T.sun(s.sc, *c.get('sun', [hd + 180 + 14, 12, 3.2, [.72, .84, 1.], 3.])); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 25.), c.get('fstop', .22)); s0 = c.get('skip', 210)
    def fr(i):
        t = i / 24; F_ = lerp(t, (0, .0), (.5, .02), (1.2, .55), (2.2, 1.9), (3.4, 4.6), (4.5, 7.2)); d = F_ - arr; film = lv - .16 * (1 - ss(.0, 1.3, d)) - .60 * (1 - ss(-.10, .035, d)) + .030 * np.exp(-((d - .10) / .09) ** 2); film = film + .020 * np.exp(-feet / .10) + .0035 * np.sin(7 * feet - 9 * t) * np.exp(-feet / 1.6) * ss(0, .4, d); set_co(s.ink, np.stack([X, Y, film], -1).reshape(-1, 3)); k = float(ss(0, 4, t)); T.aim(s.cam, np.array([*(e2 * (1 - .10 * k)), lv + c.get('high', .50) + .06 * k]) + shake(t, .35), [0, 0, lv + c.get('aim', .16)]); s.cam.data.dof.focus_distance = D - .25; s.pose('m', s0 + i % 60, (.03 * math.sin(t * 3), .03)); m.lamp.data.energy = 26. * c.get('power', 1.5) * flicker(t)
    return fr


SHOTS = dict(look=look, seep=seep, tip=tip, drag=drag, comma=comma, wake=wake, opens=opens, writing=writing, dot=dot, trench=trench, greet=greet, hood=hood, four=four, voice=voice, quake=quake, clock=clock, bead=bead, veins=veins, toes=toes, fold=fold)

def probe(sc):
    """What surrounds the camera: first surface in each direction."""
    dg = bpy.context.evaluated_depsgraph_get(); c = sc.camera; e = c.matrix_world.translation.copy(); q = c.matrix_world.to_quaternion(); print('[set] eye', [round(v, 2) for v in e], 'looks', [round(v, 2) for v in q @ Vector((0, 0, -1))])
    for nm, d in dict(down=(0, 0, -1), up=(0, 0, 1), fwd=q @ Vector((0, 0, -1)), left=q @ Vector((-1, 0, 0)), right=q @ Vector((1, 0, 0))).items():
        h, loc, n, i, ob, m = sc.ray_cast(dg, e, Vector(d)); print('[set] ', nm, ob.name if h else None, round((loc - e).length, 2) if h else '')


if __name__ == '__main__':
    cfg = json.loads(sys.argv[-1]) if sys.argv[-1].startswith('{') else json.load(open(sys.argv[-1])); t = time.time(); s = Set(cfg); fr = SHOTS[cfg['shot']](s); W.quiet(); T.settings(s.sc, cfg.get('w', 960), cfg.get('spp', 32), thr=cfg.get('thr', .02), gpu=cfg.get('gpu', False), bounces=cfg.get('bounces', 5)); print('built', round(time.time() - t, 1), flush=True)
    if cfg.get('dbg'): [setattr(o, 'hide_render', True) for o in bpy.data.objects if o.name.startswith(('lid', 'roots'))]
    for f in cfg.get('frames', [0]): fr(f); bpy.context.view_layer.update(); probe(s.sc) if cfg.get('probe') else None; print('frame', f, 'render', round(T.shoot(s.sc, cfg['out'] % f if '%' in cfg['out'] else cfg['out']), 1), flush=True)
