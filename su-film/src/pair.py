"""Two men in one shell hole. Poses in their common frame (metres, y up): the southerner folded over his knees facing +z,
the teacher from the north lying over him as a roof."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body
from body import rot, ex, ey, ez
from acts import leg, place, chest


def curl(R, side, a, thumb=(18, 20)):
    for f, q in zip(('index', 'middle', 'ring', 'pinky'), a):
        for k, w in ((1, .8), (2, 1.), (3, .6)): sg = 1 if side == 'left' else -1; R[f'{side}_hand_{f}_{k}'] = rot(np.array([.70, 0, .71 * sg]), q * w + 1e-6)
    return R


def folded(p, breathe=0.):
    """Curled over his knees, forehead almost on the ground, arms drawn in over the chest."""
    root = np.array([0., -.560, -.16]); R = {'hips': rot(ex, 30)}
    for q, f in (('spine_1', .34), ('spine_2', .34), ('spine_3', .32)): R[q] = rot(ex, (62 + 1.5 * breathe) * f)
    R['neck'] = rot(ex, 20); R['head'] = rot(ex, 22) @ rot(ey, -8); R = leg(p, R, root, 'left', np.array([.135, .105, -.520]), [.20, -.25, 1.2], [.04, -1., .1]); R = leg(p, R, root, 'right', np.array([-.135, .105, -.500]), [-.18, -.25, 1.2], [-.04, -1., .2])
    R = place(p, R, root, 'left', [.10, .150, .50], [.70, .20, -.05], [-.55, -.30, .75], [.2, .85, .40], local=False); R = place(p, R, root, 'right', [-.10, .155, .47], [-.70, .20, -.05], [.55, -.30, .75], [-.2, .85, .40], local=False); return curl(curl(R, 'left', (52, 56, 60, 62)), 'right', (52, 56, 60, 62)), root


def roof(p, breathe=0.):
    """Kneeling behind him, whole weight thrown forward, both arms closed around the other's head and shoulders."""
    root = np.array([.035, -.395, -.50]); R = {'hips': rot(ex, 46) @ rot(ez, 3)}
    for q, f in (('spine_1', .34), ('spine_2', .34), ('spine_3', .32)): R[q] = rot(ex, (36 + 1.5 * breathe) * f) @ rot(ey, 5 * f)
    R['neck'] = rot(ex, 8) @ rot(ey, 22); R['head'] = rot(ex, 16) @ rot(ey, 24) @ rot(ez, -8); R = leg(p, R, root, 'left', np.array([.245, .105, -1.02]), [.34, -.30, 1.2], [.10, -1., .05]); R = leg(p, R, root, 'right', np.array([-.215, .100, -.90]), [-.36, -.30, 1.2], [-.14, -1., .15])
    R = place(p, R, root, 'left', [.225, .300, .455], [.85, .55, -.05], [-.62, -.42, .60], [.42, .72, .35], local=False); R = place(p, R, root, 'right', [-.215, .310, .420], [-.85, .60, -.10], [.62, -.36, .62], [-.42, .72, .35], local=False); return curl(curl(R, 'left', (30, 34, 38, 44)), 'right', (24, 30, 36, 42)), root


if __name__ == '__main__':
    import bpy, cv2; from mathutils import Matrix, Vector
    S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for nm, f, col in (('south', folded, (.30, .33, .20)), ('north', roof, (.55, .42, .25))):
        R, root = f(p); G, o = p.fk(R, root); V = p.verts(G, o); print(nm, 'low', V.min(0).round(3), 'high', V.max(0).round(3), 'head', o[p.j('head')].round(2), 'chest', o[p.j('spine_3')].round(2), 'hands', o[p.j('left_hand')].round(2), o[p.j('right_hand')].round(2)); me = bpy.data.meshes.new(nm); me.from_pydata((V @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])).tolist(), [], p.quads.tolist()); m = bpy.data.materials.new(nm); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; me.materials.append(m); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_plane_add(size=9); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .52, .55, 1); l = bpy.data.lights.new('s', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (.8, -.4, 0); cam = bpy.data.cameras.new('c'); cam.lens = 50; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.render.resolution_x = sc.render.resolution_y = 380; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; I = []
    for k, (az, el) in enumerate(((0, 8), (50, 30), (180, 45), (-60, 55))):
        a, e = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); co.matrix_world = Matrix.Translation(Vector((0, .1 if False else .1, .35)) + d * 3.1) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.render.filepath = S + f'work/pv{k}.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(S + f'work/pv{k}.png'))
    cv2.imwrite(S + 'renders/check/pair.jpg', np.vstack([np.hstack(I[:2]), np.hstack(I[2:])]))
