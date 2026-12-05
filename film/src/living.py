"""The living world of the ending: villages with warm windows, copses, wind turbines, a flock of birds, lantern strings and a swing.

Everything is cheap instanced geometry with one shared material per kind so a single keyed Value ('lit') switches every window on at dusk.
Growth is a keyed scale pop (time-lapse 'construction'); an object whose growth ended before the shot starts is simply built full-size.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from .core import (MB, link, empty, kf, lerp, smoothstep, ease_out_back, set_interp, math_node, maprange, mix_color, mix_shader, principled,
                   noise_tex, texcoord, simple_mat)

_MATS = {}


def lit_value():
    """Shared Value node holder: all emissive materials read the same 'lit' Value from a tiny dummy material (we key it per material)."""
    return _MATS.setdefault('lit_nodes', [])


def _lit_nodes():
    return _MATS.setdefault('lit_nodes', [])


def set_lit(f, v):
    for s in _lit_nodes():
        s.default_value = v
        s.keyframe_insert('default_value', frame=f)


def key_lit(table):
    for f, v in table:
        set_lit(f, v)


def window_mat(color=(1.0, 0.60, 0.24), strength=16.0):
    if 'win' in _MATS:
        return _MATS['win']
    mb = MB('Windows')
    lit = mb.n('ShaderNodeValue')
    lit.name = 'lit'
    _lit_nodes().append(lit.outputs[0])
    obj = texcoord(mb).outputs['Object']
    nz = noise_tex(mb, 0.35, 2.0, 0.5, obj)                         # not every window is lit at once
    on = maprange(mb, math_node(mb, 'SUBTRACT', math_node(mb, 'MULTIPLY', lit.outputs[0], 1.25), math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 0.65)), 0.0, 0.25)
    em = mb.n('ShaderNodeEmission', {'Strength': strength})
    em.inputs['Color'].default_value = (*color, 1)
    em2 = mb.n('ShaderNodeEmission')
    em2.inputs['Color'].default_value = (*color, 1)
    mb.l(math_node(mb, 'MULTIPLY', on, strength), em2.inputs['Strength'])
    glass = principled(mb, **{'Roughness': 0.12, 'Metallic': 0.0})
    glass.inputs['Base Color'].default_value = (0.02, 0.03, 0.04, 1)
    mb.finish(mix_shader(mb, on, glass.outputs['BSDF'], em2.outputs['Emission']))
    _MATS['win'] = mb.m
    return mb.m


def lantern_mat(color=(1.0, 0.58, 0.22), strength=40.0):
    if 'lan' in _MATS:
        return _MATS['lan']
    mb = MB('Lantern')
    lit = mb.n('ShaderNodeValue')
    lit.name = 'lanterns'
    _MATS['lan_node'] = lit.outputs[0]
    em = mb.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    mb.l(math_node(mb, 'MULTIPLY', lit.outputs[0], strength), em.inputs['Strength'])
    paper = principled(mb, **{'Roughness': 0.7})
    paper.inputs['Base Color'].default_value = (0.9, 0.55, 0.3, 1)
    mb.finish(mix_shader(mb, math_node(mb, 'MINIMUM', lit.outputs[0], 1.0), paper.outputs['BSDF'], em.outputs['Emission']))
    _MATS['lan'] = mb.m
    return mb.m


def key_lanterns(table):
    s = _MATS['lan_node']
    for f, v in table:
        s.default_value = v
        s.keyframe_insert('default_value', frame=f)


def plaster_mat():
    if 'plaster' in _MATS:
        return _MATS['plaster']
    mb = MB('Plaster')
    oi = mb.n('ShaderNodeObjectInfo')
    r = oi.outputs['Random']
    c1 = mix_color(mb, maprange(mb, r, 0.0, 0.5), (0.74, 0.66, 0.52), (0.62, 0.36, 0.23))
    c2 = mix_color(mb, maprange(mb, r, 0.5, 1.0), c1, (0.56, 0.60, 0.60))
    nz = noise_tex(mb, 5.0, 5.0, 0.6, texcoord(mb).outputs['Object'])
    c3 = mix_color(mb, math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 0.35), c2, (0.38, 0.33, 0.26))
    p = principled(mb, **{'Roughness': 0.92})
    mb.l(c3, p.inputs['Base Color'])
    mb.finish(p.outputs['BSDF'])
    _MATS['plaster'] = mb.m
    return mb.m


def roof_mat():
    if 'roof' in _MATS:
        return _MATS['roof']
    mb = MB('RoofTile')
    oi = mb.n('ShaderNodeObjectInfo')
    c = mix_color(mb, maprange(mb, oi.outputs['Random'], 0.3, 0.7), (0.42, 0.16, 0.09), (0.15, 0.15, 0.17))
    nz = noise_tex(mb, 22.0, 3.0, 0.6, texcoord(mb).outputs['Object'])
    c = mix_color(mb, math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 0.4), c, (0.05, 0.05, 0.05))
    p = principled(mb, **{'Roughness': 0.75})
    mb.l(c, p.inputs['Base Color'])
    mb.finish(p.outputs['BSDF'])
    _MATS['roof'] = mb.m
    return mb.m


def foliage_mat():
    if 'fol' in _MATS:
        return _MATS['fol']
    mb = MB('Foliage')
    oi = mb.n('ShaderNodeObjectInfo')
    nz = noise_tex(mb, 1.6, 5.0, 0.6, texcoord(mb).outputs['Object'])
    base = mix_color(mb, maprange(mb, oi.outputs['Random'], 0.0, 1.0), (0.06, 0.16, 0.03), (0.16, 0.26, 0.04))
    c = mix_color(mb, nz.outputs['Fac'], base, (0.30, 0.36, 0.07))
    p = principled(mb, **{'Roughness': 0.95})
    mb.l(c, p.inputs['Base Color'])
    mb.finish(p.outputs['BSDF'])
    _MATS['fol'] = mb.m
    return mb.m


def white_mat():
    if 'white' in _MATS:
        return _MATS['white']
    _MATS['white'] = simple_mat('TurbineWhite', (0.80, 0.80, 0.78), 0.45)
    return _MATS['white']


# ----------------------------------------------------------------------------------------------------------- meshes
def _house_mesh(rnd, name, w, d, h, roof_h, windows=True):
    bm = bmesh.new()
    me = bpy.data.meshes.new(name)
    vs = [bm.verts.new(p) for p in ((-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0),
                                    (-w / 2, -d / 2, h), (w / 2, -d / 2, h), (w / 2, d / 2, h), (-w / 2, d / 2, h))]
    for q in ((0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = 0
    # gable roof (ridge along x)
    ov = 0.45
    a = bm.verts.new((-w / 2 - ov, -d / 2 - ov, h - 0.05))
    b = bm.verts.new((w / 2 + ov, -d / 2 - ov, h - 0.05))
    c = bm.verts.new((w / 2 + ov, d / 2 + ov, h - 0.05))
    e = bm.verts.new((-w / 2 - ov, d / 2 + ov, h - 0.05))
    r1 = bm.verts.new((-w / 2 - ov, 0, h + roof_h))
    r2 = bm.verts.new((w / 2 + ov, 0, h + roof_h))
    for q in ((a, b, r2, r1), (c, e, r1, r2), (e, a, r1), (b, c, r2)):
        f = bm.faces.new(q)
        f.material_index = 1
    if windows:
        for side in (-1, 1):
            n = max(2, int(w // 2.6))
            for i in range(n):
                x = -w / 2 + (i + 0.5) * w / n
                for z0 in (0.9, h - 1.5) if h > 3.6 else (0.95,):
                    y = side * (d / 2 + 0.02)
                    ws, hs = 0.55, 0.85
                    q = [bm.verts.new((x - ws / 2, y, z0)), bm.verts.new((x + ws / 2, y, z0)), bm.verts.new((x + ws / 2, y, z0 + hs)), bm.verts.new((x - ws / 2, y, z0 + hs))]
                    f = bm.faces.new(q if side < 0 else q[::-1])
                    f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(plaster_mat())
    me.materials.append(roof_mat())
    me.materials.append(window_mat())
    return me


def _blob_mesh(rnd, name, r, squash=1.0, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        k = 1.0 + 0.22 * rnd.uniform(-1, 1) + 0.12 * math.sin(v.co.x * 3.1 + v.co.y * 2.3)
        v.co = Vector((v.co.x * k, v.co.y * k, v.co.z * k * squash))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(foliage_mat())
    return me


def _pop(obj, t0, dur, f0, n, s_full=(1, 1, 1)):
    """Time-lapse growth: scale 0.002 -> full with a soft overshoot.  Keys are in local frames (master T = f + f0)."""
    fa, fb = t0 - f0, t0 + dur - f0
    full = tuple(s_full)
    tiny = tuple(0.002 * s for s in full)
    if fb < 0:
        obj.scale = full
        return
    obj.scale = tiny
    if fa > n + 2:
        return
    kf(obj, 'scale', min(fa, 0) - 1)
    for k in range(1, 8):
        t = k / 7
        e = max(0.002, ease_out_back(t, 1.2))
        obj.scale = tuple(e * s for s in full)
        kf(obj, 'scale', fa + dur * t)
    obj.scale = full
    kf(obj, 'scale', fb + 1)


def village(center, count, radius, gfn, seed, f0, n, grow=(6, 96), avoid=None, yaw_to=None, dur=16):
    rnd = random.Random(seed)
    variants = [_house_mesh(rnd, f'house{seed}_{i}', rnd.uniform(5.5, 9.0), rnd.uniform(4.5, 6.5), rnd.uniform(3.0, 4.0), rnd.uniform(1.8, 2.8)) for i in range(4)]
    placed = []
    objs = []
    tries = 0
    while len(placed) < count and tries < count * 80:
        tries += 1
        a, r = rnd.uniform(0, 6.283), radius * math.sqrt(rnd.random())
        x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        if avoid and avoid(x, y):
            continue
        if any(math.hypot(x - px, y - py) < 15 for px, py in placed):
            continue
        placed.append((x, y))
        z = gfn(x, y) - 0.25
        o = bpy.data.objects.new(f'house{seed}_{len(placed)}', rnd.choice(variants))
        link(o)
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, (yaw_to(x, y) if yaw_to else 0.0) + rnd.choice((0, 0, math.pi / 2)) + rnd.uniform(-0.25, 0.25))
        _pop(o, rnd.uniform(*grow), dur, f0, n)
        objs.append(o)
    return objs


def copse(center, count, radius, gfn, seed, f0, n, grow=(0, 70), avoid=None, size=(3.0, 6.5)):
    rnd = random.Random(seed)
    variants = [_blob_mesh(rnd, f'blob{seed}_{i}', 1.0, squash=rnd.uniform(1.1, 1.8)) for i in range(5)]
    trunk = None
    objs = []
    for i in range(count):
        a, r = rnd.uniform(0, 6.283), radius * math.sqrt(rnd.random())
        x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        if avoid and avoid(x, y):
            continue
        s = rnd.uniform(*size)
        z = gfn(x, y) - 0.2
        o = bpy.data.objects.new(f'tree{seed}_{i}', rnd.choice(variants))
        link(o)
        o.location = (x, y, z + s * 0.9)
        o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        _pop(o, rnd.uniform(*grow), 28, f0, n, (s, s * rnd.uniform(0.85, 1.15), s))
        objs.append(o)
    return objs


def turbine(name, loc, h, rotor, f0, n, grow_t0, rpm_hz=0.35, yaw=0.0):
    """Wind turbine: tower grows up, then the rotor spins.  Rotor animation is linear (motion-blurred)."""
    mw = white_mat()
    root = empty(name, loc, (0, 0, yaw), size=1.0)
    from .core import cyl, box
    tw = cyl(name + '_tower', rotor * 0.065, rotor * 0.035, h, mw, loc=(0, 0, 0), segs=16, parent=root, center=(0, 0, h / 2))
    nac = box(name + '_nac', (rotor * 0.16, rotor * 0.07, rotor * 0.07), mw, loc=(0, 0, h), parent=root, bevel=0.1, segs=1)
    hub = empty(name + '_hub', (0, rotor * 0.09, h), parent=root, size=1.0)
    hub.rotation_mode = 'XYZ'
    for i in range(3):
        bl = box(name + f'_blade{i}', (rotor * 0.028, rotor * 0.012, rotor * 0.5), mw, loc=(0, 0, 0), parent=hub, center=(0, 0, rotor * 0.25), bevel=0.2, segs=1)
        bl.rotation_euler = (0, i * 2.0944, 0)
    # spin about the hub's local Y axis
    f_end = n + 2
    for f in (-4, f_end):
        hub.rotation_euler = (0, 0, 0)
    # keyed rotation on Y (axis the blades turn around)
    hub.rotation_euler = (0, 0, 0)
    kf(hub, 'rotation_euler', -4)
    hub.rotation_euler = (0, (f_end + 4) * rpm_hz * 2 * math.pi / 24, 0)
    kf(hub, 'rotation_euler', f_end)
    set_interp(hub, 'LINEAR')
    _pop(root, grow_t0, 40, f0, n)
    return root


# ----------------------------------------------------------------------------------------------------------- birds
def bird_mesh(name='bird'):
    bm = bmesh.new()
    body = [bm.verts.new(p) for p in ((0, 0.18, 0), (0.035, 0.0, 0.01), (-0.035, 0.0, 0.01), (0, -0.16, 0.0), (0, 0.0, -0.03))]
    for q in ((0, 1, 4), (0, 4, 2), (3, 4, 1), (3, 2, 4), (0, 2, 1), (3, 1, 2)):
        bm.faces.new([body[i] for i in q])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def wing_mesh(name, side):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((0, 0.10, 0), (0, -0.07, 0), (side * 0.34, -0.10, 0.0), (side * 0.30, 0.06, 0.0))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def flock(center, radius, count, f0, n, seed=1, z_range=(18, 36), speed=0.16):
    """Birds circling a thermal above the hill: root path + flapping wings, keyed every frame."""
    rnd = random.Random(seed)
    mb = simple_mat('Bird', (0.05, 0.05, 0.06), 0.8)
    bme = bird_mesh()
    wl, wr = wing_mesh('wl', 1), wing_mesh('wr', -1)
    for m in (bme, wl, wr):
        m.materials.append(mb)
    out = []
    for i in range(count):
        root = empty(f'bird{i}', size=0.2)
        b = bpy.data.objects.new(f'bird{i}_b', bme)
        link(b, root)
        wings = []
        for sd, me in ((1, wl), (-1, wr)):
            h = empty(f'bird{i}_h{sd}', (0.03 * sd, 0.0, 0.0), parent=root, size=0.1)
            w = bpy.data.objects.new(f'bird{i}_w{sd}', me)
            link(w, h)
            wings.append((h, sd))
        r = radius * rnd.uniform(0.7, 1.25)
        a0 = rnd.uniform(0, 6.28)
        z0 = rnd.uniform(*z_range)
        dirn = 1 if i % 4 else -1
        fl = rnd.uniform(2.2, 3.2)
        ph = rnd.uniform(0, 6.28)
        sc_ = rnd.uniform(1.6, 2.6)
        root.scale = (sc_, sc_, sc_)
        for f in range(-2, n + 3):
            T = f + f0
            a = a0 + dirn * speed * T * 24 / (2 * math.pi * r) * 0.9 * 4.0
            p = Vector((center[0] + r * math.cos(a), center[1] + r * math.sin(a), z0 + 1.6 * math.sin(T * 0.07 + ph)))
            root.location = p
            tang = Vector((-math.sin(a) * dirn, math.cos(a) * dirn, 0.0))
            root.rotation_euler = (0.0, -0.35 * dirn, math.atan2(-tang.x, tang.y))
            kf(root, 'location', f)
            kf(root, 'rotation_euler', f)
            fa = 0.55 * math.sin(T * fl + ph) + 0.1
            for h, sd in wings:
                h.rotation_euler = (0, sd * fa, 0)
                kf(h, 'rotation_euler', f)
        out.append(root)
    return out


# ----------------------------------------------------------------------------------------------------------- lanterns + swing
def lantern(name, loc, r=0.13, parent=None):
    from .core import sphere
    o = sphere(name, r, lantern_mat(), loc=loc, scale=(1, 1, 1.25), segs=14, rings=8, parent=parent)
    return o


def string_lights(name, p0, p1, sag, n, parent=None, mat_wire=None, r=0.12):
    """Catenary of lanterns between two points (dark wire is a thin curve)."""
    from .core import cyl
    pts = []
    for i in range(n + 1):
        t = i / n
        p = Vector(p0).lerp(Vector(p1), t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    wire = mat_wire or simple_mat('Wire', (0.02, 0.02, 0.02), 0.6)
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        mid = (a + b) / 2
        d = b - a
        L = d.length
        c = cyl(f'{name}_w{i}', 0.006, 0.006, L, wire, loc=mid, segs=6, center=(0, 0, 0))
        c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        if i % 2 == 0:
            lantern(f'{name}_l{i}', a.lerp(b, 0.5) - Vector((0, 0, r * 1.3)), r, parent)
    return pts


def swing(name, loc, yaw, f0, n, height=2.5, width=1.5, sway=0.07, T_start=None):
    from .core import cyl, box
    wood = simple_mat('SwingWood', (0.16, 0.09, 0.05), 0.8)
    rope = simple_mat('SwingRope', (0.30, 0.24, 0.16), 0.9)
    root = empty(name, loc, (0, 0, yaw), size=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = cyl(f'{name}_post', 0.05, 0.045, height * 1.05, wood, loc=(sx * width / 2, sy * 0.6, 0), segs=10, parent=root, center=(0, 0, height * 0.525))
        # leaning pair meets at the top: just two A-frames approximated with slight tilt
    beam = cyl(f'{name}_beam', 0.05, 0.05, width + 0.25, wood, loc=(0, 0, height * 1.05), rot=(0, math.pi / 2, 0), segs=10, parent=root)
    piv = empty(name + '_piv', (0, 0, height), parent=root, size=0.3)
    seat = box(name + '_seat', (0.5, 0.2, 0.04), wood, loc=(0, 0, -height + 0.45), parent=piv, bevel=0.01, segs=1)
    for sx in (-1, 1):
        cyl(f'{name}_rope', 0.008, 0.008, height - 0.45, rope, loc=(sx * 0.24, 0, -(height - 0.45) / 2), segs=6, parent=piv)
    piv.rotation_mode = 'XYZ'
    for f in range(-2, n + 3):
        T = f + f0
        a = sway * math.sin(T * 0.11) * (0.6 + 0.4 * math.sin(T * 0.037))
        piv.rotation_euler = (a, 0, 0)
        kf(piv, 'rotation_euler', f)
    return root
