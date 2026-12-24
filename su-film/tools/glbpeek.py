"""glbpeek.py -- out.jpg uid[,az] ...   small lit pictures of downloaded models with their size and face count"""
import bpy, sys, math, os, numpy as np, cv2
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out, U = a[0], a[1:]; S = '/tmp/claude-0/s/673020358756/scratchpad/'; I = []
for u in U:
    u, *az = u.split(','); az = float(az[0]) if az else 35.; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    try: bpy.ops.import_scene.gltf(filepath=f'{S}assets/objaverse/{u}.glb')
    except Exception as e: print(u, 'failed', e); continue
    bpy.context.view_layer.update(); P = []; nf = 0
    for o in sc.objects:
        if o.type == 'MESH' and len(o.data.vertices): V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', V); M = np.array(o.matrix_world); P.append(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); nf += len(o.data.polygons)
    P = np.concatenate(P); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; r = np.linalg.norm(hi - lo) / 2; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .58, .62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    L = bpy.data.lights.new('s', 'SUN'); L.energy = 3.; L.angle = .1; lo_ = bpy.data.objects.new('s', L); sc.collection.objects.link(lo_); lo_.rotation_euler = (math.radians(50), 0, math.radians(az + 40)); cam = bpy.data.cameras.new('c'); cam.lens = 60; cam.clip_end = 1e5; cam.clip_start = r * .01; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; d = Vector((math.sin(math.radians(az)) * .92, -math.cos(math.radians(az)) * .92, .38)); co.location = Vector(c) + d * r * 3.6; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.render.resolution_x = 420; sc.render.resolution_y = 360; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.render.filepath = f'/tmp/claude-0/s/673020358756/scratchpad/work/pk_{u[:6]}.png'; bpy.ops.render.render(write_still=True); im = np.ascontiguousarray(cv2.imread(sc.render.filepath)); n = [o.name for o in sc.objects if o.type == 'MESH']; cv2.putText(im, f'{u[:6]} {"x".join("%.3g" % v for v in hi - lo)} f{nf} m{len(n)}', (6, 16), 0, .45, (0, 0, 220), 1, cv2.LINE_AA); I.append(im); print(u, hi - lo, nf, n[:12], flush=True)
k = 4; I += [np.zeros_like(I[0])] * (-len(I) % k); cv2.imwrite(out, np.vstack([np.hstack(I[i:i + k]) for i in range(0, len(I), k)]), [1, 88])
