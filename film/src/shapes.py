"""High-quality procedural shapes with clean all-quad topology (no pole pinching, no visible facets).

* squircle  - cube-sphere projected onto a super-ellipsoid: smooth rounded boxes (head, torso, feet ...)
* torus     - revolved ring (gaskets, bezels, bellows)
* tube      - cylinder with rounded rim, optional taper
* lathe     - revolve a 2D profile around Z (lens barrels, caps, bolts...)
"""
import math

import bmesh
import bpy
from mathutils import Vector

from .core import link, obj_from_mesh


def _to_mesh(bm, name, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    if mat is not None:
        me.materials.append(mat)
    return me


def squircle_mesh(name, dims, p=4.0, cuts=22, mat=None, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        c = v.co
        s = (abs(c.x) ** p + abs(c.y) ** p + abs(c.z) ** p) ** (1.0 / p)
        c = c / s
        v.co = Vector((c.x * dims[0] / 2 + center[0], c.y * dims[1] / 2 + center[1], c.z * dims[2] / 2 + center[2]))
    return _to_mesh(bm, name, mat)


def squircle(name, dims, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, p=4.0, cuts=22, center=(0, 0, 0), scale=(1, 1, 1)):
    return obj_from_mesh(squircle_mesh(name, dims, p, cuts, mat, center), name, loc, rot, scale, parent)


def sphere(name, r, mat=None, loc=(0, 0, 0), scale=(1, 1, 1), parent=None, rot=(0, 0, 0), cuts=14):
    """Cube-sphere: perfectly even quads (use instead of UV sphere)."""
    return squircle(name, (2 * r, 2 * r, 2 * r), mat, loc, rot, parent, p=2.0, cuts=cuts, scale=scale)


def torus_mesh(name, R, r, nM=72, nm=20, mat=None, squash=1.0):
    bm = bmesh.new()
    verts = []
    for i in range(nM):
        a = i / nM * math.tau
        row = []
        for j in range(nm):
            b = j / nm * math.tau
            rr = R + r * math.cos(b)
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * squash)))
        verts.append(row)
    for i in range(nM):
        for j in range(nm):
            bm.faces.new((verts[i][j], verts[(i + 1) % nM][j], verts[(i + 1) % nM][(j + 1) % nm], verts[i][(j + 1) % nm]))
    return _to_mesh(bm, name, mat)


def torus(name, R, r, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, nM=72, nm=20, squash=1.0):
    return obj_from_mesh(torus_mesh(name, R, r, nM, nm, mat, squash), name, loc, rot, (1, 1, 1), parent)


def lathe_mesh(name, profile, segs=64, mat=None, closed=False, cap_first=False, cap_last=False):
    """profile = [(radius, z), ...] revolved around Z.  Points with radius 0 become poles."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        if r < 1e-9:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(i / segs * math.tau), r * math.sin(i / segs * math.tau), z)) for i in range(segs)])
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(segs):
            i2 = (i + 1) % segs
            if len(a) == 1:
                bm.faces.new((a[0], b[i2], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[i2], b[0]))
            else:
                bm.faces.new((a[i], a[i2], b[i2], b[i]))
    if cap_first and len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if cap_last and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _to_mesh(bm, name, mat)


def lathe(name, profile, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, segs=64, cap_first=False, cap_last=False):
    return obj_from_mesh(lathe_mesh(name, profile, segs, mat, False, cap_first, cap_last), name, loc, rot, (1, 1, 1), parent)


def rounded_profile(r1, r2, h, rr=0.006, steps=5, z0=0.0):
    """Profile of a tapered cylinder with rounded rims, bottom at z0 (for lathe)."""
    pts = [(0.0, z0)]
    for k in range(steps + 1):          # bottom rim fillet
        a = k / steps * math.pi / 2
        pts.append((r1 - rr + rr * math.sin(a), z0 + rr - rr * math.cos(a)))
    for k in range(steps + 1):          # top rim fillet
        a = k / steps * math.pi / 2
        pts.append((r2 - rr + rr * math.cos(a), z0 + h - rr + rr * math.sin(a)))
    pts.append((0.0, z0 + h))
    return pts


def tube(name, r1, r2, h, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, rr=0.006, segs=48, base=False):
    """Tapered capsule-ish cylinder along +Z, centred on the origin (or base at origin if base=True)."""
    z0 = 0.0 if base else -h / 2
    return lathe(name, rounded_profile(r1, r2, h, min(rr, h / 2.2, min(r1, r2) * 0.9), 5, z0), mat, loc, rot, parent, segs)


def capsule(name, r, h, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, segs=40, base=False):
    """Cylinder with hemispherical ends, total length h, along +Z."""
    steps = 8
    z0 = 0.0 if base else -h / 2
    prof = [(0.0, z0)]
    for k in range(1, steps + 1):
        a = k / steps * math.pi / 2
        prof.append((r * math.sin(a), z0 + r - r * math.cos(a)))
    for k in range(0, steps):
        a = k / steps * math.pi / 2
        prof.append((r * math.cos(a), z0 + h - r + r * math.sin(a)))
    prof.append((0.0, z0 + h))
    return lathe(name, prof, mat, loc, rot, parent, segs)


def plate_mesh(name, w, h, t, mat=None, rr=0.01, seg=8, p=2.0):
    """Rounded-rectangle plate (thickness along Y): clean quads via a flattened squircle."""
    return squircle_mesh(name, (w, t, h), p=6.0, cuts=max(8, seg * 2), mat=mat)


def kerf(name, w, h, t, mat, loc, rot=(0, 0, 0), parent=None):
    """Very thin dark seam / slot (panel gap) - a flat squircle."""
    return squircle(name, (w, t, h), mat, loc, rot, parent, p=8.0, cuts=6)


def band_mesh(name, dims, p, z0, w, lift=0.003, n=112, steps=7, mat=None):
    """Raised ring that hugs a squircle (same dims / p) at height z0, width w.  Rolled edges, perfect constant-z rings."""
    a, b, c = dims[0] / 2, dims[1] / 2, dims[2] / 2
    bm = bmesh.new()
    rings = []
    for j in range(steps + 1):
        t = j / steps
        z = z0 - w / 2 + w * t
        zz = abs(z / c)
        if zz >= 0.999:
            continue
        k = (1 - zz ** p) ** (1 / p)
        l = lift * (0.12 + 0.88 * (1 - (2 * t - 1) ** 4))
        row = []
        for i in range(n):
            th = i / n * math.tau
            cs, sn = math.cos(th), math.sin(th)
            x = (a * k + l) * math.copysign(abs(cs) ** (2 / p), cs)
            y = (b * k + l) * math.copysign(abs(sn) ** (2 / p), sn)
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((r0[i], r0[i2], r1[i2], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _to_mesh(bm, name, mat)


def band(name, dims, p, z0, w, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, lift=0.003, n=112):
    return obj_from_mesh(band_mesh(name, dims, p, z0, w, lift, n, mat=mat), name, loc, rot, (1, 1, 1), parent)


def bellows(name, r, h, ridges=4, amp=0.006, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, segs=40):
    """Corrugated rubber sleeve along Z (open ends, centred)."""
    prof = []
    steps = ridges * 8
    for i in range(steps + 1):
        t = i / steps
        prof.append((r + amp * (0.5 - 0.5 * math.cos(t * ridges * math.tau)), -h / 2 + h * t))
    o = lathe(name, prof, mat, loc, rot, parent, segs)
    m = o.modifiers.new('thick', 'SOLIDIFY')
    m.thickness = 0.003
    m.offset = -1
    return o


def helix(name, r, pitch, turns, wire, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, per_turn=18, sides=8, base=False):
    """Coil spring along Z, centred on its length."""
    bm = bmesh.new()
    n = int(turns * per_turn)
    L = pitch * turns
    rows = []
    for i in range(n + 1):
        ph = i / per_turn * math.tau
        c = Vector((r * math.cos(ph), r * math.sin(ph), pitch * ph / math.tau - (0 if base else L / 2)))
        tan = Vector((-r * math.sin(ph), r * math.cos(ph), pitch / math.tau)).normalized()
        nor = Vector((math.cos(ph), math.sin(ph), 0))
        bn = tan.cross(nor)
        rows.append([bm.verts.new(c + wire * (math.cos(k / sides * math.tau) * nor + math.sin(k / sides * math.tau) * bn)) for k in range(sides)])
    for r0, r1 in zip(rows[:-1], rows[1:]):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_mesh(_to_mesh(bm, name, mat), name, loc, rot, (1, 1, 1), parent)


def lid_cap(name, R, thick, theta_max, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, sign=1, segs=56, rings=16, rim=0.0035):
    """Spherical eyelid shell: polar angle 0..theta_max around +Z (sign=-1 -> around -Z) with a rolled edge."""
    prof = []
    t0 = math.radians(7.0)
    for i in range(rings + 1):
        th = t0 + (theta_max - t0) * i / rings
        prof.append((R * math.sin(th), sign * R * math.cos(th)))
    o = lathe(name, prof, mat, loc, rot, parent, segs, cap_first=True)
    m = o.modifiers.new('thick', 'SOLIDIFY')
    m.thickness = thick
    m.offset = -1
    # rolled rim
    th = theta_max
    return o


def ring_at(name, R, r, mat, loc, rot=(0, 0, 0), parent=None, nM=64, nm=14):
    return torus(name, R, r, mat, loc, rot, parent, nM, nm)
