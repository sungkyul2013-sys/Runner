"""The shock wave arrives: everything loose in the living room is thrown, as a deterministic function of master time.

Every moving thing is integrated from its own start time (blast front arrives from the window) and keyed only for the frames of the
requested shot, so shots 22 and 23 agree frame for frame.  Contact is a rotated-box / capsule floor test with bounce, sliding friction
and a 'righting' pull that lays tumbled things down on a face instead of leaving them balanced on a corner.
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from .core import *  # noqa: F401,F403
from . import roomhq as RH

G = 9.8
HALF_PI = math.pi / 2


def _snap(a):
    return round(a / HALF_PI) * HALF_PI


def _low_box(pos, ang, dims):
    m = Euler(tuple(ang), 'XYZ').to_matrix()
    return pos.z - (abs(m[2][0]) * dims[0] + abs(m[2][1]) * dims[1] + abs(m[2][2]) * dims[2]) / 2.0


def _low_cap(pos, ang, r, h):
    c = Euler(tuple(ang), 'XYZ').to_matrix()[2][2]
    return pos.z + min(0.0, h * c) - r * math.sqrt(max(0.0, 1.0 - c * c))


def simulate(base_pos, base_ang, t_start, v0, w0, t_end, dims=None, cap=None, rest=None, bounce=0.30, fric=0.55, drag=0.12):
    """Return {tp: (pos, ang)} for tp in [t_start, t_end] (master frames).  dims: box extent for contact; cap: (radius, height) for a
    root whose origin is at the bottom.  rest: target (rx, ry) the object relaxes to after touching down (None: nearest face)."""
    pos, ang = Vector(base_pos), Vector(base_ang)
    v, w = Vector(v0), Vector(w0)
    out = {}
    contact, rested = 0, False
    for tp in range(t_start, t_end + 1):
        for _ in range(3):
            h = 1.0 / 72.0
            if not rested:
                v.z -= G * h
                v *= (1.0 - drag * h)
                pos += v * h
                ang += w * h
                low = _low_box(pos, ang, dims) if dims else _low_cap(pos, ang, *cap)
                if low <= 0.0 and v.z < 0.0:
                    pos.z -= low
                    v.z = -v.z * bounce
                    v.x *= (1.0 - 0.45 * fric)
                    v.y *= (1.0 - 0.45 * fric)
                    w *= 0.55
                    contact += 1
                    if abs(v.z) < 0.55:
                        v.z = 0.0
                        rested = True
            else:
                pos.x += v.x * h
                pos.y += v.y * h
                v.x *= (1.0 - 5.0 * h)
                v.y *= (1.0 - 5.0 * h)
                w *= (1.0 - 7.0 * h)
                ang += w * h
        if contact:
            k = 0.30
            tx, ty = (rest if rest is not None else (_snap(ang.x), _snap(ang.y)))
            ang.x += (tx - ang.x) * k
            ang.y += (ty - ang.y) * k
            if dims:
                low = _low_box(pos, ang, dims)
                pos.z -= low if rested else min(low, 0.0)
            else:
                low = _low_cap(pos, ang, *cap)
                pos.z -= low if rested else min(low, 0.0)
        out[tp] = (Vector(pos), Vector(ang))
    return out


def key_sim(obj, sim, f0, n):
    """Key a simulation result onto obj for the local frames of this shot; stops keying once the object has settled (holds the last key)."""
    if not sim:
        return
    tps = sorted(sim)
    last = tps[-1]
    settle = last
    for tp in reversed(tps[:-1]):
        a, b = sim[tp], sim[last]
        if (a[0] - b[0]).length > 2e-4 or (a[1] - b[1]).length > 2e-4:
            break
        settle = tp
    lo, hi = 1 + f0, f0 + n
    if hi < tps[0]:
        return
    first = max(lo, tps[0])
    stop = min(hi, settle + 1)
    if stop < first:
        first = stop = max(lo, min(hi, settle))
    prev = None
    for tp in range(first, stop + 1):
        p, a = sim[min(max(tp, tps[0]), last)]
        obj.location = tuple(p)
        obj.rotation_euler = tuple(a)
        kf(obj, 'location', tp - f0)
        kf(obj, 'rotation_euler', tp - f0)


def throw(obj, t0, f0, n, rng, push=1.0, delay_y=None, up=0.8, side=(0.0, 0.0), dims=None, cap=None, rest=None, spin=6.0, t_end=None, bounce=0.30):
    """Throw one object: the blast front hits it `delay` frames after t0 (it travels in from the window at y = +2.7), pushes it towards -Y."""
    y = obj.location.y if delay_y is None else delay_y
    td = int(t0 + max(0.0, (2.7 - y)) * 1.5 + rng.uniform(0.0, 2.0))
    sp = push * rng.uniform(0.75, 1.25)
    v0 = Vector((rng.uniform(-0.7, 0.7) + side[0], -sp * rng.uniform(2.6, 5.2) + side[1], rng.uniform(0.2, 1.0) * up))
    w0 = Vector((rng.uniform(-spin, spin), rng.uniform(-spin, spin), rng.uniform(-spin, spin))) * 0.9
    base_p, base_a = Vector(obj.location), Vector(obj.rotation_euler)
    sim = simulate(base_p, base_a, td, v0, w0, t_end or (f0 + n), dims=dims, cap=cap, rest=rest, bounce=bounce)
    key_sim(obj, sim, f0, n)


# ------------------------------------------------------------------------------------------------------------ pieces
def make_shards(count, t0, f0, n, rng, glass, window, y_plane, speed=1.0):
    """Window glass: thin angular plates thrown into the room."""
    (x0, x1), (z0, z1) = window
    for i in range(count):
        w, d = rng.uniform(0.03, 0.14), rng.uniform(0.03, 0.12)
        o = bpy.data.objects.new
        me = bpy.data.meshes.new(f'shard{i}')
        # an irregular quad/triangle plate, 3 mm thick
        import bmesh
        bm = bmesh.new()
        pts = [(rng.uniform(-w, 0.0), rng.uniform(-d, 0.0)), (rng.uniform(0.0, w), rng.uniform(-d, 0.0)), (rng.uniform(0.0, w), rng.uniform(0.0, d))]
        if rng.random() < 0.55:
            pts.append((rng.uniform(-w, 0.0), rng.uniform(0.0, d)))
        for zz in (-0.0015, 0.0015):
            vs = [bm.verts.new((px, py, zz)) for px, py in pts]
            bm.faces.new(vs if zz > 0 else vs[::-1])
        top = [v for v in bm.verts if v.co.z > 0]
        bot = [v for v in bm.verts if v.co.z < 0]
        for a in range(len(pts)):
            b = (a + 1) % len(pts)
            bm.faces.new((bot[a], bot[b], top[b], top[a]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(glass)
        ob = obj_from_mesh(me, f'shard{i}')
        ob.location = (rng.uniform(x0, x1), y_plane, rng.uniform(z0, z1))
        ob.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28))
        ob.hide_render = True
        ob.keyframe_insert('hide_render', frame=1)
        td = int(t0 + rng.uniform(0.0, 2.5))
        v0 = Vector((rng.uniform(-1.8, 1.8), -rng.uniform(3.0, 9.0) * speed, rng.uniform(-0.5, 3.2)))
        w0 = Vector((rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-14, 14)))
        sim = simulate(Vector(ob.location), Vector(ob.rotation_euler), td, v0, w0, f0 + n, dims=(max(w, d) * 1.2, max(w, d) * 1.2, 0.004), bounce=0.22, fric=0.8)
        # visible only after the pane breaks
        for fr in range(1, n + 1):
            vis = (fr + f0) >= td
            ob.hide_render = not vis
            if fr in (1, n) or ((fr + f0) in (td - 1, td)):
                ob.keyframe_insert('hide_render', frame=fr)
        key_sim(ob, sim, f0, n)


def make_chips(count, t0, f0, n, rng, mat, room):
    """Plaster / ceiling dust chips raining down."""
    (x0, x1), (y0, y1), zc = room
    for i in range(count):
        s = rng.uniform(0.008, 0.035)
        ob = box(f'chip{i}', (s * rng.uniform(0.7, 1.6), s * rng.uniform(0.7, 1.4), s * rng.uniform(0.3, 0.8)), mat,
                 loc=(rng.uniform(x0, x1), rng.uniform(y0, y1), zc - 0.03), rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)), bevel=0.0, segs=1)
        td = int(t0 + 2 + rng.uniform(0.0, 40.0))
        v0 = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), -rng.uniform(0.0, 1.2)))
        w0 = Vector((rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-8, 8)))
        sim = simulate(Vector(ob.location), Vector(ob.rotation_euler), td, v0, w0, f0 + n, dims=tuple(ob.dimensions), bounce=0.25, fric=1.0, drag=0.5)
        ob.hide_render = True
        ob.keyframe_insert('hide_render', frame=1)
        for fr in (1, max(1, td - f0 - 1), td - f0, n):
            if 1 <= fr <= n:
                ob.hide_render = (fr + f0) < td
                ob.keyframe_insert('hide_render', frame=fr)
        key_sim(ob, sim, f0, n)


def whip_curtains(pivots, t0, f0, n):
    """Drapes and voile are sucked out and then thrown in by the blast wave, then flutter in the draught through the broken window."""
    for piv, kind, sx in pivots:
        amp = 1.15 if kind == 'sheer' else 0.62
        om = 0.52 if kind == 'sheer' else 0.38
        for fr in range(1, n + 1):
            T = fr + f0
            dt = T - t0
            if dt < -4:
                a = 0.0
                lean = 0.0
            else:
                env = math.exp(-max(dt, 0.0) / 26.0)
                pre = -0.10 * smoothstep(-4, 0, dt) * (1.0 - smoothstep(0, 3, dt))      # the pressure drop before the wave: sucked out
                a = pre - amp * smoothstep(0, 4, dt) * env * (0.55 + 0.45 * math.cos(om * dt))
                a += -0.14 * smoothstep(0, 30, dt) - 0.05 * math.sin(T * (0.17 if kind == 'sheer' else 0.11) + sx) * smoothstep(20, 50, dt)
                lean = 0.08 * sx * env * math.sin(om * dt * 0.8)
            piv.rotation_euler = (a, lean, 0.0)
            kf(piv, 'rotation_euler', fr)
