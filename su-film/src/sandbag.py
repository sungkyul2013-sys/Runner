"""Sandbags as they are: two sheets of burlap sewn along three sides, filled with damp earth, the mouth turned under. The fill presses on the
cloth like a heavy liquid (more at the bottom than at the top), the bag slumps on the ground and is trodden flat by the next course.
python sandbag.py out_dir first last     simulates bags first..last-1 -> <n>.npz (V, F, uv, seam, up)"""
import bpy, sys, os, math, time, numpy as np


def flat(L, W, nu, nv, rng):
    """Two sheets with a common border, a thin lens to start with. uv in metres; the back sheet is laid next to the front one."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); edge = np.minimum(np.minimum(u, 1 - u) * L, np.minimum(v, 1 - v) * W); r = .035; cx, cy = np.abs(u - .5) * L, np.abs(v - .5) * W; k = np.maximum(cx - (L / 2 - r), 0), np.maximum(cy - (W / 2 - r), 0); d = np.hypot(*k); x, y = (u - .5) * L, (v - .5) * W; s = np.where((k[0] > 0) & (k[1] > 0), np.minimum(1, r / np.maximum(d, 1e-9)), 1.); x = np.where(s < 1, np.sign(x) * (L / 2 - r + k[0] * s), x); y = np.where(s < 1, np.sign(y) * (W / 2 - r + k[1] * s), y); z = .012 * np.sqrt(np.clip(edge / .06, 0, 1)) + .0015 * rng.normal(0, 1, u.shape) * (edge > .01)
    top = np.stack([x, y, z], -1).reshape(-1, 3); bot = np.stack([x, y, -z], -1).reshape(-1, 3); i = np.arange(nu * nv).reshape(nu, nv); border = np.zeros((nu, nv), bool); border[[0, -1]] = border[:, [0, -1]] = True; b = border.ravel(); new = np.cumsum(~b) - 1 + nu * nv; j = np.where(b, i.ravel(), new).reshape(nu, nv); V = np.r_[top, bot[~b]]; q = lambda k: np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); F = np.r_[q(i), q(j)[:, ::-1]]; U = np.stack([u * L, v * W], -1).reshape(-1, 2); ut = U[q(i)]; ub = U[q(i)][:, ::-1] + [0, W + .013]; seam = np.r_[edge.ravel(), edge.ravel()[~b]]; return V, F, np.r_[ut, ub].reshape(-1, 2), seam


def mesh(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def one(n, out, nu=76, nv=43, frames=60):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24; r = np.random.default_rng(100 + n); L, W = r.uniform(.66, .73), r.uniform(.37, .41); V, F, uv, seam = flat(L, W, nu, nv, r); V[:, 2] += .05; o = mesh('bag', V, F); m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 7; s.mass = float(os.environ.get('MASS', .004)); s.air_damping = 1.; s.tension_stiffness = s.compression_stiffness = 38.; s.shear_stiffness = 14.; s.bending_stiffness = .35; s.tension_damping = s.compression_damping = 12.; s.shear_damping = 6.; s.bending_damping = .8; s.bending_model = 'ANGULAR'; s.use_pressure = True; s.use_pressure_volume = True; s.target_volume = r.uniform(.0165, .0195); s.uniform_pressure_force = float(os.environ.get('PRES', 2.)) * r.uniform(.9, 1.2); s.pressure_factor = 1.; s.fluid_density = float(os.environ.get('RHO', 1.5)); c = m.collision_settings; c.collision_quality = 3; c.distance_min = .003; c.use_self_collision = False; c.friction = 12.
    g = mesh('ground', np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0.]]), np.array([[0, 1, 2, 3]])); g.modifiers.new('c', 'COLLISION'); g.collision.thickness_outer = .004; g.collision.cloth_friction = 25.
    # the next course treads on it: a plate that is not quite flat comes down
    k = np.linspace(-.6, .6, 41); X, Y = np.meshgrid(k, k); a = r.uniform(-.05, .05, 2); Z = a[0] * X + a[1] * Y + .010 * np.cos(X * 6.5 + r.uniform(0, 6)) + .006 * np.cos(Y * 11 + r.uniform(0, 6)); i = np.arange(41 * 41).reshape(41, 41); p = mesh('plate', np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)); p.modifiers.new('c', 'COLLISION'); p.collision.thickness_outer = .004; p.collision.cloth_friction = 25.; h = r.uniform(.128, .146); p.location.z = .55; p.keyframe_insert('location', frame=18); p.location.z = h; p.keyframe_insert('location', frame=42); p.keyframe_insert('location', frame=frames)
    m.point_cache.frame_end = frames; t = time.time()
    for f in range(1, frames + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P = np.empty(len(V) * 3, np.float32); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3); np.savez_compressed(f'{out}/{n}.npz', V=P, F=F.astype(np.int32), uv=uv.astype(np.float32), seam=seam.astype(np.float32), size=np.array([L, W])); print(n, 'volume l', round(float(abs((P[F[:, 0]] * np.cross(P[F[:, 1]], P[F[:, 2]])).sum() + (P[F[:, 0]] * np.cross(P[F[:, 2]], P[F[:, 3]])).sum()) / 6 * 1000), 1), 'flat', round(L, 2), round(W, 2), 'filled', np.ptp(P, axis=0).round(3), round(time.time() - t, 1), 's', flush=True); return P, F


if __name__ == '__main__':
    out, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(out, exist_ok=True)
    for n in range(a, b): one(n, out)
