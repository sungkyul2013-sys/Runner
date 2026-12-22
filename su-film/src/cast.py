"""Assemble a performer: face, hair, body, clothes, played frame by frame."""
import bpy, os, sys, json, math, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import actor, hair, groom, body as bd, poses, perf_fit as pf, fabric, tears, wear, fields as F, headmesh as hm
from actor import Z, G, nodes, mesh_obj, set_co, set_attr

LOOK = dict(
    mother=dict(style='lowtie', hair=dict(melanin=.965, redness=.25), eye_red=.34, outfit='cardigan', ctx=dict(col=(.60, .535, .445), size=(15.6, 16.2), depth=.00105), fuzz='cardigan'),
    son=dict(style='kboy', hair=dict(melanin=.975, redness=.22, seed=9, brow_thick=1.18, brow_density=1.25, lash_clump=.3), eye_red=.12, outfit='uniform', ctx=dict(name='한윤슬'), fuzz='vest'))


class Performance:
    """Expression, gaze and head motion measured from an actor, moved onto another face."""
    def __init__(s, gnm, base, fit, first=None, last=None, neutral=None):
        s.M = pf.Model(gnm, np.arange(17821)); s.id = np.load(base)['ids'].astype(np.float64); f = np.load(fit); k = slice(None) if first is None else slice(list(f['frames']).index(first), list(f['frames']).index(last) + 1); s.ex = f['expression'][k].astype(np.float64); s.R = f['R'][k].astype(np.float64); s.frames = f['frames'][k]; U, _, Vt = np.linalg.svd((s.R[:, 0]).mean(0)); s.C = (U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt).T
        if neutral is not None: s.ex = s.ex - neutral
        s.n = len(s.ex)
    def at(s, t, gain=1.):
        """t in source frames (fractional allowed). Returns face vertices (only expression and gaze), neck and head rotation."""
        t = min(max(t, 0), s.n - 1.001); i = int(t); a = t - i; w = lambda A: A[i] * (1 - a) + A[i + 1] * a; sl = lambda j: s.R[i, j] @ bd.rodr(a * bd.rlog(s.R[i, j].T @ s.R[i + 1, j])); R = np.stack([np.eye(3), np.eye(3), sl(2), sl(3)]); return s.M.verts(s.id, w(s.ex) * gain, R, np.zeros(3)), s.C @ sl(0), sl(1)


class Actor:
    def __init__(s, name, paths, outfit=None, density=1., level=2, root=(0, 0, 0), yaw=0., cfg=None, fuzz=True):
        L = LOOK[name]; p = paths; d = f"{p['actors']}/{name}"; s.P = bd.Person(p['body'], p['h2b'], d + '/base.npz', np.load(d + '/body_shape.npy')); s.coll = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(s.coll); s.H = actor.Head(d + '/base.npz', d + '/maps', s.coll, L['eye_red'], level)
        s.hair = hair.attach(s.H, dict(base=d + '/base.npz', canon=p['canon'], style=L['style'], density=density, **L['hair'], **(cfg or {})), s.H.V0); s.parts = []; s.fz = None; s.R = {}; s.rim = tears.Rim(s.H, s.hair.lash, s.coll); s.tracks = []
        if outfit: s.dress(d + f'/wear/{outfit}.npz', L, p, fuzz)
        s.root = bpy.data.objects.new(name + '_root', None); s.root.location = root; s.root.rotation_euler = (0, 0, yaw); s.coll.objects.link(s.root)
        for o in s.coll.objects:
            if o != s.root: o.parent = s.root
    def tear(s, side, **kw):
        seed = kw.pop('seed', 1); width = kw.pop('width', .0017); t = tears.Track(s.H, tears.cheek_path(s.H, s.hair.lash, side, **kw), s.coll, seed, width); t.o.parent = s.root; s.tracks.append(t); return t
    def dress(s, path, L, p, fuzz):
        d = np.load(path); s.R = poses.POSES[str(d['pose'])](s.P); P = s.P; G0, o0 = P.fk(s.R); X = d['V']; q = d['quads']; B = P.verts(G0, o0); ok = np.nonzero((~P.isHead) | (P.V[:, 1] < P.J[P.j('neck')][1] - .02))[0]; dd, i = cKDTree(B[ok]).query(X, k=8); w = 1 / (dd + .004) ** 2; w /= w.sum(1, keepdims=True); W = np.einsum('jvk,vk->jv', P.w[:, ok[i]], w)
        e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; deg = np.bincount(e[:, 0], minlength=len(X))
        for _ in range(12): W = .5 * W + .5 * np.stack([np.bincount(e[:, 0], W[j][e[:, 1]], minlength=len(X)) for j in range(len(W))]) / np.maximum(deg, 1)
        s.G0, s.o0 = G0, o0; tile = p['actors'] + '/knit.png'; fabric.knit(tile); near = (P.V[:, 1] > P.J[P.j('spine_3')][1]) & (P.V[:, 1] < P.J[P.j('head')][1] + .03) & (np.abs(P.V[:, 0]) < .12); Bn = hm.normals(B, P.quads); ax = groom.nrm(.55 * groom.nrm(o0[P.j('head')] - o0[P.j('neck')]) + .45 * G0[P.j('spine_3')][:, 1]); t = wear.Tailor(d, X, W); wear.OUTFITS[L['outfit']](t, P, dict(L['ctx'], tile=tile, skin=B[near], skin_n=Bn[near], axis=ax, font=p['fonts'] + '/' + p.get('tag_font', 'pretendard-700.ttf'), tmp=p['actors']))
        for r in t.parts:
            o = mesh_obj(r['name'], Z(r['X']), r['q'], r['mat'], r['uv'], s.coll); s.parts.append((o, r['X'], r['W']))
            if r['sub']: m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = r['sub']
            if r['solid']: m = o.modifiers.new('th', 'SOLIDIFY'); m.thickness = r['solid']; m.offset = -1
        arm = P.w[[P.j(sd + k) for sd in ('left', 'right') for k in ('_elbow', '_hand')]].sum(0) + P.w[[k for k, n in enumerate(P.names) if '_hand_' in n]].sum(0); keep = (arm > .55) & ~P.isHead; qa = P.quads[keep[P.quads].all(1)]; s.armq, _, s.armi = hm.compact(qa, P.uv[keep[P.quads].all(1)], np.ones(len(qa), bool)); s.arms = mesh_obj('arms', Z(B[s.armi]), s.armq, arm_skin(), None, s.coll); m = s.arms.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 2
        if fuzz:      # loose fibres that catch the rim light
            r = [x for x in t.parts if x['name'] == L['fuzz']][0]; X, q = r['X'], r['q']; T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; Tm = X[T] * 1000; rng = np.random.default_rng(4); f, ti, bc = F.blue_points(Tm, np.ones(len(T)), 2.1, rng, 3.); n = groom.nrm(np.cross(Tm[ti, 1] - Tm[ti, 0], Tm[ti, 2] - Tm[ti, 0])); m = len(f); d1 = groom.nrm(n * .8 + rng.normal(0, .6, (m, 3))); d2 = groom.nrm(d1 + rng.normal(0, 1.1, (m, 3))); ln = rng.gamma(2., .75, m).clip(.5, 5.) * L.get('fuzz_len', 1.); u = np.linspace(0, 1, 5); Pf = f[:, None] + (d1[:, None] * (u * (1 - .5 * u))[None, :, None] + d2[:, None] * (.5 * u ** 2)[None, :, None]) * ln[:, None, None]
            s.fz = (hair.Strands('lint', Pf, rng.uniform(.006, .011, m), lint(L['ctx'].get('col', (.05, .06, .09))), .3, s.coll), T[ti], bc, Pf, X, r['W'])
    def play(s, Vh, neck, head, follow=.22, breath=0., R=None, flush=0., pupil=2.2, down=(0, -1., 0), brim=.08, run=()):
        """Vh: face vertices; neck, head: rotations in the torso's upright frame."""
        R = dict(s.R if R is None else R); tw = bd.rodr(bd.rlog(neck) * follow); R['spine_3'] = R.get('spine_3', np.eye(3)) @ bd.rot(bd.ex, -breath * 1.2 + 1e-9) @ tw; Gt, o = s.P.fk({k: v for k, v in R.items()}); g3 = Gt[s.P.j('spine_3')]; R['neck'] = g3.T @ neck; R['head'] = head; Gt, o = s.P.fk(R); V = s.P.head(Vh, Gt, o); s.V = V; s.H.update(V, flush=flush, pupil=pupil); s.hair.pose(V, None if brim < .3 else min(.35 + .5 * brim, .85), down); s.rim.pose(s.H.S, brim); w = None
        for tr, h in zip(s.tracks, list(run) + [0.] * len(s.tracks)): w = tr.pose(s.H.S, s.H.N, h, w); tr.o.hide_render = h <= 0
        if w is not None: actor.set_attr(s.H.skin, 'wet', w)
        if s.parts:
            D = np.einsum('jab,jcb->jac', Gt, s.G0); off = o - np.einsum('jab,jb->ja', D, s.o0); sk = lambda X, W: np.einsum('jv,jab,vb->va', W, D, X, optimize=True) + np.einsum('jv,ja->va', W, off)
            for ob, X, W in s.parts: set_co(ob, Z(sk(X, W)))
            B = s.P.verts(Gt, o); set_co(s.arms, Z(B[s.armi]))
            if s.fz: st, T, bc, Pf, X0, W = s.fz; mv = ((sk(X0, W) - X0)[T] * bc[..., None]).sum(1) * 1000; st.set(Pf + mv[:, None])
        return Gt, o


def lint(col):
    m, t, out = nodes('lint'); g = G(t); b = g.new('BsdfPrincipled'); [g.set(b, k, v) for k, v in (('Base Color', (*[min(1, x * 1.25) for x in col], 1)), ('Roughness', .7), ('Transmission Weight', .3))]; t.links.new(b.outputs[0], out.inputs[0]); return m


def arm_skin():
    """Hands and forearms: same skin response as the face, relief from object-space cells."""
    m, t, out = nodes('arm_skin'); g = G(t); tc = g.new('TexCoord'); P = tc.outputs['Object']; n = g.new('TexNoise', Scale=60., Detail=4.); g.set(n, 'Vector', P); n2 = g.new('TexNoise', Scale=14., Detail=3.); g.set(n2, 'Vector', P); c = g.mix(g.ramp(n2.outputs[0], .35, .68), (.70, .465, .36, 1), (.63, .375, .285, 1)); c = g.mix(g.ramp(n.outputs[0], .4, .7, 0, .4), c, (.74, .51, .40, 1)); v = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=1150.); g.set(v, 'Vector', P); v2 = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=420.); g.set(v2, 'Vector', P); h = g.m('ADD', g.m('MULTIPLY', g.ramp(v.outputs['Distance'], 0, .16), .000016), g.m('MULTIPLY', g.ramp(v2.outputs['Distance'], 0, .10), .000022)); bp = g.new('Bump', Strength=1., Distance=1., Height=h)
    b = g.new('BsdfPrincipled', {'subsurface_method': 'RANDOM_WALK_SKIN'}); [g.set(b, k, v) for k, v in (('Base Color', c), ('Subsurface Weight', 1.), ('Subsurface Radius', (1, .36, .2)), ('Subsurface Scale', .0024), ('Subsurface IOR', 1.4), ('Subsurface Anisotropy', .8), ('Roughness', .46), ('IOR', 1.42), ('Normal', bp.outputs[0]))]; t.links.new(b.outputs[0], out.inputs[0]); return m
