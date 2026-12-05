"""Procedural life: a growing tree (curve bevel growth + popping leaf sprays), flowers, grass and butterflies."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

from .core import (empty, link, obj_from_mesh, lerp, clamp, smoothstep, kf, set_interp, ease_out_back, _finish_bm, catmull, MB,
                   principled, mix_shader, noise_tex, texcoord, math_node, maprange, mix_color)
from . import mats, fx


# --------------------------------------------------------------------------- leaves
def leaf_cluster_mesh(rnd, name='leafspray', n=6, size=0.34):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    for k in range(n):
        az = k / n * math.tau + rnd.uniform(-0.3, 0.3)
        up = rnd.uniform(-0.15, 0.5)
        L = size * rnd.uniform(0.75, 1.15)
        W = L * 0.42
        d = Vector((math.cos(az) * math.cos(up), math.sin(az) * math.cos(up), math.sin(up)))
        side = d.cross(Vector((0, 0, 1))).normalized()
        if side.length < 0.1:
            side = Vector((1, 0, 0))
        base = d * 0.02
        rows = []
        for j in range(4):
            t = j / 3
            w = W * math.sin(math.pi * (0.12 + 0.88 * t) ** 0.9) * 0.5
            droop = Vector((0, 0, -1)) * (0.25 * L * t * t)
            c = base + d * (L * t) + droop
            rows.append((bm.verts.new(c - side * w), bm.verts.new(c), bm.verts.new(c + side * w)))
        for j in range(3):
            for i in range(2):
                f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                for lp, (u, v) in zip(f.loops, ((i / 2, j / 3), ((i + 1) / 2, j / 3), ((i + 1) / 2, (j + 1) / 3), (i / 2, (j + 1) / 3))):
                    lp[uvl].uv = (u, v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me


# --------------------------------------------------------------------------- tree
def _branch_pts(rnd, p0, d0, length, r0, r1, nseg, tropism):
    pts = []
    p, d = Vector(p0), Vector(d0).normalized()
    for i in range(nseg + 1):
        t = i / nseg
        pts.append((p.copy(), lerp(r0, r1, t ** 0.85), d.copy()))
        d = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.5))) * 0.13 + Vector((0, 0, tropism))).normalized()
        p = p + d * (length / nseg)
    return pts


_TAPERS = {}


def _taper(ratio):
    """Shared taper curve object: radius multiplier 1 -> ratio along the length (mapped onto the visible part while growing)."""
    key = round(ratio, 2)
    o = _TAPERS.get(key)
    if o is not None and o.name in bpy.data.objects:
        return o
    cu = bpy.data.curves.new(f'taper{key}', 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(7)
    for i, pt in enumerate(sp.points):
        t = i / 7
        pt.co = (t * 4.0, lerp(1.0, key, t ** 0.85), 0.0, 1.0)
    o = bpy.data.objects.new(f'taper{key}', cu)
    link(o)
    o.hide_render = True
    o.hide_viewport = True
    _TAPERS[key] = o
    return o


def _curve_obj(name, pts, mat, parent=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = 3
    r0 = max(pts[0][1], 1e-4)
    cu.bevel_depth = r0
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = 'SPLINE'
    cu.taper_object = _taper(max(0.05, pts[-1][1] / r0))
    cu.use_map_taper = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, (p, r, d) in zip(sp.bezier_points, pts):
        bp.co = p
        bp.radius = 1.0
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    link(o, parent)
    return o, cu


def grow_tree(base, seed, height, t0, dur, mat_bark, mat_leaf, leaf_size=0.36, n_br=8, parent=None):
    """Whole tree grows between frames t0 and t0+dur.  Returns dict(objs, leaves, root)."""
    rnd = random.Random(seed)
    root = empty('treeroot', base, parent=parent, size=0.5)
    objs, leaves = [], []
    spray = [leaf_cluster_mesh(rnd, f'spray{i}', n=rnd.randint(7, 9), size=leaf_size) for i in range(4)]
    for m in spray:
        m.materials.append(mat_leaf)

    def grow(cu, ts, te):
        cu.bevel_factor_end = 0.0
        cu.keyframe_insert('bevel_factor_end', frame=int(ts))
        cu.bevel_factor_end = 1.0
        cu.keyframe_insert('bevel_factor_end', frame=int(te))
        full = cu.bevel_depth
        cu.bevel_depth = full * 0.3
        cu.keyframe_insert('bevel_depth', frame=int(ts))
        cu.bevel_depth = full
        cu.keyframe_insert('bevel_depth', frame=int(te + (te - ts) * 0.6))

    def add_leaves(pts, ts, te, count, level):
        for k in range(count):
            u = rnd.uniform(0.35, 1.0) if level else rnd.uniform(0.5, 1.0)
            i = min(len(pts) - 1, int(u * (len(pts) - 1)))
            p = pts[i][0]
            tl = ts + (te - ts) * (i / (len(pts) - 1)) + rnd.uniform(3, 14)
            o = obj_from_mesh(spray[rnd.randrange(4)], 'leaf', loc=p, rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.28)), parent=root)
            s = rnd.uniform(0.8, 1.25)
            o.scale = (0.001,) * 3
            kf(o, 'scale', int(tl))
            o.scale = (s * 1.12,) * 3
            kf(o, 'scale', int(tl) + 9)
            o.scale = (s,) * 3
            kf(o, 'scale', int(tl) + 14)
            leaves.append(o)

    # trunk
    tl = height * 0.62
    tpts = _branch_pts(rnd, (0, 0, -0.1), (0.07, 0.04, 1.0), tl, 0.30, 0.075, 9, 0.02)
    o, cu = _curve_obj('trunk', tpts, mat_bark, root)
    grow(cu, t0, t0 + dur * 0.55)
    objs.append(o)
    ttrunk = (t0, t0 + dur * 0.55)

    def spawn(pts, ts, te, level, count, len_f, ang):
        for k in range(count):
            u = rnd.uniform(0.3 if level == 1 else 0.15, 0.97)
            i = min(len(pts) - 2, int(u * (len(pts) - 1)))
            p0, r_here, d = pts[i]
            az = rnd.uniform(0, math.tau)
            a = rnd.uniform(*ang)
            side = d.cross(Vector((math.cos(az), math.sin(az), 0.3)))
            if side.length < 1e-3:
                side = Vector((1, 0, 0))
            side.normalize()
            nd = (d * math.cos(a) + side.cross(d).normalized() * math.sin(a)).normalized()
            L = (pts[-1][0] - pts[0][0]).length * len_f * (1.0 - 0.45 * u) + 0.4
            r0 = max(0.012, r_here * (0.55 if level == 1 else 0.6))
            bp = _branch_pts(rnd, p0, nd, L, r0, 0.006, 6 if level < 3 else 4, 0.03 if level < 3 else 0.0)
            ts2 = ts + (te - ts) * (i / (len(pts) - 1))
            te2 = ts2 + (te - ts) * (0.55 if level == 1 else 0.5) + 6
            o, cu = _curve_obj(f'br{level}', bp, mat_bark, root)
            grow(cu, ts2, te2)
            objs.append(o)
            if level == 1:
                spawn(bp, ts2, te2, 2, 3, 0.6, (0.5, 1.1))
            elif level == 2:
                spawn(bp, ts2, te2, 3, 3, 0.7, (0.5, 1.2))
                add_leaves(bp, ts2, te2, 4, 2)
            else:
                add_leaves(bp, ts2, te2, 5, 3)

    spawn(tpts, *ttrunk, 1, n_br, 0.68, (0.55, 1.05))
    # crown leaves at the trunk top
    add_leaves(tpts, *ttrunk, 16, 1)
    return {'root': root, 'objs': objs, 'leaves': leaves}


# --------------------------------------------------------------------------- sprout (first 2 leaves + stem)
def sprout(base, f0, f1, mat_stem, mat_leaf, parent=None, height=0.16):
    root = empty('sprout', base, parent=parent, size=0.1)
    pts = [(Vector((0, 0, 0)), 0.006, None), (Vector((0.005, 0.0, height * 0.5)), 0.005, None), (Vector((0.02, 0.0, height)), 0.0035, None)]
    o, cu = _curve_obj('stem', pts, mat_stem, root)
    cu.bevel_factor_end = 0.0
    cu.keyframe_insert('bevel_factor_end', frame=f0)
    cu.bevel_factor_end = 1.0
    cu.keyframe_insert('bevel_factor_end', frame=f1)
    rnd = random.Random(2)
    for side in (-1, 1):
        me = leaf_cluster_mesh(rnd, 'cot', n=1, size=0.07)
        me.materials.append(mat_leaf)
        l = obj_from_mesh(me, 'cotyledon', loc=(0.02, 0, height), rot=(0, 0, 1.57 + side * 1.5), parent=root)
        l.scale = (0.001,) * 3
        kf(l, 'scale', int(f0 + (f1 - f0) * 0.7))
        l.scale = (1.0,) * 3
        kf(l, 'scale', f1)
    return root


# --------------------------------------------------------------------------- grass + flowers (static geometry)
def grass_mat(name='Grass', c0=(0.015, 0.06, 0.01), c1=(0.26, 0.42, 0.06)):
    mb = MB(name)
    uv = mb.n('ShaderNodeUVMap')
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(uv.outputs['UV'], sep.inputs['Vector'])
    vc = mb.n('ShaderNodeVertexColor', layer_name='tint')
    base = mix_color(mb, maprange(mb, sep.outputs['Y'], 0.0, 1.0), c0, c1)
    col = mix_color(mb, vc.outputs['Color'], base, (0.5, 0.45, 0.1))
    col = mix_color(mb, 0.0, col, col)
    p = principled(mb, **{'Roughness': 0.55})
    mb.l(base, p.inputs['Base Color'])
    tr = mb.n('ShaderNodeBsdfTranslucent')
    lc = mix_color(mb, 0.5, base, (0.55, 0.7, 0.1))
    mb.l(lc, tr.inputs['Color'])
    return mb.finish(mix_shader(mb, 0.45, p.outputs['BSDF'], tr.outputs['BSDF']))


def grass(name, region, n, zfn, mask, seed, mat, hmin=0.14, hmax=0.42):
    """Merged mesh of n blade tufts (5 blades each) placed where mask(x,y) > random."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    x0, y0, x1, y1 = region
    placed = 0
    tries = 0
    while placed < n and tries < n * 6:
        tries += 1
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if rnd.random() > mask(x, y):
            continue
        placed += 1
        z = zfn(x, y)
        h0 = rnd.uniform(hmin, hmax) * (0.6 + 0.6 * mask(x, y))
        for b in range(5):
            a = rnd.uniform(0, math.tau)
            off = Vector((rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0))
            h = h0 * rnd.uniform(0.6, 1.1)
            lean = Vector((math.cos(a), math.sin(a), 0)) * h * rnd.uniform(0.15, 0.5)
            w = rnd.uniform(0.010, 0.017)
            side = Vector((-math.sin(a), math.cos(a), 0)) * w
            pb = Vector((x, y, z - 0.01)) + off
            pm = pb + lean * 0.35 + Vector((0, 0, h * 0.5))
            pt = pb + lean + Vector((0, 0, h * 0.92))
            v = [bm.verts.new(pb - side), bm.verts.new(pb + side), bm.verts.new(pm - side * 0.65), bm.verts.new(pm + side * 0.65), bm.verts.new(pt)]
            f1 = bm.faces.new((v[0], v[1], v[3], v[2]))
            f2 = bm.faces.new((v[2], v[3], v[4]))
            for f, uvs in ((f1, ((0, 0), (1, 0), (1, 0.5), (0, 0.5))), (f2, ((0, 0.5), (1, 0.5), (0.5, 1.0)))):
                for lp, uv in zip(f.loops, uvs):
                    lp[uvl].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(mat)
    return obj_from_mesh(me, name)


def flower_mesh(rnd, petal_mat, center_mat, size=0.05, petals=8, name='flower'):
    bm = bmesh.new()
    for k in range(petals):
        a = k / petals * math.tau
        sub = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        verts = sub['verts']
        for v in verts:
            v.co = Vector((v.co.x * size * 0.55 + size * 0.7, v.co.y * size * 0.22, v.co.z * size * 0.06))
            c, s = math.cos(a), math.sin(a)
            v.co = Vector((v.co.x * c - v.co.y * s, v.co.x * s + v.co.y * c, v.co.z + 0.0))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(petal_mat)
    return me


def flowers(n, region, zfn, mask, seed, f0, f1, petal_mats, stem_mat, parent=None):
    rnd = random.Random(seed)
    heads = [flower_mesh(rnd, pm, pm, size=rnd.uniform(0.045, 0.07), name=f'fl{i}') for i, pm in enumerate(petal_mats)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.004, radius2=0.003, depth=1.0)
    for v in bm.verts:
        v.co.z += 0.5
    stem = bpy.data.meshes.new('stem')
    bm.to_mesh(stem)
    bm.free()
    stem.materials.append(stem_mat)
    x0, y0, x1, y1 = region
    out = []
    placed = 0
    while placed < n:
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if rnd.random() > mask(x, y):
            continue
        placed += 1
        z = zfn(x, y)
        h = rnd.uniform(0.15, 0.4)
        r = empty('flower', (x, y, z), parent=parent, size=0.03)
        o1 = obj_from_mesh(stem, 'stem', scale=(1, 1, h), parent=r)
        o2 = obj_from_mesh(heads[rnd.randrange(len(heads))], 'head', loc=(0, 0, h), rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6)), parent=r)
        t = rnd.uniform(f0, f1 - 12)
        r.scale = (0.001,) * 3
        kf(r, 'scale', int(t))
        r.scale = (1.0,) * 3
        kf(r, 'scale', int(t) + 14)
        out.append(r)
    return out


# --------------------------------------------------------------------------- butterfly
def butterfly_mat(name='Butterfly', c1=(1.0, 0.45, 0.05), c2=(0.02, 0.015, 0.01)):
    mb = MB(name)
    uv = mb.n('ShaderNodeUVMap')
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(uv.outputs['UV'], sep.inputs['Vector'])
    x, y = sep.outputs['X'], sep.outputs['Y']
    vor = mb.n('ShaderNodeTexVoronoi', {'Scale': 9.0, 'Randomness': 0.8}, feature='DISTANCE_TO_EDGE')
    mb.l(uv.outputs['UV'], vor.inputs['Vector'])
    veins = maprange(mb, vor.outputs['Distance'], 0.0, 0.06)
    edge = maprange(mb, math_node(mb, 'ADD', x, math_node(mb, 'MULTIPLY', y, 0.4)), 0.78, 0.9)
    spots = mb.n('ShaderNodeTexVoronoi', {'Scale': 14.0, 'Randomness': 1.0}, feature='F1')
    mb.l(uv.outputs['UV'], spots.inputs['Vector'])
    spot = maprange(mb, spots.outputs['Distance'], 0.18, 0.12)
    dark = math_node(mb, 'MAXIMUM', math_node(mb, 'MAXIMUM', edge, math_node(mb, 'SUBTRACT', 1.0, veins)), math_node(mb, 'MULTIPLY', spot, 0.6))
    col = mix_color(mb, dark, c1, c2)
    p = principled(mb, **{'Roughness': 0.45, 'Specular IOR Level': 0.5})
    mb.l(col, p.inputs['Base Color'])
    tr = mb.n('ShaderNodeBsdfTranslucent')
    mb.l(col, tr.inputs['Color'])
    return mb.finish(mix_shader(mb, 0.4, p.outputs['BSDF'], tr.outputs['BSDF']))


def butterfly(name, mat, body_mat, scale=1.0):
    root = empty(name, size=0.05)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.008)
    for v in bm.verts:
        v.co.y *= 3.4
    body = bpy.data.meshes.new('body')
    bm.to_mesh(body)
    bm.free()
    body.materials.append(body_mat)
    obj_from_mesh(body, 'body', parent=root)
    # wing outline (right wing), hinge on the body axis
    outline = [(0.0, 0.012), (0.03, 0.04), (0.07, 0.06), (0.11, 0.05), (0.125, 0.015), (0.105, -0.02), (0.075, -0.05), (0.045, -0.06), (0.02, -0.035), (0.0, -0.012)]
    wings = []
    for side in (-1, 1):
        hinge = empty(f'{name}_hinge', parent=root, size=0.03)
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        cen = bm.verts.new((0.0, 0.0, 0.0))
        vs = [bm.verts.new((side * x, y, 0.0)) for x, y in outline]
        for i in range(len(vs)):
            f = bm.faces.new((cen, vs[i], vs[(i + 1) % len(vs)]) if side > 0 else (cen, vs[(i + 1) % len(vs)], vs[i]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = (abs(co.x) / 0.125, (co.y + 0.06) / 0.12)
        me = bpy.data.meshes.new('wing')
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.materials.append(mat)
        obj_from_mesh(me, 'wing', parent=hinge)
        wings.append((hinge, side))
    root.scale = (scale,) * 3
    return root, wings


def fly(root, wings, path_pts, f0, f1, flap_hz=7.0, seed=1, wobble=0.04, land_at=None):
    """Keys position along a Catmull path, heading along velocity, wing flap each frame."""
    rnd = random.Random(seed)
    prev = None
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        p = catmull(path_pts, u)
        p2 = catmull(path_pts, min(1.0, u + 0.01))
        w = Vector((math.sin(f * 0.37 + seed) * wobble, math.sin(f * 0.51 + 2 * seed) * wobble, math.sin(f * 0.23 + seed) * wobble))
        pos = Vector(p) + w
        d = Vector(p2) - Vector(p)
        if d.length < 1e-6:
            d = Vector((0, 1, 0))
        q = d.normalized().to_track_quat('Y', 'Z')
        root.location = pos
        e = q.to_euler('XYZ', prev) if prev else q.to_euler('XYZ')
        prev = e
        root.rotation_euler = e
        kf(root, 'location', f)
        kf(root, 'rotation_euler', f)
        flap = math.sin(f / 24.0 * flap_hz * math.tau + seed)
        amp = 0.95 if (land_at is None or f < land_at) else 0.95 * max(0.15, 1 - (f - land_at) / 8.0) * (0.5 + 0.5 * math.sin(f * 0.3))
        for hinge, side in wings:
            hinge.rotation_euler = (0, side * (0.25 + amp * flap), 0)
            kf(hinge, 'rotation_euler', f)
