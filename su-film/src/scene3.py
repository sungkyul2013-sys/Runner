"""The human half of the film: the hill, the pit, the hands. blender-as-module: python scene3.py -- '{"shot": ...}'"""
import bpy, os, sys, json, math, time, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, war, fields as F, cv2
from actor import G, nodes, mesh_obj, set_co, set_attr
from scene2 import Set, hdri, A, R0, ss, rad, SUNAZ
TEX = A + '/polyhaven/tex'


def photo(g, tex, k, size, turn=0., data=True, src=None, warp=None):
    """One photographed map laid on the ground from above."""
    p = src or g.attr('at').outputs['Vector']; mp = g.new('Mapping'); g.set(mp, 'Vector', p); mp.inputs['Scale'].default_value = (1 / size,) * 3; mp.inputs['Rotation'].default_value = (0, 0, turn); return g.img(f'{TEX}/{tex}/{k}.jpg', data, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]


def grey(g, c): b = g.new('RGBToBW'); g.set(b, 0, c); return b.outputs[0]


def wave(c):
    """From straight above. Starting at the shell hole the hill turns over, tile by tile, and its other side is the letter.
    t: how far the wave has run (metres from the shell hole)."""
    s = War(c); W = c.get('above', 124.); hh = W / c.get('aspect', 2.388); at = c.get('at', [6., 22.]); a = c.get('tile_m', 1.6); st = W / s.w * c.get('px', 1.35); n = max(int(round(a / st)) + 1, 6); st = a / (n - 1); t, L = c.get('t', 30.), c.get('front', 17.); ox, oy = c.get('from', [0., 0.]); h, sh, k, tk = s.hill, s.sh, war.M / S.K, c.get('tile', 'a'); low = c.get('low', -.9)
    nx, ny = int(math.ceil(W * 1.10 / a)), int(math.ceil(hh * 1.14 / a)); x0, y0 = at[0] - nx * a / 2, at[1] - ny * a / 2; cx, cy = np.meshgrid(x0 + (np.arange(nx) + .5) * a, y0 + (np.arange(ny) + .5) * a); r = np.random.default_rng(c.get('wave_seed', 4)); shp = cx.shape
    R = np.hypot(cx - ox, cy - oy); late = r.normal(0, 1.5, shp); drift = 3. * war.fbm(cx, cy, 23., 3, 61); far = lambda t_: np.where(t_ <= 0, 0., np.clip((t_ - R + late * ss(0, 8., t_) + drift) / L, 0, 1)); q = far(t); q9 = far(t + c['speed'] * .004) if c.get('speed') else None; air = (q > 0) & (q < 1); s.log('wave', nx, ny, 'in the air', int(air.sum()), 'turned', int((q >= 1).sum()))
    # torn scraps instead of squares: every small piece of ground belongs to the nearest of the scattered centres, along a frayed border
    fy, fx = ny * (n - 1), nx * (n - 1); qx, qy = np.meshgrid(x0 + (np.arange(fx) + .5) * st, y0 + (np.arange(fy) + .5) * st); jit = c.get('torn', .36) * a; cx, cy = cx + r.uniform(-jit, jit, shp), cy + r.uniform(-jit, jit, shp)
    if jit > 0: from scipy.spatial import cKDTree; wx, wy = (.13 * a * war.fbm(qx, qy, .55 * a, 3, 71 + i_) + .035 * a * war.fbm(qx, qy, .16 * a, 2, 81 + i_) for i_ in (0, 1)); own = cKDTree(np.c_[cx.ravel(), cy.ravel()]).query(np.c_[(qx + wx).ravel(), (qy + wy).ravel()], workers=2)[1].reshape(fy, fx)
    else: own = np.repeat(np.repeat(np.arange(nx * ny).reshape(ny, nx), n - 1, 0), n - 1, 1)
    # ground that has not moved yet, and the letter that is already there
    gx, gy = (x0 + np.arange(nx * (n - 1) + 1) * st).astype(np.float32), (y0 + np.arange(ny * (n - 1) + 1) * st).astype(np.float32); X, Y = np.meshgrid(gx, gy); big = lambda m: m.ravel()[own]; put = lambda o, X, Y: o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel())
    soil_ = spur(c.get('bump', 1.), c.get('ground')); fences(s, x0, x0 + nx * a, y0, y0 + ny * a, lambda x, y: t - math.hypot(x - ox, y - oy) < -2.5) if c.get('fence', 1) else None; paper_ = S.paper(sh, 'paper', tk, through=.15, **c.get('paper', {})); thin = c.get('relief', .55)
    if (q <= 0).any(): put(S.surface('hill', X, Y, h.z(X, Y), soil_, h.attrs(X, Y), keep=big(q <= 0)), X, Y)
    if (q > 0).any(): S.ground(sh, (X / k, Y / k, np.full(X.shape, st / k, np.float32)), paper_, 'letter', tk, place=lambda x, y, z: (X, Y, (z * k * thin + low).astype(np.float32)), keep=big(q > 0), trim=False)
    if air.any():
        jj, ii = np.nonzero(air); m = len(jj); C = np.stack([cx[jj, ii], cy[jj, ii]], 1)
        if jit > 0: n = int(round(1.95 * a / st)) + 1; i0, j0 = (np.round((C[:, 0] - x0) / st).astype(int) - (n - 1) // 2, np.round((C[:, 1] - y0) / st).astype(int) - (n - 1) // 2); C = np.stack([x0 + (i0 + (n - 1) / 2) * st, y0 + (j0 + (n - 1) / 2) * st], 1); I_, J_ = i0[:, None, None] + np.arange(n - 1)[None, None, :], j0[:, None, None] + np.arange(n - 1)[None, :, None]; in_ = (I_ >= 0) & (I_ < fx) & (J_ >= 0) & (J_ < fy); mine = in_ & (own[np.clip(J_, 0, fy - 1), np.clip(I_, 0, fx - 1)] == (jj * nx + ii)[:, None, None]); part = np.zeros((m * n - 1, n - 1), bool); rows = (np.arange(m)[:, None] * n + np.arange(n - 1)[None]).ravel(); part[rows] = mine.reshape(-1, n - 1)
        else: part = None
        u = (np.linspace(-.5, .5, n) * (n - 1) * st).astype(np.float32); q1 = q[jj, ii][:, None, None]; e3 = lambda v: v[:, None, None]; TX = (e3(C[:, 0]) + u[None, None, :] + 0 * u[None, :, None]).astype(np.float32); TY = (e3(C[:, 1]) + 0 * u[None, None, :] + u[None, :, None]).astype(np.float32); flat = lambda v: np.asarray(v, np.float32).reshape(m * n, n); cells = np.repeat(np.arange(m), n)[:, None] * np.ones((1, n), int)
        rr = np.random.default_rng(c.get('wave_seed', 4) + 77); own_way, hops, bends, yaws, leans = rr.normal(0, .35, shp)[jj, ii], rr.uniform(.5, 1.5, shp)[jj, ii], rr.uniform(.5, 1.35, shp)[jj, ii], rr.normal(0, 22., shp)[jj, ii], rr.normal(0, 16., shp)[jj, ii]; an = np.arctan2(C[:, 1] - oy, C[:, 0] - ox) + (own_way if jit > 0 else 0.); p1, p2 = e3(np.cos(an)), e3(np.sin(an)); lx, ly = TX - e3(C[:, 0]), TY - e3(C[:, 1]); U, V = lx * p1 + ly * p2, -lx * p2 + ly * p1; U, V = U, V
        def turned(q1):
            """Where every point of the flying scraps is when they have come q1 of the way: the function (u across the hinge, v along it, z off the scrap's own skin) -> position, and how much of the ground's relief is left."""
            th = np.pi * q1 * q1 * (3 - 2 * q1); mid = np.sin(np.pi * q1); be = rad(50.) * e3(bends) * mid; yaw = np.radians(e3(yaws)) * mid; lean = np.radians(e3(leans)) * mid; up = a * .55 * np.abs(np.sin(th)) + c.get('hop', 2.6) * e3(hops) * mid
            def turn(u, v, z):
                b = np.maximum(be, 1e-3) / (a * .5); al = th + b * u; x_, z_ = (np.sin(al) - np.sin(th)) / b - np.sin(al) * z, -(np.cos(al) - np.cos(th)) / b + np.cos(al) * z; x2, v2 = x_ * np.cos(yaw) - v * np.sin(yaw), v * np.cos(yaw) + x_ * np.sin(yaw); return flat(e3(C[:, 0]) + x2 * p1 - v2 * p2), flat(e3(C[:, 1]) + x2 * p2 + v2 * p1), flat(z_ + v * np.sin(lean) + up + low * ss(.55, 1., q1))
            return turn, 1 - ss(.02, .34, q1)
        turn, fl = turned(q1); Z = h.z(flat(TX), flat(TY)).reshape(m, n, n); P = turn(U, V, Z * fl + .03); so = S.surface('flying', *P, soil_, h.attrs(flat(TX), flat(TY)), cells=cells, keep=part); put(so, flat(TX), flat(TY))
        under = {}
        def back(x, y, z): under['z'] = np.asarray(z).reshape(m, n, n) * k * thin + .02; return turn(-U, V, -under['z'])
        pa = S.ground(sh, (flat(TX) / k, flat(TY) / k, np.full((m * n, n), st / k, np.float32)), paper_, 'underside', tk, place=back, cells=cells, keep=part, trim=False)
        if q9 is not None:                                      # metres per second, for the blur of a real shutter
            turn9, fl9 = turned(q9[jj, ii][:, None, None])
            for o, A_, B_ in ((so, P, turn9(U, V, Z * fl9 + .03)), (pa, turn(-U, V, -under['z']), turn9(-U, V, -under['z']))):
                D_ = (np.stack(B_, -1) - np.stack(A_, -1)).reshape(-1, 3).astype(np.float32) / .004
                if o is not None and len(o.data.vertices) == len(D_): o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', D_.ravel())
                else: print('no speed for', o and o.name, o and len(o.data.vertices), len(D_), flush=True)
            s.sc.render.use_motion_blur = True; s.sc.render.motion_blur_shutter = c.get('shutter', .5)
    if c.get('stumps_n', 150) and t < 200: s.trees(c.get('stumps_n', 150), (at[0] - W * .5, at[0] + W * .5, at[1] - hh * .55, at[1] + hh * .55)); s.settle(lambda x, y: t - math.hypot(x - ox, y - oy) > -2.5)
    s.pools(c.get('wet', .45)); s.settle(lambda x, y: t - math.hypot(x - ox, y - oy) > -2.5, 'puddle')
    s.beyond(dict(mud_z=-14., mud=[.004, .003, .003])); s.daylight(c); [T.key(s.sc, *l) for l in c.get('keys', [])]; z = W / 2 / math.tan(s.fov(c.get('lens', 50.)) / 2); s.cam(np.array([at[0], at[1], z]), np.array([at[0], at[1] + .01, 0.]), c.get('lens', 50.), 0., None, c.get('roll', 0.)); return s, lambda f: None


def settle(s, out, kind='stump'):
    """Tree stumps and puddles go with the ground they stand on."""
    for o in list(bpy.context.scene.collection.objects):
        if o.name.startswith(kind) and out(o.matrix_world.translation.x, o.matrix_world.translation.y): bpy.data.objects.remove(o)


def hillside(near=1.):
    """Weathered granite soil: burnt grass, yellow spoil thrown up from the trenches, soot, wet clay at the bottom of every hole."""
    m, t, out = nodes('hillside'); g = G(t); at = g.attr('at').outputs['Vector']; bowl, burnt, dug, deep, green = (g.attr(k).outputs['Fac'] for k in ('bowl', 'burnt', 'dug', 'deep', 'green'))
    def nz(wave, det=5., rough=.6, off=0.): v = g.new('VectorMath', {'operation': 'ADD'}); g.set(v, 0, at); v.inputs[1].default_value = (off, off * .7, 0); n = g.new('TexNoise', Scale=1. / wave, Detail=det, Roughness=rough); g.set(n, 'Vector', v.outputs[0]); return n.outputs[0]
    n1, n2, n3 = nz(23.), nz(3.4, 6., .65, 40.), nz(.55, 5., .65, 11.); d1, d2, d3 = photo(g, 'brown_mud_03', 'Diffuse', 2.7, .4, False), photo(g, 'brown_mud_dry', 'Diffuse', 3.9, 1.9, False), photo(g, 'withered_grass', 'Diffuse', 2.3, .9, False); h1, h2, h3 = grey(g, photo(g, 'brown_mud_03', 'Displacement', 2.7, .4)), grey(g, photo(g, 'brown_mud_dry', 'Displacement', 3.9, 1.9)), grey(g, photo(g, 'withered_grass', 'Displacement', 2.3, .9))
    f = g.ramp(g.m('ADD', n2, g.m('MULTIPLY', n1, .5)), .60, .92); soil = g.mix(f, g.mix(1., d1, (.46, .44, .43, 1), 'MULTIPLY'), g.mix(1., d2, (.42, .40, .37, 1), 'MULTIPLY')); h = g.new('Mix', {'data_type': 'FLOAT'}); g.set(h, 0, f); t.links.new(h1, h.inputs[2]); t.links.new(h2, h.inputs[3]); hs = h.outputs[0]
    gr = g.m('SUBTRACT', g.m('ADD', g.m('ADD', n1, g.m('MULTIPLY', n2, .55)), g.m('MULTIPLY', h3, .22)), g.m('ADD', g.m('ADD', g.m('MULTIPLY', burnt, .75), g.m('MULTIPLY', dug, .55)), g.m('MULTIPLY', deep, 1.5))); gm = g.ramp(gr, .60, .80); c = g.mix(gm, soil, g.mix(1., d3, (.50, .56, .36, 1), 'MULTIPLY'))
    spoil = g.ramp(g.m('ADD', g.m('ADD', dug, g.m('MULTIPLY', burnt, .28)), g.m('MULTIPLY', g.m('SUBTRACT', n2, .5), .9)), .30, .85); c = g.mix(g.m('MULTIPLY', spoil, .78), c, g.mix(g.ramp(g.m('ADD', h1, g.m('MULTIPLY', g.m('SUBTRACT', n3, .5), .8)), .25, .95), (.060, .045, .033, 1), (.235, .185, .130, 1)))
    soot = g.ramp(g.m('ADD', burnt, g.m('MULTIPLY', g.m('SUBTRACT', n3, .5), .7)), .52, 1.0); c = g.mix(g.m('MULTIPLY', soot, .62), c, (.026, .022, .019, 1)); wet = g.ramp(g.m('ADD', g.m('ADD', bowl, g.m('MULTIPLY', deep, .8)), g.m('MULTIPLY', g.m('SUBTRACT', n2, .5), .5)), .35, .95); c = g.mix(g.m('MULTIPLY', wet, .70), c, (.052, .038, .026, 1)); c = g.mix(green, c, g.mix(g.ramp(n1, .35, .65), (.030, .036, .020, 1), (.085, .078, .046, 1)))
    hh = g.new('Mix', {'data_type': 'FLOAT'}); g.set(hh, 0, gm); t.links.new(hs, hh.inputs[2]); t.links.new(h3, hh.inputs[3]); H = g.m('ADD', g.m('MULTIPLY', hh.outputs[0], .085), g.m('MULTIPLY', n3, .07)); b = g.new('Bump', Distance=1., Strength=.8 * near); g.set(b, 'Height', H); c = g.mix(1., c, (.74, .74, .76, 1), 'MULTIPLY'); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', g.m('ADD', .60, g.m('MULTIPLY', n2, .42)), g.m('MULTIPLY', wet, .42))); g.set(p, 'Specular IOR Level', .42); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def spur(near=1., look=None):
    """The same hill as a camera in the air sees it: drone photographs of real earth, burnt scrub in patches, pale spoil along the trenches."""
    k = dict(wet=.62, soot=.50, scrub=.92, spoil=.80, tone=(1., 1., 1.), bump=1.); k.update(look or {}); m, t, out = nodes('spur'); g = G(t); at = g.attr('at').outputs['Vector']; bowl, burnt, dug, deep, road = (g.attr(q).outputs['Fac'] for q in ('bowl', 'burnt', 'dug', 'deep', 'road'))
    def nz(wave, det=5., rough=.6, off=0.): v = g.new('VectorMath', {'operation': 'ADD'}); g.set(v, 0, at); v.inputs[1].default_value = (off, off * .7, 0); n = g.new('TexNoise', Scale=1. / wave, Detail=det, Roughness=rough); g.set(n, 'Vector', v.outputs[0]); return n.outputs[0]
    fl = lambda f, a, b: (lambda h: (g.set(h, 0, f), t.links.new(a, h.inputs[2]), t.links.new(b, h.inputs[3]), h.outputs[0])[-1])(g.new('Mix', {'data_type': 'FLOAT'}))
    n0, n1, n2, n3 = nz(74., 4., .55, 90.), nz(21., 5., .6), nz(3.6, 6., .65, 40.), nz(.6, 5., .65, 11.)
    A_, B_, C_ = ('dirt_aerial_03', 25., .3), ('dirt_aerial_03', 31., 2.3), ('aerial_ground_rock', 20., 1.2); D_, E_ = ('aerial_grass_rock', 17., .8), ('dirt_aerial_02', 20., 1.9); pic = lambda q: photo(g, q[0], 'Diffuse', q[1], q[2], False); hgt = lambda q: grey(g, photo(g, q[0], 'Displacement', q[1], q[2]))
    fa, fb = g.ramp(n1, .44, .56), g.ramp(g.m('ADD', n2, g.m('MULTIPLY', n0, .9)), .88, 1.06); c = g.mix(fb, g.mix(fa, pic(A_), pic(B_)), pic(C_)); h = fl(fb, fl(fa, hgt(A_), hgt(B_)), hgt(C_)); hs = g.new('HueSaturation'); g.set(hs, 'Color', c); g.set(hs, 'Saturation', .88); g.set(hs, 'Value', .86); c = hs.outputs[0]
    grass = pic(D_); hd = hgt(D_); gs = g.new('HueSaturation'); g.set(gs, 'Color', grass); g.set(gs, 'Hue', .468); g.set(gs, 'Saturation', .46); g.set(gs, 'Value', .40); lum = grey(g, grass)
    keep = g.m('SUBTRACT', g.m('ADD', g.m('ADD', g.m('MULTIPLY', n0, 1.1), g.m('MULTIPLY', n1, .8)), g.m('MULTIPLY', n2, .55)), g.m('ADD', g.m('ADD', g.m('MULTIPLY', burnt, .9), g.m('MULTIPLY', dug, 1.0)), g.m('ADD', g.m('MULTIPLY', deep, 2.), g.m('MULTIPLY', road, 1.2)))); gm = g.ramp(g.m('SUBTRACT', keep, g.m('MULTIPLY', lum, .5)), 1.02, 1.16); c = g.mix(g.m('MULTIPLY', gm, k['scrub']), c, gs.outputs[0]); h = fl(gm, h, hd)
    ph = g.new('HueSaturation'); g.set(ph, 'Color', pic(E_)); g.set(ph, 'Hue', .492); g.set(ph, 'Saturation', .52); g.set(ph, 'Value', 1.22); pale = ph.outputs[0]; sp = g.ramp(g.m('ADD', g.m('ADD', dug, g.m('MULTIPLY', burnt, .22)), g.m('MULTIPLY', g.m('SUBTRACT', n2, .5), 1.1)), .36, .92); c = g.mix(g.m('MULTIPLY', sp, k['spoil']), c, pale); c = g.mix(g.m('MULTIPLY', road, .70), c, g.mix(g.ramp(n3, .3, .7), (.30, .245, .185, 1), (.40, .335, .26, 1)))
    soot = g.ramp(g.m('ADD', burnt, g.m('MULTIPLY', g.m('SUBTRACT', n3, .5), .8)), .50, 1.0); c = g.mix(g.m('MULTIPLY', soot, k['soot']), c, (.040, .034, .029, 1)); wet = g.ramp(g.m('ADD', g.m('ADD', bowl, g.m('MULTIPLY', deep, .8)), g.m('MULTIPLY', g.m('SUBTRACT', n2, .5), .6)), .40, 1.05); c = g.mix(g.m('MULTIPLY', wet, k['wet']), c, (.066, .050, .036, 1)); c = g.mix(1., c, (*k['tone'], 1), 'MULTIPLY')
    H = g.m('ADD', g.m('MULTIPLY', h, .16), g.m('MULTIPLY', n3, .05)); b = g.new('Bump', Distance=1., Strength=.85 * near * k['bump']); g.set(b, 'Height', H); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', g.m('ADD', .66, g.m('MULTIPLY', n2, .36)), g.m('MULTIPLY', wet, .40))); g.set(p, 'Specular IOR Level', .38); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def fences(s, x0, x1, y0, y1, there=lambda x, y: True, seed=17, step=2.7):
    """Barbed wire fences seen from the air: every ruled line of the letter is one of them. Shells and trenches have torn gaps into them."""
    h = s.hill; r = np.random.default_rng(seed); V, Q, n = [], [], 0; W_, L_, nw = [], [], 0
    def post(a, b, w):
        nonlocal n; d = b - a; d = d / np.linalg.norm(d); u = np.cross(d, [0, 1., 0]); u /= np.linalg.norm(u); v = np.cross(d, u); c = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]) * w / 2; V.append(np.r_[a + c[:, :1] * u + c[:, 1:] * v, b + c[:, :1] * u * .8 + c[:, 1:] * v * .8]); Q.append(np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]) + n); n += 8
    def strand(a, b, sag, w=.013):
        nonlocal nw; u = np.linspace(0, 1, 5)[:, None]; c = a * (1 - u) + b * u; c[:, 2] -= 4 * sag * (u * (1 - u))[:, 0]; d = (b - a)[:2]; d = d / (np.linalg.norm(d) + 1e-9); e = np.array([-d[1], d[0], 0]) * w; W_.append(np.concatenate([c + e, c - e])); L_.append(np.array([[i, i + 1, i + 6, i + 5] for i in range(4)]) + nw); nw += 10
    for j in range(-6, 24):
        y = h.RULE0 - h.RULE * j
        if not y0 < y < y1: continue
        for row in (-1.1, 1.1):
            x = np.arange(x0, x1, step); x = x + r.normal(0, .25, len(x)); w = y + row + .7 * war.fbm(x, 0 * x + y, 27., 3, 141 + j) + r.normal(0, .14, len(x)); d = s.sh.ink(x / war.M * .8, w / war.M * .8) * war.M; hole = h._r(h.S, x.astype(np.float32), w.astype(np.float32)); gap = war.fbm(x, 0 * x + y + row, 19., 3, 171); ok = (d < -1.7) & (hole < .55) & (gap > -.62) & (np.hypot(x, w) > 4.); z = h.z(x.astype(np.float32), w.astype(np.float32)); tops = [None] * len(x)
            for i in np.nonzero(ok)[0]:
                if not there(x[i], w[i]): continue
                a = np.array([x[i], w[i], z[i] - .1]); b = a + [r.normal(0, .16), r.normal(0, .16), r.uniform(1.15, 1.5)]; post(a, b, r.uniform(.07, .11)); tops[i] = (a + [0, 0, .1], b)
            for i in range(len(x) - 1):
                if tops[i] is None or tops[i + 1] is None: continue
                (a0, a1), (b0, b1) = tops[i], tops[i + 1]
                for f in (.95, .62, .30): strand(a0 + (a1 - a0) * f, b0 + (b1 - b0) * f, r.uniform(.02, .12))
                strand(a1, b0 + [0, -1.2 * np.sign(row) * -1, 0], .02); strand(b1, a0 + [0, -1.2 * np.sign(row) * -1, 0], .02)
    if not n: return
    m, t, out = nodes('stake'); g = G(t); p = g.new('BsdfPrincipled', Roughness=.85); g.set(p, 'Base Color', (.085, .066, .048, 1)); t.links.new(p.outputs[0], out.inputs[0]); mesh_obj('stakes', np.concatenate(V), np.concatenate(Q), m, smooth=False); m, t, out = nodes('rust'); g = G(t); p = g.new('BsdfPrincipled', Roughness=.6, Metallic=.4); g.set(p, 'Base Color', (.11, .065, .04, 1)); t.links.new(p.outputs[0], out.inputs[0]); mesh_obj('strands', np.concatenate(W_), np.concatenate(L_), m, smooth=False); s.log('fences', len(V), 'stakes', len(W_), 'strands')


def water():
    m, t, out = nodes('puddle'); g = G(t); tc = g.attr('at').outputs['Vector'] if False else g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=2.2, Detail=3.); g.set(n, 'Vector', tc); b = g.new('Bump', Distance=.004, Strength=.35); g.set(b, 'Height', n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=.025, IOR=1.333); g.set(p, 'Base Color', (.030, .022, .014, 1)); g.set(p, 'Specular IOR Level', .5); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def smoke(at, h, r0, r1, wind, dens=.05, col=(.10, .095, .09), seed=0, glow=0., aniso=.3, wave=.22, power=1.25):
    """A column that rises, widens and leans with the wind. h: height, r0/r1: radius below/above, wind: drift at the top (x, y)."""
    m, t, out = nodes(f'smoke{seed}'); g = G(t); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['Object']); x, y, z = sp.outputs; k = g.m('MAXIMUM', g.m('DIVIDE', z, h), 0.); q = g.m('POWER', k, power); R = g.m('ADD', r0, g.m('MULTIPLY', g.m('POWER', k, .8), r1 - r0)); ax, ay = g.m('SUBTRACT', x, g.m('MULTIPLY', q, wind[0])), g.m('SUBTRACT', y, g.m('MULTIPLY', q, wind[1])); u = g.m('DIVIDE', g.m('SQRT', g.m('ADD', g.m('MULTIPLY', ax, ax), g.m('MULTIPLY', ay, ay))), R)
    cb = g.new('CombineXYZ'); g.set(cb, 0, g.m('DIVIDE', ax, R)); g.set(cb, 1, g.m('DIVIDE', ay, R)); g.set(cb, 2, g.m('DIVIDE', z, g.m('ADD', r0, (r1 - r0) * .55))); mp = g.new('Mapping'); g.set(mp, 'Vector', cb.outputs[0]); mp.inputs['Location'].default_value = (seed * 7.3, seed * 3.1, seed * 5.7); n = g.new('TexNoise', Scale=1. / max(wave, .01) * .30, Detail=9., Roughness=.60, Distortion=.9); g.set(n, 'Vector', mp.outputs[0]); f = g.ramp(g.m('ADD', u, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), 2.6)), 1.02, .42); top = g.ramp(k, 1., .55); d = g.m('MULTIPLY', g.m('MULTIPLY', f, top), g.m('MULTIPLY', dens, g.m('ADD', .35, g.m('POWER', g.m('SUBTRACT', 1., k), 1.5)))); v = g.new('VolumePrincipled', Anisotropy=aniso); g.set(v, 'Color', (*col, 1)); g.set(v, 'Density', d)
    if glow: e = g.m('MULTIPLY', g.ramp(k, .10, .0), glow); g.set(v, 'Emission Strength', g.m('MULTIPLY', e, f)); g.set(v, 'Emission Color', (1., .32, .07, 1))
    t.links.new(v.outputs[0], out.inputs['Volume']); a = np.array([min(0, wind[0]) - r1 * 1.3, min(0, wind[1]) - r1 * 1.3, 0.]); b = np.array([max(0, wind[0]) + r1 * 1.3, max(0, wind[1]) + r1 * 1.3, h]); V = np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[l][2]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]); o = mesh_obj(f'smoke{seed}', V, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), m, smooth=False); o.location = at; return o


def card(name, at, h, eye, sun=(1., .72, .45), sky=(.2, .21, .24), albedo=(.5, .47, .44), k=1., flip=False, turn=0., emit=0., shadow=False, dens=1., feather=False):
    """A cloud computed by plume.py, standing in the scene and turned to the camera. h: height in metres."""
    z = np.load(f'{R0}/work/plume/{name}.npz'); a, q, o = z['S'], z['A'], z['O']; ny, nx = o.shape; px = np.zeros((ny, nx, 4), np.float32); e = np.maximum(o, 1e-3); px[..., 0], px[..., 1], px[..., 2], px[..., 3] = a / e, q / e, 0, 1; px = px if not flip else px[:, ::-1]; oo = o if not flip else o[:, ::-1]; oo = oo if dens == 1. else 1 - (1 - np.clip(oo, 0, 1)) ** dens; wx = np.clip(np.minimum(np.arange(nx) + .5, nx - np.arange(nx) - .5) / (.20 * nx), 0, 1); wy = np.clip(np.minimum((ny - np.arange(ny) - .5) / (.22 * ny), (np.arange(ny) + .5) / (.16 * ny)), 0, 1); px[..., 2] = oo * ((wx * wx * (3 - 2 * wx))[None] * (wy * wy * (3 - 2 * wy))[:, None] if feather else 1.); im = bpy.data.images.new('cloud_' + name, nx, ny, alpha=True, float_buffer=True, is_data=True); im.pixels.foreach_set(px.ravel()); im.pack(); m, t, out = nodes('cloud_' + name); g = G(t); n = g.new('TexImage', {'image': im, 'interpolation': 'Cubic', 'extension': 'CLIP'}); sp = g.new('SeparateColor'); g.set(sp, 0, n.outputs[0])
    def col(c, f): v = g.new('VectorMath', {'operation': 'SCALE'}); v.inputs[0].default_value = tuple(float(x) * float(w) * k for x, w in zip(c, albedo)); g.set(v, 'Scale', f); return v.outputs[0]
    ad = g.new('VectorMath', {'operation': 'ADD'}); g.set(ad, 0, col(sun, sp.outputs[0])); g.set(ad, 1, col(sky, sp.outputs[1])); em = g.new('Emission'); g.set(em, 'Color', ad.outputs[0]); tr = g.new('BsdfTransparent'); mx = g.new('MixShader'); g.set(mx, 0, sp.outputs[2]); g.set(mx, 1, tr.outputs[0]); g.set(mx, 2, em.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); lo, hi = z['lo'], z['hi']; s_ = h / 1.; x0, x1 = (lo[0], hi[0]) if not flip else (-hi[0], -lo[0]); V = np.array([[x0, 0, lo[2]], [x1, 0, lo[2]], [x1, 0, hi[2]], [x0, 0, hi[2]]]) * s_; ob = mesh_obj('cloud', V, np.array([[0, 1, 2, 3]]), m, np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), smooth=False); d = np.array(eye[:2]) - np.array(at[:2]); ob.location = at; ob.rotation_euler = (0, 0, math.atan2(d[1], d[0]) + math.pi / 2 + rad(turn)); ob.visible_shadow = shadow; ob.visible_diffuse = ob.visible_glossy = True; return ob


def stump_mesh(seed, h=2.4, r=.17):
    """What shelling leaves of a pine: a splintered pole, one or two broken limbs."""
    rng = np.random.default_rng(seed); V, Q = [], []; n0 = 0
    def limb(p, d, L, r0, r1, m=14, k=11, jag=.0, bend=.10):
        nonlocal n0
        t = np.linspace(0, 1, m); d = d / np.linalg.norm(d); a = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); ph = rng.uniform(0, 6.28, 2); C = p + d * (t * L)[:, None] + a * (bend * L * np.sin(t * 2.4 + ph[0]) * t)[:, None] + b * (bend * L * np.sin(t * 2. + ph[1]) * t)[:, None]; th = np.linspace(0, 2 * np.pi, k, endpoint=False); R = r0 + (r1 - r0) * t ** .8; w = 1 + .16 * np.sin(th * 3 + ph[0])[None] + .07 * rng.normal(0, 1, (m, k)); P = C[:, None] + (a * np.cos(th)[:, None] + b * np.sin(th)[:, None])[None] * (R[:, None] * w)[..., None]; P[-1] += d * (jag * rng.uniform(-.2, 1.6, k) ** 2)[:, None]; P[-1] = C[-1] + (P[-1] - C[-1]) * .82; i = np.arange(m * k).reshape(m, k); j = np.roll(i, -1, 1); V.append(P.reshape(-1, 3)); Q.append(np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4) + n0); n0 += m * k; return C
    C = limb(np.array([0, 0, -.3]), np.array([rng.normal(0, .10), rng.normal(0, .10), 1.]), h, r, r * .55, 18, 13, .55)
    for _ in range(int(rng.integers(1, 5))): q = rng.uniform(.35, .92); a = rng.uniform(0, 6.28); limb(C[int(q * 17)], np.array([math.cos(a), math.sin(a), rng.uniform(.1, .9)]), h * rng.uniform(.12, .42), r * .34, r * .12, 9, 7, .18, .16)
    return np.concatenate(V), np.concatenate(Q)


def charred():
    m, t, out = nodes('charred'); g = G(t); tc = g.new('TexCoord'); mp = g.new('Mapping'); g.set(mp, 'Vector', tc.outputs['Object']); mp.inputs['Scale'].default_value = (1, 1, .16); n = g.new('TexNoise', Scale=22., Detail=8., Roughness=.65); g.set(n, 'Vector', mp.outputs[0]); c = g.mix(g.ramp(n.outputs[0], .42, .70), (.018, .015, .013, 1), (.115, .090, .066, 1)); b = g.new('Bump', Distance=.02, Strength=.9); g.set(b, 'Height', n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=.9); g.set(p, 'Base Color', c); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


class War(Set):
    def __init__(s, c): super().__init__(c); s.hill = war.Hill(s.sh, **c.get('hill', {})); s.log('hill')
    def daylight(s, c, sky='belfast_sunset_puresky'):
        """Photographed sky with its own sun turned to where the scene's sun stands."""
        su = c.get('sun'); k = c.get('sky', sky); hdri(s.sc, k, c.get('sky_e', .8), c.get('turn', SUNAZ.get(k, 0) - su[0] if su else 0.), tint=tuple(c.get('sky_tint', [1, 1, 1])), tilt=(c['sky_tilt'], su[0] if su else 0.) if c.get('sky_tilt') else None); su and T.sun(s.sc, *su)
    def H(s, x, y): return float(s.hill.z(np.array([float(x)], np.float32), np.array([float(y)], np.float32))[0])
    def terrain(s, eye, hd, half, r0, r1, da, alt, name='hill', near=1., mat=None):
        X, Y, st = S.fan(eye, hd, half, r0, r1, da, alt); h = s.hill; Z = h.z(X, Y); o = S.surface(name, X, Y, Z, mat or hillside(near), h.attrs(X, Y)); a = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel()); s.log('terrain', X.size); return o
    def pools(s, k=.45, rmin=1.5, seed=3):
        """July: rain stands in the older holes."""
        h = s.hill; rng = np.random.default_rng(seed); m = water(); n = 0
        for x, y, R, D, rim, fr in h.C:
            if R < rmin or fr > .8 or rng.random() > k: continue
            x, y = x + h.box[0], y + h.box[2]; g = np.linspace(-1, 1, 9) * R * .8; X, Y = np.meshgrid(x + g, y + g); q = np.hypot(X - x, Y - y) < R * .8; z = h.z(X, Y)[q]; lv = float(z.min()) + (float(np.percentile(z, 90)) - float(z.min())) * rng.uniform(.25, .55); a = np.linspace(0, 2 * np.pi, 20, endpoint=False); o = mesh_obj('puddle', np.r_[[[0, 0, 0]], np.c_[np.cos(a) * R * 1.05, np.sin(a) * R * 1.05, 0 * a]], np.array([[0, 1 + i, 1 + (i + 1) % 20] for i in range(20)]), m); o.location = (x, y, lv); n += 1
        s.log('pools', n)
    def trees(s, n, box, seed=5, clear=3.):
        rng = np.random.default_rng(seed); mt = charred(); ms = [mesh_obj(f'stump{i}', *stump_mesh(i, rng.uniform(1.3, 3.9), rng.uniform(.10, .20)), mt) for i in range(9)]; h = s.hill
        for o in ms: bpy.context.scene.collection.objects.unlink(o)
        x, y = rng.uniform(box[0], box[1], n * 4), rng.uniform(box[2], box[3], n * 4); d = s.sh.ink(x / war.M * .8, y / war.M * .8) * war.M; g = war.fbm(x, y, 45., 3, 8); k = (d < -1.6) & (np.hypot(x, y) > clear) & (g > rng.uniform(-.9, .35, n * 4)); x, y = x[k][:n], y[k][:n]; z = h.z(x.astype(np.float32), y.astype(np.float32))
        for a, b, c in zip(x, y, z): o = bpy.data.objects.new('stump', ms[int(rng.integers(9))].data); q = rng.uniform(.6, 1.25); o.matrix_world = Matrix.Translation((a, b, float(c) - .05)) @ Matrix.Rotation(rng.normal(0, .16), 4, 'X') @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(q, 4); bpy.context.scene.collection.objects.link(o)
        s.log('stumps', len(x))


def aerial(c):
    """From the smoke above the hill: trenches, shell holes, one of them a full stop."""
    s = War(c); eye = np.array(c.get('eye', [14., -165., 95.]), float); at = np.array(c.get('at', [6., 90., 0.]), float); z0 = s.H(0, 0); eye[2] += z0; at[2] += z0; lens = c.get('lens', 24.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = s.fov(lens) * .60; da = s.fov(lens) / s.w * c.get('px', 1.5); lo = c.get('range', [60., 14000.]); s.terrain(eye, hd, half, lo[0], lo[1], da, eye[2] - z0, near=c.get('bump', 1.), mat=spur(c.get('bump', 1.), c.get('ground')) if c.get('air', 1) else None); c.get('fence', 1) and fences(s, -150., 170., -105., 285.); s.pools(c.get('wet', .45)); s.trees(c.get('stumps', 420), (-190, 230, -140, 420))
    for k in c.get('clouds', []): x, y = k['at']; card(k['name'], (x, y, s.H(x, y) + k.get('dz', -.5)), k['h'], eye, tuple(k.get('sun', [1., .72, .45])), tuple(k.get('sky', [.2, .21, .24])), tuple(k.get('albedo', [.5, .47, .44])), k.get('k', 1.), k.get('flip', False))
    for i, k in enumerate(c.get('smoke', [])): x, y = k['at']; smoke((x, y, s.H(x, y) - .5), k['h'], k['r'][0], k['r'][1], k['wind'], k.get('d', .05), tuple(k.get('col', [.12, .11, .10])), i, k.get('glow', 0.), wave=k.get('wave', .22))
    for x, y, e, r in c.get('fires', []): T.lamp(s.sc, (x, y, s.H(x, y) + 1.2), e, (1., .42, .12), r)
    s.daylight(c); s.cam(eye, at, lens, c.get('fstop', 0.)); return s, lambda f: None


def prop(name, M, only=None, lod='LOD0', dark=1.):
    """A photoscanned object from Poly Haven placed with matrix M (its own origin kept)."""
    P = f'{A}/polyhaven/models/{name}/{name}.blend'
    with bpy.data.libraries.load(P) as (a, b): b.objects = [n for n in a.objects if ('_LOD' not in n or lod in n) and (only is None or any(q in n for q in only))]
    E = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(E); E.matrix_world = M; L = []
    for o in b.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o); L.append(o)
        if o.parent is None: o.parent = E
    if dark != 1.:
        for o in L:
            for m in getattr(o.data, 'materials', []) or []:
                if m and m.use_nodes and not m.get('dk'):
                    for q in m.node_tree.nodes:
                        if q.type == 'BSDF_PRINCIPLED' and q.inputs['Base Color'].is_linked: l = q.inputs['Base Color'].links[0]; g = G(m.node_tree); c = g.mix(1., l.from_socket, (dark, dark * .94, dark * .86, 1), 'MULTIPLY'); g.set(q, 'Base Color', c)
                    m['dk'] = 1
    return E, L


def gray(tex, k='Displacement'):
    import cv2; return cv2.cvtColor(cv2.imread(f'{TEX}/{tex}/{k}.jpg'), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.


def tiled(I, x, y, size, turn=0.):
    """The same mapping as photo(), read in numpy, so that real relief and picture coincide."""
    import cv2; h, w = I.shape; c, s_ = math.cos(turn), math.sin(turn); u, v = x / size, y / size; a, b = u * c - v * s_, u * s_ + v * c; return cv2.remap(I, np.mod(a * w, w).astype(np.float32), np.mod((1 - np.mod(b, 1.)) * h, h).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).reshape(x.shape)


class Pit(War):
    """The shell hole that is the full stop of the hill: churned mud, rain water, roots, what two men left lying."""
    def __init__(s, c):
        super().__init__(c); h = s.hill; gx, gy = np.meshgrid(h.box[0] + h.cell * np.arange(h.H.shape[1], dtype=np.float32), h.box[2] + h.cell * np.arange(h.H.shape[0], dtype=np.float32)); k = 1 - ss(8., 15., np.hypot(gx, gy)); h.H = h.H * (1 - k) + cv2.GaussianBlur(h.H, (0, 0), .30 / h.cell) * k; s.tail = np.array(c['tail'], float) if c.get('tail') else None; s.tail is not None and s.dig(h, gx, gy); z0 = min(s.hill.z(np.array([a], np.float32), np.array([b], np.float32))[0] for a in np.linspace(-.5, .5, 9) for b in np.linspace(-.5, .5, 9)); s.z0 = float(z0) + .13; s.gap = c.get('gap', 1.); s.mud = gray('brown_mud_03'); s.fine = gray('muddy_tracks'); s.press = []; s.kneel = None
    def along(s, x, y):
        """Distance to the middle line of the trench stub in units of its half width there, and its depth there."""
        T = s.tail; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T[:, :2], axis=0), axis=1))]; from scipy.interpolate import CubicSpline; u = np.linspace(0, l[-1], 160); C = CubicSpline(l, T[:, :2])(u); w, dp = np.interp(u, l, T[:, 2]), np.interp(u, l, T[:, 3]); from scipy.spatial import cKDTree; d, i = cKDTree(C).query(np.stack([np.ravel(x), np.ravel(y)], 1)); return (d / w[i]).reshape(np.shape(x)).astype(np.float32), dp[i].reshape(np.shape(x)).astype(np.float32)
    def dig(s, h, gx, gy):
        k = (np.abs(gx) < 16) & (np.abs(gy) < 16); x, y = gx[k], gy[k]; q, dp = s.along(x, y); q = q + .10 * war.fbm(x, y, 1.3, 3, 71) + .05 * war.fbm(x, y, .4, 2, 72); H = h.H[k]; own = np.hypot(x, y); lev = 1 - ss(1.5, 2.3, own); H = H + .16 * np.exp(-((q - 1.38) / .26) ** 2) * (own > 2.3) - dp * ss(1.10, .66, q) * (1 - lev); h.H[k] = H
    def z(s, x, y, detail=1.):
        x, y = np.asarray(x, np.float32), np.asarray(y, np.float32); z = s.hill.z(x, y) - s.z0; r = np.hypot(x, y); near = 1 - ss(9., 26., r)
        if s.gap: lane = ss(2.1, 1.0, np.abs(x + .18 * y + .15 * np.sin(y * 1.3))) * ss(.2, -.7, y) * ss(-9., -5., y); z = z * (1 - lane) + np.minimum(z, .05 + .055 * np.clip(-y - .8, 0, 9)) * lane
        k = .10; f = -.012 + .02 * war.fbm(x, y, 1.1, 3, 31); z = np.where(z - f > k, z, np.where(z - f < -k, f, f + (z - f + k) ** 2 / (4 * k)))          # trodden floor
        d = tiled(s.mud, x, y, 2.7, .4) - .5; e = tiled(s.fine, x, y, 2.1, 1.1) - .5; z = z + near * detail * (.105 * d + .050 * e + .05 * war.fbm(x, y, .55, 4, 33) * ss(.7, 1.9, r) + .018 * war.fbm(x, y, .13, 3, 34))
        for a, b, rx, ry, t, dep in s.press: c_, s_ = math.cos(t), math.sin(t); u, v = ((x - a) * c_ + (y - b) * s_) / rx, (-(x - a) * s_ + (y - b) * c_) / ry; q = np.sqrt(u * u + v * v); z = z - dep * ss(1.05, .55, q) * (s.kneel is None) + dep * .55 * np.exp(-((q - 1.22) / .20) ** 2)
        if s.kneel is not None:
            f, seg, dz = s.kneel; sh = z.shape; Q = np.stack([x.ravel(), y.ravel()], 1).astype(float); d_ = np.full(len(Q), 9.)
            near_ = (np.abs(Q) < 2.2).all(1); q_ = Q[near_]
            for a, b in seg: ab = b - a; t = np.clip(((q_ - a) @ ab) / (ab @ ab), 0, 1); d_[near_] = np.minimum(d_[near_], np.linalg.norm(q_ - a - t[:, None] * ab, axis=1))
            w = ss(.62, .16, d_); k = w > 0; g_ = np.zeros(len(Q)); 
            if k.any(): g_[k] = f(Q[k]) + dz
            zz = z.ravel(); zz = zz * (1 - w) + (g_ + .16 * (zz - np.where(k, 0., 0.)) * 0 + detail * .010 * (d.ravel() if np.ndim(d) else d) + detail * .012 * (e.ravel() if np.ndim(e) else e)) * w; z = zz.reshape(sh)
        return z
    def H(s, x, y): return float(s.z(np.array([float(x)]), np.array([float(y)]))[0])
    def earthwork(s, eye, at, lens, w, aspect=2.388, R=13., px=1.3, seed=3, look=None):
        """The hole itself: rings of real earth, as fine as the picture needs where the camera sees it, coarse where it only keeps the light out."""
        import earth as E; eye, at = np.asarray(eye, float), np.asarray(at, float); f = at - eye; f /= np.linalg.norm(f); rt = np.cross(f, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, f); tw = 18. / lens; th = tw / aspect; ang = 2 * tw / w; look = look or {}
        def sees(P, m=.06, pad=.25): q = P - eye; d = q @ f; return (d > .05) & (np.abs(q @ rt) < d * tw * (1 + m) + pad) & (np.abs(q @ up) < d * th * (1 + m) + pad)
        rs = np.linspace(0, R, 520); an = np.linspace(0, 2 * np.pi, 24, endpoint=False); pz = np.array([s.z(rs * math.cos(a), rs * math.sin(a), 0.) for a in an]); arc = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(rs) ** 2 + (np.diff(pz, axis=1) ** 2).mean(0)))]); old = np.median(pz[:, (rs > 3.6) & (rs < 6.)], axis=1); mat = E.soil('earth', **look.get('mat', {})); parts = []; s.old = float(np.median(old))
        def ring(a, b, d):
            sa, sb = np.interp([a, b], rs, arc); r = np.interp(np.linspace(sa, sb, max(3, int((sb - sa) / d) + 1)), arc, rs); t = np.linspace(0, 2 * np.pi, max(48, int(2 * np.pi * b / d)) + 1); r_, t_ = np.meshgrid(r, t, indexing='ij'); x, y = r_ * np.cos(t_), r_ * np.sin(t_); z = s.z(x, y, 0.); return np.stack([x, y, z], -1)
        def normals(P): a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(a, b); n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n * np.where(n[..., 2:] < 0, -1, 1)
        def dress(P, N, least):
            r = np.hypot(P[:, 0], P[:, 1]); ot = s.old; n1 = E.fbm(P, .55, 4, 91); n2 = E.fbm(P, 2.3, 3, 92); dep = ot - P[:, 2] + .10 * n1; mix = ss(2.75, 4.4, r + .9 * n2 + .35 * n1); floor = ss(1.0, .45, r); tq = s.along(P[:, 0], P[:, 1])[0] if s.tail is not None else None; mix = mix if tq is None else mix * ss(.95, 1.45, tq + .15 * n2); calm = 1 - .62 * floor
            for a, b, rx, ry, t, d_ in s.press: calm = calm * (1 - .45 * np.exp(-((P[:, 0] - a) ** 2 + (P[:, 1] - b) ** 2) / (1.3 * max(rx, ry)) ** 2))
            Q, A_ = E.skin(P, N, seed, mix=mix, k=calm * look.get('k', 1.), least=least, mid=1 - .55 * floor); A_['humus'] = (ss(-.06, .04, dep) * ss(.42, .24, dep) * (r > 1.2) + .55 * ss(.35, .9, n1) * ss(2.2, 2.7, r) * ss(4.4, 3.2, r)).clip(0, 1); A_['damp'] = np.maximum(ss(.62, .02, P[:, 2] + .10 * n1), 0) * ss(1.7, .9, r) + .25 * ss(.3, .9, n2); A_['damp'] = A_['damp'] if tq is None else np.maximum(A_['damp'], .9 * ss(1.0, .35, tq)); A_['soot'] = .75 * np.exp(-(r / 1.35) ** 2) * ss(-.5, .6, n1 + .4 * n2) + .5 * ss(.25, .9, n2 + .5 * n1) * ss(1.5, 3., r); return Q, A_
        cuts = [.02, .55, 1.05, 1.55, 2.05, 2.55, 3.1, 3.9, 5., 6.6, 9., R]; tot = 0
        for a, b in zip(cuts[:-1], cuts[1:]):
            t = ring(a, b, .12).reshape(-1, 3); v = sees(t, .1, .35)
            if not v.any(): continue
            d = max(.0022, float(np.percentile(np.linalg.norm(t[v] - eye, axis=1), 12)) * ang * px); P = ring(max(a - .5 * d, .02), b + 1.5 * d, d); N = normals(P); v = sees(P.reshape(-1, 3)); m = v.reshape(P.shape[:2]); i = np.arange(m.size).reshape(m.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); q = q[v[q].all(1)]
            if not len(q): continue
            use = np.zeros(m.size, bool); use[q.ravel()] = True; new = np.cumsum(use) - 1; q = new[q]; P0 = P.reshape(-1, 3)[use]; N0 = N.reshape(-1, 3)[use]; Q, A_ = dress(P0.astype(float), N0.astype(float), 2.3 * d); o = mesh_obj('earth', Q, q, mat); E.attach(o, A_); nn = np.empty(len(Q) * 3, np.float32); o.data.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3); flip = np.sign((nn * N0).sum(1).mean()); parts.append((Q, nn * flip, np.full(len(Q), d * d), N0)); tot += len(Q)
        P = ring(.02, R, .045); N = normals(P); p_ = P.reshape(-1, 3); v = sees(p_, -.03, -.03); i = np.arange(len(p_)).reshape(P.shape[:2]); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); q = q[~v[q].all(1)]; Q, A_ = dress(p_.astype(float), N.reshape(-1, 3).astype(float), .10); o = mesh_obj('earth_far', Q - np.array([0, 0, .012]), q, mat); E.attach(o, A_)
        s.P, s.N, s.Aw, s.N0 = (np.concatenate([p[i] for p in parts]) for i in range(4)); s.mat = mat; s.eye_ = eye; from scipy.spatial import cKDTree; s.tree = cKDTree(s.P[:, :2]); s.tree2 = cKDTree(Q[:, :2]); s.Q2 = Q; s.log('earth', tot)
    def steps(s, x, y):
        """Where men have walked: a trodden path along the trench and one to the hole."""
        q, _ = s.along(x, y); n = war.fbm(x, y, 1.4, 3, 211); p1 = np.exp(-((q - 2.25 - .22 * n) / .34) ** 2); X = np.asarray(x); Y = np.asarray(y); line = np.abs(Y - 2.9 - .22 * (X - 2.) - .5 * war.fbm(X, 0 * X, 6., 2, 212)) + .10 * n; p2 = ss(.42, .16, line) * ss(1.2, 2.6, X); return np.clip(np.maximum(.55 * p1 * (Y < -1.5), .75 * p2), 0, 1).astype(np.float32)
    def Hs(s, x, y, r=.05):
        """Height of the finished ground."""
        i = s.tree.query_ball_point([x, y], r)
        if len(i) > 5: return float(np.percentile(s.P[i, 2], 70))
        return float(s.Q2[s.tree2.query([x, y])[1], 2])
    def litter(s, n=(60000, 15000, 1000, 70, 300, 170), seed=5, clear=(), look=None):
        """Everything loose: dust to clods as big as a head, stones, torn roots."""
        import earth as E; n = [max(int(q), 1) for q in n]; r = np.random.default_rng(seed); P, N = s.P, s.N.astype(float); R = np.hypot(P[:, 0], P[:, 1]); d = np.linalg.norm(P - s.eye_, axis=1); ok = (d > .55).astype(float)
        for a, b, c in clear: ok *= np.hypot(P[:, 0] - a, P[:, 1] - b) > c
        foot = np.exp(-((R - 1.05) / .42) ** 2); rim = np.exp(-((R - 2.55) / .55) ** 2); out_ = ss(2.9, 3.6, R); base = s.Aw * ok; patch = np.clip(.55 + 1.2 * E.fbm(P, .8, 3, 77), .08, 2.)
        def pick(m, f): f = np.maximum(f, 0); c = np.cumsum(f); return np.searchsorted(c, r.random(m) * c[-1])
        L = lambda sz, lv, k, sd: [(E.lump(sd + j, sz, lv, s.mat, name=f'l{lv}'), sz) for j in range(k)]; sz = lambda m, a, sg, lo, hi: np.clip(np.exp(r.normal(math.log(a), sg, m)), lo, hi)
        j = pick(n[0], base * patch * (.35 + .9 * foot + 1.0 * rim + .30 * out_)); E.strew(L(.007, 3, 6, 40), P[j], N[j], sz(len(j), .0056, .38, .002, .014), 1, name='tiny')
        j = pick(n[1], base * patch * (.22 + 1.0 * foot + 1.2 * rim + .22 * out_)); E.strew(L(.02, 4, 8, 60), P[j], N[j], sz(len(j), .0150, .42, .006, .045), 2, name='small')
        j = pick(n[2], base * patch * (.10 + 1.0 * foot + 1.5 * rim + .20 * out_)); E.strew(L(.06, 5, 8, 80), P[j], N[j], sz(len(j), .048, .40, .018, .13), 3, sink=.24, name='mid')
        j = pick(n[3], base * (.02 + .35 * foot + 1.6 * rim + .10 * out_)); E.strew(L(.17, 6, 7, 100), P[j], N[j], sz(len(j), .150, .33, .08, .34), 4, sink=.24, name='big')
        j = pick(n[4], base * (.45 + .4 * foot + .8 * rim + .35 * out_)); E.strew(E.stones(), P[j], N[j], sz(len(j), .040, .62, .010, .19), 5, sink=.40, name='stone')
        dep = s.old - P[:, 2]; f = base * np.exp(-((dep - .17) / .13) ** 2) * (R > 1.5) * (R < 2.75); f.sum() > 0 and (j := pick(n[5], f), E.roots(P[j], N[j], 7)); s.log('litter', *n)
    def ground(s, eye, hd, half, r0, r1, da, alt, near=1.):
        X, Y, st = S.fan(eye, hd, half, r0, r1, da, alt); Z = s.z(X, Y); a = s.hill.attrs(X, Y); r = np.hypot(X, Y); hide = r < s.cut if getattr(s, 'cut', 0) else None; a = [(k, np.maximum(v, ss(2.2, .9, r) * .75) if k == 'bowl' else np.maximum(v, ss(3.4, 1.6, r) * .55) if k == 'burnt' else v) for k, v in a]; o = S.surface('pit', X, Y, Z, hillside(near), a, hide); q = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel()); s.log('pit', X.size); return o
    def rubble(s, n, box, seed=4, size=(.013, .85, .15), clear=(), eye=None):
        """Clods and crumbs of the same earth, thickest on the slopes and round the lip."""
        import props; r = np.random.default_rng(seed); s.E = getattr(s, 'E', None) or props.Earth(props.soil('clods', 'brown_mud_03', size=1.1, dark=.70, wet=.15), seed); x, y = r.uniform(box[0], box[1], n * 3), r.uniform(box[2], box[3], n * 3); q = np.hypot(x, y); p = (.18 + .82 * np.exp(-((q - 2.3) / .9) ** 2) + .35 * (q > 3)) * np.where(q < .9, .35, 1.); k = r.random(n * 3) < p
        for a, b, c in clear: k &= np.hypot(x - a, y - b) > c
        if eye is not None: k &= np.hypot(x - eye[0], y - eye[1]) > .7
        x, y = x[k][:n], y[k][:n]; w = np.clip(size[0] * np.exp(r.normal(0, size[1], len(x))), .006, size[2]); z = s.z(x, y) + w * .30; b = w > .075; [s.E.put((x[i], y[i], z[i]), w[i]) for i in np.nonzero(b)[0]]; s.E.grains(np.c_[x, y, z][~b], w[~b], name='crumbs'); s.log('clods', int(b.sum()), 'crumbs', int((~b).sum()))
    def pool(s, lv, r=2.2, at=(0, 0)):
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False); o = mesh_obj('pool', np.r_[[[0, 0, 0]], np.c_[np.cos(a) * r, np.sin(a) * r, 0 * a]], np.array([[0, 1 + i, 1 + (i + 1) % 48] for i in range(48)]), water()); o.location = (*at, lv); return o


def wire(s, posts, sag=.10, seed=3, strands=3, h=1.05, coil=0):
    """Barbed wire on leaning stakes: double-twisted strands with four-pointed barbs."""
    r = np.random.default_rng(seed); m, t, out = nodes('wire'); g = G(t); n = g.new('TexNoise', Scale=60., Detail=3.); g.set(n, 'Vector', g.new('TexCoord').outputs['Object']); p = g.new('BsdfPrincipled', Roughness=.62, Metallic=.65); g.set(p, 'Base Color', g.mix(n.outputs[0], (.060, .030, .017, 1), (.16, .10, .07, 1))); t.links.new(p.outputs[0], out.inputs[0]); import paperworld as W; C, R = [], []; tops = []
    for x, y, lean in posts: z = s.H(x, y); d = np.array([math.cos(lean), math.sin(lean), 0]) * r.uniform(.05, .28); tops.append((np.array([x, y, z - .1]), np.array([x, y, z]) + d + [0, 0, h * r.uniform(.8, 1.1)]))
    def line(a, b, sg):
        n_ = max(8, int(np.linalg.norm(b - a) / .012)); u = np.linspace(0, 1, n_)[:, None]; c = a * (1 - u) + b * u; c[:, 2] -= 4 * sg * (u * (1 - u))[:, 0]; c = c + r.normal(0, .004, (1, 3)) + .012 * np.sin(u * r.uniform(9, 20) + r.uniform(0, 6)) * r.normal(0, 1, 3); T_ = np.gradient(c, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; U = np.cross(T_, [0, 0, 1.]); U /= np.linalg.norm(U, axis=1)[:, None] + 1e-9; V = np.cross(T_, U); ph = np.arange(n_) * .55
        for q in (0, np.pi): C.append(c + .0022 * (np.cos(ph + q)[:, None] * U + np.sin(ph + q)[:, None] * V)); R.append(np.full(n_, .0013))
        for k in range(4, n_ - 4, 9):
            for q in range(2): e = r.normal(0, 1, 3); e -= T_[k] * (e @ T_[k]); e /= np.linalg.norm(e); w = np.linspace(-1, 1, 6)[:, None]; C.append(c[k] + e * w * .016 + T_[k] * (.004 * np.sin(w * 3) + (q - .5) * .006)); R.append(np.r_[.0003, np.full(4, .0011), .0003])
    for (b0, t0), (b1, t1) in zip(tops[:-1], tops[1:]):
        for k in range(strands): f = (k + .8) / strands; line(b0 + (t0 - b0) * f, b1 + (t1 - b1) * f, sag * r.uniform(.5, 1.8))
    cu = bpy.data.hair_curves.new('wire') if hasattr(bpy.data, 'hair_curves') else None; cu.add_curves([len(c) for c in C]); cu.position_data.foreach_set('vector', np.concatenate(C).astype(np.float32).ravel()); a = cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(R).astype(np.float32)); cu.materials.append(m); o = bpy.data.objects.new('wire', cu); bpy.context.scene.collection.objects.link(o); wd = charred(); K = 14
    for i, (b, t_) in enumerate(tops):
        an = np.linspace(0, 2 * np.pi, K, endpoint=False); u = np.linspace(0, 1, 9); L = []
        for v in u: c = b + (t_ - b) * v; rr = .034 * (1 - .25 * v) * (1 + .18 * np.sin(an * 3 + i + v * 4)) * (1 if v < .97 else .55); L.append(np.stack([c[0] + rr * np.cos(an), c[1] + rr * np.sin(an), np.full(K, c[2])], -1))
        V = np.concatenate(L); j = np.arange(len(V)).reshape(-1, K); f = np.stack([j[:-1], np.roll(j, -1, 1)[:-1], np.roll(j, -1, 1)[1:], j[1:]], -1).reshape(-1, 4); mesh_obj('stake', V, f, wd)
    return o


def floating(s, n, eye, at, seed=6, spread=3.2, lit=1.):
    """Glowing ash carried by the draught: tiny flakes that cool as they fly, each drawn out by the shutter into a thin curved trace."""
    import paperworld; r = np.random.default_rng(seed); d = np.array(at, float) - eye; L = np.linalg.norm(d); d /= L; far = r.uniform(.55, 2.3, n); P = eye + d * far[:, None] * L + r.normal(0, 1, (n, 3)) * spread * [.50, .50, .34]; P[:, 2] = np.abs(P[:, 2] - .25) + .25; keep = np.linalg.norm(P - eye, axis=1) > .55 * L; P = P[keep]; n = len(P); K = 9; u = np.linspace(-.5, .5, K); v = np.array([.55, .12, 1.]) + r.normal(0, .55, (n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; w = np.cross(v, r.normal(0, 1, (n, 3))); run = .0035 * np.exp(r.normal(0, .75, n)); size = .00026 * np.exp(r.normal(0, .42, n)); C = P[:, None] + (v[:, None] * u[None, :, None] + w[:, None] * (u ** 2 - .08)[None, :, None] * .9) * run[:, None, None]
    for k, (col, e) in enumerate((((1., .23, .035), 9.), ((1., .36, .075), 34.), ((1., .55, .20), 120.))):
        m, t, out = nodes(f'ember{k}'); g = G(t); em = g.new('Emission', Strength=e * lit); g.set(em, 'Color', (*col, 1)); t.links.new(em.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; q = np.arange(n) % 9; sel = (q < 5) if k == 0 else (q >= 5) & (q < 8) if k == 1 else q == 8; o = paperworld.Curves(f'embers{k}', C[sel], size[sel][:, None] * (1 - (np.abs(u) * 2) ** 2.4)[None] + 1e-6, m).o; o.visible_diffuse = o.visible_shadow = False


def bagline(s, seed=3, off=.42, gone=.22, blown=26, planks=9, r0=2.9, wmin=.52):
    """What is left of a trench seen from above: sandbags along both lips, some thrown about, planks."""
    import trench; T_ = s.tail; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T_[:, :2], axis=0), axis=1))]; from scipy.interpolate import CubicSpline; u = np.linspace(0, l[-1], 400); sp = CubicSpline(l, T_[:, :2]); C = sp(u); D = sp(u, 1); D /= np.linalg.norm(D, axis=1)[:, None]; w = np.interp(u, l, T_[:, 2]); lo, hi = C.min(0) - 5., C.max(0) + 5.; B = trench.Bags(s, (*lo, *hi), seed, 0); q = s.P; k = ((q[:, :2] > lo) & (q[:, :2] < hi)).all(1); B.ground(*q[k].T); r = B.r
    for sd in (-1, 1):
        for course in (0, 1):
            t = .3 + .26 * course
            while t < l[-1]:
                i = np.searchsorted(u, t).clip(0, 399); p = C[i] + np.array([-D[i, 1], D[i, 0]]) * sd * (w[i] * 1.08 + off + (.10 if course else 0) * sd * 0); far = np.hypot(*p) > r0 and w[i] > wmin
                if far and r.random() > gone + .35 * course: B.lay(*(p + r.normal(0, .035, 2)), math.degrees(math.atan2(D[i, 1], D[i, 0])) + r.normal(0, 7.), r.normal(0, 4.), r.uniform(.94, 1.05))
                t += .53 * r.uniform(.95, 1.08)
    for _ in range(blown): i = r.integers(0, 400); p = C[i] + np.array([-D[i, 1], D[i, 0]]) * r.choice([-1, 1]) * (w[i] + r.uniform(.9, 2.6)) + r.normal(0, .3, 2); np.hypot(*p) > r0 and B.lay(*p, r.uniform(0, 360), r.normal(0, 8.), r.uniform(.92, 1.04))
    B.build(trench.burlap()); W = trench.Wood(seed + 4)
    for _ in range(planks):
        i = r.integers(40, 360); a = r.uniform(0, np.pi) if r.random() < .6 else math.atan2(D[i, 1], D[i, 0]) + np.pi / 2; p = C[i] + np.array([-D[i, 1], D[i, 0]]) * r.choice([-1, 1]) * (w[i] + r.uniform(.5, 2.2)); L = r.uniform(.6, 1.15); e = np.array([math.cos(a), math.sin(a)]) * L; e0, e1 = p - e, p + e; W.board(np.array([*e0, s.H(*e0) + .06]), np.array([*e1, s.H(*e1) + .06]), np.array([0, 0, 1.]), r.uniform(.11, .16), .028, d=.014, bend=.01, chew=.02)
    W.build(trench.timber('planks'), 'planks'); s.log('bags and planks along the trench')


def overhead(s, eye, lens, w, aspect=2.388, px=1.25, look=None, pad=1.08):
    """The hole and its trench seen from high above: one sheet of the hill, as fine as the picture, dressed in drone photographs of real earth."""
    hx = 18. / lens * eye[2] * pad; hy = hx / aspect * 1.04; st = 2 * hx / pad / w * px; x, y = np.arange(eye[0] - hx, eye[0] + hx, st, dtype=np.float32), np.arange(eye[1] - hy, eye[1] + hy, st, dtype=np.float32); X, Y = np.meshgrid(x, y); r = np.hypot(X, Y); q, dp = s.along(X, Y); q = np.where(r < 2.3, 9., q); h = s.hill; big, mid, low = war.fbm(X, Y, 9., 4, 201), war.fbm(X, Y, 2.1, 4, 202), war.fbm(X, Y, .5, 4, 203)
    Z = s.z(X, Y, .55) + .030 * mid + .012 * low; n = h.attrs(X, Y); A_ = dict(n); lip = np.exp(-((r - 2.75) / .60) ** 2); bank = np.exp(-((q - 1.42) / .34) ** 2); hole = ss(2.2, 1.0, r); ditch = ss(1.0, .55, q)
    A_['dug'] = np.maximum.reduce([A_['dug'], .95 * bank, .9 * lip]).astype(np.float32); A_['deep'] = np.maximum(A_['deep'], .75 * ditch).astype(np.float32); A_['bowl'] = np.maximum(A_['bowl'], .8 * hole).astype(np.float32); A_['burnt'] = np.maximum(A_['burnt'], .55 * ss(4.4, 2.2, r) * (.6 + .5 * mid)).astype(np.float32); track = s.steps(X, Y); A_['road'] = np.maximum(A_['road'], track).astype(np.float32)
    mat = spur(1., look); o = S.surface('hole', X, Y, Z, mat, list(A_.items())); o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel())
    from scipy.spatial import cKDTree; k = max(1, int(round(.045 / st))); gx, gy = np.gradient(Z, st, axis=1)[::k, ::k], np.gradient(Z, st, axis=0)[::k, ::k]; P = np.stack([X, Y, Z], -1)[::k, ::k].reshape(-1, 3).astype(float); N = np.stack([-gx, -gy, np.ones_like(gx)], -1).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True); import earth as E; s.P, s.N, s.N0, s.Aw = P, N, N, np.full(len(P), (st * k) ** 2); s.mat = E.soil('clods'); s.eye_ = eye; s.tree = cKDTree(P[:, :2]); s.tree2, s.Q2 = s.tree, P; s.old = float(np.median(P[(np.hypot(P[:, 0], P[:, 1]) > 3.6) & (np.hypot(P[:, 0], P[:, 1]) < 6), 2])); s.log('overhead', X.size)


def lie(s, x, y, r):
    """Turn that lays a thing on the slope it rests on: the plane of the ground within r metres."""
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); X, Y = x + r * np.cos(a), y + r * np.sin(a); h = np.array([float(s.H(u, v)) for u, v in zip(X, Y)]); g = np.linalg.lstsq(np.c_[X - x, Y - y, np.ones(16)], h, rcond=None)[0]; n = Vector((-g[0], -g[1], 1.)).normalized(); return Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()


def pit(c):
    """Eye level in the shell hole: two men on their knees, holding each other, the burning evening above the rim."""
    import soldiers; s = Pit(c); eye = np.array(c.get('eye', [.55, -3.45, 1.0]), float); at = np.array(c.get('at', [0, 0, .60]), float); lens = c.get('lens', 27.); az = c.get('yaw', 0.); M = Matrix.Translation((*c.get('men', [0, 0]), 0)) @ Matrix.Rotation(rad(az), 4, 'Z'); d = np.load(R0 + '/work/pair/' + c.get('pair', 'two0.npz')) if c.get('pair', 'two0.npz') else None; low = []; ca, sa = math.cos(rad(az)), math.sin(rad(az)); mx, my = c.get('men', [0, 0]); W2 = lambda q: (mx + q[0] * ca + q[2] * sa, my + q[0] * sa - q[2] * ca)
    if c.get('pair', 'two0.npz'):
        for k in ('south', 'north'):
            o_ = d[k + '_o']; V = d[k + '_V']
            for q in range(2):
                sd = V[(V[:, 0] > o_[0, 0]) == bool(q)]; kn = sd[sd[:, 1] < sd[:, 1].min() + 9.]; w = kn[np.argsort(kn[:, 1])[:60]].mean(0); low.append(w)
            for sg in ('left', 'right'): j = soldiers.body  # joints are read below
        names = json.load(open(R0 + '/paths.json')); p = soldiers.body.Person(names['body'], names['h2b'], names['actors'] + '/son/base.npz'); ca, sa = math.cos(rad(az)), math.sin(rad(az)); mx, my = c.get('men', [0, 0]); W2 = lambda q: (mx + q[0] * ca + q[2] * sa, my + q[0] * sa - q[2] * ca); base = []
        for k in ('south', 'north'):
            for sg in ('left', 'right'):
                kn, ft = d[k + '_o'][p.j(sg + '_knee')], d[k + '_o'][p.j(sg + '_foot')]; x, y = W2(kn); fx, fy = W2(ft); t = math.atan2(fy - y, fx - x); base.append((kn[1] - .062, x, y)); s.press.append([x, y, .15, .13, t, .035]); s.press.append([(x * .35 + fx * .65), (y * .35 + fy * .65), .26, .075, t, .018])
    new = 'uni' in (c.get('pair', 'two0.npz') or '')
    if new:
        import uniform2, soldiers2; H = {k + '_V': d[k + '_V'] for k in ('south', 'north')}; gr = uniform2.Ground(p, H); loc = lambda Q: ((Q[:, 0] - mx) * ca + (Q[:, 1] - my) * sa, (Q[:, 0] - mx) * sa - (Q[:, 1] - my) * ca); f = lambda Q: gr(*loc(Q)); seg = [(np.array(W2(gr.at[2 * i])), np.array(W2(gr.at[2 * i + 1]))) for i in range(4)]; dz = float(np.mean([s.H(*W2(q)) - q[1] for q in gr.at])) + c.get('lift', 0.); s.press = [[*q[:4], q[4], q[5]] for q in s.press]; s.kneel = (f, seg, dz)
    if not c.get('old'): R_ = c.get('R', 13.); s.cut = R_ - .15; (overhead(s, eye, lens, s.w, c.get('aspect', 2.388), c.get('px', 1.25), c.get('ground')) if c.get('above') else s.earthwork(eye, at, lens, s.w, c.get('aspect', 2.388), R=R_, px=c.get('px', 1.3), look=c.get('look'))); s.H = s.Hs; s.litter(tuple(c.get('litter', (60000, 15000, 1000, 70, 300, 170))), clear=[(*W2((0, 0, 0)), .50)])
    if c.get('pair', 'two0.npz'):
        P0 = s.press; s.press = [] if c.get('old') else s.press; dz = float(np.mean([s.H(x, y) - h for h, x, y in base])) - c.get('settle', .030 if c.get('old') else .012); s.press = P0; dz = s.kneel[2] - c.get('settle', .010) if new else dz; M = Matrix.Translation((0, 0, dz)) @ M; s.log('men stand at', round(dz, 3)); s.men2 = soldiers2.pair_of(R0 + '/work/pair/' + c['pair'], M)[0] if new else soldiers.pair_of(R0 + '/work/pair/' + c.get('pair', 'two0.npz'), M)
    if c.get('stand'): import soldiers2; f_, x_, y_, w_ = c['stand']; Ms = Matrix.Translation((x_, y_, s.H(x_, y_) + c.get('lift', 0.))) @ Matrix.Rotation(rad(w_), 4, 'Z'); [setattr(soldiers2, k_, tuple(v_) if isinstance(v_, list) else v_) for k_, v_ in c.get('cloth', {}).items()]; s.men2 = soldiers2.pair_of(R0 + '/work/pair/' + f_, Ms, fine=0)[0]; s.log('men stand on', round(s.H(x_, y_), 3))
    if c.get('bags'): bagline(s, **c['bags'])
    hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); da = s.fov(lens) / s.w * c.get('px', 1.5); None if c.get('above') else s.ground(eye, hd, s.fov(lens) * .62, .32, 9000., da, max(eye[2], .8), near=c.get('bump', .35)); lv = s.pool(c.get('water', .012), 1.75) if c.get('water') is not None else None; c.get('old') and s.rubble(c.get('crumbs', 9000), (-5.5, 5.5, -4.5, 6.5), clear=[(*W2((0, 0, 0)), .62)], eye=eye)
    for k in c.get('props', []):
        x, y, z, yaw, tx, ty, sc_ = k[1:8]; prop(k[0], Matrix.Translation((x, y, s.H(x, y) + z)) @ lie(s, x, y, .30 * sc_) @ Matrix.Rotation(rad(yaw), 4, 'Z') @ Matrix.Rotation(rad(tx), 4, 'X') @ Matrix.Rotation(rad(ty), 4, 'Y') @ Matrix.Scale(sc_, 4), k[8] if len(k) > 8 else None, dark=k[9] if len(k) > 9 else .55)
    if c.get('helmet'): x, y, z, yaw, tx, ty = c['helmet']; soldiers.lost_helmet(Matrix.Translation((x, y, s.H(x, y) + z)) @ lie(s, x, y, .16) @ Matrix.Rotation(rad(yaw), 4, 'Z') @ Matrix.Rotation(rad(tx), 4, 'X') @ Matrix.Rotation(rad(ty), 4, 'Y'))
    if c.get('wire'): wire(s, c['wire'])
    for x, y, h, r, i, lean in c.get('trunks', []): o = mesh_obj('trunk', *stump_mesh(i, h, r), charred()); o.matrix_world = Matrix.Translation((x, y, s.H(x, y) - .15)) @ Matrix.Rotation(rad(lean), 4, 'Y') @ Matrix.Rotation(i * 1.7, 4, 'Z')
    for k in c.get('clouds', []): x, y = k['at']; card(k['name'], (x, y, s.H(x, y) + k.get('dz', -.5)), k['h'], eye, tuple(k.get('sun', [1., .72, .45])), tuple(k.get('sky', [.2, .21, .24])), tuple(k.get('albedo', [.5, .47, .44])), k.get('k', 1.), k.get('flip', False))
    for x, y, z, e, col, r in c.get('lamps', []): T.lamp(s.sc, (x, y, z), e, tuple(col), r)
    for k in c.get('keys', []): T.key(s.sc, *k)
    c.get('embers') and floating(s, c['embers'], eye, at); s.daylight(c); s.cam(eye, at, lens, c.get('fstop', 0.), focus=float(np.linalg.norm(np.array(c['focus'], float) - eye)) if c.get('focus') else None); return s, lambda f: None


War.settle = settle
SHOTS = dict(aerial=aerial, pit=pit, wave=wave)

if __name__ == '__main__':
    c = json.loads(sys.argv[sys.argv.index('--') + 1]); t0 = time.time(); s, pose = SHOTS[c['shot']](c); print('built', round(time.time() - t0, 1), 's', flush=True); vol = bool(c.get('smoke') or c.get('volume')); T.settings(s.sc, c.get('w', 960), c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 5), volume=vol, threads=c.get('threads', 0))
    if vol: s.sc.cycles.volume_bounces = c.get('vb', 1)
    if 'border' in c: r = s.sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c['border']
    for f in c.get('frames', range(len(c['suns'])) if c.get('suns') else [0]): c.get('suns') and T.aim_sun(*c['suns'][f]); pose(f); print('frame', f, round(T.shoot(s.sc, c['out'] % f), 1), 's', flush=True)
