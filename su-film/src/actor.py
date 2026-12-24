"""A photographic CG head for Blender (bpy): skin, layered eyes, tear film. Input meshes in metres, y-up."""
import bpy, os, sys, math, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm

Z = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)      # y-up -> Blender z-up, facing -Y


def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial'); return m, t, o


class G:
    """Tiny helper to write shader graphs as expressions."""
    def __init__(s, t): s.t = t
    def new(s, ty, _p=None, **kw):
        n = s.t.nodes.new('ShaderNode' + ty)
        for k, v in (_p or {}).items(): setattr(n, k, v)
        for k, v in kw.items(): s.set(n, k.replace('_', ' '), v)
        return n
    def set(s, n, k, v):
        i = n.inputs[int(k)] if isinstance(k, int) or k.isdigit() else n.inputs[k]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else: i.default_value = v
    def m(s, op, a, b=0., c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.set(n, i, v)
        return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.set(n, 0, f); s.set(n, 6, a); s.set(n, 7, b); return n.outputs[2]
    def ramp(s, x, a, b, c=0., d=1., smooth=True):
        n = s.new('MapRange', {'interpolation_type': 'SMOOTHSTEP' if smooth else 'LINEAR'}); s.set(n, 0, x)
        for i, v in enumerate((a, b, c, d)): s.set(n, i + 1, v)
        return n.outputs[0]
    def attr(s, name): return s.new('Attribute', {'attribute_name': name})
    def img(s, path, data=False, interp='Cubic', ext='EXTEND', vec=None):
        im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        n = s.new('TexImage', {'image': im, 'interpolation': interp, 'extension': ext})
        if vec is not None: s.set(n, 'Vector', vec)
        return n


def mesh_obj(name, V, quads, mat, uv=None, coll=None, smooth=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    k = quads.shape[1]; me.loops.add(len(quads) * k); me.loops.foreach_set('vertex_index', np.asarray(quads, np.int32).ravel())
    me.polygons.add(len(quads)); me.polygons.foreach_set('loop_start', np.arange(0, len(quads) * k, k, dtype=np.int32))
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    me.update(calc_edges=True); me.validate(verbose=False)
    if smooth: me.shade_smooth()
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o


def set_co(o, V): o.data.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); o.data.update()


def set_attr(o, name, x):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(x, np.float32).ravel())


OIL = 1.      # 1 = clean oily skin under a lamp, .3 = a face that has been dusty for days


def skin_material(maps, sss=.0023, uv='UVMap'):
    m, t, out = nodes('skin'); g = G(t); al = g.img(maps + '/albedo.png'); rb = g.img(maps + '/rough_blood_lip.png', True); sp = g.new('SeparateColor'); g.set(sp, 0, rb.outputs[0]); rough, blood, lip = sp.outputs
    flush, cmpr, wet, scalp = (g.attr(n).outputs['Fac'] for n in ('flush', 'compress', 'wet', 'scalp'))
    # crying pushes blood into lids, nose and cheeks
    col = g.mix(g.m('MULTIPLY', flush, blood, clamp=True), al.outputs[0], g.mix(1., al.outputs[0], (.97, .60, .60, 1), 'MULTIPLY'))
    col = g.mix(g.m('MULTIPLY', scalp, .965), col, (.0125, .0115, .0120, 1))      # hair roots shade the scalp
    h = g.img(maps + '/height.png', True); w = g.img(maps + '/wrinkle.png', True)
    mm = lambda n: g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .002)          # map value -> metres
    H = g.m('ADD', mm(h), g.m('MULTIPLY', mm(w), cmpr)); bump = g.new('Bump', Strength=1., Distance=1., Height=H)
    b = g.new('BsdfPrincipled', {'subsurface_method': 'RANDOM_WALK_SKIN'}); g.set(b, 'Base Color', col); g.set(b, 'Subsurface Weight', g.m('SUBTRACT', 1., scalp, clamp=True)); g.set(b, 'Subsurface Radius', (1., .36, .20)); g.set(b, 'Subsurface Scale', sss)
    g.set(b, 'Subsurface IOR', 1.4); g.set(b, 'Subsurface Anisotropy', .8); g.set(b, 'IOR', 1.42); g.set(b, 'Roughness', g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', rough, .55 + .45 * OIL), .30 * (1 - OIL)), g.m('SUBTRACT', 1., g.m('MULTIPLY', wet, .55)))); g.set(b, 'Normal', bump.outputs[0])
    oil = g.ramp(rough, .50, .33); g.set(b, 'Coat Weight', g.m('ADD', g.m('ADD', .05 * OIL, g.m('ADD', g.m('MULTIPLY', oil, .22 * OIL), g.m('MULTIPLY', lip, .30))), g.m('MULTIPLY', wet, .9), clamp=True)); g.set(b, 'Coat Roughness', g.m('MULTIPLY', g.ramp(wet, 0, 1, 1., .15), g.ramp(lip, 0, 1, .20, .13))); g.set(b, 'Coat IOR', 1.38); bare = g.m('SUBTRACT', 1., g.m('MULTIPLY', scalp, .96), clamp=True); g.set(b, 'Coat Weight', g.m('MULTIPLY', b.inputs['Coat Weight'].links[0].from_socket, bare)); g.set(b, 'Specular IOR Level', g.m('MULTIPLY', .5, bare));          # between the roots no light is thrown back
    g.set(b, 'Coat Normal', g.new('Bump', Strength=.55, Distance=1., Height=H).outputs[0])
    t.links.new(b.outputs[0], out.inputs[0]); return m


def wet_material(name='tear', ior=1.336, rough=0., tint=(1, 1, 1, 1), refract=True):
    """Clear water / cornea: refracts for the camera, lets light through to what is underneath."""
    m, t, out = nodes(name); g = G(t); fr = g.new('Fresnel', IOR=ior); gl = g.new('BsdfAnisotropic', Roughness=rough); g.set(gl, 'Color', (1, 1, 1, 1)); tr = g.new('BsdfTransparent', Color=tint)
    inner = tr.outputs[0]
    if refract: rf = g.new('BsdfRefraction', IOR=ior, Roughness=0., Color=tint); lp = g.new('LightPath'); mx = g.new('MixShader'); g.set(mx, 0, g.m('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])); g.set(mx, 1, rf.outputs[0]); g.set(mx, 2, tr.outputs[0]); inner = mx.outputs[0]
    geo = g.new('NewGeometry'); f = g.m('MULTIPLY', fr.outputs[0], g.m('SUBTRACT', 1., geo.outputs['Backfacing'])); mx = g.new('MixShader'); g.set(mx, 0, f); g.set(mx, 1, inner); g.set(mx, 2, gl.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def flesh_material(name, col, rough=.3, sss=.0015, coat=.3, noise=0.):
    m, t, out = nodes(name); g = G(t); b = g.new('BsdfPrincipled', {'subsurface_method': 'RANDOM_WALK'}); c = col + (1,)
    if noise: n = g.new('TexNoise', Scale=noise, Detail=4.); c = g.mix(n.outputs[0], tuple(x * .72 for x in col) + (1,), tuple(min(1, x * 1.18) for x in col) + (1,))
    for k, v in (('Base Color', c), ('Roughness', rough), ('Subsurface Weight', 1.), ('Subsurface Radius', (1., .4, .3)), ('Subsurface Scale', sss), ('Coat Weight', coat), ('Coat Roughness', .05)): g.set(b, k, v)
    t.links.new(b.outputs[0], out.inputs[0]); return m


class Eye:
    """Layered eyeball in its own frame (mm, +Z = gaze): inner sclera/iris bowl and an outer wet cornea."""
    R, RHO, LIMB, IRIS = 14.62, 8.7, 6.25, 5.95
    def __init__(s, side, tex, coll):
        th = np.r_[np.linspace(0, .62, 60), np.linspace(.62, 1.75, 40)[1:]]; ph = np.linspace(0, 2 * np.pi, 129)[:-1]; T, P = np.meshgrid(th, ph, indexing='ij'); nT, nP = T.shape
        cz = math.sqrt(s.R ** 2 - s.LIMB ** 2) - math.sqrt(s.RHO ** 2 - s.LIMB ** 2)
        st, ct = np.sin(T), np.cos(T); rc = cz * ct + np.sqrt(np.maximum(s.RHO ** 2 - (cz * st) ** 2, 0)); k = .45; h = np.clip(.5 + .5 * (rc - s.R) / k, 0, 1); r = s.R * (1 - h) + rc * h + k * h * (1 - h) * .5
        s.outer = np.stack([r * st * np.cos(P), r * st * np.sin(P), r * ct], -1).reshape(-1, 3)
        rr = np.r_[np.linspace(0, 1, 40), 1 + np.linspace(0, 1, 60)[1:]]; Rr, P2 = np.meshgrid(rr, ph, indexing='ij'); s.rr, s.ph = Rr, P2; zi = math.sqrt((s.R - .1) ** 2 - s.IRIS ** 2) - .15; s.zi = zi
        q = lambda a, b: np.array([[i * b + j, (i + 1) * b + j, (i + 1) * b + (j + 1) % b, i * b + (j + 1) % b] for i in range(a - 1) for j in range(b)])
        s.pupil = None; uv = lambda R_, P_: np.stack([.5 + .5 * np.minimum(R_ / 2, 1) * np.cos(P_), .5 + .5 * np.minimum(R_ / 2, 1) * np.sin(P_)], -1).reshape(-1, 2)
        qi, qo = q(len(rr), nP), q(nT, nP); s.inner_o = mesh_obj('eye_in_' + side, s.inner(2.1), qi, tex, uv(Rr, P2)[qi], coll); s.outer_o = mesh_obj('eye_out_' + side, s.outer, qo, bpy.data.materials['cornea'], None, coll)
    def inner(s, pupil):
        """Radial parameter: 0..1 pupil+iris, 1..2 sclera."""
        a = np.clip(s.rr, 0, 1); r = a * s.IRIS; dep = s.zi - .55 * np.clip(1 - np.abs(a - .42) / .58, 0, 1) * 0 + .38 * np.exp(-((r - pupil * 1.35) / 1.1) ** 2) - 1.2 * np.clip((pupil - r) / .25, 0, 1)
        lim = math.asin(s.IRIS / (s.R - .1)); th = lim + np.clip(s.rr - 1, 0, 1) * (1.75 - lim); Rs = s.R - .1
        rad = np.where(s.rr <= 1, r, Rs * np.sin(th)); z = np.where(s.rr <= 1, dep, Rs * np.cos(th)); return np.stack([rad * np.cos(s.ph), rad * np.sin(s.ph), z], -1).reshape(-1, 3)
    def place(s, M, c, pupil=2.1):
        """M: rotation (columns = eye axes, y-up metres frame), c: centre in metres."""
        for o, p in ((s.inner_o, s.inner(pupil)), (s.outer_o, s.outer)): set_co(o, Z(p * .001 @ M.T + c))


def eye_texture(path, res=2048, seed=5, red=.35):
    """Iris and sclera painted in polar layout; radius 0..1 = iris, 1..2 = sclera."""
    import cv2, fields as F
    if os.path.exists(path): return
    print('painting eye', path)
    y, x = np.mgrid[0:res, 0:res].astype(np.float32); x = (x + .5) / res * 2 - 1; y = 1 - (y + .5) / res * 2; r = np.hypot(x, y) * 2; a = np.arctan2(y, x); P = lambda fr, fa, z=0.: np.stack([np.cos(a) * fa, np.sin(a) * fa, r * fr + z], -1).reshape(-1, 3).astype(np.float32)
    n = lambda p, f, o, s: F.fbm(p, f, o, s).reshape(res, res); warp = .05 * n(P(3, 2), 1., 2, 1); fib = np.abs(n(P(.9, 15), 1., 3, seed)); fib2 = n(P(2.2, 38), 1., 2, seed + 1); cry = n(P(5, 5), 1., 3, seed + 2); ss = lambda a_, b_, t: np.clip((t - a_) / (b_ - a_), 0, 1) ** 2 * (3 - 2 * np.clip((t - a_) / (b_ - a_), 0, 1))
    q = r + warp; dark, mid, lit = np.array([.009, .0048, .0032]), np.array([.026, .0125, .0065]), np.array([.066, .031, .0145]); w1 = ss(.95, .62, q)[..., None]; w2 = (np.exp(-((q - .50) / .15) ** 2))[..., None]
    iris = dark * (1 - w1) + mid * w1; iris = iris * (1 - .75 * w2) + lit * .75 * w2; iris = iris * (1 + .85 * (fib - .25) + .35 * fib2)[..., None] * (1 - .45 * ss(.1, .6, cry) * ss(.35, .6, q) * ss(.98, .75, q))[..., None]; iris = np.clip(iris, .002, 1)
    s = np.array([.80, .745, .69]) * (1 + .03 * n(P(6, 6), 1., 3, 9))[..., None]; can = np.abs(np.cos(a)); s = s * (1 - (.10 * ss(1.15, 2, r) * (.4 + can))[..., None] * np.array([.4, 1., 1.]))
    vein = np.zeros((res, res), np.float32); rng = np.random.default_rng(seed)
    def grow(px, py, d, w, L):
        pts = [(px, py)]
        for _ in range(L):
            d += rng.normal(0, .26); px += np.cos(d) * .012; py += np.sin(d) * .012; pts.append((px, py))
            if np.hypot(px, py) * 2 < 1.12: break
            if w > .5 and rng.random() < .07: grow(px, py, d + rng.choice([-.7, .7]), w * .62, L // 2)
        q = (np.array([[(p + 1) / 2 * res, (1 - o) / 2 * res] for p, o in pts]) * 16).astype(np.int32); cv2.polylines(vein, [q.reshape(-1, 1, 2)], False, float(min(1, .35 + .4 * w)), max(1, int(round(w * res / 1100))), cv2.LINE_AA, 4)
    for _ in range(95):
        t = rng.choice([0, np.pi]) + rng.normal(0, .55); rr = rng.uniform(.78, .99); grow(rr * np.cos(t), rr * np.sin(t), t + np.pi + rng.normal(0, .5), rng.uniform(.35, 1.5), int(rng.uniform(15, 50)))
    vein = cv2.GaussianBlur(vein, (0, 0), res / 1500) + .6 * cv2.GaussianBlur(vein, (0, 0), res / 260); s = s * np.exp(-np.clip(vein, 0, 1.4)[..., None] * np.array([.12, 1.15, .95]) * (red + .45)); s = s * np.exp(-red * .30 * (.35 + can ** 2 * ss(1.0, 1.7, r))[..., None] * np.array([.05, .85, .75])); s = s * (1 - .16 * ss(1.02, 1.25, r)[..., None] * (np.abs(n(P(2.2, 2.6), 1., 3, 31)))[..., None] * np.array([.3, .7, 1.2]))
    k = ss(.93, 1.10, r + .02 * n(P(1, 4), 1., 2, 12))[..., None]; c = iris * (1 - k) + s * k; c = c * (1 - .55 * np.exp(-((r - .985) / .055) ** 2))[..., None]
    c = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055); cv2.imwrite(path, (np.clip(c, 0, 1)[..., ::-1] * 65535).astype(np.uint16))


def eye_material(path):
    m, t, out = nodes('eyeball'); g = G(t); im = g.img(path); uv = g.new('TexCoord'); d = g.new('VectorMath', {'operation': 'DISTANCE'}); g.set(d, 0, uv.outputs['UV']); g.set(d, 1, (.5, .5, 0)); r = g.m('MULTIPLY', d.outputs['Value'], 4.); pup = g.attr('pupil').outputs['Fac']
    c = g.mix(g.ramp(r, g.m('SUBTRACT', pup, .02), g.m('ADD', pup, .02)), (.0012, .001, .001, 1), im.outputs[0]); b = g.new('BsdfPrincipled', {'subsurface_method': 'RANDOM_WALK'})
    for k, v in (('Base Color', c), ('Roughness', .55), ('Specular IOR Level', .15), ('Subsurface Weight', g.ramp(r, .95, 1.1, 0., .85)), ('Subsurface Radius', (1., .55, .42)), ('Subsurface Scale', .0016)): g.set(b, k, v)
    t.links.new(b.outputs[0], out.inputs[0]); return m


def kabsch(A, B):
    a, b = A.mean(0), B.mean(0); U, _, Vt = np.linalg.svd((A - a).T @ (B - b)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; return R, b - R @ a


class Head:
    def __init__(s, base, maps, coll=None, eye_red=.35, level=2):
        d = np.load(base); s.V0 = d['V'].astype(np.float64); Q, uv, tile = d['quads'], d['uv'], d['tile']; s.g = dict(zip(d['names'], d['groups'])); s.coll = coll
        sk = tile == 1001; q, u, M = Q[sk], uv[sk], None
        for _ in range(level): A, q, u, _p = hm.subdivide(q, len(s.V0) if M is None else M.shape[0], u); M = A if M is None else A @ M
        s.q, s.u, s.ids = hm.compact(q, u, np.ones(len(q), bool)); s.M = M[s.ids].tocsr(); s.back = np.full(M.shape[0], -1); s.back[s.ids] = np.arange(len(s.ids)); s.S0 = s.M @ s.V0; s.N0 = hm.normals(s.S0, s.q)
        s.skin = mesh_obj('skin', Z(s.S0), s.q, skin_material(maps), s.u, coll); s.area0 = s._area(s.S0)
        for n in ('flush', 'compress', 'wet', 'scalp'): set_attr(s.skin, n, np.zeros(len(s.S0)))
        # mouth interior
        s.bite = [(np.nonzero(s.g['upper_teeth_and_gums'] > .5)[0], np.array([0, -.0021, .0014])), (np.nonzero(s.g['lower_teeth_and_gums'] > .5)[0], np.array([0, -.0002, .0008]))]
        s.mouth = []
        for tl, nm, mat in ((1006, 'teeth', None), (1007, 'tongue', flesh_material('tongue', (.42, .13, .12), .35, .002, .5, 300.))):
            qq, uu, ids = hm.compact(Q[tile == tl], uv[tile == tl], np.ones((tile == tl).sum(), bool)); A, q2, u2, pf = hm.subdivide(qq, len(ids), uu); o = mesh_obj(nm, Z(A @ s.V0[ids]), q2, mat, u2, coll); s.mouth.append((o, A, ids))
            if nm == 'teeth':
                gum = (A @ s.g['gums'][ids]) ; o.data.materials.append(flesh_material('enamel', (.74, .66, .52), .22, .0012, .6)); o.data.materials.append(flesh_material('gums', (.50, .17, .15), .32, .0015, .6)); o.data.polygons.foreach_set('material_index', (gum[q2].mean(1) > .5).astype(np.int32))
        wet_material('cornea', 1.376); wet_material('tear', 1.336); tp = maps + '/eye.png'; eye_texture(tp, red=eye_red); em = eye_material(tp); s.eyes = {}
        for sd in ('left', 'right'):
            k = (s.g[sd + '_eye'] > .5) & (s.g['eye_exteriors'] > .5) & (s.g['corneas'] < .5) if 'corneas' in s.g else (s.g[sd + '_eye'] > .5) & (s.g['eye_exteriors'] > .5); p = s.V0[k]; x = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0][:3]
            ir = s.V0[(s.g[sd + '_eye'] > .5) & (s.g['irises'] > .5)].mean(0) - x; f = ir / np.linalg.norm(ir); r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); s.eyes[sd] = dict(k=np.nonzero(k)[0], c=x, F=np.stack([r, np.cross(f, r), f], 1), e=Eye(sd, em, coll))
            set_attr(s.eyes[sd]['e'].inner_o, 'pupil', np.full(len(s.eyes[sd]['e'].inner(2.)), .35))
    def _area(s, S):
        a, b, c, d = (S[s.q[:, i]] for i in range(4)); f = .5 * np.linalg.norm(np.cross(c - a, d - b), axis=1); v = np.zeros(len(S))
        for i in range(4): np.add.at(v, s.q[:, i], f)
        return v
    def update(s, V, flush=0., wet=None, pupil=2.1, gain=2.2):
        s.S = s.M @ V; s.N = hm.normals(s.S, s.q); set_co(s.skin, Z(s.S)); c = np.clip(1 - s._area(s.S) / np.maximum(s.area0, 1e-12), 0, .5) * gain; set_attr(s.skin, 'compress', c); set_attr(s.skin, 'flush', np.full(len(s.S), flush)); set_attr(s.skin, 'wet', np.zeros(len(s.S)) if wet is None else wet)
        W = V.copy()          # upper teeth show a little below the lip line, as they do in life
        for k, off in s.bite: R, _t = kabsch(s.V0[k], V[k]); W[k] = W[k] + R @ off
        for o, A, ids in s.mouth: set_co(o, Z(A @ W[ids]))
        for e in s.eyes.values(): R, t = kabsch(s.V0[e['k']], V[e['k']]); e['M'], e['pos'] = R @ e['F'], R @ e['c'] + t; e['e'].place(e['M'], e['pos'], pupil); set_attr(e['e'].inner_o, 'pupil', np.full(len(e['e'].inner_o.data.vertices), pupil / Eye.IRIS))
