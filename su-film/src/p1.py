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
        s.c = cfg; s.sc = T.fresh(); s.paths = json.load(open(cfg['paths'])); s.land = W.Land(cfg['paper'], **cfg.get('land', {})); s.rng = np.random.default_rng(cfg.get('seed', 1)); s.w = cfg.get('w', 960); s.k = cfg.get('density', 1.); s.men = {}; s.log = lambda *a: print('[set]', *a, flush=True)
    def h(s, x, y): return float(s.land.hill(np.array([x]), np.array([y]))[0])
    def z(s, x, y): return float(s.land.z(np.array([x]), np.array([y]))[0])
    def ground(s, cx, cy, R=26., step=.09, far=420., fstep=1.2, sink=.05, white=(.70, .675, .62)):
        s.gm = W.ground_material(white=white); s.fm = W.ground_material('far', white=white, far=True); s.near = W.grid(s.land, cx - R, cx + R, cy - R, cy + R, step, 'near', s.gm)
        if far: s.far = W.grid(s.land, -far, far, -far, far, fstep, 'far', s.fm, detail=False, hole=(cx - R + fstep, cx + R - fstep, cy - R + fstep, cy + R - fstep), sink=sink)
    def felt(s, eye, n, rmax, near=14., arc=None, fuzz=0, frmax=None, clear=(), flen=5.5, tube=11., eyes=None, grit=5000, land=None, **kw):
        """Fibres around the viewer. eyes: camera positions over the shot; whatever comes within `tube` metres of them becomes a real mesh."""
        L = land or s.land; s.fb = W.fibre_material(); s.st = W.straw_material(); E = np.atleast_2d(np.asarray(eyes if eyes is not None else [eye], float))[:, :2]; s.curves = []
        for nm, d in (('felt', W.mat_fibres(L, s.rng, int(n * s.k), eye, rmax, near, arc, **kw)),) + ((('fuzz', W.fuzz(L, s.rng, int(fuzz * s.k), eye, frmax or rmax * .4, 8., arc, clear=clear, length=(flen, .5))),) if fuzz else ()):
            P, r, i, t = d; q = np.min([np.hypot(P[..., 0] - x, P[..., 1] - y).min(1) for x, y in E], 0) < tube
            if (~q).any(): s.curves.append((W.Curves(nm, P[~q], r[~q], s.fb, i[~q], t[~q]), P[~q]))
            if q.any(): s.curves.append((W.Tubes(nm + 'T', P[q], r[q], s.st, i[q], t[q], seed=len(s.curves)), P[q])); W.grit(L, s.rng, int(grit * .6), E[0], tube, W.grit_material(), on=(P[q], r[q])) if grit else None
        if grit: W.grit(L, s.rng, grit, E[0], tube * 1.6, W.grit_material(), arc=arc)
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
    c = s.c; L = s.land; e0 = c.get('eye', [-7.5, -9.0, 1.0]); a0 = c.get('at', [0, 0, 4.2]); eye = np.array([e0[0], e0[1], s.h(e0[0], e0[1]) + e0[2]]); g0 = s.z(0, 0); at = np.array([a0[0], a0[1], g0 + a0[2]]); s.ground(0, 0, c.get('near', 24.), c.get('step', .08)); hd = np.arctan2(at[1] - eye[1], at[0] - eye[0]); s.felt(eye[:2], c.get('n', 60000), 180., 10., (hd, rad(c.get('half', 55))), c.get('fuzz', 500), clear=[(eye[0], eye[1], 5.), (0, 0, 2.6)], tube=c.get('tube', 10.), grit=c.get('grit', 4000)); s.man('m', c['npz'], 0, 0, c.get('yaw', 200.), fuzz=c.get('nap', 40000), power=c.get('power', 1.5)); s.log('land')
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
    T.sky(s.sc, top=(0, 0, 0), low=(0, 0, 0), ground=(0, 0, 0), strength=0.) if not c.get('dbg') else T.sky(s.sc, strength=1.); BE = BEATS; W.set_heart((x, y, g0)); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 27.), c.get('fstop', .20)); p0 = m.lamp.data.energy; bk = np.array([x, y, g0]) + [2.6 * math.cos(rad(hd + 152)), 2.6 * math.sin(rad(hd + 152)), 2.15]; s.rim = T.key(s.sc, bk, (x, y, g0 + .95), .7, .7, 1., (.42, .58, 1.), 55, 'rim'); s.bg = T.key(s.sc, np.array([x, y, g0]) + [5.5 * math.cos(rad(hd + 200)), 5.5 * math.sin(rad(hd + 200)), .5], np.array([x, y, g0]) + [9 * math.cos(rad(hd + 180)), 9 * math.sin(rad(hd + 180)), 2.], 2., 1., 1., (.40, .55, 1.), 120, 'bg')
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


def dot(s):
    """3. From very high up: a white sheet and one black dot. The dot begins to walk."""
    c = s.c; x, y = S0; L = s.land; yaw = c.get('yaw', 162.); hgt = c.get('high', 90.); wd = c.get('wide', 54.); L.calm = ((x, y, 40., .75),); dx = np.array([math.cos(rad(yaw)), math.sin(rad(yaw))]); L.press = [(x, y, 2., .9)] + [(x + dx[0] * d, y + dx[1] * d, .9, .8) for d in np.arange(1, 7, .8)]; s.ground(x, y, wd * .56, .11, far=0); s.felt((x, y), c.get('n', 42000), wd * .6, 200., None, c.get('fuzz', 900), clear=[(x, y, 1.6)], tube=0., flen=3., grit=0); m = s.man('m', c['npz'], x, y, yaw, dz=.10, fuzz=0); s.pr = prints(s, dict(o=m.o), m.M.matrix_world); s.log('land', len(s.pr), 'prints'); T.sky(s.sc, top=(.55, .62, .74), low=(.8, .84, .9), strength=.62); T.sun(s.sc, c.get('az', 215.), c.get('el', 21.), 7.5, (1, .93, .82), 1.); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), 36 * hgt / wd, 0.); hold = c.get('hold', 40)
    def fr(i):
        t = i / 24; k = float(ss(0, 168, i)); h = hgt * (1 - .10 * k); g = s.h(x, y); s.cam.location = (x + 1.2 * k * dx[0], y + 1.2 * k * dx[1], g + h); from mathutils import Quaternion; s.cam.rotation_quaternion = Quaternion((0, 0, 1), rad(c.get('spin', 0.) + 5 * k)); f = max(0, i - hold); s.pose('m', f)
        for ob, a in s.pr: ob.hide_render = a > f or a == 0
    return fr


def duo(s, a, xy, yaw, i, fuzz=0, name='stand'):
    """One of the four, in the middle of his own black pool. a: take, i: which full stop."""
    px, py = s.land.dotw[i]; o = W.pool(s.land, i); m = s.man(name, a, px, py, yaw, dz=.30, fuzz=fuzz, lantern=None); return o, m


def trench(s):
    """4a. Down in the black trench: he comes toward us over broken ink."""
    c = s.c; L = s.land; x, y = c.get('from', [4.4, 471.5]); yaw = c.get('yaw', -86.); ex, ey, eh = c.get('eye', [6.1, 447.6, .42]); s.ground((x + ex) / 2, (y + ey) / 2, 22., .065); s.felt((ex, ey), c.get('n', 60000), 130., 9., (rad(94), rad(60)), c.get('fuzz', 1500), clear=[(ex, ey, 1.6)] + [(x + (ex - x) * k, y + (ey - y) * k, 1.4) for k in np.linspace(0, .9, 9)], tube=12., eyes=[(ex, ey), (ex, ey + 9)], grit=c.get('grit', 5000)); m = s.man('m', c['npz'], x, y, yaw, dz=.04, fuzz=c.get('nap', 40000)); s.log('land'); T.sky(s.sc, **c.get('sky', dict(top=(.10, .15, .24), low=(.70, .74, .80), strength=.8))); T.sun(s.sc, *c.get('sun', [40, 13, 8.])); g = s.z(ex, ey); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 32.), c.get('fstop', .22)); s0 = c.get('skip', 0)
    def fr(i):
        t = i / 24; o = m.o[min(i + s0, len(m.o) - 1)][0] - m.o[0][0]; p = np.array(m.M.matrix_world @ Vector((m.o[0][0][0] + o[0], -(m.o[0][0][2] + o[2]), 0))); eye = np.array([ex, ey, g + eh]) + shake(t, .5); T.aim(s.cam, eye, [p[0] * .6 + ex * .4, p[1], g + c.get('aim', 1.25)]); s.cam.data.dof.focus_distance = float(np.hypot(p[0] - ex, p[1] - ey)); s.pose('m', i + s0, (.09 * math.sin(t * 4.4), .04 * math.sin(t * 5.2)))
    return fr


def greet(s):
    """4b. Two identical men, one black mirror between them. One salutes; the other never moves again."""
    c = s.c; L = s.land; k = c.get('dot', 0); px, py = L.dotw[k]; L.calm = ((px, py, 22., .9),); hd = c.get('from', -96.); dst = c.get('dist', 13.5); eye = np.array([px + dst * math.cos(rad(hd)), py + dst * math.sin(rad(hd))]); side = c.get('side', 180.); mx, my = px + c.get('gap', 3.2) * math.cos(rad(side)), py + c.get('gap', 3.2) * math.sin(rad(side)); L.press = [(px, py, 6.6, .75), (*eye, 2.5, .93), (*(eye * .7 + np.array([px, py]) * .3), 2.5, .8)]; s.ground(px, py, 20., .07); s.felt(eye, c.get('n', 60000), 170., 9., (rad(hd + 180), rad(65)), c.get('fuzz', 900), clear=[(*eye, 2.5), (px, py, 5.4)] + [(*(eye * (1 - q) + np.array([px, py]) * q), 1.4) for q in (.2, .35, .5, .65)], tube=8., eyes=[eye], grit=c.get('grit', 5000)); s.po, s.st = duo(s, c['stand'], None, side, k, c.get('nap', 30000)); m = s.man('m', c['npz'], mx, my, side + 180, dz=.24, fuzz=c.get('nap', 30000)); s.pose('stand', 0); s.log('land'); T.sky(s.sc, **c.get('sky', dict(top=(.12, .17, .27), low=(.95, .90, .82), strength=.8))); T.sun(s.sc, *c.get('sun', [hd + 180 + 9, 6.5, 9., [1, .82, .62]])); g = s.h(px, py); s.cam = T.camera(s.sc, (0, 0, 0), (0, 1, 0), c.get('lens', 45.), c.get('fstop', .35)); ax = np.array([(px + mx) / 2, (py + my) / 2]) + c.get('shift', 0.) * np.array([math.cos(rad(side)), math.sin(rad(side))])
    def fr(i):
        t = i / 24; e = np.array([*eye, g + c.get('high', .55)]) + shake(t, .35) + np.array([math.cos(rad(hd + 90)), math.sin(rad(hd + 90)), 0]) * (.5 - t / 6) * c.get('slide', .6); T.aim(s.cam, e, [*ax, g + c.get('aim', 1.0)]); s.cam.data.dof.focus_distance = float(np.linalg.norm(e[:2] - ax)); s.pose('m', i + c.get('skip', 0), (.02 * math.sin(t * 3), .02 * math.sin(t * 2.6))); s.pose('stand', i % 60); W.ripple(s.po, [t + 1.1 - 1.5 * j for j in range(5)], .010)
    return fr


SHOTS = dict(look=look, tip=tip, wake=wake, opens=opens, dot=dot, trench=trench, greet=greet)

if __name__ == '__main__':
    cfg = json.loads(sys.argv[-1]) if sys.argv[-1].startswith('{') else json.load(open(sys.argv[-1])); t = time.time(); s = Set(cfg); fr = SHOTS[cfg['shot']](s); W.quiet(); T.settings(s.sc, cfg.get('w', 960), cfg.get('spp', 32), thr=cfg.get('thr', .02), gpu=cfg.get('gpu', False), bounces=cfg.get('bounces', 5)); print('built', round(time.time() - t, 1), flush=True)
    if cfg.get('dbg'): [setattr(o, 'hide_render', True) for o in bpy.data.objects if o.name.startswith(('lid', 'roots'))]
    for f in cfg.get('frames', [0]): fr(f); print('frame', f, 'render', round(T.shoot(s.sc, cfg['out'] % f if '%' in cfg['out'] else cfg['out']), 1), flush=True)
