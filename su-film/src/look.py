"""Look-development stills of the CG head."""
import bpy, sys, os, math, time, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import actor
a = json.loads(sys.argv[sys.argv.index('--') + 1]); T = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.scale_length = 1
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = a.get('spp', 48); c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 10; c.transparent_max_bounces = 24; c.transmission_bounces = 8; c.sample_clamp_indirect = 6; c.caustics_refractive = False; c.caustics_reflective = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = a.get('look', 'AgX - Medium High Contrast'); sc.view_settings.exposure = a.get('exp', 0.)
H = actor.Head(a['base'], a['maps'], eye_red=a.get('eye_red', .35)); V = H.V0
if a.get('verts'): V = np.load(a['verts'])['V'][a.get('i', 0)].astype(np.float64)
H.update(V, flush=a.get('flush', 0.), pupil=a.get('pupil', 2.1))
if a.get('hair'): import hair; hair.attach(H, a['hair'], V)
def look(o, at):
    from mathutils import Vector
    o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('c'); cam.lens = a.get('lens', 85); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; tg = a.get('target', [0, -.11, .285]); yaw, pit, dist = math.radians(a.get('yaw', 0)), math.radians(a.get('pitch', 0)), a.get('dist', .75)
co.location = (tg[0] + dist * math.sin(yaw) * math.cos(pit), tg[1] - dist * math.cos(yaw) * math.cos(pit), tg[2] + dist * math.sin(pit)); look(co, tg); cam.clip_start = .01
if a.get('fstop'): cam.dof.use_dof = True; cam.dof.aperture_fstop = a['fstop']; cam.dof.focus_distance = a.get('focus', dist - .0)
def area(loc, at, w, h, e, col):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = h; l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; sc.collection.objects.link(o); look(o, at); return o
at = (0, -.09, .28)
for L in a.get('lights', [[(-.75, -.95, .75), .55, .55, 9, (1, .86, .70)], [(.9, .35, .55), .25, .9, 7, (.60, .76, 1.)], [(.5, -1.2, .0), .9, .9, .9, (.8, .88, 1)]]): area(L[0], at, *L[1:])
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*a.get('world', [.012, .014, .018]), 1); sc.world = w
sc.render.resolution_x, sc.render.resolution_y = a.get('res', [900, 900]); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = a['out']
print('built', round(time.time() - T, 1), flush=True); T = time.time(); bpy.ops.render.render(write_still=True); print('rendered', round(time.time() - T, 1), flush=True)
