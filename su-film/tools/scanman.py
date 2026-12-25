"""scanman.py take frame   which object is seen first from the front, on a grid (letters), to find what sticks through the cloak"""
import sys, os, numpy as np, bpy; sys.path.insert(0, '/home/user/Runner/su-film/src'); import inkman, manview; from mathutils import Matrix, Vector
R0 = '/tmp/claude-0/s/673020358756/scratchpad'; a = sys.argv[sys.argv.index('--') + 1:]; t, f = a[0], int(a[1]); m = inkman.Man(R0 + '/paths.json'); bpy.ops.wm.read_factory_settings(use_empty=True); fo = next(f'{R0}/work/{q}/{t}' for q in ('man5', 'man4') if os.path.exists(f'{R0}/work/{q}/{t}_tunic.npz')); z = np.load(fo + '.npz'); v = manview.View(m, Matrix.Identity(4), lantern='left', clean=True); v.wear(np.load(fo + '_tunic.npz')['X']); os.path.exists(fo + '_scarf.npz') and v.muffle(np.load(fo + '_scarf.npz')['X'], R0 + '/actors/son/base.npz'); v.set(z['X'][f], z['G'][f], z['o'][f], (0., 0.), f)
G = z['G'][f][0]; fw = manview.Z((G @ np.array([0, 0, 1.]))[None])[0]; fw[2] = 0; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.]); c = manview.Z(z['o'][f][0][None])[0]; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); names = {}
for h in np.arange(1.35, .05, -.05):
    row = ''
    for x in np.arange(-.6, .6, .03):
        o = Vector((c[0], c[1], 0)) + Vector(fw) * 2. + Vector(rt) * float(x) + Vector((0, 0, float(h))); ok, loc, n, i, ob, _ = bpy.context.scene.ray_cast(dg, o, Vector(-fw))
        row += ' ' if not ok else names.setdefault(ob.name, chr(97 + len(names)))
    print(f'{h:.2f} {row}')
print(names)

# WHERE: details of every hit on the inner coat below the arms
from scipy.spatial import cKDTree
X = manview.Z(z['X'][f].astype(float))[:m.info['nc']]; kd = cKDTree(X); tv = manview.Z(np.load(fo + '_tunic.npz')['X'][f].astype(float)); tk = cKDTree(tv); co = np.empty(len(bpy.data.objects['tunic'].data.vertices) * 3); bpy.data.objects['tunic'].data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
for h in np.arange(.85, .6, -.025):
    for x in np.arange(-.6, .6, .03):
        o = Vector((c[0], c[1], 0)) + Vector(fw) * 2. + Vector(rt) * float(x) + Vector((0, 0, float(h))); ok, loc, n, i, ob, _ = bpy.context.scene.ray_cast(dg, o, Vector(-fw))
        if ok and ob.name == 'tunic': d, j = tk.query(np.array(loc)); e, k = kd.query(np.array(loc)); print(f'h {h:.3f} x {x:.2f} nearest simulated coat point {100*d:.1f} cm (pattern {v.tn.P[j].round(2)}), cloak point {100*e:.1f} cm')
