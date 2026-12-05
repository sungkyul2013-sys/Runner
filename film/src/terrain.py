"""World pieces: height-field ground, rocks, ruined skyline, elevated highway, wrecked cars, pylons."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise as mn

from .core import (box, cyl, sphere, empty, link, obj_from_mesh, set_mat, lerp, clamp, smoothstep, add_mod,
                   mesh_from_bm, _finish_bm)
from . import mats


def fbm(x, y, seed=0.0, octs=5, h=0.55, lac=2.0):
    return mn.fractal(Vector((x, y, seed)), h, lac, octs, noise_basis='PERLIN_ORIGINAL')


# --------------------------------------------------------------------------- ground
def heightfield(name, cx, cy, sx, sy, nx, ny, fn, mat, sharp=False):
    """Grid of (2*sx) x (2*sy) metres centred at (cx, cy); z from fn(x, y)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5)
    for v in bm.verts:
        x = cx + v.co.x * 2 * sx
        y = cy + v.co.y * 2 * sy
        v.co = Vector((x, y, fn(x, y)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(mat)
    return obj_from_mesh(me, name)


def dune_fn(seed=1.0, amp=3.0, hill=None, flat=None, corridor=None):
    """Rolling dunes. hill=(x,y,radius,height) adds a smooth mountain; flat=(x,y,r,z) blends towards a platform."""
    def fn(x, y):
        z = amp * (0.5 * fbm(x * 0.012, y * 0.016, seed, 5) + 0.35 * (1 - abs(fbm(x * 0.006 + 3, y * 0.01, seed + 4, 3))) ** 2)
        z += 0.12 * fbm(x * 0.15, y * 0.15, seed + 7, 3)
        if hill:
            hx, hy, hr, hh = hill
            d = math.hypot(x - hx, y - hy) / hr
            prof = math.exp(-d * d * 1.6)
            z = z * (1 - 0.8 * prof) + hh * prof + 2.2 * prof * fbm(x * 0.05, y * 0.05, seed + 9, 5)
        if corridor:
            cw, cb = corridor
            z *= smoothstep(cw, cw + cb, abs(x))
        if flat:
            fx, fy, fr, fz = flat
            d = math.hypot(x - fx, y - fy)
            t = 1 - smoothstep(fr, fr * 1.8, d)
            z = lerp(z, fz, t)
        return z
    return fn


# --------------------------------------------------------------------------- rocks
def rock(name, r, mat, loc, seed=0, squash=0.7, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    rnd = random.Random(seed)
    off = rnd.random() * 100
    for v in bm.verts:
        p = v.co
        n = fbm(p.x * 1.3 / r + off, p.y * 1.3 / r, p.z * 1.3 / r + off, 5, 0.6) if False else mn.fractal(p * (1.4 / r) + Vector((off, off, off)), 0.6, 2.0, 5, noise_basis='PERLIN_ORIGINAL')
        v.co = p * (1.0 + 0.38 * n)
        v.co.z *= squash
    me = _finish_bm(bm, name, 80)
    me.materials.append(mat)
    o = obj_from_mesh(me, name, loc=loc, rot=rot or (rnd.random() * 0.3, rnd.random() * 0.3, rnd.random() * 6.28))
    return o


def scatter_rocks(region, n, mat, seed=0, rmin=0.2, rmax=1.6, zfn=None, avoid=None):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = region
    out = []
    for i in range(n):
        x = rnd.uniform(x0, x1)
        y = rnd.uniform(y0, y1)
        if avoid and avoid(x, y):
            continue
        r = rmin + (rmax - rmin) * rnd.random() ** 2.5
        z = zfn(x, y) if zfn else 0.0
        out.append(rock(f'rock{i}', r, mat, (x, y, z + r * 0.15), seed + i, rnd.uniform(0.5, 0.9)))
    return out


# --------------------------------------------------------------------------- buildings
def _uv_box_faces(bm, roof_zero=True):
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7:
                u, v = 0.0, 0.0 if roof_zero else c.y
            elif abs(n.x) > abs(n.y):
                u, v = c.y + 100.0, c.z
            else:
                u, v = c.x + 100.0, c.z
            l[uvl].uv = (u, v)


def building(name, w, d, h, mat, loc, seed=0, tilt=0.0, ruin=0.6, rot=0.0):
    """Tower of 3x3 columns with ragged tops + a few exposed floor slabs."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    nx, ny = 3, 3
    cw, cd = w / nx, d / ny
    for i in range(nx):
        for j in range(ny):
            hh = h * (1.0 if rnd.random() > ruin * 0.8 else rnd.uniform(0.45, 0.95))
            if i == 1 and j == 1:
                hh = h
            if (i, j) in ((0, 0), (2, 2)) and rnd.random() < ruin:
                hh *= rnd.uniform(0.3, 0.7)
            ret = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret['verts']:
                v.co = Vector(((v.co.x + i - 1) * cw, (v.co.y + j - 1) * cd, (v.co.z + 0.5) * hh))
    # extra jagged spikes (rebar / broken walls) on top
    for k in range(int(3 + ruin * 5)):
        bx, by = rnd.uniform(-w / 2, w / 2), rnd.uniform(-d / 2, d / 2)
        sh = rnd.uniform(2, 9)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        sx, sy = rnd.uniform(0.15, 0.7), rnd.uniform(0.15, 0.7)
        for v in ret['verts']:
            v.co = Vector((bx + v.co.x * sx, by + v.co.y * sy, h + (v.co.z + 0.5) * sh))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _uv_box_faces(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.shade_flat()
    o = obj_from_mesh(me, name, loc=loc, rot=(rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rot))
    return o


def skyline(center, span, n, seed, mat, y_range=None, hmin=25, hmax=140, gap=None):
    rnd = random.Random(seed)
    cx, cy = center
    out = []
    for i in range(n):
        x = cx + rnd.uniform(-span[0], span[0])
        y = cy + rnd.uniform(-span[1], span[1])
        if gap and gap(x, y):
            continue
        w = rnd.uniform(16, 48)
        d = rnd.uniform(16, 48)
        h = rnd.uniform(hmin, hmax) * (1.0 + 0.5 * rnd.random() ** 3)
        out.append(building(f'bld{i}', w, d, h, mat, (x, y, -3), seed + i, tilt=0.03, ruin=rnd.uniform(0.3, 0.9), rot=rnd.choice((0, math.pi / 2)) + rnd.uniform(-0.1, 0.1)))
    return out


# --------------------------------------------------------------------------- cars
_car_cache = {}


def car_meshes(M):
    """Returns (mesh_body, mesh_glass, mesh_wheel) shared by all cars."""
    key = id(M['paint'])
    if key in _car_cache:
        return _car_cache[key]
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret['verts']:
        t_ = v.co.z + 0.5
        v.co = Vector((v.co.x * 1.82, v.co.y * (4.4 - 0.5 * t_) - 0.0, v.co.z * 0.62 + 0.66))
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret['verts']:
        t_ = v.co.z + 0.5
        v.co = Vector((v.co.x * (1.62 - 0.26 * t_), v.co.y * (2.35 - 0.8 * t_) - 0.25, 0.97 + t_ * 0.6))
    body = mesh_from_bm(bm, 'car_body', M['paint'], bevel=0.16, segs=4, sharp_angle=55)
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret['verts']:
        t_ = v.co.z + 0.5
        v.co = Vector((v.co.x * (1.66 - 0.26 * t_), v.co.y * (2.28 - 0.8 * t_) - 0.25, 1.05 + t_ * 0.46))
    glass = mesh_from_bm(bm, 'car_glass', M['glass'], bevel=0.07, segs=2, sharp_angle=55)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.38, radius2=0.38, depth=0.28)
    for v in bm.verts:
        v.co = Vector((v.co.z, v.co.y, v.co.x))   # axis along x
    wheel = mesh_from_bm(bm, 'car_wheel', M['rubber'], bevel=0.04, segs=2)
    _car_cache[key] = (body, glass, wheel)
    return _car_cache[key]


def make_car_mats(seed=0):
    rnd = random.Random(seed)
    cols = [(0.35, 0.05, 0.03), (0.04, 0.10, 0.20), (0.5, 0.42, 0.28), (0.12, 0.13, 0.12), (0.45, 0.30, 0.04), (0.5, 0.5, 0.48)]
    ms = []
    for i, c in enumerate(cols):
        ms.append(mats.car_paint(f'car{i}', c))
    M = {'paint': ms[0], 'glass': mats.simple_mat('car_glass', (0.01, 0.012, 0.014), 0.1, 0.0), 'rubber': mats.rubber('car_rubber', 0.6), 'paints': ms}
    return M


def car(name, M, loc, yaw, rnd, sink=0.0, pitch=0.0, roll=0.0, paint_i=None):
    body, glass, wheel = car_meshes(M)
    root = empty(name, loc, (pitch, roll, yaw), size=0.5)
    ob = obj_from_mesh(body, name + '_b', parent=None)
    link_parent(ob, root)
    if paint_i is None:
        paint_i = rnd.randrange(len(M['paints']))
    ob.data = body.copy() if False else body
    # per-object material override
    ob.material_slots[0].link = 'OBJECT'
    ob.material_slots[0].material = M['paints'][paint_i]
    og = obj_from_mesh(glass, name + '_g')
    link_parent(og, root)
    for sx in (-1, 1):
        for sy in (-1.4, 1.5):
            w = obj_from_mesh(wheel, name + '_w', loc=(sx * 0.82, sy, 0.38))
            link_parent(w, root)
    root.location.z -= sink
    return root


def link_parent(o, parent):
    o.parent = parent


# --------------------------------------------------------------------------- highway
def highway(name, y0, y1, width, height, gap=None, mats_=None, pillar_every=18.0, x=0.0, sand_mat=None, rail=True):
    """Elevated deck from y0 to y1 at z=height; optional gap=(ya, yb) leaves a hole. Returns list of segment objects."""
    objs = []
    segs = [(y0, y1)] if not gap else [(y0, gap[0]), (gap[1], y1)]
    for si, (a, b) in enumerate(segs):
        L = b - a
        deck = box(f'{name}_deck{si}', (width, L, 1.4), mats_['asphalt'], loc=(x, (a + b) / 2, height - 0.7), bevel=0.04)
        objs.append(deck)
        # side parapets
        for sx in (-1, 1):
            p = box(f'{name}_par{si}', (0.5, L, 0.9), mats_['concrete'], loc=(x + sx * (width / 2 - 0.25), (a + b) / 2, height + 0.45), bevel=0.04)
            objs.append(p)
        # pillars
        n = int(L // pillar_every)
        for i in range(n + 1):
            y = a + i * (L / max(n, 1))
            for sx in (-1, 1):
                objs.append(box(f'{name}_pil', (1.6, 2.0, height), mats_['concrete'], loc=(x + sx * width * 0.32, y, height / 2 - 0.7), bevel=0.05))
    # broken edge chunks at the gap
    if gap:
        rnd = random.Random(5)
        for (edge, sgn) in ((gap[0], 1), (gap[1], -1)):
            for k in range(7):
                cx = x + rnd.uniform(-width / 2 + 0.6, width / 2 - 0.6)
                objs.append(box('jag', (rnd.uniform(0.4, 1.2), rnd.uniform(0.5, 1.6), 0.5), mats_['concrete'], loc=(cx, edge + sgn * rnd.uniform(0.2, 0.7), height - 0.55 - rnd.random() * 0.3),
                                rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3)), bevel=0.04))
            # rebar sticking out
            for k in range(12):
                cx = x + rnd.uniform(-width / 2 + 0.3, width / 2 - 0.3)
                L = rnd.uniform(0.6, 1.8)
                objs.append(cyl('rebar', 0.012, 0.012, L, mats_['rust'], loc=(cx, edge + sgn * L / 2 * 0.8, height - 0.2 - rnd.random() * 0.8), rot=(math.pi / 2 + rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2), 0), segs=6))
    return objs


def guard_rail(name, x, y0, y1, z, mat, post_every=3.0):
    objs = []
    n = int((y1 - y0) // post_every)
    objs.append(box(name + '_rail', (0.06, y1 - y0, 0.28), mat, loc=(x, (y0 + y1) / 2, z + 0.72), bevel=0.01))
    for i in range(n + 1):
        y = y0 + i * post_every
        objs.append(box(name + '_post', (0.08, 0.08, 0.8), mat, loc=(x, y, z + 0.4), bevel=0.01))
    return objs


def pylon(name, loc, h, mat, lean=0.0, yaw=0.0):
    root = empty(name, loc, (lean, 0, yaw))
    o = cyl(name + '_pole', 0.22, 0.13, h, mat, loc=(0, 0, h / 2), parent=root, segs=8)
    for k, (z, w) in enumerate(((h * 0.92, 2.6), (h * 0.80, 1.8))):
        box(name + '_arm', (w, 0.14, 0.14), mat, loc=(0, 0, z), parent=root, bevel=0.01)
    return root


def droop_cable(name, p0, p1, sag, mat, r=0.015):
    cv = bpy.data.curves.new(name, 'CURVE')
    cv.dimensions = '3D'
    cv.bevel_depth = r
    cv.bevel_resolution = 1
    sp = cv.splines.new('BEZIER')
    sp.bezier_points.add(2)
    p0, p1 = Vector(p0), Vector(p1)
    mid = (p0 + p1) / 2 - Vector((0, 0, sag))
    for bp, c in zip(sp.bezier_points, (p0, mid, p1)):
        bp.co = c
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cv)
    o.data.materials.append(mat)
    link(o)
    return o
