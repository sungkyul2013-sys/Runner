"""The human half of the film: the hill, the pit, the hands. blender-as-module: python scene3.py -- '{"shot": ...}'"""
import bpy, os, sys, json, math, time, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, stage as T, war, fields as F
from actor import G, nodes, mesh_obj, set_co, set_attr
from scene2 import Set, hdri, A, R0, ss, rad, SUNAZ
TEX = A + '/polyhaven/tex'


def photo(g, tex, k, size, turn=0., data=True, src=None, warp=None):
    """One photographed map laid on the ground from above."""
    p = src or g.attr('at').outputs['Vector']; mp = g.new('Mapping'); g.set(mp, 'Vector', p); mp.inputs['Scale'].default_value = (1 / size,) * 3; mp.inputs['Rotation'].default_value = (0, 0, turn); return g.img(f'{TEX}/{tex}/{k}.jpg', data, 'Linear', 'REPEAT', mp.outputs[0]).outputs[0]


def grey(g, c): b = g.new('RGBToBW'); g.set(b, 0, c); return b.outputs[0]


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


def water():
    m, t, out = nodes('puddle'); g = G(t); tc = g.attr('at').outputs['Vector'] if False else g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=2.2, Detail=3.); g.set(n, 'Vector', tc); b = g.new('Bump', Distance=.004, Strength=.35); g.set(b, 'Height', n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=.025, IOR=1.333); g.set(p, 'Base Color', (.030, .022, .014, 1)); g.set(p, 'Specular IOR Level', .5); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def smoke(at, h, r0, r1, wind, dens=.05, col=(.10, .095, .09), seed=0, glow=0., aniso=.3, wave=.22, power=1.25):
    """A column that rises, widens and leans with the wind. h: height, r0/r1: radius below/above, wind: drift at the top (x, y)."""
    m, t, out = nodes(f'smoke{seed}'); g = G(t); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['Object']); x, y, z = sp.outputs; k = g.m('MAXIMUM', g.m('DIVIDE', z, h), 0.); q = g.m('POWER', k, power); R = g.m('ADD', r0, g.m('MULTIPLY', g.m('POWER', k, .8), r1 - r0)); ax, ay = g.m('SUBTRACT', x, g.m('MULTIPLY', q, wind[0])), g.m('SUBTRACT', y, g.m('MULTIPLY', q, wind[1])); u = g.m('DIVIDE', g.m('SQRT', g.m('ADD', g.m('MULTIPLY', ax, ax), g.m('MULTIPLY', ay, ay))), R)
    cb = g.new('CombineXYZ'); g.set(cb, 0, g.m('DIVIDE', ax, R)); g.set(cb, 1, g.m('DIVIDE', ay, R)); g.set(cb, 2, g.m('DIVIDE', z, g.m('ADD', r0, (r1 - r0) * .55))); mp = g.new('Mapping'); g.set(mp, 'Vector', cb.outputs[0]); mp.inputs['Location'].default_value = (seed * 7.3, seed * 3.1, seed * 5.7); n = g.new('TexNoise', Scale=1. / max(wave, .01) * .30, Detail=9., Roughness=.60, Distortion=.9); g.set(n, 'Vector', mp.outputs[0]); f = g.ramp(g.m('ADD', u, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), 2.6)), 1.02, .42); top = g.ramp(k, 1., .55); d = g.m('MULTIPLY', g.m('MULTIPLY', f, top), g.m('MULTIPLY', dens, g.m('ADD', .35, g.m('POWER', g.m('SUBTRACT', 1., k), 1.5)))); v = g.new('VolumePrincipled', Anisotropy=aniso); g.set(v, 'Color', (*col, 1)); g.set(v, 'Density', d)
    if glow: e = g.m('MULTIPLY', g.ramp(k, .10, .0), glow); g.set(v, 'Emission Strength', g.m('MULTIPLY', e, f)); g.set(v, 'Emission Color', (1., .32, .07, 1))
    t.links.new(v.outputs[0], out.inputs['Volume']); a = np.array([min(0, wind[0]) - r1 * 1.3, min(0, wind[1]) - r1 * 1.3, 0.]); b = np.array([max(0, wind[0]) + r1 * 1.3, max(0, wind[1]) + r1 * 1.3, h]); V = np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[l][2]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]); o = mesh_obj(f'smoke{seed}', V, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), m, smooth=False); o.location = at; return o


def card(name, at, h, eye, sun=(1., .72, .45), sky=(.2, .21, .24), albedo=(.5, .47, .44), k=1., flip=False, turn=0., emit=0., shadow=False):
    """A cloud computed by plume.py, standing in the scene and turned to the camera. h: height in metres."""
    z = np.load(f'{R0}/work/plume/{name}.npz'); a, q, o = z['S'], z['A'], z['O']; ny, nx = o.shape; px = np.zeros((ny, nx, 4), np.float32); e = np.maximum(o, 1e-3); px[..., 0], px[..., 1], px[..., 2], px[..., 3] = a / e, q / e, 0, 1; px = px if not flip else px[:, ::-1]; oo = o if not flip else o[:, ::-1]; px[..., 2] = oo; im = bpy.data.images.new('cloud_' + name, nx, ny, alpha=True, float_buffer=True, is_data=True); im.pixels.foreach_set(px.ravel()); im.pack(); m, t, out = nodes('cloud_' + name); g = G(t); n = g.new('TexImage', {'image': im, 'interpolation': 'Cubic', 'extension': 'CLIP'}); sp = g.new('SeparateColor'); g.set(sp, 0, n.outputs[0])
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
        su = c.get('sun'); k = c.get('sky', sky); hdri(s.sc, k, c.get('sky_e', .8), c.get('turn', SUNAZ.get(k, 0) - su[0] if su else 0.), tint=tuple(c.get('sky_tint', [1, 1, 1]))); su and T.sun(s.sc, *su)
    def H(s, x, y): return float(s.hill.z(np.array([float(x)], np.float32), np.array([float(y)], np.float32))[0])
    def terrain(s, eye, hd, half, r0, r1, da, alt, name='hill', near=1.):
        X, Y, st = S.fan(eye, hd, half, r0, r1, da, alt); h = s.hill; Z = h.z(X, Y); o = S.surface(name, X, Y, Z, hillside(near), h.attrs(X, Y)); a = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel()); s.log('terrain', X.size); return o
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
    s = War(c); eye = np.array(c.get('eye', [14., -165., 95.]), float); at = np.array(c.get('at', [6., 90., 0.]), float); z0 = s.H(0, 0); eye[2] += z0; at[2] += z0; lens = c.get('lens', 24.); hd = math.atan2(at[1] - eye[1], at[0] - eye[0]); half = s.fov(lens) * .60; da = s.fov(lens) / s.w * c.get('px', 1.5); lo = c.get('range', [60., 14000.]); s.terrain(eye, hd, half, lo[0], lo[1], da, eye[2] - z0, near=c.get('bump', 1.)); s.pools(c.get('wet', .45)); s.trees(c.get('stumps', 420), (-190, 230, -140, 420))
    for k in c.get('clouds', []): x, y = k['at']; card(k['name'], (x, y, s.H(x, y) + k.get('dz', -.5)), k['h'], eye, tuple(k.get('sun', [1., .72, .45])), tuple(k.get('sky', [.2, .21, .24])), tuple(k.get('albedo', [.5, .47, .44])), k.get('k', 1.), k.get('flip', False))
    for i, k in enumerate(c.get('smoke', [])): x, y = k['at']; smoke((x, y, s.H(x, y) - .5), k['h'], k['r'][0], k['r'][1], k['wind'], k.get('d', .05), tuple(k.get('col', [.12, .11, .10])), i, k.get('glow', 0.), wave=k.get('wave', .22))
    for x, y, e, r in c.get('fires', []): T.lamp(s.sc, (x, y, s.H(x, y) + 1.2), e, (1., .42, .12), r)
    s.daylight(c); s.cam(eye, at, lens, c.get('fstop', 0.)); return s, lambda f: None


SHOTS = dict(aerial=aerial)

if __name__ == '__main__':
    c = json.loads(sys.argv[sys.argv.index('--') + 1]); t0 = time.time(); s, pose = SHOTS[c['shot']](c); print('built', round(time.time() - t0, 1), 's', flush=True); vol = bool(c.get('smoke') or c.get('volume')); T.settings(s.sc, c.get('w', 960), c.get('spp', 48), c.get('thr', .02), c.get('aspect', 2.388), c.get('bounces', 5), volume=vol, threads=c.get('threads', 0))
    if vol: s.sc.cycles.volume_bounces = c.get('vb', 1)
    for f in c.get('frames', [0]): pose(f); print('frame', f, round(T.shoot(s.sc, c['out'] % f), 1), 's', flush=True)
