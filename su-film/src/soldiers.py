"""The two men in the shell hole as Blender objects: simulated jackets, wool trousers, boots, bare muddy hands, a steel helmet
and a soft field cap. Their faces stay hidden in each other's shoulders."""
import bpy, os, sys, math, json, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes, mesh_obj, set_co, set_attr, Z
import body, dress, inkman, subdiv, manview, headmesh as hm, paperworld as W, fields as F
from body import rot, ex, ey, ez

R0 = '/tmp/claude-0/s/673020358756/scratchpad'
ss = inkman.ss


def cloth(name, col, uvn='UVMap', scale=.30, mud=.55, wet=.25, quilt=0.):
    """Coarse uniform cotton: a photographed weave dyed, sun-bleached on the ridges, darkened and shining where it is wet, caked with mud."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap', {'uv_map': uvn}) if uvn else g.new('TexCoord'); src = uv.outputs[0] if uvn else uv.outputs['Object']; mp = g.new('Mapping'); g.set(mp, 'Vector', src); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    def im(f, data): n = g.img(f'{manview.TEX}rough_linen/{f}.jpg', data, 'Linear', 'REPEAT', mp.outputs[0]); n.projection = 'FLAT' if uvn else 'BOX'; n.projection_blend = .25; return n.outputs[0]
    d, h = g.new('RGBToBW'), g.new('RGBToBW'); g.set(d, 0, im('Diffuse', False)); g.set(h, 0, im('Displacement', True)); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=7., Detail=6., Roughness=.62); g.set(n, 'Vector', ob); n2 = g.new('TexNoise', Scale=46., Detail=5., Roughness=.6); g.set(n2, 'Vector', ob); geo = g.new('NewGeometry'); pt = g.ramp(geo.outputs['Pointiness'], .47, .56)
    c = g.mix(g.ramp(d.outputs[0], .15, .75), (*[x * .55 for x in col], 1), (*[x * 1.25 for x in col], 1)); c = g.mix(g.m('MULTIPLY', pt, .40), c, (*[min(x * 1.9 + .02, 1) for x in col], 1)); hd = g.attr('hem').outputs['Fac']; sm = g.m('SUBTRACT', 1., g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', hd, .0215)), .0004, .0020)); w = g.m('MULTIPLY', g.ramp(n.outputs[0], .52, .40), wet * 2.); c = g.mix(w, c, (*[x * .28 for x in col], 1)); lo = g.attr('low').outputs['Fac']; md = g.ramp(g.m('ADD', g.m('ADD', lo, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), 1.5)), g.m('MULTIPLY', g.m('SUBTRACT', n2.outputs[0], .5), .9)), .62 - .3 * mud, .86 - .3 * mud); c = g.mix(md, c, g.mix(n2.outputs[0], (.050, .034, .022, 1), (.135, .098, .066, 1)))
    hh = g.m('ADD', g.m('ADD', g.m('MULTIPLY', h.outputs[0], g.m('SUBTRACT', 1., g.m('MULTIPLY', md, .7))), g.m('MULTIPLY', sm, -1.2)), g.m('MULTIPLY', g.m('MULTIPLY', md, n2.outputs[0]), 3.2))
    if quilt: v = g.new('SeparateXYZ'); g.set(v, 0, src); q = g.m('ABSOLUTE', g.m('SINE', g.m('MULTIPLY', v.outputs[0], math.pi / quilt))); hh = g.m('ADD', hh, g.m('MULTIPLY', g.m('POWER', q, .4), 4.)); c = g.mix(g.m('MULTIPLY', g.ramp(q, .28, .0), .5), c, (*[x * .35 for x in col], 1))
    bp = g.new('Bump', Strength=.8, Distance=.0016, Height=hh); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', .92, g.m('MULTIPLY', g.m('MAXIMUM', w, g.m('MULTIPLY', md, .5)), .45))); g.set(p, 'Specular IOR Level', .28); g.set(p, 'Sheen Weight', .08); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def skin(name='hands', col=(.40, .225, .150), mud=.5):
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=34., Detail=6., Roughness=.6); g.set(n, 'Vector', ob); v = g.new('TexVoronoi', Scale=900.); g.set(v, 'Vector', ob); geo = g.new('NewGeometry'); cav = g.ramp(geo.outputs['Pointiness'], .50, .42); c = g.mix(g.ramp(n.outputs[0], .3, .7), (*[x * .78 for x in col], 1), (*col, 1)); md = g.m('MAXIMUM', g.m('MULTIPLY', g.ramp(n.outputs[0], .62 - .25 * mud, .72 - .2 * mud), .85), cav); c = g.mix(md, c, (.060, .042, .028, 1)); bp = g.new('Bump', Strength=.35, Distance=.0010, Height=g.m('ADD', v.outputs[0], g.m('MULTIPLY', md, 1.5))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('ADD', .42, g.m('MULTIPLY', md, .30))); g.set(p, 'Subsurface Weight', .12); g.set(p, 'Subsurface Radius', (.012, .004, .002)); g.set(p, 'Subsurface Scale', 1.); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def muddy(src, name='issueboot'):
    """Keeps the scan's stitching and creases (its normal map), throws away its colour."""
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=24., Detail=8., Roughness=.64); g.set(n, 'Vector', ob); n2 = g.new('TexNoise', Scale=130., Detail=4.); g.set(n2, 'Vector', ob); im = {}
    if src and src.use_nodes:
        for q in src.node_tree.nodes:
            if q.type == 'TEX_IMAGE' and q.image:
                for l in q.outputs[0].links: im['n' if l.to_node.type == 'NORMAL_MAP' else 'c' if 'Color' in l.to_socket.name else 'x'] = q.image
    lum = .5
    if 'c' in im: tx = g.new('TexImage', {'image': im['c']}); bw = g.new('RGBToBW'); g.set(bw, 0, tx.outputs[0]); lum = g.ramp(bw.outputs[0], .01, .20)
    c = g.mix(lum, (.0085, .0068, .0052, 1), (.050, .030, .017, 1)); md = g.ramp(g.m('ADD', n.outputs[0], g.m('MULTIPLY', n2.outputs[0], .25)), .52, .68); c = g.mix(g.m('MULTIPLY', md, .92), c, g.mix(n2.outputs[0], (.050, .035, .023, 1), (.125, .091, .061, 1))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('ADD', .42, g.m('MULTIPLY', md, .30))); g.set(p, 'Specular IOR Level', .4); bp = g.new('Bump', Strength=.7, Distance=.004, Height=g.m('MULTIPLY', md, g.m('ADD', .6, n2.outputs[0])))
    if 'n' in im: im['n'].colorspace_settings.name = 'Non-Color'; tn = g.new('TexImage', {'image': im['n']}); nm = g.new('NormalMap', Strength=1.); g.set(nm, 'Color', tn.outputs[0]); g.set(bp, 'Normal', nm.outputs[0])
    g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def paint(name='helmet'):
    """Olive paint over steel, sand in it, chipped along the rim, mud splashes."""
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=16., Detail=8., Roughness=.65); g.set(n, 'Vector', ob); f = g.new('TexNoise', Scale=330., Detail=2.); g.set(f, 'Vector', ob); geo = g.new('NewGeometry'); chip = g.ramp(g.m('ADD', geo.outputs['Pointiness'], g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .30)), .56, .60); c = g.mix(n.outputs[0], (.030, .034, .018, 1), (.062, .066, .038, 1)); c = g.mix(chip, c, (.060, .040, .028, 1)); md = g.ramp(n.outputs[0], .56, .66); c = g.mix(g.m('MULTIPLY', md, .8), c, (.115, .084, .056, 1)); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('ADD', .52, g.m('MULTIPLY', md, .35))); g.set(p, 'Normal', g.new('Bump', Strength=.45, Distance=.0008, Height=g.m('ADD', f.outputs[0], g.m('MULTIPLY', md, 2.))).outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def tube(C, r, name, mat, k=8):
    """A closed or open tube along a polyline (straps, cords)."""
    C = np.asarray(C, float); T = inkman.nrm(np.gradient(C, axis=0)); u = inkman.nrm(np.cross(T, [0, 1., .13])); v = np.cross(T, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); r = np.broadcast_to(np.asarray(r, float), (len(C), 2)) if np.ndim(r) < 2 else r; V = C[:, None] + u[:, None] * (np.cos(a)[None, :, None] * r[:, :1, None]) + v[:, None] * (np.sin(a)[None, :, None] * r[:, 1:, None]); i = np.arange(len(C) * k).reshape(-1, k); j = np.roll(i, -1, 1); return mesh_obj(name, Z(V.reshape(-1, 3)), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4), mat)


def field_cap(mat):
    """Soft cotton cap with a stitched peak, squashed by days of sleeping in it. Head frame: metres, y up, z forward."""
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False); rows = [(.000, .0, .000), (.010, .0, .1), (.040, .0, .5), (.052, .006, 1.0), (.058, .010, 1.12), (.070, .012, 1.16), (.082, .010, 1.12), (.094, .004, .98), (.101, 0., .76), (.104, 0., .45), (.105, 0., .15), (.105, 0., .0)]; V = []
    for y, puff, k in [(.000, 0, 1.), (.012, 0, 1.005), (.026, 0, 1.), (.036, .002, 1.02), (.046, .008, 1.06), (.058, .012, 1.09), (.070, .012, 1.08), (.082, .008, 1.02), (.091, .002, .88), (.096, 0., .64), (.0985, 0., .34), (.099, 0., .12), (.099, 0., .0)]:
        x = np.sin(a) * (.082 * k + puff); z = np.cos(a) * (.103 * k + puff) - .004; q = F.fbm(np.stack([x * 22, np.full(160, y * 30), z * 22], -1), 1., 3, 5, .5); s_ = ss(.03, .06, y); V.append(np.stack([x * (1 + .05 * q * s_), y + q * .010 * s_ + .012 * s_ * np.cos(a) - .006 * (1 - s_), z * (1 + .05 * q * s_)], -1))
    V = np.concatenate(V); i = np.arange(len(V)).reshape(-1, 160); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); o = mesh_obj('cap', Z(V), f, mat); md = o.modifiers.new('t', 'SOLIDIFY'); md.thickness = .0030; o.modifiers.new('s', 'SUBSURF').render_levels = 2; b = np.linspace(-1.08, 1.08, 48); P = []
    for u in np.linspace(0, 1, 9): r = .052 * u; w = np.cos(b * .92 / 1.08 * 1.18) ** .7; P.append(np.stack([np.sin(b) * (.0835 + r * .45), .004 - .020 * u ** 1.3 - .010 * u * np.abs(b) ** 1.5 + 0 * b, np.cos(b) * .104 + r * w - .004], -1))
    P = np.concatenate(P); i = np.arange(len(P)).reshape(-1, 48); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); v = mesh_obj('peak', Z(P), f, mat); md = v.modifiers.new('t', 'SOLIDIFY'); md.thickness = .0035; v.modifiers.new('s', 'SUBSURF').render_levels = 2; return [o, v]


def helmet():
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=R0 + '/assets/objaverse/04c818c79b6548e0aad6b41e34a6ada1.glb'); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); out = []; pm = paint(); st = cloth('strap', (.085, .078, .042), None, .12, .2)
    for o in new:
        if o.type != 'MESH': continue
        me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); w = np.array(o.matrix_world); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; e = v.max(0) - v.min(0); nm = (o.name + ' ' + ' '.join(m.name for m in me.materials if m)).lower(); out.append((o, v, e, nm, len(v)))
    return out, new, pm, st


class Soldier:
    def __init__(s, p, who, d, place):
        from uniform import Jacket
        s.M = bpy.data.objects.new(who, None); bpy.context.scene.collection.objects.link(s.M); s.M.matrix_world = place; V, Gr, o = d[who + '_V'], d[who + '_G'], d[who + '_o']; south = who == 'south'; col = (.088, .090, .046) if south else (.215, .165, .092); P2, side = d[who + '_P'], d[who + '_side']; sh = subdiv.Shell(d[who + '_T'], d[who + '_uv'], len(P2), 1); q = sh.rim_distance(sh.S @ np.c_[P2, side * .02], .06); q = np.where(np.isfinite(q), q, 1.); sh.th = .0028 + .0026 * (1 - ss(.018, .025, q)) * ss(0, .005, q); X = d[who + '_X'].astype(float); Y, mid, N = sh(X); jm = cloth(who + 'jacket', col, 'UVMap', .26, .50, .22, 0. if south else .052); j = mesh_obj(who + '_jacket', Z(Y), sh.F, jm, sh.uv.reshape(-1, 2)); set_attr(j, 'hem', np.r_[q, q]); set_attr(j, 'low', 1 - ss(.35, .75, Y[:, 1])); s.o = [j]
        dr = dress.Dress(p, 4 if south else 9); dr.tuck = (.40, .0585); u = dr(Gr, o)[0]; nl = 2 * dr.NV * dr.NU; tr = mesh_obj(who + '_trousers', Z(u[:nl]), dr.F[(dr.F < nl).all(1)], cloth(who + 'trousers', tuple(x * .92 for x in col), None, .26, .95, .40)); set_attr(tr, 'low', 1 - ss(.02, .36, u[:nl, 1])); set_attr(tr, 'hem', np.ones(nl)); s.o.append(tr)
        names = p.names; own = p.w.argmax(0); st = np.array([names[k] in ('hips', 'spine_1', 'left_leg', 'right_leg') for k in own]) & (p.V[:, 1] > .70) & (p.V[:, 1] < 1.10); f = p.quads[st[p.quads].all(1)]; ids = np.unique(f); inv = np.full(len(p.V), -1); inv[ids] = np.arange(len(ids)); q = inv[f]; e = np.concatenate([q[:, [k, (k + 1) % 4]] for k in range(4)]); import scipy.sparse as sp; Ad = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(ids),) * 2).tocsr(); Ad.data[:] = 1; Ad = sp.diags(1 / np.asarray(Ad.sum(1)).ravel()) @ Ad; v = V[ids].copy()
        for _ in range(70): v = v * .5 + (Ad @ v) * .5
        nrm_ = hm.normals(v, q); fo = F.fbm(np.ascontiguousarray(p.V[ids] * [1, .5, 1], np.float64), 11., 4, 3, .5); fo2 = F.fbm(np.ascontiguousarray(p.V[ids] * [1.5, .28, 1.5], np.float64), .085, 4, 12, .5); hg = p.V[ids][:, 1]; v = v + nrm_ * ((.037 + .012 * fo + .013 * fo2 * ss(1.02, .90, hg)) * ss(.725, .845, hg))[:, None]; v[:, 1] -= .012 * ss(.78, .88, hg) * ss(1.02, .90, hg); se = mesh_obj(who + '_seat', Z(v), q, tr.data.materials[0]); set_attr(se, 'low', np.zeros(len(v))); set_attr(se, 'hem', np.ones(len(v))); se.modifiers.new('s', 'SUBSURF').render_levels = 1; s.o.append(se)
        isl = np.array(['hand' in names[k] for k in own]); f = p.quads[isl[p.quads].any(1) & ~p.isHead[p.quads].any(1)]; ids = np.unique(f); inv = np.full(len(p.V), -1); inv[ids] = np.arange(len(ids)); h = mesh_obj(who + '_hands', Z(V[ids]), inv[f], skin(who + 'hands')); h.modifiers.new('s', 'SUBSURF').render_levels = 1; s.o.append(h)
        # neck and head, cropped hair under the hat
        f = p.quads[p.isHead[p.quads].any(1) | (np.array(['neck' in names[k] for k in own])[p.quads]).any(1)]; ids = np.unique(f); inv[:] = -1; inv[ids] = np.arange(len(ids)); hd = mesh_obj(who + '_head', Z(V[ids]), inv[f], skin(who + 'face', mud=.0)); hd.modifiers.new('s', 'SUBSURF').render_levels = 1; s.o.append(hd); k = p.j('head'); A, a = Gr[k], o[k]; s.crop(p, who, V, A, a, south)
        s.hat(p, south, A, a, col); s.boots(p, Gr, o); s.wraps(p, Gr, o, who, (.135, .118, .066) if south else (.200, .150, .086)); s.belt(d, who, Gr, p, .940 if south else .985, south)
        for x in s.o: x.parent = s.M

    def crop(s, p, who, V, A, a, bare):
        """A soldier's short crop, thick and even over the whole scalp: about as long as a fingertip on top, shorter round the ears."""
        t = p.quads[p.isHead[p.quads].all(1)]; L = (V - a) @ A; c = L[t].mean(1); ph = np.abs(np.degrees(np.arctan2(c[:, 0], c[:, 2] - .010))); line = np.interp(ph, [0, 28, 52, 74, 86, 98, 112, 135, 180], [.158, .160, .140, .108, .082, .098, .060, .022, .006]); keep = (c[:, 1] > line) & (np.linalg.norm(c - [0, .085, .0], axis=1) > .055)
        if not bare: keep &= c[:, 1] < .150
        t, c = t[keep], c[keep]; ar = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 3]] - V[t[:, 0]]), axis=1); rng = np.random.default_rng(3); n = 90000 if bare else 34000; i = rng.choice(len(t), n, p=ar / ar.sum()); w = rng.random((n, 2, 1)); B = lambda Q: (Q[t[i, 0]] * (1 - w[:, 0]) + Q[t[i, 1]] * w[:, 0]) * (1 - w[:, 1]) + (Q[t[i, 3]] * (1 - w[:, 0]) + Q[t[i, 2]] * w[:, 0]) * w[:, 1]; P = B(V); nr = inkman.nrm(B(hm.normals(V, p.quads))); l = (P - a) @ A; edge = l[:, 1] - np.interp(np.abs(np.degrees(np.arctan2(l[:, 0], l[:, 2] - .010))), [0, 28, 52, 74, 86, 98, 112, 135, 180], [.158, .160, .140, .108, .082, .098, .060, .022, .006]); k = rng.random(n) < ss(-.001, .012, edge) + .25; P, nr, l, edge = P[k], nr[k], l[k], edge[k]; n = len(P); top = ss(.10, .175, l[:, 1]); ln = (.0045 + .0085 * top) * rng.uniform(.75, 1.2, n) * (.55 + .45 * ss(0, .02, edge)); wh = np.array([.018, 0, -.055]); fl = np.stack([l[:, 0] - wh[0], 0 * l[:, 0], l[:, 2] - wh[2]], 1); fl = inkman.nrm(fl + .35 * np.stack([-(l[:, 2] - wh[2]), 0 * l[:, 0], l[:, 0] - wh[0]], 1)); fl = fl * top[:, None] + np.array([0, -1., -.15]) * (1 - top)[:, None]; cl = rng.normal(0, 1, (400, 3)); g = np.floor(l / .009).astype(int); hs = (g @ np.array([73856093, 19349663, 83492791])) % 400; dn = inkman.nrm(nr * .85 + (fl @ A.T) * .62 + cl[hs] * .13 + rng.normal(0, .12, (n, 3))); u = np.linspace(0, 1, 5)[None, :, None]; C = P[:, None] + dn[:, None] * u * ln[:, None, None] + (fl @ A.T)[:, None] * u ** 2 * ln[:, None, None] * .30; m, t_, out = nodes(who + 'hair'); G_ = G(t_); hb = G_.new('ShaderNodeBsdfHairPrincipled' if False else 'BsdfPrincipled', Roughness=.38); G_.set(hb, 'Base Color', (.0085, .0070, .0062, 1)); G_.set(hb, 'Specular IOR Level', .55); t_.links.new(hb.outputs[0], out.inputs[0]); hc = W.Curves(who + '_hair', np.zeros((n, 5, 3)), np.array([1, .95, .85, .65, .25])[None] * .000062 * np.ones((n, 1)), m); hc.set(Z(C.reshape(-1, 3)).reshape(n, 5, 3)); s.o.append(hc.o)

    def hat(s, p, south, A, a, col):
        if south: return
        def fit(at, pitch, k=1., yaw=0.): R = A @ rot(ey, yaw + 1e-6) @ rot(ex, pitch + 1e-6); M = np.eye(4); M[:3, :3] = np.stack([Z(R @ ex), Z(R @ -ez), Z(R @ ey)], 1) * k; M[:3, 3] = Z(a + A @ np.asarray(at, float)); return Matrix(M.tolist())
        if True:
            E = bpy.data.objects.new('capE', None); bpy.context.scene.collection.objects.link(E); E.matrix_world = fit([0, .121, .004], -6., .985); s.o.append(E)
            for o in field_cap(cloth('capcloth', col, None, .2, .15)): o.parent = E; set_attr(o, 'hem', np.ones(len(o.data.vertices))); set_attr(o, 'low', np.zeros(len(o.data.vertices)))

    def wraps(s, p, G_, o_, who, col):
        """Puttees: a wool bandage wound from the ankle to below the knee over the real shape of his calf; trousers end in it, it ends in the boot."""
        for q, sd in enumerate(('left', 'right')):
            k, f = p.j(sd + '_knee'), p.j(sd + '_foot'); J = p.J; ax = J[f] - J[k]; L = np.linalg.norm(ax); t = ax / L; fr = inkman.nrm(ez - t * t[2]); si = np.cross(fr, t); m = (p.wc[k] > .4) | (p.w[f] > .4); Y = p.V[m] - J[k]; h, y, x = Y @ t, Y @ si, Y @ fr; an, rd = np.arctan2(y, x), np.hypot(x, y); nv, nu = 190, 112; v = np.linspace(.315 * L, 1.02 * L, nv); a = np.linspace(0, 2 * np.pi, nu, endpoint=False); da = (a[:, None] - an + np.pi) % (2 * np.pi) - np.pi; wa = np.exp(-(da / .22) ** 2); wv = np.exp(-((v[:, None] - h) / .011) ** 2); ok = rd < .10; R = ((wv * (rd * ok)) @ wa.T) / ((wv * ok) @ wa.T + 1e-9)
            A, H = np.meshgrid(a, v); pitch = .040; wob = .10 * np.sin(A * 1 + 1.3 * q) + .05 * np.sin(2 * A + H * 40); ph = -(H / pitch + (A / (2 * np.pi)) * (1 if q else -1) + wob); u = ph - np.floor(ph); step = ss(0, .035, u) * (1 - .80 * u) * .0034; Q = np.stack([np.cos(A) * .05, np.sin(A) * .05, H], -1).reshape(-1, 3); n1 = F.fbm(np.ascontiguousarray(Q * [1, 1, .8], np.float64), .030, 4, 31 + q, .5).reshape(A.shape); n2 = F.fbm(np.ascontiguousarray(Q * [.45, .45, 2.2], np.float64), .014, 3, 41 + q, .5).reshape(A.shape); R = R + .0062 + step + .0022 * n1 + .0010 * n2 + .0020 * np.exp(-((H - v[0]) / .010) ** 2); R[:3] -= np.array([.006, .003, .0008])[:, None]
            P = J[k] + H[..., None] * t + R[..., None] * (np.cos(A)[..., None] * fr + np.sin(A)[..., None] * si); W_ = (P.reshape(-1, 3) - J[k]) @ G_[k].T + o_[k]; i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 1); F_ = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); uv = np.stack([np.stack([(ph + 0 * A).ravel()[F_] * .04, ((A / (2 * np.pi) * .33 + 0 * ph)).ravel()[F_]], -1)], 0)[0]; w = mesh_obj(who + '_wrap_' + sd, Z(W_), F_, cloth(who + 'wrap', col, None, .34, .9, .42)); w.modifiers.new('s', 'SUBSURF').render_levels = 1; set_attr(w, 'hem', np.where(u < .05, .012, 1.).ravel()); set_attr(w, 'low', 1 - ss(.0, .22, W_[:, 1])); s.o.append(w)

    BOOT = None

    def boots(s, p, G_, o_):
        """A photogrammetric work boot, re-dressed in cracked brown leather and pit mud; the shaft follows the shin."""
        if Soldier.BOOT is None:
            before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=R0 + '/assets/objaverse/d9506d9a318e4c56ac3d8ab273bd2540.glb'); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); L = []
            for o in new:
                if o.type != 'MESH': continue
                me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); w = np.array(o.matrix_world); L.append((me, v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]))
            A_ = np.concatenate([v for _, v in L]); lo = A_[A_[:, 2] < A_[:, 2].min() + .12 * np.ptp(A_[:, 2])]; c = lo[:, :2].mean(0); _, _, vt = np.linalg.svd(lo[:, :2] - c, full_matrices=False); f = vt[0]; top = A_[A_[:, 2] > A_[:, 2].max() - .15 * np.ptp(A_[:, 2])][:, :2].mean(0); f = -f if (top - c) @ f > 0 else f; sd = np.array([f[1], -f[0]]); k = .305 / np.ptp(lo[:, :2] @ f); z0 = A_[:, 2].min(); y0 = (lo[:, :2] @ f).min(); Soldier.BOOT = [(me, np.stack([(v[:, :2] - c) @ sd * k, (v[:, 2] - z0) * k, ((v[:, :2] @ f) - y0) * k - .078], -1)) for me, v in L]; [bpy.data.objects.remove(o) for o in new]
        for sd in ('left', 'right'):
            for me, U in Soldier.BOOT:
                m2 = me.copy(); U = U * ([1, 1, 1] if sd == 'left' else [-1, 1, 1]); o = bpy.data.objects.new('boot_' + sd, m2); bpy.context.scene.collection.objects.link(o)
                if sd == 'right': m2.flip_normals()
                k, f, tb = p.j(sd + '_knee'), p.j(sd + '_foot'), p.j(sd + '_toe_base'); J = p.J; base = np.array([J[f][0], -.012, J[f][2]]); ang = np.arctan2(J[tb][0] - J[f][0], J[tb][2] - J[f][2]); Y = U @ rot(ey, np.degrees(ang) + 1e-6).T + base; a = ss(.085, .15, U[:, 1])[:, None]; sh = (Y - J[k]) @ G_[k].T + o_[k]; ft = (Y - J[f]) @ G_[f].T + o_[f]; set_co(o, Z(ft * (1 - a) + sh * a)); mt = muddy(m2.materials[0] if m2.materials else None); m2.materials.clear(); m2.materials.append(mt); s.o.append(o)

    def belt(s, d, who, G_, p, h, south):
        P2, X = d[who + '_P'], d[who + '_X'].astype(float); r = (np.abs(P2[:, 1] - h) < .012) & (np.abs(P2[:, 0]) < .315); Q = X[r]; c = Q.mean(0); A = G_[p.j('spine_1')]; e = Q - c; th = np.arctan2(e @ A[:, 0], e @ A[:, 2]); o = np.argsort(th); m = 180; g = np.linspace(-np.pi, np.pi, m, endpoint=False); q = np.r_[th[o] - 2 * np.pi, th[o], th[o] + 2 * np.pi]; R = np.array([np.interp(g, q, np.tile(e[o] @ A[:, k], 3)) for k in range(3)]).T; ker = np.exp(-np.linspace(-2, 2, 13) ** 2); ker /= ker.sum(); R = np.stack([np.convolve(np.r_[R[-6:, k], R[:, k], R[:6, k]], ker, 'valid') for k in range(3)], 1); T = inkman.nrm(np.roll(R, -1, 0) - np.roll(R, 1, 0)); N = inkman.nrm(np.cross(np.array([0, 1., 0]), T)); N = np.where((N * R).sum(1).mean() > 0, 1., -1.) * N; hw = .028 if south else .022; b = np.array([[-.0024, -hw], [.0012, -hw * 1.02], [.0030, -hw * .9], [.0032, 0], [.0030, hw * .9], [.0012, hw * 1.02], [-.0024, hw]]); K = R[:, None] + N[:, None] * (b[None, :, :1] + .0060) + np.array([0, 1., 0]) * b[None, :, 1:]; W_ = K.reshape(-1, 3) @ A.T + c; i = np.arange(m * len(b)).reshape(m, -1); j = np.roll(i, -1, 0); f = np.stack([i[:, :-1], j[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 4); bo = mesh_obj(who + '_belt', Z(W_), f, cloth('webbing', (.120, .112, .064), None, .1, .3) if south else manview.leather('beltleather', True)); bo.modifiers.new('s', 'SUBSURF').render_levels = 2; set_attr(bo, 'hem', np.ones(len(W_))); set_attr(bo, 'low', np.zeros(len(W_))); s.o.append(bo)
        if south:      # cartridge pouches along the web belt
            for q in range(10):
                k = int((q + .5) / 10 * m) % m; c0 = (R[k] + N[k] * .024) @ A.T + c; t, n = A @ T[k], A @ N[k]; u = np.cross(n, t); u = u * np.sign(u @ A[:, 1]); bpy.ops.mesh.primitive_cube_add(size=1); x = bpy.context.object; x.data.materials.append(cloth('pouch', (.105, .098, .054), None, .1, .4)); M = np.eye(4); M[:3, :3] = np.stack([Z(t) * .056, Z(n) * .030, Z(u) * .076], 1); M[:3, 3] = Z(c0 - u * .010); x.matrix_world = Matrix(M.tolist()); bv = x.modifiers.new('b', 'BEVEL'); bv.width = .010; bv.segments = 3; set_attr(x, 'hem', np.ones(8)); set_attr(x, 'low', np.zeros(8)); s.o.append(x)


def lost_helmet(M):
    """His helmet, rolled away in the mud. M: world matrix (origin = middle of the rim, z = up through the crown)."""
    parts, new, pm, st = helmet(); body_ = next(q for q in parts if 'helm ' in q[3] + ' ' or q[4] == max(x[4] for x in parts if 'patrone' not in x[3])); body_ = max((q for q in parts if 'patrone' not in q[3] and 'band' not in q[3]), key=lambda q: q[2].prod()); sh = body_[1]; w = np.ptp(sh[:, 0]); k = .236 / w; E = bpy.data.objects.new('helmet', None); bpy.context.scene.collection.objects.link(E); E.matrix_world = M; c = np.array([(sh[:, 0].max() + sh[:, 0].min()) / 2, (sh[:, 1].max() + sh[:, 1].min()) / 2, sh[:, 2].min()])
    for o, v, e, nm, n in parts:
        if any(q in nm for q in ('bullet', 'ammo', 'patrone')): o.hide_render = True; continue
        me = o.data; me.vertices.foreach_set('co', ((v - c) * k).astype(np.float32).ravel()); me.update(); o.parent = E; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
        if o is body_[0]: me.materials.clear(); me.materials.append(pm)
    return E


def pair_of(npz, place):
    P = json.load(open(R0 + '/paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = np.load(npz); return [Soldier(p, k, d, place) for k in ('south', 'north')]


if __name__ == '__main__':
    import cv2, stage as T
    a = sys.argv[sys.argv.index('--') + 1:]; sc = T.fresh(); L = pair_of(a[0], Matrix.Identity(4)); bpy.ops.mesh.primitive_plane_add(size=9); g = bpy.context.object; g.data.materials.append(manview.plain('floor', (.16, .13, .10), .9)); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .33, .38, 1); l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.4; l.angle = .05; l.color = (1, .82, .62); lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (.9, -.5, .3); cam = bpy.data.cameras.new('c'); cam.lens = 58; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(a[2]); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x = sc.render.resolution_y = int(a[1]); sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.view_settings.view_transform = 'AgX'; I = []
    for k in a[3:]:
        az, el = map(float, k.split(',')); e, z = math.radians(el), math.radians(az); d = Vector((math.cos(z) * math.cos(e), math.sin(z) * math.cos(e), math.sin(e))); co.matrix_world = Matrix.Translation(Vector((0, 0, .52)) + d * 2.9) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.render.filepath = R0 + '/work/sv.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(R0 + '/work/sv.png'))
    cv2.imwrite(R0 + '/renders/check/soldiers.jpg', np.hstack(I))
