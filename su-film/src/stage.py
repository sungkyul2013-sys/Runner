"""Sky, sun, camera, render settings and the finishing pass shared by the paper-world shots."""
import bpy, math, os, sys, time, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
from actor import G, nodes


def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene


def sky(sc, top=(.20, .24, .30), low=(.62, .64, .66), ground=(.30, .29, .27), strength=1., blots=(), power=.55, glow=()):
    """Vertical gradient; blots are huge soft shapes (azimuth, elevation, width, height, darkness) hanging over the land."""
    w = bpy.data.worlds.new('sky'); w.use_nodes = True; t = w.node_tree; t.nodes.clear(); g = G(t); out = t.nodes.new('ShaderNodeOutputWorld'); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['Generated']); z = sp.outputs[2]; up = g.m('POWER', g.m('MAXIMUM', z, 0.), power); c = g.mix(up, (*low, 1), (*top, 1)); c = g.mix(g.ramp(z, -.02, -.10), c, (*ground, 1))
    for az, el, wd, ht, dk, col, *soft in blots:
        a, e = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); r = Vector((-math.sin(a), math.cos(a), 0)); u = r.cross(d) * -1; n = tc.outputs['Generated']
        def dot(v): x = g.new('VectorMath', {'operation': 'DOT_PRODUCT'}); g.set(x, 0, n); x.inputs[1].default_value = v; return x.outputs['Value']
        q = g.m('SQRT', g.m('ADD', g.m('POWER', g.m('DIVIDE', dot(r), math.sin(math.radians(wd))), 2.), g.m('POWER', g.m('DIVIDE', dot(u), math.sin(math.radians(ht))), 2.))); f = g.m('MULTIPLY', g.ramp(q, 1 + soft[0], 1 - soft[0]) if soft else g.ramp(q, 1.25, .45), g.ramp(dot(d), 0., .3)); c = g.mix(g.m('MULTIPLY', f, dk), c, (*col, 1))
    for az, el, wd, k, col in glow:      # light soaked into dusty air around the sun: (azimuth, elevation, width in degrees, strength, colour)
        a, e = math.radians(az), math.radians(el); x = g.new('VectorMath', {'operation': 'DOT_PRODUCT'}); g.set(x, 0, tc.outputs['Generated']); x.inputs[1].default_value = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); f = g.m('MULTIPLY', g.m('POWER', g.m('MAXIMUM', x.outputs['Value'], 0.), .693 / (1 - math.cos(math.radians(wd)))), k); q = g.new('Mix', {'data_type': 'RGBA', 'blend_type': 'ADD'}); q.inputs[0].default_value = 1.; h = g.new('VectorMath', {'operation': 'SCALE'}); h.inputs[0].default_value = col; g.set(h, 'Scale', f); t.links.new(c if hasattr(c, 'links') else c, q.inputs[6]); t.links.new(h.outputs[0], q.inputs[7]); c = q.outputs[2]
    b = g.new('Background', Strength=strength); g.set(b, 'Color', c); t.links.new(b.outputs[0], out.inputs[0]); sc.world = w; return w


def sun(sc, az, el, e, col=(1, .93, .84), size=1.2):
    """az: compass angle the light comes from (degrees, x axis = 0), el: height."""
    l = bpy.data.lights.new('sun', 'SUN'); l.energy, l.color, l.angle = e, col, math.radians(size); o = bpy.data.objects.new('sun', l); a, h = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); return o


def aim_sun(az, el, e=None):
    """The same light standing somewhere else: a flare on its way down, a day going by."""
    o = bpy.data.objects['sun']; a, h = math.radians(az), math.radians(el); o.rotation_euler = Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h))).to_track_quat('Z', 'Y').to_euler(); o.data.energy = o.data.energy if e is None else e


def lamp(sc, loc, e, col=(1, .55, .22), r=.06, name='lamp'): l = bpy.data.lights.new(name, 'POINT'); l.energy, l.color, l.shadow_soft_size = e, col, r; o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o); return o


def key(sc, loc, at, w, h, e, col, spread=70, name='key'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color, l.spread = w, h, e, col, math.radians(spread); o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o); return o


def aim(o, eye, at, roll=0.):
    from mathutils import Quaternion
    o.location = eye; o.rotation_quaternion = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll))


def camera(sc, loc, at, lens=35., fstop=0., focus=None, roll=0., clip=3000.):
    c = bpy.data.cameras.new('cam'); c.lens, c.sensor_width, c.clip_start, c.clip_end = lens, 36., .05, clip; o = bpy.data.objects.new('cam', c); q = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_mode = 'QUATERNION'; from mathutils import Quaternion; o.location = loc; o.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(roll)); sc.collection.objects.link(o); sc.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus or (Vector(at) - Vector(loc)).length; c.dof.aperture_blades = 0
    return o


def settings(sc, w=960, spp=48, thr=.02, aspect=2.388, bounces=5, volume=False, threads=0, gpu=False):
    r, c = sc.render, sc.cycles; r.engine = 'CYCLES'; c.device = 'GPU' if gpu else 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = min(16, spp); c.use_denoising = False; c.max_bounces = bounces; c.diffuse_bounces = min(3, bounces); c.glossy_bounces = 3; c.transmission_bounces = bounces; c.transparent_max_bounces = 8; c.volume_bounces = 0; c.sample_clamp_indirect = 6.; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True; r.resolution_x, r.resolution_y, r.resolution_percentage = w, int(round(w / aspect / 2)) * 2, 100; r.film_transparent = False; r.use_persistent_data = False; sc.cycles_curves.shape = 'THICK'; sc.cycles_curves.subdivisions = 2
    if threads: r.threads_mode, r.threads = 'FIXED', threads
    v = sc.view_layers[0]; v.use_pass_z = True; v.cycles.denoising_store_passes = True; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'


def shoot(sc, path):
    t = time.time(); sc.render.filepath = path; bpy.ops.render.render(write_still=True); return time.time() - t
