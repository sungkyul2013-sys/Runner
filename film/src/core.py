"""Core helpers for the procedural short film: render setup, math, mesh + material DSL,
camera / keyframe utilities.  Everything is generated from code (no external assets).

Blender (as the `bpy` module, v5.0) + Cycles path tracer.
"""
import math
import random

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix, Quaternion

FPS = 24
DEPTH_NODE = None
RES_W, RES_H = 1280, 536  # 2.39:1 scope


# --------------------------------------------------------------------------- math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else 0.0
    return t * t * (3 - 2 * t)


def smootherstep(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else 0.0
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_in(t, p=2.0):
    return clamp(t) ** p


def ease_out(t, p=2.0):
    return 1 - (1 - clamp(t)) ** p


def ease_out_back(t, s=1.70158):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def remap(x, a, b, c=0.0, d=1.0):
    return c + (d - c) * clamp((x - a) / (b - a))


def vlerp(a, b, t):
    return Vector(a) * (1 - t) + Vector(b) * t


def catmull(pts, u):
    """Catmull-Rom through Vector points, u in [0,1]."""
    n = len(pts) - 1
    if n < 1:
        return Vector(pts[0])
    x = clamp(u) * n
    i = min(int(x), n - 1)
    t = x - i
    p0 = Vector(pts[max(i - 1, 0)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[i + 1])
    p3 = Vector(pts[min(i + 2, n)])
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def noise1(t, seed=0, octaves=3):
    """Smooth pseudo-noise in about [-1, 1] (sum of sines with seeded phases)."""
    r = random.Random(seed * 7919 + 13)
    v, a, f = 0.0, 1.0, 1.0
    tot = 0.0
    for _ in range(octaves):
        v += a * math.sin(t * f * 2.1 + r.random() * 6.283) * 0.6 + a * math.sin(t * f * 3.7 + r.random() * 6.283) * 0.4
        tot += a
        a *= 0.5
        f *= 2.03
    return v / tot


def shake(t, amp=1.0, speed=1.0, seed=0):
    """Slow, organic hand-held drift (periods of ~1-5 s).  The old version fed the noise with t*speed*2.1 rad per frame, i.e. a 3-10 Hz
    vibration right at the Nyquist limit of 24 fps, which showed up as a nervous trembling camera."""
    tt = t * speed * 0.035
    return Vector((noise1(tt, seed, 2), noise1(tt, seed + 1, 2), noise1(tt, seed + 2, 2))) * amp


# --------------------------------------------------------------------------- scene + render config
FRAME_EXTRA = {}          # frame -> dict of extra per-frame data exported to camera.json (sun, fog colours, ...)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    return sc


def setup_render(sc, scale=1.0, samples=16, min_samples=4, threshold=0.04, exr=True):
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x = int(RES_W * scale) // 2 * 2
    sc.render.resolution_y = int(RES_H * scale) // 2 * 2
    sc.render.resolution_percentage = 100
    c = sc.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = threshold
    c.adaptive_min_samples = min_samples
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 5
    c.diffuse_bounces = 2
    c.glossy_bounces = 3
    c.transmission_bounces = 4
    c.transparent_max_bounces = 8
    c.volume_bounces = 1
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.denoising_prefilter = 'ACCURATE'
    c.seed = 7
    c.use_animated_seed = False
    c.denoising_quality = 'BALANCED'
    c.sample_clamp_indirect = 4.0
    c.sample_clamp_direct = 0.0
    c.volume_step_rate = 1.0
    c.volume_max_steps = 64
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.use_persistent_data = True
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR'
    sc.render.image_settings.color_depth = '16'
    sc.render.image_settings.exr_codec = 'DWAA'
    # depth pass -> separate EXR per frame via the compositor (used by the post-fog)
    sc.view_layers[0].use_pass_z = True
    ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    sc.compositing_node_group = ng
    rl = ng.nodes.new('CompositorNodeRLayers')
    fo = ng.nodes.new('CompositorNodeOutputFile')
    fo.format.media_type = 'IMAGE'
    fo.format.file_format = 'OPEN_EXR'
    fo.format.color_depth = '32'
    fo.format.color_mode = 'BW'
    fo.file_name = 'z_'
    fo.file_output_items.new('FLOAT', 'D')
    ng.links.new(rl.outputs['Depth'], fo.inputs[0])
    global DEPTH_NODE
    DEPTH_NODE = fo
    sc.render.use_file_extension = True


# --------------------------------------------------------------------------- objects
def link(obj, parent=None, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, size=0.05):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = size
    o.location = loc
    o.rotation_euler = rot
    link(o, parent)
    return o


def _finish_bm(bm, name, sharp_angle=38.0):
    ang = math.radians(sharp_angle)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) < ang
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me


def mesh_from_bm(bm, name, mat=None, bevel=0.0, segs=2, sharp_angle=38.0):
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET', segments=segs, profile=0.65, affect='EDGES')
    me = _finish_bm(bm, name, sharp_angle)
    if mat is not None:
        me.materials.append(mat)
    return me


def obj_from_mesh(me, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None, coll=None):
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    link(o, parent, coll)
    return o


def box(name, dims, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segs=2, parent=None, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    me = mesh_from_bm(bm, name, mat, bevel, segs)
    return obj_from_mesh(me, name, loc, rot, parent=parent)


def cyl(name, r1, r2, h, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), segs=16, bevel=0.0, parent=None, center=(0, 0, 0), bsegs=2, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    for v in bm.verts:
        v.co += Vector(center)
    me = mesh_from_bm(bm, name, mat, bevel, bsegs)
    return obj_from_mesh(me, name, loc, rot, parent=parent)


def sphere(name, r, mat=None, loc=(0, 0, 0), scale=(1, 1, 1), segs=24, rings=14, parent=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    except TypeError:
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, diameter=r)
    me = mesh_from_bm(bm, name, mat)
    return obj_from_mesh(me, name, loc, rot, scale, parent)


def grid_mesh(name, size_x, size_y, nx, ny, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5)
    for v in bm.verts:
        v.co.x *= size_x * 2
        v.co.y *= size_y * 2
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    if mat is not None:
        me.materials.append(mat)
    return me


def set_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def add_mod(obj, kind, **kw):
    m = obj.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


# --------------------------------------------------------------------------- materials DSL
class MB:
    """Tiny node-material builder."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new('ShaderNodeOutputMaterial')
        self.out.location = (1200, 0)

    def n(self, kind, inp=None, **attrs):
        node = self.nt.nodes.new(kind)
        for k, v in attrs.items():
            setattr(node, k, v)
        for k, v in (inp or {}).items():
            if k in node.inputs:
                try:
                    node.inputs[k].default_value = v
                except TypeError:
                    node.inputs[k].default_value = type(node.inputs[k].default_value)(v) if not hasattr(v, '__len__') else v
        return node

    def l(self, a, b):
        self.nt.links.new(a, b)

    def ramp(self, fac, stops, interp='LINEAR'):
        """stops = [(pos, (r,g,b,a)), ...] -> ColorRamp node linked from fac (socket)."""
        r = self.n('ShaderNodeValToRGB')
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        while len(els) > len(stops):
            els.remove(els[-1])
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = c if len(c) == 4 else (*c, 1)
        if fac is not None:
            self.l(fac, r.inputs['Fac'])
        return r

    def finish(self, shader_socket):
        self.l(shader_socket, self.out.inputs['Surface'])
        return self.m


def noise_tex(mb, scale=5.0, detail=4.0, rough=0.5, vec=None, distortion=0.0, dims='3D'):
    n = mb.n('ShaderNodeTexNoise', {'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': distortion}, noise_dimensions=dims)
    if vec is not None:
        mb.l(vec, n.inputs['Vector'])
    return n


def texcoord(mb):
    return mb.n('ShaderNodeTexCoord')


def math_node(mb, op, a=None, b=None, clamp_out=False):
    m = mb.n('ShaderNodeMath', operation=op, use_clamp=clamp_out)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            mb.l(v, m.inputs[i])
    return m.outputs[0]


def maprange(mb, val, a, b, c=0.0, d=1.0, clamp_out=True):
    m = mb.n('ShaderNodeMapRange', {'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}, clamp=clamp_out)
    if isinstance(val, (int, float)):
        m.inputs['Value'].default_value = val
    else:
        mb.l(val, m.inputs['Value'])
    return m.outputs['Result']


def mix_color(mb, fac, a, b, blend='MIX'):
    m = mb.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        mb.l(fac, m.inputs[0])
    for idx, v in ((6, a), (7, b)):
        if hasattr(v, 'is_output') or hasattr(v, 'node'):
            mb.l(v, m.inputs[idx])
        else:
            m.inputs[idx].default_value = v if len(v) == 4 else (*v, 1)
    return m.outputs[2]


def mix_shader(mb, fac, a, b):
    m = mb.n('ShaderNodeMixShader')
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        mb.l(fac, m.inputs[0])
    mb.l(a, m.inputs[1])
    mb.l(b, m.inputs[2])
    return m.outputs[0]


def dust_mask(mb, amount=0.7, scale=30.0, up_lo=0.25, up_hi=0.85):
    """World-space 'dust settles on upward-facing surfaces' mask (0..1)."""
    g = mb.n('ShaderNodeNewGeometry')
    d = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    d.inputs[1].default_value = (0, 0, 1)
    mb.l(g.outputs['Normal'], d.inputs[0])
    up = maprange(mb, d.outputs['Value'], up_lo, up_hi)
    tc = texcoord(mb)
    nz = noise_tex(mb, scale, 5.0, 0.55, tc.outputs['Object'])
    nm = maprange(mb, nz.outputs['Fac'], 0.30, 0.70)
    m = math_node(mb, 'MULTIPLY', up, nm)
    return math_node(mb, 'MULTIPLY', m, amount, True)


def principled(mb, **inp):
    p = mb.n('ShaderNodeBsdfPrincipled')
    for k, v in inp.items():
        k = k.replace('_', ' ')
        if k in p.inputs:
            p.inputs[k].default_value = v
    return p


def simple_mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, **extra):
    mb = MB(name)
    p = principled(mb, **{'Base Color': (*color, 1), 'Roughness': rough, 'Metallic': metal})
    for k, v in extra.items():
        k = k.replace('_', ' ')
        if k in p.inputs:
            p.inputs[k].default_value = v
    if emit is not None:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = emit_strength
    return mb.finish(p.outputs['BSDF'])


def emission_mat(name, color, strength):
    mb = MB(name)
    e = mb.n('ShaderNodeEmission', {'Color': (*color, 1), 'Strength': strength})
    return mb.finish(e.outputs['Emission'])


# --------------------------------------------------------------------------- animation helpers
def kf(obj, path, frame, index=-1):
    obj.keyframe_insert(data_path=path, index=index, frame=frame)


def set_interp(obj_or_data, interp='BEZIER'):
    """Set interpolation on all F-curves (handles layered actions in Blender 5)."""
    ad = getattr(obj_or_data, 'animation_data', None)
    if ad is None or ad.action is None:
        return
    act = ad.action
    fcs = []
    if hasattr(act, 'fcurves'):
        fcs = list(act.fcurves)
    else:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs.extend(cb.fcurves)
    for fc in fcs:
        for p in fc.keyframe_points:
            p.interpolation = interp


class Cam:
    def __init__(self, sc, fstop=2.8, sensor=36.0):
        data = bpy.data.cameras.new('cam')
        self.obj = bpy.data.objects.new('cam', data)
        link(self.obj)
        sc.camera = self.obj
        data.sensor_width = sensor
        data.sensor_fit = 'HORIZONTAL'
        data.clip_start = 0.03
        data.clip_end = 30000.0
        data.dof.use_dof = True
        data.dof.aperture_fstop = fstop
        data.dof.aperture_blades = 7
        data.dof.aperture_rotation = 0.3
        self.data = data
        self.obj.rotation_mode = 'XYZ'
        self._prev = Euler((math.radians(90), 0, 0))

    def key(self, frame, pos, target, lens=35.0, focus=None, fstop=None, roll=0.0):
        pos = Vector(pos)
        tgt = Vector(target)
        d = (tgt - pos)
        if d.length < 1e-6:
            d = Vector((0, 1, 0))
        q = d.normalized().to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Quaternion((0, 0, 1), roll)
        e = q.to_euler('XYZ', self._prev)
        self._prev = e
        self.obj.location = pos
        self.obj.rotation_euler = e
        self.data.lens = lens
        self.data.dof.focus_distance = max(0.05, focus if focus is not None else d.length)
        if fstop is not None:
            self.data.dof.aperture_fstop = fstop
        kf(self.obj, 'location', frame)
        kf(self.obj, 'rotation_euler', frame)
        self.data.keyframe_insert('lens', frame=frame)
        self.data.dof.keyframe_insert('focus_distance', frame=frame)
        if fstop is not None:
            self.data.dof.keyframe_insert('aperture_fstop', frame=frame)


def hide_at(obj, frame_on, frame_off=None):
    """Render-visibility keyed: visible from frame_on (to frame_off)."""
    def setv(vis, f):
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert('hide_render', frame=f)
        obj.keyframe_insert('hide_viewport', frame=f)
    setv(False, max(1, frame_on - 1) if frame_on > 1 else 1)
    if frame_on > 1:
        setv(True, frame_on)
    else:
        setv(True, 1)
    if frame_off is not None:
        setv(False, frame_off)
    # constant interpolation for these
    set_interp(obj, 'CONSTANT')
