"""Puts the simulated man into a Blender scene."""
import bpy, os, sys, json, math, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes, mesh_obj, set_co, set_attr, Z
import inkman, acts, subdiv, dress, fields as F
from body import rot, ex, ey, ez

POLY = os.environ.get('POLY', '/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/models/')


def wool(name='wool', col=(.0040, .0043, .0054), dust=True):
    """Felted black wool: matte, faint nap, a cooler sheen at grazing angles, pale dust where it has settled."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap'); mp = g.new('Mapping'); g.set(mp, 'Vector', uv.outputs[0]); mp.inputs['Scale'].default_value = (420, 420, 420); w = g.new('TexWave', {'wave_type': 'BANDS', 'bands_direction': 'DIAGONAL'}, Scale=.5, Distortion=2.2, Detail=3.); g.set(w, 'Vector', mp.outputs[0]); m2 = g.new('Mapping'); g.set(m2, 'Vector', uv.outputs[0]); m2.inputs['Scale'].default_value = (60, 60, 60); n = g.new('TexNoise', Scale=9., Detail=6., Roughness=.7); g.set(n, 'Vector', m2.outputs[0]); b = g.new('TexNoise', Scale=.10, Detail=4.); g.set(b, 'Vector', m2.outputs[0])
    h = g.m('ADD', g.m('MULTIPLY', w.outputs['Color'], .35), g.m('MULTIPLY', n.outputs[0], .9)); hd = g.attr('hem').outputs['Fac']; sm = g.m('SUBTRACT', 1., g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', hd, .0262)), .0004, .0022)); h = g.m('SUBTRACT', h, g.m('MULTIPLY', sm, 1.6)); bp = g.new('Bump', Strength=.45, Distance=.0012, Height=h); c = g.mix(g.ramp(b.outputs[0], .35, .7), (*col, 1), (*[x * 2.2 for x in col], 1)); c = g.mix(g.ramp(n.outputs[0], .45, .8, 0, .5), c, (*[x * 3.4 for x in col], 1))
    if dust: d = g.attr('dust').outputs['Fac']; k = g.m('MULTIPLY', g.ramp(g.m('ADD', d, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), 1.1)), .32, .62), g.ramp(d, .02, .2)); c = g.mix(k, c, (.42, .40, .36, 1))
    p = g.new('BsdfPrincipled', Roughness=.92); g.set(p, 'Base Color', c); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Specular IOR Level', .22); g.set(p, 'Sheen Weight', .30); g.set(p, 'Sheen Roughness', .42); g.set(p, 'Sheen Tint', (.55, .60, .75, 1)); t.links.new(p.outputs[0], out.inputs[0]); return m


ss_ = lambda q: np.clip(q * 1.2, -.8, 1.2)


def plain(name, col, rough=.5, spec=.4, coat=0., sheen=0.):
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); n = g.new('TexNoise', Scale=60., Detail=6.); g.set(n, 'Vector', tc.outputs['Object']); bp = g.new('Bump', Strength=.35, Distance=.002, Height=n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=rough); g.set(p, 'Base Color', (*col, 1)); g.set(p, 'Specular IOR Level', spec); g.set(p, 'Coat Weight', coat); g.set(p, 'Sheen Weight', sheen); g.set(p, 'Sheen Roughness', .4); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def void(): m, t, out = nodes('void'); g = G(t); d = g.new('BsdfDiffuse'); g.set(d, 'Color', (.0004, .0004, .0005, 1)); t.links.new(d.outputs[0], out.inputs[0]); return m


class View:
    """The man as Blender objects; call set() for every frame."""
    def __init__(s, man, place=Matrix.Identity(4), sub=1, dust=None, fuzz=0, seed=1, lantern='left', power=1.):
        s.man, s.p = man, man.p; s.M = bpy.data.objects.new('man', None); bpy.context.scene.collection.objects.link(s.M); s.M.matrix_world = place; T = man.T; s.sh = subdiv.Shell(T, man.info['cuv'], len(man.X0), sub); d = s.sh.rim_distance(s.sh.S @ man.rest, .06); d = np.where(np.isfinite(d), d, 1.); s.sh.th = .0040 + .0034 * (1 - inkman.ss(.024, .031, d)) * inkman.ss(0, .005, d); s.cl = mesh_obj('cloak', Z(s.sh(man.X0)[0]), s.sh.F, wool(), s.sh.uv.reshape(-1, 2)); s.cl.parent = s.M; set_attr(s.cl, 'hem', np.r_[d, d])
        q = s.p.quads; names = s.p.names; own = s.p.w.argmax(0); isl = np.array([('leg' in names[j] or 'knee' in names[j] or 'hips' in names[j] or 'spine' in names[j] or 'foot' in names[j] or 'toe' in names[j]) for j in own]); isa = np.array([('arm' in names[j] or 'elbow' in names[j] or 'shoulder' in names[j]) for j in own]); ish = np.array(['hand' in names[j] for j in own]); s.parts = []
        for nm, sel, mat, puff in (('legs', isl, plain('trousers', (.0070, .0070, .0078), .9, .18, sheen=.25), .010), ('arms', isa, plain('sleeve', (.0070, .0070, .0078), .9, .18, sheen=.25), .012), ('gloves', ish, plain('glove', (.012, .011, .0105), .52, .45), .0022)):
            f = q[sel[q].any(1) & ~s.p.isHead[q].any(1)]; ids = np.unique(f); inv = np.full(len(s.p.V), -1); inv[ids] = np.arange(len(ids)); o = mesh_obj(nm, Z(s.p.V[ids]), inv[f], mat); o.parent = s.M; s.parts.append((o, ids, inv[f], puff))
        s.dr = dress.Dress(s.p); s.under = mesh_obj('under', Z(s.dr(*s.p.fk({}, np.zeros(3)))[0]) if False else np.zeros((s.dr.F.max() + 1, 3)), s.dr.F, plain('undercloth', (.0070, .0070, .0078), .9, .18, sheen=.25)); s.under.parent = s.M; V0 = s.p.V; q = F.fbm(np.ascontiguousarray(V0 * [1, .55, 1], np.float64), 9., 4, 7, .5); y = V0[:, 1]; s.loose = np.where(y > 1.02, 1., .35) * (.012 * ss_(q) + .010); s.head = mesh_obj('void', np.zeros((0, 3)), np.zeros((0, 4), int), void()) if False else None; bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20); s.head = bpy.context.object; s.head.name = 'void'; s.head.data.materials.append(void()); s.head.parent = s.M
        s.boots(); s.lan = None
        if lantern: s.lantern(lantern, power)
        s.dust = dust; s.fz = None
        if fuzz: s.nap(fuzz, seed)
    def boots(s):
        s.bt = []; P = POLY + 'rubber_boots/rubber_boots.blend'
        with bpy.data.libraries.load(P) as (a, b): b.objects = [n for n in a.objects if n in ('rubber_boots_l_LOD0', 'rubber_boots_r_LOD0')]
        mat = plain('boot', (.010, .010, .011), .34, .5, .15)
        for o in b.objects:
            bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; toe = V[V[:, 2] < .06]; flip = 1 if abs(toe[:, 1].max()) > abs(toe[:, 1].min()) else 1; W = np.stack([V[:, 0], V[:, 2], -V[:, 1]], -1); lo = W[:, 1] < .05; fw = W[lo][:, 2]; heel = W[W[:, 1] > .3][:, 2].mean(); W = W * [-1, 1, -1] if abs(fw.max() - heel) < abs(fw.min() - heel) else W; o.matrix_world = Matrix.Identity(4); o.parent = s.M; me.materials.clear(); me.materials.append(mat); s.bt.append([o, W])
        s.bt.sort(key=lambda b: 0)
    def lantern(s, side, power):
        s.side = side; k = 'Lantern_01'; P = f'{POLY}{k}/{k}.blend'
        with bpy.data.libraries.load(P) as (a, b): b.objects = [n for n in a.objects]
        s.lan = bpy.data.objects.new('lantern', None); bpy.context.scene.collection.objects.link(s.lan); s.lan.parent = s.M
        for o in b.objects: bpy.context.scene.collection.objects.link(o); o.parent = s.lan
        gl = next(o for o in b.objects if 'glass' in o.name); m, t, out = nodes('chimney'); g = G(t); a = g.new('BsdfPrincipled', Roughness=.04); g.set(a, 'Base Color', (1, 1, 1, 1)); g.set(a, 'Transmission Weight', 1.); g.set(a, 'IOR', 1.45); tr = g.new('BsdfTransparent'); lp = g.new('LightPath'); mx = g.new('MixShader'); g.set(mx, 0, g.m('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])); g.set(mx, 1, a.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); gl.data.materials.clear(); gl.data.materials.append(m)
        n = 28; h = np.linspace(0, 1, n); r = .0062 * np.sin(np.pi * h ** .62) ** 1.1 * (1 - .35 * h); a = np.linspace(0, 2 * np.pi, 20, endpoint=False); V = np.stack([np.outer(r, np.cos(a)), np.outer(r, np.sin(a)) * .62, np.repeat(h[:, None] * .034, 20, 1)], -1).reshape(-1, 3) + [0, 0, .083]; F = np.array([[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(n - 1) for j in range(20)]); m, t, out = nodes('flame'); g = G(t); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['Object']); z = g.ramp(sp.outputs[2], .083, .112); c = g.mix(z, (1., .33, .06, 1), (1., .62, .24, 1)); e = g.new('Emission'); g.set(e, 'Color', c); g.set(e, 'Strength', g.m('MULTIPLY', g.ramp(sp.outputs[2], .083, .096, .15, 1.), 90. * power)); t.links.new(e.outputs[0], out.inputs[0]); fl = mesh_obj('flame', V, F, m); fl.parent = s.lan; fl.visible_shadow = False; s.flame = fl
        l = bpy.data.lights.new('lan', 'POINT'); l.energy, l.color, l.shadow_soft_size = 16. * power, (1, .50, .19), .012; s.lamp = bpy.data.objects.new('lan', l); s.lamp.location = (0, 0, .099); s.lamp.parent = s.lan; bpy.context.scene.collection.objects.link(s.lamp); s.lamp.visible_camera = False
    def nap(s, n, seed):
        """Short wool hairs over the cloak: they catch the light along every edge."""
        rng = np.random.default_rng(seed); T = s.man.T; R = s.man.rest; A = np.linalg.norm(np.cross(R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]), axis=1); i = rng.choice(len(T), n, p=A / A.sum()); b = rng.dirichlet((1, 1, 1), n); L = np.clip(.0042 * np.exp(rng.normal(0, .55, n)), .0012, .016); d = rng.normal(0, 1, (n, 3)); s.fz = dict(i=i, b=b, L=L, d=d, side=np.where(rng.random(n) < .85, 1., -1.)); m, t, out = nodes('nap'); g = G(t); h = g.new('BsdfPrincipled', Roughness=.6); g.set(h, 'Base Color', (.012, .012, .015, 1)); t.links.new(h.outputs[0], out.inputs[0]); import paperworld as W; k = 5; s.fz['c'] = W.Curves('nap', np.zeros((n, k, 3)), np.linspace(1, .35, k)[None] * .000085 * np.ones((n, 1)), m); s.fz['c'].o.parent = s.M
    def set(s, X, G_, o_, swing=(0., 0.)):
        """X: cloak vertices (his frame, y up); G_, o_: joint frames; swing: lantern angles (forward, side) in radians."""
        set_co(s.cl, Z(s.sh(X)[0])); p = s.p; V = p.verts(G_, o_)
        for o, ids, f, puff in s.parts:
            import headmesh as hm; v = V[ids]; N = hm.normals(v, f); set_co(o, Z(v + N * (puff + (0 if puff < .005 else s.loose[ids]))[..., None] if puff >= .005 else v + N * puff))
        set_co(s.under, Z(s.dr(G_, o_)[0])); c = o_[p.j('head')] + G_[p.j('head')] @ np.array([0, .062, .012]); M = np.eye(4); M[:3, :3] = np.stack([Z(G_[p.j('head')] @ e) for e in (ex, -ez, ey)], 1) @ np.diag([.088, .100, .128]); M[:3, 3] = Z(c); s.head.matrix_local = Matrix(M.tolist())
        for (o, W), sd in zip(s.bt, ('left', 'right')):
            k, f, tb = p.j(sd + '_knee'), p.j(sd + '_foot'), p.j(sd + '_toe_base'); J = p.J; R0 = J[f] - J[k]; base = np.array([J[f][0], 0., J[f][2] + .062]); Y = W * [1, 1, 1] + base; ang = np.arctan2(J[tb][0] - J[f][0], J[tb][2] - J[f][2]); Y = (W @ rot(ey, np.degrees(ang) + 1e-6).T) + base; a = inkman.ss(.075, .20, W[:, 1])[:, None]; b = inkman.ss(.045, .10, W[:, 2] - .0)[:, None]; sh = (Y - J[k]) @ G_[k].T + o_[k]; ft = (Y - J[f]) @ G_[f].T + o_[f]; tt = (Y - J[tb]) @ G_[tb].T + o_[tb]; ft = ft * (1 - b * .8) + tt * b * .8; set_co(o, Z(ft * (1 - a) + sh * a))
        if s.lan:
            sd = s.side; g = (o_[p.j(sd + '_hand_middle_1')] * .42 + o_[p.j(sd + '_hand_middle_2')] * .58) + G_[p.j(sd + '_hand')] @ np.array([0, -.012, .0]); f = G_[0] @ ez; yaw = math.atan2(f[0], f[2]); R = rot(ey, math.degrees(yaw) + 90 + 1e-6) @ rot(ex, math.degrees(swing[0]) + 1e-6) @ rot(ez, math.degrees(swing[1]) + 1e-6); A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T; Zm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]); Rb = Zm @ R @ Zm.T; M = np.eye(4); M[:3, :3] = Rb; M[:3, 3] = Z(g) + Rb @ np.array([0, 0, -.290]); s.lan.matrix_local = Matrix(M.tolist())
        if s.dust is not None: q = s.sh.S @ s.dust; set_attr(s.cl, 'dust', np.r_[q, q * 0])
        if s.fz: q = s.fz; T = s.man.T[q['i']]; P = np.einsum('nk,nkj->nj', q['b'], X[T]); n = inkman.nrm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])) * q['side'][:, None]; d = inkman.nrm(n * .75 + q['d'] * .55); u = np.linspace(0, 1, 5)[None, :, None]; C = P[:, None] + n[:, None] * .0020 + (d[:, None] * u + (q['d'] * [.3, .3, .3])[:, None] * u ** 2 * .5 - np.array([0, .25, 0]) * u ** 2) * q['L'][:, None, None]; q['c'].set(Z(C))
    def lamp_pos(s): bpy.context.view_layer.update(); return s.lamp.matrix_world.translation.copy()
