"""Puts the simulated man into a Blender scene."""
from scipy.spatial import cKDTree
import bpy, os, sys, json, math, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes, mesh_obj, set_co, set_attr, Z
import inkman, acts, subdiv, dress, fields as F
from body import rot, ex, ey, ez

POLY = os.environ.get('POLY', '/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/models/')


TEX = os.environ.get('TEX', '/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/tex/')


def wool(name='wool', dark=(.0215, .0212, .0232), dust=True, scale=.34, uvn='UVMap', bump=1., low=True):
    """Heavy melton: a photographed coat cloth dyed black long ago. The dye has gone brown where the sun reached it, the hems are
    worn to the thread, the folds are rubbed, lint and paper dust sit in the nap, and the skirt is powdered from walking."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap', {'uv_map': uvn}) if uvn else g.new('TexCoord'); src = uv.outputs[0] if uvn else uv.outputs['Object']; mp = g.new('Mapping'); g.set(mp, 'Vector', src); mp.inputs['Scale'].default_value = (1 / scale,) * 3; pj = {} if uvn else {'projection': 'BOX', 'projection_blend': .25}
    def im(f, data): n = g.img(f'{TEX}caban/{f}.jpg', data, 'Linear', 'REPEAT', mp.outputs[0]); [setattr(n, k, v) for k, v in pj.items()]; return n.outputs[0]
    def nz(sc, de, ro=.6, vec=src, di=0.): n = g.new('TexNoise', Scale=sc, Detail=de, Roughness=ro, Distortion=di); g.set(n, 'Vector', vec); return n.outputs[0]
    ob = g.new('TexCoord').outputs['Object']; geo = g.new('NewGeometry'); d, h, r = im('Diffuse', False), im('Displacement', True), im('Rough', True); bw = g.new('RGBToBW'); g.set(bw, 0, d); hb = g.new('RGBToBW'); g.set(hb, 0, h); k = g.ramp(bw.outputs[0], .02, .42); big, mid, fine = nz(5.5, 6., .62), nz(31., 5., .58), nz(420., 3., .5); D = lambda q: (*[x * q for x in dark], 1); mul = lambda a, b: g.m('MULTIPLY', a, b); add = lambda a, b: g.m('ADD', a, b)
    c = g.mix(k, D(.42), D(1.22)); c = g.mix(g.ramp(big, .40, .72, 0, .75), c, (dark[0] * 2.05, dark[1] * 1.72, dark[2] * 1.34, 1)); c = g.mix(mul(g.ramp(mid, .52, .74), .35), c, D(2.0))
    hd = g.attr('hem').outputs['Fac']; sm = g.m('SUBTRACT', 1., g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', hd, .0262)), .0004, .0022)); dot = g.ramp(g.m('SINE', mul(add(hd, 0.), 0.)), 0., 1.) if False else None; edge = mul(g.ramp(add(hd, mul(g.m('SUBTRACT', mid, .5), .010)), .0085, .0), g.ramp(big, .30, .62, .35, 1.)); c = g.mix(mul(edge, .72), c, (dark[0] * 5.2, dark[1] * 4.9, dark[2] * 4.3, 1))
    rub = mul(g.ramp(add(geo.outputs['Pointiness'], mul(g.m('SUBTRACT', mid, .5), .10)), .515, .575), .42); c = g.mix(rub, c, D(3.1)); vo = g.new('TexVoronoi', Scale=95.); g.set(vo, 'Vector', src); lint = mul(g.ramp(vo.outputs[0], .115, .06), g.ramp(nz(24., 2.), .60, .68)); c = g.mix(mul(lint, .55), c, (.30, .27, .22, 1))
    sp = g.new('SeparateXYZ'); g.set(sp, 0, ob); lo = g.ramp(add(sp.outputs[2], mul(g.m('SUBTRACT', big, .5), .42)), .42, -.06) if low else 0.
    if low:          # paper dust from walking: a fine powder that thins out upward, held by the nap, and a few small dried splashes
        soft = mul(mul(lo, lo), add(.30, mul(g.ramp(fine, .30, .74), add(.35, mul(mid, .7))))); c = g.mix(mul(soft, .34), c, (.40, .36, .29, 1)); vs = g.new('TexVoronoi', Scale=120.); g.set(vs, 'Vector', src); vc = g.new('SeparateXYZ'); g.set(vc, 0, vs.outputs['Color']); drop = mul(g.ramp(vs.outputs[0], add(.05, mul(vc.outputs[0], .20)), .02) if False else g.m('LESS_THAN', vs.outputs[0], mul(vc.outputs[1], .20)), g.m('GREATER_THAN', vc.outputs[0], .83)); c = g.mix(mul(mul(drop, lo), .30), c, (.30, .27, .22, 1))
    hh = add(add(hb.outputs[0], mul(fine, .30)), add(mul(sm, -1.5), mul(edge, -.7))); bp = g.new('Bump', Strength=.95 * bump, Distance=.0017, Height=hh)
    if dust: q = g.attr('dust').outputs['Fac']; e = mul(g.ramp(add(q, mul(g.m('SUBTRACT', big, .5), 1.1)), .32, .62), g.ramp(q, .02, .2)); c = g.mix(e, c, (.42, .36, .27, 1))
    p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', .90); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Specular IOR Level', .16); g.set(p, 'Sheen Weight', .16); g.set(p, 'Sheen Roughness', .42); g.set(p, 'Sheen Tint', (.72, .70, .68, 1)); t.links.new(p.outputs[0], out.inputs[0]); return m


R0_ = inkman.R0
ss_ = lambda q: np.clip(q * 1.2, -.8, 1.2)


def plain(name, col, rough=.5, spec=.4, coat=0., sheen=0.):
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); n = g.new('TexNoise', Scale=60., Detail=6.); g.set(n, 'Vector', tc.outputs['Object']); bp = g.new('Bump', Strength=.35, Distance=.002, Height=n.outputs[0]); p = g.new('BsdfPrincipled', Roughness=rough); g.set(p, 'Base Color', (*col, 1)); g.set(p, 'Specular IOR Level', spec); g.set(p, 'Coat Weight', coat); g.set(p, 'Sheen Weight', sheen); g.set(p, 'Sheen Roughness', .4); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def leather(name='boot', glove=False):
    """Issue boots after a long road: black leather gone grey at the creases and toes, dust in every pore."""
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); ob = tc.outputs['Object']; n = g.new('TexNoise', Scale=26., Detail=8., Roughness=.65); g.set(n, 'Vector', ob); v = g.new('TexVoronoi', Scale=620.); g.set(v, 'Vector', ob); mp = g.new('Mapping'); g.set(mp, 'Vector', ob); mp.inputs['Scale'].default_value = (1, 1, 6.5); cr = g.new('TexNoise', Scale=9., Detail=6., Roughness=.55, Distortion=1.4); g.set(cr, 'Vector', mp.outputs[0]); cz = g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', cr.outputs[0], .5)), .055, .0); sp = g.new('SeparateXYZ'); g.set(sp, 0, ob); low = g.ramp(sp.outputs[2], .16, .0)
    geo = g.new('NewGeometry'); wear = g.ramp(g.m('ADD', geo.outputs['Pointiness'], g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .16)), .515, .60); c = g.mix(g.ramp(n.outputs[0], .3, .75), (.0105, .0088, .0078, 1), (.0230, .0185, .0150, 1)); c = g.mix(g.m('MULTIPLY', wear, .7), c, (.085, .066, .050, 1)); du = g.m('MULTIPLY', g.ramp(g.m('ADD', n.outputs[0], g.m('MULTIPLY', low, 0. if glove else .55)), .55, .98), .10 if glove else .42); c = g.mix(du, c, (.16, .135, .102, 1)); h = g.m('ADD', g.m('ADD', g.m('MULTIPLY', v.outputs[0], .16), g.m('MULTIPLY', cz, -1.)), g.m('MULTIPLY', n.outputs[0], .5)); bp = g.new('Bump', Strength=.8, Distance=.0032, Height=h)
    p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('ADD', .50, g.m('MULTIPLY', g.m('MAXIMUM', du, g.m('MULTIPLY', n.outputs[0], .5)), .38))); g.set(p, 'Specular IOR Level', .22 if glove else .38); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def gauze(col=(.034, .033, .035)):
    """Washed cotton gauze: open crinkled weave, thin enough to glow at the edges."""
    m, t, out = nodes('gauze'); g = G(t); uv = g.new('UVMap', {'uv_map': 'UVMap'}).outputs[0]; ob = g.new('TexCoord').outputs['Object']; w1 = g.new('TexNoise', Scale=42., Detail=4.); g.set(w1, 'Vector', uv); q = g.new('SeparateXYZ'); g.set(q, 0, uv); d = g.m('MULTIPLY', g.m('SUBTRACT', w1.outputs[0], .5), .012); u, v = g.m('ADD', q.outputs[0], d), g.m('ADD', q.outputs[1], g.m('MULTIPLY', d, .7)); a, b = (g.m('SINE', g.m('MULTIPLY', x, 2 * math.pi / .00165)) for x in (u, v)); cr = g.new('TexNoise', Scale=1., Detail=5., Roughness=.6); mp = g.new('Mapping'); g.set(mp, 'Vector', uv); mp.inputs['Scale'].default_value = (150., 26., 1.); g.set(cr, 'Vector', mp.outputs[0]); n = g.new('TexNoise', Scale=16., Detail=6., Roughness=.6); g.set(n, 'Vector', ob); wv = g.m('MULTIPLY', g.m('ADD', a, b), .5)
    c = g.mix(g.ramp(n.outputs[0], .32, .70), (*[x * .62 for x in col], 1), (*[x * 1.35 for x in col], 1)); c = g.mix(1., c, g.mix(g.m('ADD', .5, g.m('MULTIPLY', wv, .5)), (.55, .55, .55, 1), (1.3, 1.3, 1.3, 1)), 'MULTIPLY'); c = g.mix(g.m('MULTIPLY', g.ramp(cr.outputs[0], .52, .70), .35), c, (*[x * 2.0 for x in col], 1)); H = g.m('ADD', g.m('MULTIPLY', cr.outputs[0], .0022), g.m('MULTIPLY', wv, .00016)); bp = g.new('Bump', Strength=1., Distance=1., Height=H); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', .92); g.set(p, 'Specular IOR Level', .15); g.set(p, 'Sheen Weight', .12); g.set(p, 'Sheen Roughness', .5); g.set(p, 'Normal', bp.outputs[0]); tl = g.new('BsdfTranslucent'); g.set(tl, 'Color', c); mx = g.new('MixShader'); g.set(mx, 0, .22); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tl.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def void(): m, t, out = nodes('void'); g = G(t); d = g.new('BsdfDiffuse'); g.set(d, 'Color', (.0004, .0004, .0005, 1)); t.links.new(d.outputs[0], out.inputs[0]); return m


class View:
    """The man as Blender objects; call set() for every frame."""
    def __init__(s, man, place=Matrix.Identity(4), sub=1, dust=None, fuzz=0, seed=1, lantern='left', power=1., clean=False):
        s.man, s.p, s.clean = man, man.p, clean; s.M = bpy.data.objects.new('man', None); bpy.context.scene.collection.objects.link(s.M); s.M.matrix_world = place @ Matrix.Diagonal((1., 1., 1.075, 1.)); T = man.T; kp = man.info['first']; s.sh = subdiv.Shell(T[:kp], man.info['cuv'][:kp], len(man.X0), sub); d = s.sh.rim_distance(s.sh.S @ man.rest, .06); d = np.where(np.isfinite(d), d, 1.); s.sh.th = .0027 + .0026 * (1 - inkman.ss(.024, .031, d)) * inkman.ss(0, .005, d); s.cl = mesh_obj('cloak', Z(s.sh(man.X0)[0]), s.sh.F, wool(low=not clean, dark=tuple(x * (.36 if clean else 1.) for x in (.0215, .0212, .0232))), s.sh.uv.reshape(-1, 2)); s.cl.parent = s.M; set_attr(s.cl, 'hem', np.r_[d, d]); s.mantle(man, sub)
        q = s.p.quads; names = s.p.names; own = s.p.w.argmax(0); isl = np.array([('leg' in names[j] or 'knee' in names[j] or 'hips' in names[j] or 'spine' in names[j] or 'foot' in names[j] or 'toe' in names[j]) for j in own]); isa = np.array([('arm' in names[j] or 'elbow' in names[j] or 'shoulder' in names[j]) for j in own]); ish = np.array(['hand' in names[j] for j in own]); s.parts = []
        for nm, sel, mat, puff in (('coat', isl | isa, wool('coatcloth', (.013, .013, .0155), False, .40, None), .0055), ('gloves', ish, leather('gloveleather', glove=True), .0022)):
            f = q[sel[q].any(1) & ~s.p.isHead[q].any(1)]; ids = np.unique(f); inv = np.full(len(s.p.V), -1); inv[ids] = np.arange(len(ids)); o = mesh_obj(nm, Z(s.p.V[ids]), inv[f], mat); o.parent = s.M; s.parts.append((o, ids, inv[f], puff)); s.even = s.relax(inv[f], len(ids)) if nm == 'coat' else getattr(s, 'even', None)
        s.dr = dress.Dress(s.p); s.under = mesh_obj('under', Z(s.dr(*s.p.fk({}, np.zeros(3)))[0]) if False else np.zeros((s.dr.F.max() + 1, 3)), s.dr.F, wool('undercloth', (.013, .013, .0155), False, .40, None)); s.under.parent = s.M; V0 = s.p.V; q = F.fbm(np.ascontiguousarray(V0 * [1, .55, 1], np.float64), 9., 4, 7, .5); y = V0[:, 1]; s.loose = np.where(y > 1.02, .12, .35) * (.012 * ss_(q) + .010); s.head = mesh_obj('void', np.zeros((0, 3)), np.zeros((0, 4), int), void()) if False else None; bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20); s.head = bpy.context.object; s.head.name = 'void'; s.head.data.materials.append(void()); s.head.parent = s.M
        s.boots(); s.lan = None; s.tn = None
        if lantern: s.lantern(lantern, power)
        s.dust = dust; s.fz = None
        if fuzz: s.nap(fuzz, seed)
    def mantle(s, man, sub):
        """The hooded cape is its own simulated garment; here it only gets thickness, hems and stitching."""
        n = man.info['first']; ids = man.info['cowl']; s.mi, s.mf = ids, man.T[n:] - man.info['nc']; s.msh = subdiv.Shell(s.mf, man.info['cuv'][n:], len(ids), sub); d = s.msh.rim_distance(s.msh.S @ man.rest[ids], .06); d = np.where(np.isfinite(d), d, 1.); s.msh.th = .0030 + .0028 * (1 - inkman.ss(.024, .031, d)) * inkman.ss(0, .005, d); s.mo = mesh_obj('mantle', Z(s.msh(man.X0[ids])[0]), s.msh.F, wool('mantlecloth', low=False, dark=tuple(x * (.36 if getattr(s, 'clean', False) else 1.) for x in (.0215, .0212, .0232))), s.msh.uv.reshape(-1, 2)); s.mo.parent = s.M; set_attr(s.mo, 'hem', np.r_[d, d])
    def wear(s, X, sub=1):
        """The sleeved, belted coat: simulated on its own (tunic.py); X: frames of its vertices."""
        import tunic
        t = s.tn = tunic.Tunic(s.p); s.tX = X; s.tsh = subdiv.Shell(t.T, t.pat['cuv'], len(t.P), sub); d = s.tsh.rim_distance(s.tsh.S @ np.c_[t.P, t.side * .02], .06); d = np.where(np.isfinite(d), d, 1.); s.tsh.th = .0026 + .0024 * (1 - inkman.ss(.024, .031, d)) * inkman.ss(0, .005, d); s.to = mesh_obj('tunic', Z(s.tsh(X[0])[0]), s.tsh.F, wool('tuniccloth', (.0270, .0258, .0262), False, .27, 'UVMap'), s.tsh.uv.reshape(-1, 2)); s.to.parent = s.M; set_attr(s.to, 'hem', np.r_[d, d]); p = s.p; B = tunic.CAPS; s.bone = [(p.j(a), p.j(b)) for a, b, *_ in B]; s.tw = None; nl = 2 * s.dr.NV * s.dr.NU; me = s.under.data; F0 = s.dr.F[(s.dr.F < nl).all(1)]; me.clear_geometry(); me.from_pydata(np.zeros((nl, 3)).tolist(), [], F0.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F0), bool)); me.materials.append(wool('trousers', (.0225, .0215, .0220), False, .40, None)) if not me.materials else None; s.nl = nl
        # belt: worn black leather with a brass frame buckle
        r = (np.abs(t.P[:, 1] - t.BELT) < .012) & (np.abs(t.P[:, 0]) < .32); s.bi = np.nonzero(r)[0]; m = 180; q = np.array([[-.0024, -.019], [.0010, -.0195], [.0026, -.017], [.0030, 0], [.0026, .017], [.0010, .0195], [-.0024, .019]]); s.bq = q; i = np.arange(m * len(q)).reshape(m, -1); j = np.roll(i, -1, 0); F1 = np.stack([i[:, :-1], j[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 4); s.belt = mesh_obj('belt', np.zeros((m * len(q), 3)), F1, leather('beltleather', True)); s.belt.parent = s.M; s.belt.modifiers.new('s', 'SUBSURF').render_levels = 2; bpy.ops.mesh.primitive_torus_add(major_segments=4, minor_segments=10, major_radius=.030, minor_radius=.0024); s.buckle = bpy.context.object; me = s.buckle.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); c, k = np.cos(np.pi / 4), np.sin(np.pi / 4); v = np.c_[v[:, 0] * c - v[:, 1] * k, v[:, 0] * k + v[:, 1] * c, v[:, 2]] * [.92, 1.12, 1]; me.vertices.foreach_set('co', v.ravel()); me.materials.append(plain('brass', (.23, .16, .07), .34, .5)); me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1. if 'Principled BSDF' in me.materials[0].node_tree.nodes else 0.; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); s.buckle.parent = s.M; b = s.buckle.modifiers.new('b', 'BEVEL'); b.width = .004; b.segments = 3
    def set_coat(s, f, G_, o_, tuck, kd, cn, X):
        """Where the coat lies under the cloak it is pressed below it; a sleeve that has come out in front stays out."""
        v = s.tX[min(f, len(s.tX) - 1)].astype(np.float64); t = s.tn; import tunic; C = t.caps(G_, o_); best = np.full(len(v), 9.); ax = np.zeros_like(v)
        for c in C[:14]: a, b = c[:3], c[3:]; d = b - a; q = np.clip(((v - a) @ d) / max(d @ d, 1e-9), 0, 1); w = a + q[:, None] * d; l = np.linalg.norm(v - w, axis=1); k = l < best; best[k] = l[k]; ax[k] = w[k]
        d, i = kd.query(ax, k=1, distance_upper_bound=.13); ok = np.isfinite(d); i = np.where(ok, i, 0); out = ok & (((ax - X[i]) * cn[i]).sum(1) > .0); y = tuck(v, .010, .075); v = np.where(out[:, None], v, y); set_co(s.to, Z(s.tsh(v)[0]))
        P = v[s.bi]; c = P.mean(0); A = G_[s.p.j('spine_1')]; e = P - c; th = np.arctan2(e @ A[:, 0], e @ A[:, 2]); o = np.argsort(th); m = 180; g = np.linspace(-np.pi, np.pi, m, endpoint=False); q = np.r_[th[o] - 2 * np.pi, th[o], th[o] + 2 * np.pi]; R = np.array([np.interp(g, q, np.tile(e[o] @ A[:, k], 3)) for k in range(3)]).T; ker = np.exp(-np.linspace(-2, 2, 13) ** 2); ker /= ker.sum(); R = np.stack([np.convolve(np.r_[R[-6:, k], R[:, k], R[:6, k]], ker, 'valid') for k in range(3)], 1); T = inkman.nrm(np.roll(R, -1, 0) - np.roll(R, 1, 0)); N = inkman.nrm(np.cross(np.array([0, 1., 0]), T)); N = np.where((N * R).sum(1).mean() > 0, 1., -1.) * N; Q = R[:, None] + N[:, None] * (s.bq[None, :, :1] + .0065) + np.array([0, 1., 0]) * s.bq[None, :, 1:]; W = Q.reshape(-1, 3) @ A.T + c; set_co(s.belt, Z(W)); k = m // 2; M = np.eye(4); M[:3, :3] = np.stack([Z(A @ T[k]), Z(A @ np.array([0, 1., 0])), Z(A @ np.cross(T[k], [0, 1., 0]))], 1); M[:3, 3] = Z(A @ (R[k] + N[k] * .0125) + c); s.buckle.matrix_local = Matrix(M.tolist())
    def set_mantle(s, X): set_co(s.mo, Z(s.msh(X[s.mi])[0]))
    def muffle(s, X, base):
        """The simulated scarf (scarf.py) and, above it, a real head that light never reaches."""
        import scarf
        k = s.wrapcut = scarf.Scarf(s.p, base); s.mX = X; q = k.quads; u = (k.UV[:, :2])[q].copy(); w = u[:, :, 0].max(1) - u[:, :, 0].min(1) > .3; u[w, :, 0] = np.where(u[w, :, 0] < 0, u[w, :, 0] + scarf.C, u[w, :, 0]); s.sc = mesh_obj('scarf', Z(X[0].astype(float)), q, gauze(), u.reshape(-1, 2)); s.sc.parent = s.M; m = s.sc.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 2; m = s.sc.modifiers.new('t', 'SOLIDIFY'); m.thickness = .0021; m.offset = 0; s.fc = mesh_obj('dark', np.zeros((len(k.face), 3)), k.fq, void()); s.fc.parent = s.M; s.head.hide_render = True
    def scarf(s, X):
        n = X[s.man.info['neck']]; t = np.linspace(0, 1, 97)[:-1]; o = np.argsort(np.arctan2(n[:, 0] - n[:, 0].mean(), n[:, 2] - n[:, 2].mean())); q = n[o]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]; C = np.stack([np.interp(t * L[-1], L, np.r_[q, q[:1]][:, k]) for k in range(3)], 1)
        for _ in range(12): C = (np.roll(C, 1, 0) + 2 * C + np.roll(C, -1, 0)) / 4
        T = inkman.nrm(np.roll(C, -1, 0) - np.roll(C, 1, 0)); c = C.mean(0); up = np.array([0, 1., 0]); O = inkman.nrm(np.cross(up, T)); O = np.where(((C - c) * O).sum(1).mean() > 0, 1., -1.) * O; U = np.cross(T, O); U = U * np.sign(U[:, 1].mean()); m = 26; a = np.linspace(0, 2 * np.pi, m, endpoint=False); th = t[:, None] * 2 * np.pi; r = 1 + .20 * np.sin(2 * a[None] + 2 * th + .6 * np.sin(th * 3)) + .11 * np.sin(5 * a[None] - th + 1.3 * np.sin(2 * th + 1)) + .06 * np.sin(9 * a[None] + 3 * th); sag = .010 * np.sin(th * 2 + .8) + .008 * np.sin(th * 5); V = C[:, None] + O[:, None] * ((np.cos(a)[None] * .034 * r + .004)[..., None]) + U[:, None] * ((np.sin(a)[None] * .043 * r + .022 + sag)[..., None])
        if not hasattr(s, 'sc'): i = np.arange(96 * m).reshape(96, m); j = np.roll(i, -1, 1); F = np.stack([i, np.roll(i, -1, 0), np.roll(j, -1, 0), j], -1).reshape(-1, 4); s.sc = mesh_obj('scarf', Z(V.reshape(-1, 3)), F, wool('scarfcloth', (.0145, .0148, .0170), False, .30, None)); s.sc.parent = s.M; s.sc.modifiers.new('s', 'SUBSURF').render_levels = 2
        else: set_co(s.sc, Z(V.reshape(-1, 3)))
    def relax(s, f, n):
        import scipy.sparse as sp
        a = f.ravel(); b = np.roll(f, -1, 1).ravel(); W = sp.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); W.data[:] = 1.; d = np.asarray(W.sum(1)).ravel(); return sp.diags(1 / np.maximum(d, 1)) @ W
    def boots(s):
        s.bt = []; P = POLY + 'rubber_boots/rubber_boots.blend'
        with bpy.data.libraries.load(P) as (a, b): b.objects = [n for n in a.objects if n in ('rubber_boots_l_LOD0', 'rubber_boots_r_LOD0')]
        mat = leather()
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
        l = bpy.data.lights.new('lan', 'POINT'); l.energy, l.color, l.shadow_soft_size = 16. * power, (1, .50, .19), .020; [setattr(o, 'visible_shadow', False) for o in b.objects]; s.lamp = bpy.data.objects.new('lan', l); s.lamp.location = (0, 0, .099); s.lamp.parent = s.lan; bpy.context.scene.collection.objects.link(s.lamp); s.lamp.visible_camera = False
    def nap(s, n, seed):
        """Short wool hairs over the cloak: they catch the light along every edge."""
        rng = np.random.default_rng(seed); T = s.man.T; R = s.man.rest; A = np.linalg.norm(np.cross(R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]), axis=1); i = rng.choice(len(T), n, p=A / A.sum()); b = rng.dirichlet((1, 1, 1), n); L = np.clip(.0042 * np.exp(rng.normal(0, .55, n)), .0012, .016); d = rng.normal(0, 1, (n, 3)); s.fz = dict(i=i, b=b, L=L, d=d, side=np.where(rng.random(n) < .85, 1., -1.)); m, t, out = nodes('nap'); g = G(t); h = g.new('BsdfPrincipled', Roughness=.6); g.set(h, 'Base Color', (.012, .012, .015, 1)); t.links.new(h.outputs[0], out.inputs[0]); import paperworld as W; k = 5; s.fz['c'] = W.Curves('nap', np.zeros((n, k, 3)), np.linspace(1, .35, k)[None] * .000085 * np.ones((n, 1)), m); s.fz['c'].o.parent = s.M
    def set(s, X, G_, o_, swing=(0., 0.), f=0):
        """X: cloak vertices (his frame, y up); G_, o_: joint frames; swing: lantern angles (forward, side) in radians."""
        set_co(s.cl, Z(s.sh(X)[0])); s.set_mantle(X); p = s.p; V = p.verts(G_, o_)
        if getattr(s, 'mX', None) is not None: set_co(s.sc, Z(s.mX[min(f, len(s.mX) - 1)].astype(float))); set_co(s.fc, Z(p.head(s.wrapcut.face, G_, o_)))
        nc = s.man.info['nc']; Tc = s.man.T[:s.man.info['first']]; cn = np.zeros((nc, 3)); fn = np.cross(X[Tc[:, 1]] - X[Tc[:, 0]], X[Tc[:, 2]] - X[Tc[:, 0]]); [np.add.at(cn, Tc[:, k], fn) for k in range(3)]; cn = inkman.nrm(cn); kd = cKDTree(X[:nc]); ax = o_[p.j('spine_1')]; sg = np.sign((cn * ((X[:nc] - ax) * [1, 0, 1])).sum(1).mean()); cn = cn * sg
        def tuck(v, gap=.017, reach=.075):
            d, i = kd.query(v, k=3, distance_upper_bound=.10); ok = np.isfinite(d[:, 0]); i0 = np.where(ok, i[:, 0], 0); w = v - X[i0]; h = (w * cn[i0]).sum(1); lat = np.linalg.norm(w - h[:, None] * cn[i0], axis=1); q = ok & (h > -gap) & (h < reach) & (lat < .020); return np.where(q[:, None], v - cn[i0] * (h + gap)[:, None], v)
        if s.tn is not None: s.set_coat(f, G_, o_, tuck, kd, cn, X)
        for o, ids, fc, puff in s.parts:
            import headmesh as hm; v = V[ids]
            if s.tn is not None and puff > .005: puff = .0008
            if puff > .005:
                for _ in range(26): v = v * .45 + (s.even @ v) * .55
            N = hm.normals(v, fc); set_co(o, Z(tuck(v + N * (puff + s.loose[ids])[..., None]) if puff >= .005 else tuck(v + N * puff)))
        u_ = s.dr(G_, o_)[0]; set_co(s.under, Z(tuck(u_ if s.tn is None else u_[:s.nl], .020))); c = o_[p.j('head')] + G_[p.j('head')] @ np.array([0, .062, .012]); M = np.eye(4); M[:3, :3] = np.stack([Z(G_[p.j('head')] @ e) for e in (ex, -ez, ey)], 1) @ np.diag([.084, .094, .106]); M[:3, 3] = Z(c); s.head.matrix_local = Matrix(M.tolist())
        for (o, W), sd in zip(s.bt, ('left', 'right')):
            k, f, tb = p.j(sd + '_knee'), p.j(sd + '_foot'), p.j(sd + '_toe_base'); J = p.J; R0 = J[f] - J[k]; base = np.array([J[f][0], 0., J[f][2] + .062]); Y = W * [1, 1, 1] + base; ang = np.arctan2(J[tb][0] - J[f][0], J[tb][2] - J[f][2]); Y = (W @ rot(ey, np.degrees(ang) + 1e-6).T) + base; a = inkman.ss(.075, .20, W[:, 1])[:, None]; b = inkman.ss(.045, .10, W[:, 2] - .0)[:, None]; sh = (Y - J[k]) @ G_[k].T + o_[k]; ft = (Y - J[f]) @ G_[f].T + o_[f]; tt = (Y - J[tb]) @ G_[tb].T + o_[tb]; ft = ft * (1 - b * .8) + tt * b * .8; set_co(o, Z(ft * (1 - a) + sh * a))
        if s.lan:
            sd = s.side; g = (o_[p.j(sd + '_hand_middle_1')] * .42 + o_[p.j(sd + '_hand_middle_2')] * .58) + G_[p.j(sd + '_hand')] @ np.array([0, -.012, .0]); f = G_[0] @ ez; yaw = math.atan2(f[0], f[2]); R = rot(ey, math.degrees(yaw) + 90 + 1e-6) @ rot(ex, math.degrees(swing[0]) + 1e-6) @ rot(ez, math.degrees(swing[1]) + 1e-6); A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T; Zm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]); Rb = Zm @ R @ Zm.T; M = np.eye(4); M[:3, :3] = Rb; M[:3, 3] = Z(g) + Rb @ np.array([0, 0, -.290]); s.lan.matrix_local = Matrix(M.tolist())
        if s.dust is not None: q = s.sh.S @ s.dust; set_attr(s.cl, 'dust', np.r_[q, q * 0])
        if s.fz: q = s.fz; T = s.man.T[q['i']]; P = np.einsum('nk,nkj->nj', q['b'], X[T]); n = inkman.nrm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])) * q['side'][:, None]; d = inkman.nrm(n * .75 + q['d'] * .55); u = np.linspace(0, 1, 5)[None, :, None]; C = P[:, None] + n[:, None] * .0020 + (d[:, None] * u + (q['d'] * [.3, .3, .3])[:, None] * u ** 2 * .5 - np.array([0, .25, 0]) * u ** 2) * q['L'][:, None, None]; q['c'].set(Z(C))
    def lamp_pos(s): bpy.context.view_layer.update(); return s.lamp.matrix_world.translation.copy()
