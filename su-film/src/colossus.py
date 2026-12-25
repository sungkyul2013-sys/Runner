"""colossus.py   the two worlds in one picture. The soldiers as the man on the letter sees them (800 times life size: hands, faces, pencil),
and the man as the soldiers would see him, if they looked: two millimetres tall."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy; from mathutils import Matrix
from actor import G, nodes, set_attr, mesh_obj; from skin_maps import ss
R0 = '/tmp/claude-0/s/673020358756/scratchpad'; rad = math.radians; nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def blow(o, k, M=None):
    """Enlarge an object that was built in true metres. Everything a material measures in metres (relief, depth of light in the skin, density of a haze) grows with it."""
    todo = [o] + list(o.children_recursive); mats = {sl.material for q in todo for sl in q.material_slots if sl.material}
    for m in mats:
        if m.get('blown'): continue
        m['blown'] = 1.; t = m.node_tree
        for n in list(t.nodes):
            sk = {'BUMP': ('Distance', k), 'BSDF_PRINCIPLED': ('Subsurface Scale', k), 'SUBSURFACE_SCATTERING': ('Scale', k), 'VOLUME_SCATTER': ('Density', 1 / k), 'VOLUME_ABSORPTION': ('Density', 1 / k)}.get(n.type)
            if not sk: continue
            i = n.inputs[sk[0]]
            if i.is_linked: q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = sk[1]; t.links.new(i.links[0].from_socket, q.inputs[0]); t.links.new(q.outputs[0], i)
            else: i.default_value *= sk[1]
    for q in todo:
        if q.type == 'LIGHT': q.data.energy *= k * k; q.data.shadow_soft_size *= k
    if M is None: o.matrix_world = o.matrix_world @ Matrix.Scale(k, 4)
    else: o.matrix_world = Matrix(np.asarray(M, float).tolist()) @ Matrix.Scale(k, 4)
    return o


def ridges(held, o, period=.00046, depth=.000060):
    """Friction ridges on the pads of the fingers: from 2 millimetres away a fingertip is a ploughed field. The lines run round the core of every pad and straighten towards the joint."""
    h = held.h; X = h.pose(held.P); n = len(X); fp, fk = np.zeros(n, np.float32), np.zeros(n, np.float32); up = h.frame[2]; N = h.normals(h.smooth(X, 6))
    for f, nm in enumerate(('thumb', 'index', 'middle', 'ring', 'little')):
        own = h.own == f; tip = X[h.tips[f]]; k = own & (np.linalg.norm(X - tip, axis=1) < .034)
        if k.sum() < 50: continue
        c = X[k].mean(0); u, s_, vt = np.linalg.svd(X[k] - c, full_matrices=False); ax = vt[0] * np.sign((tip - c) @ vt[0]); m = nrm(N[k & (((X - tip) @ ax) > -.016)]); pad = h.pad(nm, X)[2] if nm in ('thumb', 'index', 'middle') else np.nonzero(k & ((N @ up) > .5))[0]; pn = nrm(N[pad].mean(0)); pn = nrm(pn - ax * (pn @ ax)); la = np.cross(ax, pn); core = X[pad].mean(0) - ax * .0015; q = X - core; a, b = q @ ax, q @ la; r = np.sqrt((np.where(a > 0, a * .86, a * .62)) ** 2 + (b * (1.05 + 9. * a)) ** 2 + (.0006) ** 2); fp[k] = r[k]; fk[k] = (ss(.10, .55, N @ pn) * ss(-.030, -.022, a) * (1 - h.nail.clip(0, 1)))[k]
    set_attr(o, 'fp', fp); set_attr(o, 'fk', fk); m = o.data.materials[0]; t = m.node_tree; g = G(t); bp = next(x for x in t.nodes if x.type == 'BUMP'); p = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED'); H0 = bp.inputs['Height'].links[0].from_socket; ob = g.new('TexCoord').outputs['Object']
    w = g.new('TexNoise', Scale=230., Detail=2., Roughness=.5); g.set(w, 'Vector', ob); w2 = g.new('TexNoise', Scale=1900., Detail=2.); g.set(w2, 'Vector', ob); at, k = g.attr('fp').outputs['Fac'], g.attr('fk').outputs['Fac']; ph = g.m('MULTIPLY', g.m('ADD', at, g.m('MULTIPLY', g.m('SUBTRACT', w.outputs[0], .5), .0030)), 2 * math.pi / period); s = g.m('ADD', g.m('MULTIPLY', g.m('SINE', ph), .5), .5); r = g.ramp(g.m('ADD', s, g.m('MULTIPLY', g.m('SUBTRACT', w2.outputs[0], .5), .45)), .12, .62); t.links.new(g.m('ADD', H0, g.m('MULTIPLY', g.m('MULTIPLY', r, k), depth)), bp.inputs['Height'])
    c0 = p.inputs['Base Color'].links[0].from_socket; w3 = g.new('TexNoise', Scale=95., Detail=4., Roughness=.6); g.set(w3, 'Vector', ob); c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', g.m('SUBTRACT', 1., r), k), g.ramp(w3.outputs[0], .40, .72, .10, .58)), c0, (.055, .036, .025, 1)); t.links.new(c, p.inputs['Base Color']); return o


def roof(s, d, i=0):
    """His open palm laid over the last sentence like a roof, when the shell comes in: finger tips standing on the paper, light between them.
    at = where the middle finger touches; yaw: the way the fingers point (degrees, 0 = +x); arch: how steeply the hand stands; size."""
    import closeup; from scene2 import S; k = S.K / .001 * d.get('size', 1.); h = closeup.Held(d.get('scan', 'open'), pose={**dict(index=[26, 7, 24, 14], middle=[24, 0, 24, 14], ring=[26, -7, 26, 15], little=[30, -16, 28, 16], thumb=[10, 16, 8, 10]), **d.get('pose', {})}, right=d.get('right', False), mud=d.get('mud', .42), name=f'roof{i}'); hh = h.h; sg = np.array([-1., 1, 1]) if h.flip else np.ones(3); lat, fw, up = (hh.frame[q] * sg for q in range(3)); up = -up; X = h.X; tips = X[hh.tips]      # frame[2] looks out of the palm
    # lie flat first (palm down, fingers along +y), then raise the wrist until the tips carry it
    A = np.stack([np.cross(fw, up), fw, up], 0); Q = X @ A.T; t = rad(d.get('arch', 24.)); R = np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]); Q = Q @ R.T; T_ = Q[hh.tips]; Q = Q - np.array([T_[2, 0], T_[2, 1], 0]); a = rad(d.get('yaw', 0.) - 90); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]]); Q = Q @ Rz.T; x, y = d['at']; W = Q * k + np.array([x, y, 0.]); low = np.linalg.norm(Q[:, :2] - Q[hh.tips[2], :2], axis=1) < .06; g = W[:, 2] - s.sh.hill(W[:, 0], W[:, 1]); dz = -np.percentile(g[low], .02) - d.get('press', .25); W[:, 2] += dz
    # flesh gives where it stands on the paper
    gap = W[:, 2] - s.sh.hill(W[:, 0], W[:, 1]); W[:, 2] += np.where(gap < .02, .02 - gap, 0.); h.W = W / k; h.R = Rz @ R @ A * 1.; h.t = np.array([x, y, dz]) / k - h.R @ X[0] + (Q[0]); o = h.build(sub=d.get('sub', 0)); ridges(h, o); blow(o, k, np.eye(4)); j = [Q[q] * k + [x, y, dz] for q in hh.tips]; print('roof hand: finger tips at', [np.round(q, 1).tolist() for q in j], 'palm height', round(float((Q[:, 2] * k + dz).max()), 1), flush=True)
    if d.get('sleeve', True): hw = h.wrist[0]; h.t = (np.array([x, y, dz]) / k); h.t = h.t + (Q - X @ h.R.T)[0]; c = closeup.cloth(h, f'roofsleeve{i}', who=d.get('who', 'north'), side='right' if d.get('right') else 'left', over=d.get('over', .012), turn=d.get('turn', 0.)); blow(c, k, np.eye(4))
    return o


def scribe(s, d, i=0):
    """The writing hand and its pencil. tip = where the lead stands on the letter; lean, tilt as in props.pencil; everything true to the solved grip."""
    import closeup, props; from scene2 import S; k = S.K / .001; x, y = d['tip'] if 'tip' in d else s.lead_at(d['lead']); z = float(s.sh.hill(np.array([x]), np.array([y]))[0]); ln, tl = rad(d.get('lean', -44.)), rad(d.get('tilt', 30.)); u = nrm(np.array([math.cos(ln) * math.sin(tl), math.sin(ln) * math.sin(tl), math.cos(tl)])); h = closeup.writer(dict(mud=d.get('mud', .30))); h.settle(np.zeros(3), u, np.eye(3), d.get('wrist_at', -52.)); r = h.W; al = r @ u; rd = r - np.outer(al, u); q = np.linalg.norm(rd, axis=1); c = (q < .00375) & (al > .006); h.W[c] += (rd[c] / np.maximum(q[c], 1e-6)[:, None]) * (.00375 - q[c])[:, None]
    M = np.eye(4); M[:3, 3] = [x, y, z]; o = h.build(); ridges(h, o); blow(o, k, M); c = closeup.cloth(h, f'scribesleeve{i}', who=d.get('who', 'north'), over=d.get('over', .016), turn=d.get('turn', 0.)); blow(c, k, M); P = props.pencil((0, 0, 0), 0., 0., 0., k=.001, length=d.get('mm', 104.), nt=600, ns=1500); e1 = nrm(np.cross(u, [0, 0, 1.])); F = np.eye(4); F[:3, :3] = np.stack([np.cross(e1, u), e1, u], 1); a = rad(d.get('roll', 25.)); Rz = np.eye(4); Rz[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]; blow(P, k, M @ F @ Rz); print('scribe: pencil stands at', round(x, 1), round(y, 1), 'fingers', round(float(h.W[:, 2].min() * k), 1), 'to', round(float(h.W[:, 2].max() * k), 1), 'm high', flush=True); return h


def face(s, d, i=0):
    """One of the two readers bending over the letter: a head of two hundred metres above the edge of the page.
    who, look (key in look.npz), az, el, dist: where the middle of the eyes stands, seen from the camera (degrees, degrees, metres); turn: how far he looks past the camera; tip: roll of the head."""
    import soldiers2, body; from scene2 import S; P = json.load(open(R0 + '/paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); k = S.K / .001 * d.get('size', 1.); F = np.load(R0 + '/work/uni2/look.npz')[d.get('look', d['who'])]; b = soldiers2.Bust(p, d['who'], F, Matrix.Identity(4), cap=R0 + '/work/uni2/cap3.npz' if d['who'] == 'north' and d.get('cap', True) else None, neck=d.get('neck', (18., 0., 0.)), head=d.get('head', (0., 0., 0.)), pupil=d.get('pupil', 2.5), red=d.get('red', .35), brim=d.get('brim', .10), cry=d.get('cry', 0.), beard=d.get('beard', 0 if d['who'] == 'south' else 5200)); j = p.j('head'); A = b.G[j]; e = (b.eye['left']['pos'] + b.eye['right']['pos']) / 2; Zm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
    az, el = rad(d['az']), rad(d['el']); dr = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]); w = s.eye + dr * d['dist']; g = b.eye['left']['M'][:, 2] + b.eye['right']['M'][:, 2]; g = nrm(Zm @ g); up = Zm @ A[:, 1]; hz = nrm(np.cross(dr, [0, 0, 1.])); tg = nrm(-dr + hz * math.tan(rad(d.get('turn', 0.))) + np.array([0, 0, math.tan(rad(d.get('lift', 0.)))]))        # the gaze meets the camera, or passes it
    def frame(f, u): x = nrm(np.cross(u, f)); return np.stack([x, nrm(np.cross(f, x)), f], 1)
    t = rad(d.get('tip', 0.)); u1 = np.array([0, 0, 1.]) * math.cos(t) + hz * math.sin(t); R = frame(tg, u1) @ frame(g, up).T; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = w - R @ (Zm @ e) * k; blow(b.M, k, M); print('face', d['who'], 'eyes at', w.round(0), 'head', round(.24 * k), 'm high', flush=True); return b


def tiny(sh, pg, d, name='tiny'):
    """The man himself in the soldiers' world: 1.8 metres divided by 800, standing on his full stop."""
    import inkman, manview; k = 1. / 800; fo = next(f"{R0}/work/{q}/{d['take']}" for q in ('man5', 'man4') if os.path.exists(f"{R0}/work/{q}/{d['take']}_tunic.npz")); z = np.load(fo + '.npz'); f = int(np.clip(d.get('frame', 0), 0, len(z['X']) - 1)); r = z['o'][0][0]; mm = inkman.Man(R0 + '/paths.json'); v = manview.View(mm, Matrix.Identity(4), lantern=d.get('hand', 'left'), power=d.get('power', 4.), clean=True); v.wear(np.load(fo + '_tunic.npz')['X']); v.muffle(np.load(fo + '_scarf.npz')['X'], R0 + '/actors/son/base.npz') if os.path.exists(fo + '_scarf.npz') else None; v.set(z['X'][f], z['G'][f], z['o'][f], (0., 0.), f); x, y = d.get('at', [0., 0.]); p, B = pg.at(x, y); a = rad(d.get('yaw', 90.) + 90); c, q = math.cos(a), math.sin(a); Rz = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); bpy.context.view_layer.update(); lo = 9.
    for o, W in v.bt: X = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', X); lo = min(lo, float((X.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3])[:, 2].min()))
    M = np.eye(4); M[:3, :3] = B @ Rz; M[:3, 3] = p + (M[:3, :3] @ np.array([-r[0], r[2], -lo])) * k; e = v.lamp.data.energy; blow(v.M, k, M); print('tiny man at', p.round(4), 'height mm', round(1800 * k, 2), 'lamp W', v.lamp.data.energy, flush=True); return v
