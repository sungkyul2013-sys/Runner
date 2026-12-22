"""The family kitchen (Italian Flat by Flavio Della Tommasa, CC-BY) relit for the film. Blender coordinates, metres."""
import bpy, math, os, sys, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
from actor import G, nodes

LAMP = Vector((2.52, 2.56, 1.50)); SEAT = Vector((2.39, 1.93, 0.))
K = lambda t: {2400: (1, .50, .20), 2700: (1, .58, .28), 3000: (1, .66, .38), 4000: (1, .80, .62), 6500: (1, .98, .95), 9000: (.70, .82, 1.)}[t]


def emit(name, col, s):
    m, t, o = nodes(name); g = G(t); e = g.new('Emission', Color=(*col, 1), Strength=s); t.links.new(e.outputs[0], o.inputs[0]); return m


def area(name, loc, at, w, h, e, col, spread=180, cam=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color, l.spread = w, h, e, col, math.radians(spread); o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = cam; bpy.context.scene.collection.objects.link(o); return o


def lathe(name, prof, mat, loc, n=96, thick=0.):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); p = np.array(prof); V = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:2], n, 1)], -1).reshape(-1, 3); m = len(p); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new(name, me); o.location = loc; bpy.context.scene.collection.objects.link(o)
    if thick: s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick
    return o


def movie_plane(name, path, loc, size, rot, strength, frames=0, start=0, blur=0.):
    m, t, out = nodes(name); g = G(t); im = bpy.data.images.load(path); n = g.new('TexImage', {'image': im, 'interpolation': 'Cubic', 'extension': 'EXTEND'})
    if frames: im.source = 'MOVIE'; n.image_user.frame_duration = frames; n.image_user.frame_start = 1; n.image_user.frame_offset = start; n.image_user.use_auto_refresh = True
    e = g.new('Emission', Strength=strength); g.set(e, 'Color', n.outputs[0]); t.links.new(e.outputs[0], out.inputs[0]); me = bpy.data.meshes.new(name); w, h = size[0] / 2, size[1] / 2; me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(); [setattr(u.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; bpy.context.scene.collection.objects.link(o); return o


def load(blend): bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False, use_scripts=False); return bpy.context.scene


def night(sc, window=None, lamp=26., glow=1., frames=0, start=0):
    for o in sc.objects:
        if o.type == 'LIGHT': o.hide_render = True
    for c in ('OutDoor', 'Tree', 'LGT InDoor', 'PRTL Lgt'):
        if c in bpy.data.collections: bpy.data.collections[c].hide_render = True
    w = bpy.data.worlds.new('night'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.010, .016, .030, 1); sc.world = w
    for o in [x for x in bpy.data.collections['Dinner'].all_objects if x]:      # clear the table; pull out her chair
        if o.type == 'MESH' and o.name not in ('Table Kitchen',) and 'Watch' not in o.name and not any(k in (o.parent.name if o.parent else '') for k in ('Chair',)) and .6 < o.matrix_world.translation.z < 1.2: o.hide_render = True
    # opal glass pendant over the table
    r = .15; a = np.linspace(math.pi * .035, math.pi * .93, 40); m, t, out = nodes('opal'); g = G(t); e = g.new('Emission', Color=(*K(2700), 1), Strength=lamp * .62); d = g.new('BsdfPrincipled', Roughness=.12); g.set(d, 'Base Color', (.9, .88, .84, 1)); ad = g.new('AddShader'); g.set(ad, 0, e.outputs[0]); g.set(ad, 1, d.outputs[0]); t.links.new(ad.outputs[0], out.inputs[0]); lathe('pendant', np.c_[np.sin(a) * r, np.cos(a) * r], m, LAMP)
    b = bpy.data.materials.new('brass'); b.use_nodes = True; p = b.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.55, .36, .16, 1); p.inputs['Metallic'].default_value = 1; p.inputs['Roughness'].default_value = .28; lathe('cap', [(0, .055), (.018, .054), (.020, .030), (.040, .012), (.044, 0), (.030, -.004)], b, LAMP + Vector((0, 0, r * .985))); k = bpy.data.materials.new('cord'); k.use_nodes = True; k.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .018, .016, 1); lathe('cord', [(.0022, 0), (.0022, 1.1)], k, LAMP + Vector((0, 0, r + .05)), 12)
    if window: movie_plane('city', window, (2.54, -.55, 1.62), (3.9, 2.19), (math.pi / 2, 0, math.pi), 1.15 * glow, frames, start)
    area('moon', (2.54, .02, 1.75), (2.45, 2.0, 1.25), 1.75, 1.0, 5.5 * glow, K(9000), 150)          # street light through the wet glass
    area('counter', (4.45, .62, 1.33), (4.45, .45, .9), .9, .03, .9 * glow, K(3000), 160); fl = bpy.data.objects.get('Point Porada Lamp')
    if fl: fl.hide_render = False; fl.data.energy = 5.; fl.data.color = K(2700)
    if 'Lamp' in bpy.data.collections: bpy.data.collections['Lamp'].hide_render = False


def camera(sc, loc, at, lens, fstop=0., focus=None, sensor=36.):
    c = bpy.data.cameras.new('shot'); c.lens, c.sensor_width, c.clip_start = lens, sensor, .02; o = bpy.data.objects.new('shot', c); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus or (Vector(at) - Vector(loc)).length; c.dof.aperture_blades = 9
    return o


def quality(sc, spp, res, out, lim='2048', fmt='JPEG', thr=.03):
    c, r = sc.cycles, sc.render; r.engine = 'CYCLES'; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.texture_limit_render = lim; r.use_simplify = True; r.simplify_subdivision_render = 2; r.use_persistent_data = False; r.use_compositing = r.use_sequencer = False; r.resolution_x, r.resolution_y, r.resolution_percentage = *res, 100; r.image_settings.file_format = fmt; r.filepath = out
    if fmt == 'JPEG': r.image_settings.quality = 93
    else: r.image_settings.color_depth = '16'
    v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = 0.; v.gamma = 1.
