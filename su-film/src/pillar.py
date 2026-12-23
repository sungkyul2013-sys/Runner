"""The pencil seen from the land: a blunt graphite point a man could stand under, cedar above it, hexagon and paint lost in cloud."""
import bpy, os, sys, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fields as F
from actor import G, nodes, mesh_obj

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def graphite(name='graphite'):
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord').outputs['Object']
    def n(sx, sy, sz, sc, det, r=.6): a = g.new('Mapping'); g.set(a, 'Vector', tc); a.inputs['Scale'].default_value = (sx, sy, sz); q = g.new('TexNoise', Scale=sc, Detail=det, Roughness=r); g.set(q, 'Vector', a.outputs[0]); return q.outputs[0]
    lay, fine, blot = n(.35, .35, 2.2, 2., 7.), n(3., 3., 9., 2.5, 6., .7), n(.5, .5, .3, 1.2, 4.); h = g.m('ADD', g.m('MULTIPLY', lay, 1.2), g.m('MULTIPLY', fine, .5)); bp = g.new('Bump', Strength=.7, Distance=.05, Height=h); c = g.mix(g.ramp(lay, .35, .68), (.018, .0185, .021, 1), (.075, .077, .083, 1)); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Metallic', .55); g.set(p, 'Roughness', g.ramp(fine, .30, .72, .24, .58)); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Anisotropic', .4); t.links.new(p.outputs[0], out.inputs[0]); return m


def cedar():
    m, t, out = nodes('cedar'); g = G(t); tc = g.new('TexCoord').outputs['Object']; a = g.new('Mapping'); g.set(a, 'Vector', tc); a.inputs['Scale'].default_value = (.8, .8, .06); n = g.new('TexNoise', Scale=1.6, Detail=8., Roughness=.65); g.set(n, 'Vector', a.outputs[0]); b = g.new('Mapping'); g.set(b, 'Vector', tc); b.inputs['Scale'].default_value = (5., 5., .22); q = g.new('TexNoise', Scale=1.5, Detail=5.); g.set(q, 'Vector', b.outputs[0]); h = g.m('ADD', n.outputs[0], g.m('MULTIPLY', q.outputs[0], .7)); c = g.mix(g.ramp(h, .6, 1.1), (.20, .085, .040, 1), (.50, .27, .14, 1)); c = g.mix(g.ramp(q.outputs[0], .60, .78, 0, .6), c, (.045, .030, .022, 1)); bp = g.new('Bump', Strength=.8, Distance=.10, Height=h); p = g.new('BsdfPrincipled', Roughness=.72); g.set(p, 'Base Color', c); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def build(tip=1.9, half=11.5, lead=4.4, top=230., seed=2):
    """Origin at the middle of the worn point. tip: radius of the blunt end; lead: core radius; all in metres of land."""
    e = bpy.data.objects.new('pillar', None); bpy.context.scene.collection.objects.link(e); tn = math.tan(math.radians(half)); zl = (lead - tip) / tn; nu, nv = 300, 260
    v = np.linspace(0, 1, nv) ** 1.9; z = np.r_[np.zeros(26), v * zl * 1.02]; r = np.r_[np.linspace(0, tip * .96, 26), tip + v * zl * 1.02 * tn]; z[:26] = -.10 * (1 - (r[:26] / tip) ** 2); a = np.linspace(0, 2 * np.pi, nu, endpoint=False); R, A = np.meshgrid(r, a, indexing='ij'); Zz = np.repeat(z[:, None], nu, 1); P = np.stack([R * np.cos(A), R * np.sin(A), Zz], -1); q = P.reshape(-1, 3)
    facet = .5 * tip * ss(.2, 1., np.cos(A - 1.1)) * np.exp(-Zz / 1.6); n1 = F.fbm(q * [1, 1, .35], .55, 4, seed, .55).reshape(R.shape); n2 = F.fbm(q * [1, 1, 2.2], 2.1, 4, seed + 1, .6).reshape(R.shape); lyr = F.fbm(np.c_[q[:, 2] * 2.6 + .6 * q[:, 0], q[:, 1] * .3, q[:, 0] * .2], 1.2, 3, seed + 2).reshape(R.shape); k = ss(0, .35 * tip, R); d = (.16 * n1 + .055 * n2 + .10 * np.sign(lyr) * np.abs(lyr) ** .5) * k; P[..., 0] += np.cos(A) * d; P[..., 1] += np.sin(A) * d; P[..., 2] += facet + .05 * n2 + .07 * n1; i = np.arange(P[..., 0].size).reshape(R.shape); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); o = mesh_obj('lead', P.reshape(-1, 3), f, graphite()); o.parent = e
    nz = 200; z = zl + np.linspace(0, 1, nz) ** 1.4 * (top - zl); hexr = 14.; R = lead + .10 + (z - zl) * tn; a = np.linspace(0, 2 * np.pi, 360, endpoint=False); Rr, A = np.meshgrid(R, a, indexing='ij'); Zz = np.repeat(z[:, None], 360, 1); hx = hexr / np.cos((A + np.pi / 6) % (np.pi / 3) - np.pi / 6); q = np.stack([Rr * np.cos(A), Rr * np.sin(A), Zz], -1); n = F.fbm(q.reshape(-1, 3) * [1, 1, .05], .9, 4, seed + 5).reshape(Rr.shape); cut = F.fbm(np.stack([np.cos(A) * 3, np.sin(A) * 3, Zz * .015], -1).reshape(-1, 3), 1.1, 3, seed + 6).reshape(Rr.shape); rr = np.minimum(Rr + .16 * n + .5 * cut * ss(0, 20, Zz - zl), hx); rim = np.exp(-np.maximum(Zz - zl, 0) / .5) * .35; q[..., 0], q[..., 1] = (rr + rim * (n > 0)) * np.cos(A), (rr + rim * (n > 0)) * np.sin(A); i = np.arange(Rr.size).reshape(Rr.shape); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); o = mesh_obj('wood', q.reshape(-1, 3), f, cedar()); o.parent = e; return e


def flakes(rng, n, box, size=(.05, .7), mat=None):
    """Black powder in the air: thin torn plates. Returns base positions, object-space plates and the object."""
    k = 7; th = np.arange(k) / k * 2 * np.pi; s = np.clip(size[0] * np.exp(rng.normal(0, size[1], n)), .008, .32); r = rng.uniform(.45, 1.1, (n, k)); from scipy.spatial.transform import Rotation as Rn; V = np.stack([np.cos(th)[None] * r, np.sin(th)[None] * r * rng.uniform(.4, 1, (n, 1)), rng.normal(0, .10, (n, k))], -1) * s[:, None, None]; V = np.concatenate([V, V * .9 + [0, 0, 0] + np.array([0, 0, 1.]) * (s * .10)[:, None, None]], 1); f = np.array([list(range(k))[::-1]]); C = np.asarray(box[0]) + rng.random((n, 3)) * (np.asarray(box[1]) - np.asarray(box[0])); T = np.array([(0, i, i + 1) for i in range(1, k - 1)]); T2 = np.r_[T[:, ::-1], T + k, np.array([(i, (i + 1) % k, (i + 1) % k + k) for i in range(k)]), np.array([(i, (i + 1) % k + k, i + k) for i in range(k)])]; o = mesh_obj('flakes', (V + C[:, None]).reshape(-1, 3), (T2[None] + 2 * k * np.arange(n)[:, None, None]).reshape(-1, 3), mat or graphite('flake'), smooth=False); return dict(o=o, V=V, C=C, s=s, ax=rng.normal(0, 1, (n, 3)), w=rng.uniform(.4, 2.2, n) * rng.choice([-1, 1], n), ph=rng.uniform(0, 6.3, n), box=box)


def fall(fl, t, wind=(.35, .1, 0), sway=.35):
    """Position of every flake after t seconds; leaving the box below brings it back on top."""
    from scipy.spatial.transform import Rotation as Rn; from actor import set_co
    lo, hi = np.asarray(fl['box'][0], float), np.asarray(fl['box'][1], float); v = .55 + 1.5 * np.sqrt(fl['s'] / .1); C = fl['C'] + np.asarray(wind)[None] * t; C[:, 2] -= v * t; C[:, 0] += sway * np.sin(1.7 * t + fl['ph']); C[:, 1] += sway * np.cos(1.3 * t + fl['ph'] * 1.7); C = lo + (C - lo) % (hi - lo); ax = fl['ax'] / np.linalg.norm(fl['ax'], axis=1, keepdims=True); Q = Rn.from_rotvec(ax * (fl['w'] * t + fl['ph'])[:, None]).as_matrix(); set_co(fl['o'], (np.einsum('nij,nkj->nki', Q, fl['V']) + C[:, None]).reshape(-1, 3))


def earth(name='earth'):
    """Crumbs of real soil at the scale of houses: dark, wet inside, sparkling with grains of quartz."""
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord').outputs['Object']
    def n(sc, det, r=.6): q = g.new('TexNoise', Scale=sc, Detail=det, Roughness=r); g.set(q, 'Vector', tc); return q.outputs[0]
    a, b, c = n(2.2, 8., .65), n(9., 6., .7), n(34., 4., .7); v = g.new('TexVoronoi', Scale=26.); g.set(v, 'Vector', tc); gr = g.m('MULTIPLY', g.ramp(v.outputs['Distance'], .11, .04), g.ramp(v.outputs['Color'], .55, .62)); col = g.mix(g.ramp(a, .34, .68), (.040, .029, .021, 1), (.190, .130, .088, 1)); col = g.mix(g.ramp(b, .55, .8, 0, .6), col, (.30, .215, .15, 1)); col = g.mix(g.m('MULTIPLY', gr, .18), col, (.42, .37, .30, 1)); bp = g.new('Bump', Strength=.9, Distance=.03, Height=g.m('ADD', g.m('ADD', g.m('MULTIPLY', a, .8), g.m('MULTIPLY', b, .5)), g.m('ADD', g.m('MULTIPLY', c, .16), g.m('MULTIPLY', gr, .10)))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', col); g.set(p, 'Roughness', g.ramp(gr, 0, 1, .86, .25)); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def rocks(folder, names, mat):
    """Library boulders normalised to a unit radius around their centre; returns meshes to be instanced."""
    out = []
    for k in names:
        with bpy.data.libraries.load(f'{folder}/{k}/{k}.blend') as (a, b): b.objects = [n for n in a.objects]
        o = next(o for o in b.objects if o.type == 'MESH'); me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); c = (V.max(0) + V.min(0)) / 2; V = (V - c) / np.linalg.norm(V - c, axis=1).max(); me.vertices.foreach_set('co', V.ravel()); me.update(); me.materials.clear(); me.materials.append(mat); out.append(me)
    return out
