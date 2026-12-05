"""Cheap physical-looking effects built from keyframed geometry: debris, sparks, dust walls, keyed visibility, light motes."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from .core import (box, cyl, empty, link, obj_from_mesh, set_interp, lerp, clamp, smoothstep, kf, simple_mat, emission_mat,
                   grid_mesh, _finish_bm)
from . import mats, terrain as T


def vis(obj, f, on, recursive=True):
    """Key render/viewport visibility of an object (and its descendants) at frame f."""
    objs = [obj] + (list(obj.children_recursive) if recursive else [])
    for o in objs:
        o.hide_render = not on
        o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f)
        o.keyframe_insert('hide_viewport', frame=f)


def _lin(o):
    set_interp(o, 'LINEAR')


def debris(n, lo, hi, vel, f0, f1, seed=1, mat=None, size=(0.03, 0.22), spin=(2.0, 9.0), sheet_frac=0.25):
    """n chunks flying through the box lo..hi with velocity ~vel (m/s), keyed linearly over f0..f1 (tumbling)."""
    rnd = random.Random(seed)
    mat = mat or mats.rock()
    meshes = []
    for k in range(4):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co *= 1.0 + 0.35 * (rnd.random() - 0.5)
            v.co.z *= 0.55
        meshes.append(_finish_bm(bm, f'debris{k}', 80))
        meshes[-1].materials.append(mat)
    sheet = bpy.data.meshes.new('sheet')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 2.0, v.co.y * 1.3, v.co.z * 0.06))
    bm.to_mesh(sheet)
    bm.free()
    sheet.materials.append(mats.rust_metal())
    out = []
    dt = (f1 - f0) / 24.0
    for i in range(n):
        p = Vector((rnd.uniform(lo[0], hi[0]), rnd.uniform(lo[1], hi[1]), rnd.uniform(lo[2], hi[2])))
        v = Vector(vel) * rnd.uniform(0.7, 1.3) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.8)))
        s = rnd.uniform(*size) ** 1.0
        me = sheet if rnd.random() < sheet_frac else meshes[rnd.randrange(4)]
        o = obj_from_mesh(me, f'deb{i}', loc=p, rot=(rnd.random() * 6, rnd.random() * 6, rnd.random() * 6), scale=(s, s, s))
        o.location = p
        o.rotation_euler = (rnd.random() * 6, rnd.random() * 6, rnd.random() * 6)
        kf(o, 'location', f0)
        kf(o, 'rotation_euler', f0)
        sp = rnd.uniform(*spin) * dt
        o.location = p + v * dt + Vector((0, 0, -0.5 * 4.0 * dt * dt))
        o.rotation_euler = (o.rotation_euler[0] + sp * rnd.uniform(-1, 1), o.rotation_euler[1] + sp * rnd.uniform(-1, 1), o.rotation_euler[2] + sp * rnd.uniform(-1, 1))
        kf(o, 'location', f1)
        kf(o, 'rotation_euler', f1)
        _lin(o)
        out.append(o)
    return out


def sparks(origin, f0, n=26, life=14, seed=3, speed=3.2, gravity=7.0, strength=40.0, size=0.011, dir_bias=(0, 0, 1)):
    rnd = random.Random(seed)
    m = emission_mat('spark', (1.0, 0.55, 0.15), strength)
    me = None
    out = []
    for i in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() + Vector(dir_bias) * 0.6
        v = d * speed * rnd.uniform(0.4, 1.2)
        l = life * rnd.uniform(0.5, 1.0)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size * rnd.uniform(0.6, 1.4))
        me = bpy.data.meshes.new('sp')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = obj_from_mesh(me, f'spark{i}', loc=origin)
        o.scale = (0.001,) * 3
        kf(o, 'scale', f0 - 1)
        for k in range(int(l) + 1):
            t = k / 24.0
            o.location = Vector(origin) + v * t + Vector((0, 0, -0.5 * gravity * t * t))
            fade = 1.0 - (k / l) ** 2
            o.scale = (max(0.001, fade),) * 3
            kf(o, 'location', f0 + k)
            kf(o, 'scale', f0 + k)
        o.scale = (0.001,) * 3
        kf(o, 'scale', f0 + int(l) + 1)
        out.append(o)
    return out


def dust_wall(cx, y, width, height, n=7, depth=60.0, color=(0.55, 0.30, 0.14), density=0.9, seed=1.0, drift=(0.0, 18.0), f0=1, f1=100, emit=0.0, z0=-5.0):
    """Layered noise-alpha cards forming a storm front (faces +Y).  Drift keyed linearly in y."""
    out = []
    for i in range(n):
        m = mats.fog_card(f'dust{i}', color, density, seed=seed + i * 7.3, emit=emit)
        g = grid_mesh(f'wall{i}', width / 2, height / 2, 1, 1, m)
        o = obj_from_mesh(g, f'wall{i}', loc=(cx, y - i * depth / max(1, n - 1), z0 + height / 2), rot=(math.pi / 2, 0, 0))
        o.visible_shadow = False
        kf(o, 'location', f0)
        o.location.y += drift[1] * (f1 - f0) / 24.0 * (1.0 + 0.15 * i)
        kf(o, 'location', f1)
        _lin(o)
        out.append(o)
    return out


def motes(n, center, radius, f0, f1, seed=1, color=(1.0, 0.75, 0.4), strength=6.0, size=0.012, drift=(0.0, 0.0, 0.25)):
    """Glowing floating particles (seed light, pollen): gently drifting emissive dots keyed linearly."""
    rnd = random.Random(seed)
    m = emission_mat('mote', color, strength)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    me = bpy.data.meshes.new('mote')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    out = []
    dt = (f1 - f0) / 24.0
    for i in range(n):
        p = Vector(center) + Vector((rnd.gauss(0, radius), rnd.gauss(0, radius), rnd.gauss(0, radius * 0.6)))
        s = size * rnd.uniform(0.5, 1.6)
        o = obj_from_mesh(me, f'mote{i}', loc=p, scale=(s, s, s))
        kf(o, 'location', f0)
        o.location = p + Vector(drift) * dt * rnd.uniform(0.5, 1.5) + Vector((rnd.gauss(0, 0.15), rnd.gauss(0, 0.15), 0))
        kf(o, 'location', f1)
        _lin(o)
        out.append(o)
    return out


def key_value(mat, node, f, v, out=0):
    n = mat.node_tree.nodes[node]
    n.outputs[out].default_value = v
    n.outputs[out].keyframe_insert('default_value', frame=f)
