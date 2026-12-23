"""Two men in one shell hole, on their knees, arms closed round each other. Common frame: metres, y up, the southerner
faces +z, the teacher from the north faces -z. Everything he does is written in his own frame and turned round at the end."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body
from body import rot, ex, ey, ez
from acts import leg, place, chest

TURN = np.diag([-1., 1., -1.])


def curl(R, side, a):
    for f, q in zip(('index', 'middle', 'ring', 'pinky'), a):
        for k, w in ((1, .8), (2, 1.), (3, .6)): sg = 1 if side == 'left' else -1; R[f'{side}_hand_{f}_{k}'] = rot(np.array([.70, 0, .71 * sg]), q * w + 1e-6)
    return R


def hug(p, who='south', breathe=0., hands=None):
    """Chest to chest. South sits lower, face buried in the other's shoulder, holding him round the waist; north bows over
    him, one hand on the back of his head, the other arm closed across his back."""
    n = who == 'north'; root = np.array([-.03 if n else -.03, -.455 if n else -.580, -.225 if n else -.200]); R = {'hips': rot(ex, 3 if n else 2)}; ln = (25 if n else 13) + 1.2 * breathe
    for q, f in (('spine_1', .30), ('spine_2', .34), ('spine_3', .36)): R[q] = rot(ex, ln * f) @ rot(ez, (5 if n else 8) * f) @ rot(ey, (6 if n else 4) * f)
    if n: R['neck'] = rot(ex, 16) @ rot(ez, 8) @ rot(ey, 10); R['head'] = rot(ex, 20) @ rot(ez, 8) @ rot(ey, 14)
    else: R['neck'] = rot(ex, 16) @ rot(ez, 7) @ rot(ey, 14); R['head'] = rot(ex, 14) @ rot(ez, 7) @ rot(ey, 24)
    if n: R = leg(p, R, root, 'left', np.array([.165, .165, -.640]), [.24, -.30, 1.2], [.06, -1., .10]); R = leg(p, R, root, 'right', np.array([-.205, .160, -.625]), [-.30, -.30, 1.2], [-.08, -1., .15])
    else: R = leg(p, R, root, 'left', np.array([.120, .165, -.590]), [.13, -.20, 1.2], [.04, -1., .1]); R = leg(p, R, root, 'right', np.array([-.165, .160, -.575]), [-.20, -.20, 1.2], [-.04, -1., .2])
    H = hands or (dict(left=([.090, .935, .165], [.62, .70, .05], [-.16, .95, .10], [.25, -.05, .97]), right=([.015, .665, .315], [-.75, .50, .10], [.95, -.10, .05], [.05, .10, .99])) if n else dict(left=([-.02, .690, .330], [.70, .45, .05], [-.93, .22, .05], [-.05, .05, .99]), right=([.03, .560, .305], [-.70, .35, .05], [.95, .12, .05], [.05, .05, .99])))
    for q in ('left', 'right'): R = place(p, R, root, q, *H[q], local=False)
    a = ((14, 16, 18, 22) if n else (34, 38, 42, 46)); return curl(curl(R, 'left', a), 'right', (22, 24, 28, 32) if n else (34, 38, 42, 46)), root


def touch(V, x, y, reach=.05):
    """Where a hand coming from behind (+z of its owner) meets the other man's back: height of the surface and its normal."""
    k = np.hypot(V[:, 0] - x, V[:, 1] - y) < reach; q = V[k]; far = q[q[:, 2] > q[:, 2].max() - .05]; A = np.c_[far[:, 0] - x, far[:, 1] - y, np.ones(len(far))]; a, b, c = np.linalg.lstsq(A, far[:, 2], rcond=None)[0]; n = np.array([-a, -b, 1.]); return np.array([x, y, max(c, far[:, 2].max() - .012)]), n / np.linalg.norm(n)


def both(p, breathe=0.):
    """Both men; every palm really lies on the other's back or head."""
    out = {}; own = lambda V: V @ TURN
    first = {k: world(p, k, breathe=breathe) for k in ('south', 'north')}; hd = p.isHead
    for k, o in (('south', 'north'), ('north', 'south')):
        V = first[o][0]; V = own(V) if k == 'north' else V; H = {}; body_ = V[~hd]; arm = np.array(['arm' in n or 'elbow' in n or 'hand' in n for n in p.names])[p.w.argmax(0)]; body_ = V[~hd & ~arm]; cx = np.median(body_[(body_[:, 1] > .5) & (body_[:, 1] < .7), 0])
        for sd, (dx, y, f, pole, th) in (dict(left=(-.045, .690, [-.93, .26, 0], [.70, .45, .05], .036), right=(.050, .545, [.95, .16, 0], [-.70, .35, .05], .036)) if k == 'south' else dict(left=(.010, None, [-.30, .92, 0], [.62, .70, .05], .050), right=(.045, .640, [.94, -.14, 0], [-.75, .50, .10], .036))).items():
            if y is None: h = V[hd]; c = h.mean(0); P, n = touch(h, c[0] + dx, c[1] - .035)
            else: P, n = touch(body_, cx + dx, y)
            f = np.array(f, float); f = f - n * (f @ n); f /= np.linalg.norm(f); w = P + n * th - f * .085; H[sd] = (w.tolist(), pole, f.tolist(), n.tolist())
        out[k] = (*world(p, k, breathe=breathe, hands=H), H)
    return out


def world(p, who, gap=0., breathe=0., hands=None):
    """Vertices, joints and frames of one man in the common frame."""
    R, root = hug(p, who, breathe, hands); G, o = p.fk(R, root); V = p.verts(G, o)
    if who == 'north': V = V @ TURN + [0, 0, gap]; o = o @ TURN + [0, 0, gap]; G = np.einsum('ij,njk->nik', TURN, G)
    return V, G, o


if __name__ == '__main__':
    import bpy, cv2; from mathutils import Matrix, Vector
    S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    H = np.load(sys.argv[1])
    for nm, col in (('south', (.16, .18, .10)), ('north', (.36, .27, .15))):
        V = H[nm + '_V']; me = bpy.data.meshes.new(nm); me.from_pydata((V @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])).tolist(), [], p.quads.tolist()); m = bpy.data.materials.new(nm); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; me.materials.append(m); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_plane_add(size=9); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .52, .55, 1); l = bpy.data.lights.new('s', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (.8, -.4, 0); cam = bpy.data.cameras.new('c'); cam.lens = 50; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.render.resolution_x = sc.render.resolution_y = 380; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; I = []
    for k, (az, el) in enumerate(((0, 8), (180, 12), (75, 35), (-75, 35))):
        a, e = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); co.matrix_world = Matrix.Translation(Vector((0, -.18, .5)) + d * 2.7) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.render.filepath = S + f'work/pv{k}.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(S + f'work/pv{k}.png'))
    cv2.imwrite(S + 'renders/check/pair.jpg', np.vstack([np.hstack(I[:2]), np.hstack(I[2:])]))
