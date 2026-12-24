"""A canvas haversack, cut and sewn, packed with a blanket and a tin, hung on the belt, its flap thrown over and strapped down.
Local frame in metres: x across, y up (0 = upper edge), z away from the wearer's back (0 = touching it).
python haversack.py out.npz [seed]"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector
W, H, D = .300, .225, .088


def box(nx=60, ny=45, nz=18, r=.020):
    """A closed box of cloth with rounded edges: vertices, quads, uv in metres (per corner), distance to the nearest seam."""
    P, F, U = [], [], []; key = {}
    def vid(p):
        k = tuple(np.round(p * 1e5).astype(int))
        if k not in key: key[k] = len(P); P.append(p)
        return key[k]
    def face(o, a, b, na, nb, off):
        g = [[vid(o + a * (i / na) + b * (j / nb)) for j in range(nb + 1)] for i in range(na + 1)]; la, lb = np.linalg.norm(a), np.linalg.norm(b)
        for i in range(na):
            for j in range(nb): F.append((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])); U.extend([(off[0] + la * i / na, off[1] + lb * j / nb), (off[0] + la * (i + 1) / na, off[1] + lb * j / nb), (off[0] + la * (i + 1) / na, off[1] + lb * (j + 1) / nb), (off[0] + la * i / na, off[1] + lb * (j + 1) / nb)])
    X, Y, Z = np.array([W, 0, 0]), np.array([0, H, 0]), np.array([0, 0, D]); o = np.array([-W / 2, -H, 0])
    face(o + Z, X, Y, nx, ny, (0, 0)); face(o + X, -X, Y, nx, ny, (.5, 0)); face(o, Z, Y, nz, ny, (1., 0)); face(o + X + Z, -Z, Y, nz, ny, (1.2, 0)); face(o, X, Z, nx, nz, (0, .5)); face(o + Y + Z, X, -Z, nx, nz, (0, .7)); P = np.array(P); c = np.array([0, -H / 2, D / 2]); h = np.array([W, H, D]) / 2; q = P - c; e = np.sort(h - np.abs(q), axis=1); seam = e[:, 1]; core = np.sign(q) * np.minimum(np.abs(q), h - r); d = q - core; n = np.linalg.norm(d, axis=1, keepdims=True); k = (np.abs(q) > h - r).sum(1) > 1; q = np.where(k[:, None], core + d / np.maximum(n, 1e-9) * r, q); return q + c, np.array(F), np.array(U), seam


def obj(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def solid(o, t=.0018, fr=20.): o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = t; o.collision.thickness_inner = .02; o.collision.cloth_friction = fr; return o


def cloth(o, pin, mass, bend, frames, quality=10, shrink=None, sm=.0):
    g = o.vertex_groups.new(name='pin'); [g.add([int(i)], float(w), 'REPLACE') for i, w in zip(*pin)]; m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = quality; s.mass = mass; s.air_damping = 2.; s.tension_stiffness = s.compression_stiffness = 30.; s.shear_stiffness = 9.; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 10.; s.shear_damping = 5.; s.bending_damping = 1.; s.bending_model = 'ANGULAR'; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.; c = m.collision_settings; c.collision_quality = 4; c.distance_min = .0016; c.friction = 10.; c.use_self_collision = False; m.point_cache.frame_end = frames
    if shrink is not None: q = o.vertex_groups.new(name='shrink'); [q.add([int(i)], float(w), 'REPLACE') for i, w in zip(*shrink)]; s.vertex_group_shrink = 'shrink'; s.shrink_min = 0.; s.shrink_max = sm
    return m


def run(o, frames, sc):
    for f in range(1, frames + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', P); return P.reshape(-1, 3).astype(float)


def make(out, seed=1, sx=.082):
    """sx: the two straps run at x = +-sx."""
    r = np.random.default_rng(seed); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24; sc.gravity = (0, -9.81, 0); t = time.time(); V, F, uv, seam = box(); V0 = V.copy(); V = V + r.normal(0, .0007, V.shape) * (seam > .01)[:, None]
    # the packed body: hangs by its upper back edge, leans on the wearer, bulges low, pulled in by the straps
    o = obj('body', V, F); wall = solid(obj('back', np.array([[-.5, -.6, -.001], [.5, -.6, -.001], [.5, .3, -.001], [-.5, .3, -.001]]), np.array([[0, 1, 2, 3]]))); top = np.nonzero((V0[:, 1] > -.006) & (V0[:, 2] < .012))[0]; st = np.exp(-((np.abs(V0[:, 0]) - sx) / .011) ** 2) * (V0[:, 2] > .02); k = np.nonzero(st > .02)[0]; m = cloth(o, (top, np.ones(len(top))), .0016, .9, 46, shrink=(k, st[k]), sm=.13); s = m.settings; s.use_pressure = True; s.use_pressure_volume = True; s.target_volume = W * H * D * .93; s.uniform_pressure_force = 1.1; s.pressure_factor = 1.; s.fluid_density = 2.4; B = run(o, 46, sc); print('body', np.ptp(B, axis=0).round(3), round(time.time() - t, 1), 's', flush=True)
    # the flap: sewn to the upper back edge, over the top and half way down the front, its lower edge held by the straps
    o.hide_render = True; bpy.data.objects.remove(o); hull = solid(obj('hull', B, F), .0020, 30.); L = .235; nu, nv = 62, 48; u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); w = W * .5 + .004; cut = 1 - .10 * np.clip(np.abs(u) - .82, 0, 1) / .18 * ss_(v); x = u * w; l = v * L * cut; topz = B[:, 1].max(); path = np.array([[.0, .0], [.012, .010], [D * .5, .017], [D + .006, .008], [D + .016, -.02], [D + .018, -.30]]); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; z, y = np.interp(l, arc, path[:, 0]), np.interp(l, arc, path[:, 1]) + max(topz, 0) + .004; P = np.stack([x, y, z], -1).reshape(-1, 3); i = np.arange(nu * nv).reshape(nu, nv); Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = obj('flap', P, Q); a = np.nonzero(v.ravel() < .03)[0]; e = np.nonzero((np.abs(np.abs(x.ravel()) - sx) < .011) & (v.ravel() > .90))[0]; m = cloth(f, (np.r_[a, e], np.r_[np.ones(len(a)), np.full(len(e), .85)]), .0012, .55, 50, quality=12)
    f.shape_key_add(name='Basis'); key = f.shape_key_add(name='pull'); T = P.copy(); hz = lambda q: max([B[j, 2] for j in np.nonzero(np.hypot(B[:, 0] - q[0], B[:, 1] - q[1]) < .008)[0]] or [D]); T[e] = [[q[0], q[1] - .004, hz(q) + .0035] for q in P[e]]; [setattr(key.data[int(j)], 'co', Vector(T[j])) for j in range(len(T))]; key.value = 0.; key.keyframe_insert('value', frame=4); key.value = 1.; key.keyframe_insert('value', frame=30); G_ = run(f, 50, sc); print('flap', np.ptp(G_, axis=0).round(3), round(time.time() - t, 1), 's', flush=True); fuv = np.stack([x, l], -1).reshape(-1, 2)[Q].reshape(-1, 2); fs = np.minimum(np.minimum((w - np.abs(x)), l * 0 + 9), (v.max(1, keepdims=True) - v) * L).ravel()
    np.savez_compressed(out, body=B, bodyF=F, bodyuv=uv, bodyseam=seam, flap=G_, flapF=Q, flapuv=fuv, flapseam=fs, sx=sx); return B, F, G_, Q


def ss_(v): q = np.clip((v - .55) / .45, 0, 1); return q * q * (3 - 2 * q)


def look(path, out):
    """Clay picture from two sides, to judge the folds."""
    import cv2; z = np.load(path); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; I = []
    for n in ('body', 'flap'): o = obj(n, z[n][:, [0, 2, 1]] * [1, -1, 1], z[n + 'F']); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.20, .17, .10, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; o.data.materials.append(m); o.modifiers.new('s', 'SUBSURF').render_levels = 1
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .53, .58, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6; l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.; l.angle = .2; lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(48), 0, math.radians(-40)); cam = bpy.data.cameras.new('c'); cam.lens = 60; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = 700; sc.render.resolution_y = 560; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
    for az in (-90, -48): d = Vector((math.cos(math.radians(az)) * .97, math.sin(math.radians(az)) * .97, .22)); co.location = Vector((0, -.04, -.115)) + d * .72; co.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sc.render.filepath = out[:-4] + '_.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(sc.render.filepath))
    cv2.imwrite(out, np.hstack(I), [1, 92]); os.remove(out[:-4] + '_.png')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'look': look(a[1], a[2])
    else: make(a[0], int(a[1]) if len(a) > 1 else 1)
