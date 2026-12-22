"""Neutral studio look at a dressed performer. python studio.py -- '{json}'"""
import bpy, sys, os, json, math, time, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import cast, body as bd, set_kitchen as K
from actor import Z

a = json.loads(sys.argv[sys.argv.index('--') + 1]); p = json.load(open(a['paths'])); T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
A = cast.Actor(a['who'], p, outfit=a.get('outfit'), density=a.get('density', .6), cfg=a.get('hair'), fuzz=a.get('fuzz', False)); R = bd.rot(bd.ex, a.get('pitch', 0.) + 1e-9) @ bd.rot(bd.ey, a.get('turn', 0.) + 1e-9); V = np.load(f"{p['actors']}/{a['who']}/base.npz")['V'].astype(float)
if 'perf' in a: Pf = cast.Performance(p['gnm'], f"{p['actors']}/{a['who']}/base.npz", p['perf'] + '/' + a['perf']); V, N, H = Pf.at(a.get('src', 0)); A.play(V, R @ N, H, brim=a.get('brim', .08))
else: A.play(V, R, np.eye(3), brim=a.get('brim', .08))
print('built', round(time.time() - T0, 1), flush=True)
mid = Vector(Z((A.H.eyes['left']['pos'] + A.H.eyes['right']['pos']) / 2)); d = a.get('dist', 1.2); at = mid + Vector(a.get('aim', (0, 0, -.06))); cp = math.radians(a.get('up', 0.)); views = a.get('views', [a.get('yaw', -25)])
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.030, .034, .042, 1); w.node_tree.nodes['Background'].inputs[1].default_value = a.get('env', 1.); sc.world = w
k = a.get('key_side', 1); K.area('key', mid + Vector((.85 * k, -.95, .60)), mid, .55, .55, a.get('key', 15.), K.K(4000), 140); K.area('fill', mid + Vector((-1.1 * k, -1.2, .1)), mid, 1.2, 1.2, a.get('fill', 3.), K.K(6500)); K.area('rim', mid + Vector((-.75 * k, .85, .55)), mid, .35, 1.0, a.get('rim', 18.), K.K(9000), 120); K.area('hair', mid + Vector((.5 * k, .7, .95)), mid, .5, .3, a.get('top', 9.), K.K(4000), 120)
K.quality(sc, a.get('spp', 16), a.get('res', [640, 640]), a['out'], '4096', thr=a.get('thr', .03)); sc.render.use_simplify = False; sc.cycles.texture_limit_render = 'OFF'; sc.view_settings.exposure = a.get('exp', 0.); sc.cycles.transparent_max_bounces = 32; 
for j, yw in enumerate(views):
    y = math.radians(yw); loc = at + Vector((math.sin(y) * math.cos(cp), -math.cos(y) * math.cos(cp), math.sin(cp))) * d; cam = K.camera(sc, loc, at, a.get('lens', 70), a.get('fstop', 4.), None); cam.data.dof.focus_distance = (mid - loc).length - .02; sc.render.filepath = a['out'] if len(views) == 1 else a['out'].replace('.jpg', f'_{j}.jpg'); t = time.time(); bpy.ops.render.render(write_still=True); print('frame', round(time.time() - t, 1), 's', flush=True)
if len(views) > 1:
    import cv2; cv2.imwrite(a['out'], np.hstack([cv2.imread(a['out'].replace('.jpg', f'_{j}.jpg')) for j in range(len(views))]), [cv2.IMWRITE_JPEG_QUALITY, 93])
