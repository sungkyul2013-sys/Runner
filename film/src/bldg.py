"""Detailed ruined towers built from real structure instead of a textured box.

Every facade is made of piers, sill/head bands and recessed openings (so windows have depth and cast shadows), with
interior walls, glass panes in varied states, ledges and A/C units.  Collapsed "bites" expose floor slabs, bare columns,
drooping slabs and rebar; roofs are stepped and broken, with mechanical clutter.  Archetypes: framed concrete,
punched-window masonry, glass curtain wall.  Level of detail 1 uses double-size bays for the far skyline.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from .core import obj_from_mesh
from . import mats as M

_CACHE = {}
MAT_CONC, MAT_INT, MAT_GLASS, MAT_RUST, MAT_METAL = range(5)


def get_mats():
    d = _CACHE.get('m')
    if d and all(m.name in bpy.data.materials for m in d):
        return d
    d = [M.facade_concrete(), M.facade_interior(), M.facade_glass(), M.rust_metal('FacadeRebar', dust=0.3), M.dark_metal('FacadeMetal', color=(0.06, 0.058, 0.055), rough=0.5, dust=0.5)]
    _CACHE['m'] = d
    return d


# --------------------------------------------------------------------------- noise helpers
def _h(i, j, s):
    n = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return n - math.floor(n)


def vnoise(x, y, s):
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    a, b, c, d = _h(i, j, s), _h(i + 1, j, s), _h(i, j + 1, s), _h(i + 1, j + 1, s)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


ARCH = {
    # pier width, sill height, head height, pier proud, band proud, opening depth, glass fraction, ledge prob
    'frame': dict(pw=0.50, sill=0.95, head=0.50, ppr=0.22, bpr=0.10, dep=0.75, glass=0.30, ledge=0.7),
    'punched': dict(pw=1.25, sill=1.00, head=0.85, ppr=0.10, bpr=0.06, dep=0.65, glass=0.25, ledge=0.9),
    'curtain': dict(pw=0.14, sill=0.38, head=0.34, ppr=0.10, bpr=0.08, dep=0.45, glass=0.78, ledge=0.0),
}


class Bld:
    def __init__(self):
        self.bm = bmesh.new()

    # ---- primitives -------------------------------------------------------------------------------
    def _paint(self, verts, mat):
        for v in verts:
            for f in v.link_faces:
                f.material_index = mat

    def box_local(self, O, T, N, u0, u1, o0, o1, z0, z1, mat):
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        for v in ret['verts']:
            u = u1 if v.co.x > 0 else u0
            o = o1 if v.co.y > 0 else o0
            z = z1 if v.co.z > 0 else z0
            v.co = O + T * u + N * o + Vector((0, 0, z))
        self._paint(ret['verts'], mat)
        return ret['verts']

    def box_w(self, x0, x1, y0, y1, z0, z1, mat):
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        for v in ret['verts']:
            v.co = Vector((x1 if v.co.x > 0 else x0, y1 if v.co.y > 0 else y0, z1 if v.co.z > 0 else z0))
        self._paint(ret['verts'], mat)
        return ret['verts']

    def quad_local(self, O, T, N, u0, u1, o, z0, z1, mat):
        vs = [self.bm.verts.new(O + T * u + N * o + Vector((0, 0, z))) for (u, z) in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
        f = self.bm.faces.new(vs)
        f.material_index = mat

    def rod(self, p0, p1, r, mat=MAT_RUST, segs=5):
        d = p1 - p0
        ln = d.length
        if ln < 1e-4:
            return
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=ln)
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for v in ret['verts']:
            v.co = rot @ v.co + (p0 + p1) / 2
        self._paint(ret['verts'], mat)

    def tilted_slab(self, cx, cy, z, sx, sy, th, pivot_dir, ang, mat=MAT_CONC):
        """Slab tile hinged at the edge facing pivot_dir (unit xy) and drooping outward by ang."""
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        piv = Vector((cx, cy, z)) + Vector((-pivot_dir.x * sx / 2, -pivot_dir.y * sy / 2, 0))
        axis = Vector((0, 0, 1)).cross(Vector((pivot_dir.x, pivot_dir.y, 0)))
        R = Matrix.Rotation(ang, 3, axis) if axis.length > 1e-6 else Matrix.Identity(3)
        for v in ret['verts']:
            p = Vector((cx + v.co.x * sx, cy + v.co.y * sy, z + v.co.z * th))
            v.co = piv + R @ (p - piv)
        self._paint(ret['verts'], mat)


def _in_ell(p, e, k=1.0):
    return ((p[0] - e[0]) / (e[3] * k)) ** 2 + ((p[1] - e[1]) / (e[4] * k)) ** 2 + ((p[2] - e[2]) / (e[5] * k)) ** 2 < 1.0


def _volume(B, rnd, seed, cx, cy, w, d, zb, nF, ruin, bay, flh, arch, lod, ragged=True, has_roof=True):
    A = ARCH[arch]
    pw, sill, head, ppr, bpr, dep = A['pw'], A['sill'], A['head'], A['ppr'], A['bpr'], A['dep']
    if lod:
        pw *= 1.0 + 0.3 * lod
        dep = min(dep, 0.7)
    hh = nF * flh
    # collapse bites (ellipsoids in volume-local coords)
    bites = []
    nbites = 0 if ruin < 0.08 else int(round(ruin * (1.2 + 2.2 * rnd.random())))
    for _ in range(nbites):
        side = rnd.randrange(4)
        t = rnd.uniform(-0.45, 0.45)
        if side % 2 == 0:
            bx, by = t * w, (-1 if side == 0 else 1) * d / 2
        else:
            bx, by = (1 if side == 1 else -1) * w / 2, t * d
        if rnd.random() < 0.35:                         # corner bite
            bx, by = rnd.choice((-1, 1)) * w / 2, rnd.choice((-1, 1)) * d / 2
        rr = rnd.uniform(0.16, 0.34) * min(w, d)
        bz = rnd.uniform(0.2, 0.92) * hh
        bites.append((bx, by, bz, rr * rnd.uniform(0.9, 1.3), rr * rnd.uniform(0.9, 1.3), rr * rnd.uniform(0.7, 1.4) + flh * 0.5))

    def drop_floors(x, y):
        if not ragged or ruin < 0.05:
            return 0
        n = vnoise(x / 11.0 + seed * 0.37, y / 11.0 + seed * 0.11, seed) ** 1.5
        return int(ruin * 4.6 * n)

    def height_at(x, y):
        return max(1, nF - drop_floors(x, y))

    def removed(x, y, z, k=1.0):
        for e in bites:
            j = 1.0 + 0.28 * (vnoise(x * 0.9 + 3.1, z * 0.9 + y * 0.7, seed + 5) - 0.5)
            if _in_ell((x, y, z), e, k * j):
                return True
        return False

    O0 = Vector((cx, cy, 0))
    sides = [(Vector((-w / 2, -d / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), w),
             (Vector((w / 2, -d / 2, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)), d),
             (Vector((w / 2, d / 2, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), w),
             (Vector((-w / 2, d / 2, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)), d)]
    for si, (O, T, N, L) in enumerate(sides):
        O = O + O0
        nb = max(2, int(round(L / bay)))
        bw = L / nb

        def wp(u):          # volume-local xy of a wall position
            p = O - O0 + T * u
            return p.x, p.y

        def alive(i, k):
            if i < 0 or i >= nb:
                return False
            x, y = wp((i + 0.5) * bw)
            x -= N.x * 0.5
            y -= N.y * 0.5
            if k >= height_at(x, y):
                return False
            return not removed(x, y, (k + 0.5) * flh)

        for k in range(nF):
            z0 = zb + k * flh
            for i in range(nb):
                if not alive(i, k):
                    continue
                u0, u1 = i * bw, (i + 1) * bw
                ou0, ou1 = u0 + pw / 2, u1 - pw / 2
                oz0, oz1 = z0 + sill, z0 + flh - head
                # bands
                B.box_local(O, T, N, u0, u1, -dep, bpr, z0, oz0, MAT_CONC)
                B.box_local(O, T, N, u0, u1, -dep, bpr, oz1, z0 + flh, MAT_CONC)
                # back wall of the room
                B.quad_local(O, T, N, u0, u1, -dep, z0, z0 + flh, MAT_INT)
                r = rnd.random()
                if r < A['glass'] * (0.6 if lod else 1.0):
                    v = rnd.random()
                    gz0, gz1, gu0, gu1 = oz0, oz1, ou0, ou1
                    if not lod:
                        if v < 0.28:
                            gz1 = oz0 + (oz1 - oz0) * rnd.uniform(0.35, 0.65)      # broken upper half
                        elif v < 0.40:
                            gu1 = ou0 + (ou1 - ou0) * rnd.uniform(0.3, 0.6)        # shard remains on one side
                        elif v < 0.46:
                            gz0 = oz0 + (oz1 - oz0) * rnd.uniform(0.4, 0.7)        # lower half gone
                    B.quad_local(O, T, N, gu0, gu1, -0.12, gz0, gz1, MAT_GLASS)
                elif r > 0.95 and not lod:
                    B.box_local(O, T, N, ou0, ou1, -0.35, -0.04, oz0, oz1, MAT_CONC)          # bricked-up opening
                elif r > 0.90 and not lod:
                    B.box_local(O, T, N, ou0, ou0 + (ou1 - ou0) * rnd.uniform(0.35, 0.6), -0.30, -0.10, oz0, oz1, MAT_INT)  # boarded / curtain
                if not lod:
                    if rnd.random() < A['ledge']:
                        B.box_local(O, T, N, ou0 - 0.05, ou1 + 0.05, 0.0, 0.20, oz0 - 0.07, oz0, MAT_CONC)
                    if rnd.random() < 0.05 and arch != 'curtain':
                        ac = rnd.uniform(0.5, 0.8)
                        uc = (u0 + u1) / 2 + rnd.uniform(-0.3, 0.3)
                        B.box_local(O, T, N, uc - ac / 2, uc + ac / 2, 0.15, 0.62, oz0 - 0.55, oz0 - 0.05, MAT_METAL)
            # piers (shared between neighbours; stubs above the broken line)
            for i in range(nb + 1):
                a, b = alive(i - 1, k), alive(i, k)
                top = flh
                if not (a or b):
                    x, y = wp(min(i, nb - 1) * bw + 0.1)
                    if k == height_at(x, y) and rnd.random() < 0.25 and ruin > 0.2 and (alive(i - 1, k - 1) or alive(i, k - 1)):
                        top = flh * rnd.uniform(0.3, 1.0)
                    else:
                        continue
                u = i * bw
                wide = pw * (1.7 if i in (0, nb) else 1.0)
                B.box_local(O, T, N, u - wide / 2, u + wide / 2, -dep, ppr, z0, z0 + top, MAT_CONC if arch != 'curtain' else MAT_METAL)

    # ---- very far towers: a solid core so no sunlight leaks through the hollow shell -----------------------------
    if lod >= 2:
        ts2 = bay
        nx2, ny2 = max(2, int(round(w / ts2))), max(2, int(round(d / ts2)))
        sx2, sy2 = w / nx2, d / ny2
        ins = dep + 0.05
        for a in range(nx2):
            for b in range(ny2):
                x = -w / 2 + (a + 0.5) * sx2
                y = -d / 2 + (b + 0.5) * sy2
                top = zb + height_at(x, y) * flh
                x0 = cx + x - sx2 / 2 + (ins if a == 0 else 0.0)
                x1 = cx + x + sx2 / 2 - (ins if a == nx2 - 1 else 0.0)
                y0 = cy + y - sy2 / 2 + (ins if b == 0 else 0.0)
                y1 = cy + y + sy2 / 2 - (ins if b == ny2 - 1 else 0.0)
                B.box_w(x0, x1, y0, y1, zb, top, MAT_INT)

    # ---- floors, columns & rebar around the bites -----------------------------------------------------
    ts = bay * (2.0 if lod > 1 else 1.0)
    ntx, nty = max(2, int(round(w / ts))), max(2, int(round(d / ts)))
    sx, sy = w / ntx, d / nty
    rebar_budget = 0 if lod else 400
    for k in range(1, nF):
        z = zb + k * flh
        for a in range(ntx):
            for b in range(nty):
                x = -w / 2 + (a + 0.5) * sx
                y = -d / 2 + (b + 0.5) * sy
                if k >= height_at(x, y):
                    continue
                inner = None
                for e in bites:
                    if _in_ell((x, y, z - zb), e, 1.45):
                        inner = e
                        break
                if inner is None:
                    continue
                jj = 0.88 + 0.3 * vnoise(x * 0.7, y * 0.7, seed + 9)
                if _in_ell((x, y, z - zb), inner, jj):
                    continue
                th = 0.3
                dirv = Vector((x - inner[0], y - inner[1], 0))
                dirv = dirv / dirv.length if dirv.length > 1e-6 else Vector((1, 0, 0))
                drop = rnd.random() < 0.3 and _in_ell((x, y, z - zb), inner, 1.2)
                if drop:
                    B.tilted_slab(cx + x, cy + y, z - th / 2, sx * 0.98, sy * 0.98, th, -dirv, rnd.uniform(0.12, 0.55))
                else:
                    B.box_w(cx + x - sx / 2, cx + x + sx / 2, cy + y - sy / 2, cy + y + sy / 2, z - th, z, MAT_CONC)
                if rebar_budget > 0 and rnd.random() < 0.35 and _in_ell((x, y, z - zb), inner, 1.15):
                    for _ in range(rnd.randrange(3, 7)):
                        p0 = Vector((cx + x - dirv.x * sx / 2 + rnd.uniform(-sx / 2, sx / 2) * abs(dirv.y), cy + y - dirv.y * sy / 2 + rnd.uniform(-sy / 2, sy / 2) * abs(dirv.x), z - th * rnd.random()))
                        ang = rnd.uniform(-0.5, 0.2)
                        p1 = p0 + Vector((-dirv.x * rnd.uniform(0.4, 1.3), -dirv.y * rnd.uniform(0.4, 1.3), ang))
                        B.rod(p0, p1, 0.012)
                        rebar_budget -= 1
        # bare columns standing in the bite
        for gx in range(1, ntx, 2):
            for gy in range(1, nty, 2):
                x = -w / 2 + gx * sx
                y = -d / 2 + gy * sy
                if k >= height_at(x, y):
                    continue
                for e in bites:
                    if _in_ell((x, y, z - zb - flh * 0.5), e, 1.1):
                        hgt = flh * (1.0 if not _in_ell((x, y, z - zb - flh * 0.5), e, 0.7) else rnd.uniform(0.25, 1.0))
                        B.box_w(cx + x - 0.3, cx + x + 0.3, cy + y - 0.3, cy + y + 0.3, z - flh, z - flh + hgt, MAT_CONC)
                        break

    # ---- roof tiles, parapet and clutter -----------------------------------------------------------------
    if has_roof:
        for a in range(ntx):
            for b in range(nty):
                x = -w / 2 + (a + 0.5) * sx
                y = -d / 2 + (b + 0.5) * sy
                hz = height_at(x, y)
                z = zb + hz * flh
                if removed(x, y, hz * flh, 0.9):
                    continue
                B.box_w(cx + x - sx / 2, cx + x + sx / 2, cy + y - sy / 2, cy + y + sy / 2, z - 0.35, z + 0.02, MAT_CONC)
                perimeter = a in (0, ntx - 1) or b in (0, nty - 1)
                if perimeter and hz == nF and not lod and rnd.random() < 0.85:
                    px0 = cx + x - sx / 2 if a == 0 else (cx + x + sx / 2 - 0.35 if a == ntx - 1 else cx + x - sx / 2)
                    py0 = cy + y - sy / 2 if b == 0 else (cy + y + sy / 2 - 0.35 if b == nty - 1 else cy + y - sy / 2)
                    pxs = 0.35 if a in (0, ntx - 1) else sx
                    pys = 0.35 if b in (0, nty - 1) else sy
                    B.box_w(px0, px0 + pxs, py0, py0 + pys, z, z + rnd.uniform(0.5, 1.1), MAT_CONC)
        # mechanical clutter / water tank / mast
        if has_roof and nF > 2:
            for _ in range(rnd.randrange(2, 5)):
                x = rnd.uniform(-w * 0.3, w * 0.3)
                y = rnd.uniform(-d * 0.3, d * 0.3)
                if height_at(x, y) != nF or removed(x, y, hh, 1.0):
                    continue
                z = zb + hh
                bx, by, bz = rnd.uniform(1.5, 4.5), rnd.uniform(1.5, 4.5), rnd.uniform(1.2, 3.2)
                B.box_w(cx + x - bx / 2, cx + x + bx / 2, cy + y - by / 2, cy + y + by / 2, z, z + bz, MAT_METAL)
                if rnd.random() < 0.5:
                    B.box_w(cx + x - bx * 0.3, cx + x + bx * 0.3, cy + y - by * 0.3, cy + y + by * 0.3, z + bz, z + bz + 0.5, MAT_CONC)
            if rnd.random() < 0.6 and not lod:
                x, y = rnd.uniform(-w * 0.25, w * 0.25), rnd.uniform(-d * 0.25, d * 0.25)
                if height_at(x, y) == nF:
                    z = zb + hh
                    for lx, ly in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        B.rod(Vector((cx + x + lx * 1.0, cy + y + ly * 1.0, z)), Vector((cx + x + lx * 1.0, cy + y + ly * 1.0, z + 2.6)), 0.07, MAT_METAL, 5)
                    ret = bmesh.ops.create_cone(B.bm, cap_ends=True, cap_tris=False, segments=14, radius1=1.5, radius2=1.5, depth=2.4)
                    for v in ret['verts']:
                        v.co = v.co + Vector((cx + x, cy + y, z + 3.8))
                    B._paint(ret['verts'], MAT_RUST)
            if rnd.random() < 0.55:
                x, y = rnd.uniform(-w * 0.25, w * 0.25), rnd.uniform(-d * 0.25, d * 0.25)
                if height_at(x, y) == nF:
                    z = zb + hh
                    B.rod(Vector((cx + x, cy + y, z)), Vector((cx + x + rnd.uniform(-0.3, 0.3), cy + y + rnd.uniform(-0.3, 0.3), z + rnd.uniform(7, 24))), 0.05, MAT_METAL, 5)


def tower(name, w, d, h, loc, seed=0, tilt=0.0, ruin=0.6, rot=0.0, lod=0, arch=None):
    """Build a detailed tower; `loc` = base centre.  Returns the Blender object."""
    rnd = random.Random(seed * 7919 + 13)
    if arch is None:
        arch = rnd.choices(('frame', 'punched', 'curtain'), weights=(5, 3, 2 if h > 30 else 0.5))[0]
    flh = (3.7, 5.2, 7.4)[lod]
    bay = (3.4, 5.0, 6.8)[lod]
    if arch == 'punched':
        bay *= 1.0
    if arch == 'curtain':
        bay *= 0.9
    B = Bld()
    nF = max(2, int(h / flh))
    setback = nF > 12 and rnd.random() < 0.55
    if setback:
        n1 = int(nF * rnd.uniform(0.5, 0.72))
        _volume(B, rnd, seed, 0, 0, w, d, 0, n1, ruin * 0.8, bay, flh, arch, lod, ragged=False, has_roof=True)
        sw, sd = w * rnd.uniform(0.55, 0.75), d * rnd.uniform(0.55, 0.75)
        _volume(B, rnd, seed + 3, rnd.uniform(-1, 1) * (w - sw) * 0.4, rnd.uniform(-1, 1) * (d - sd) * 0.4, sw, sd, n1 * flh, nF - n1, ruin, bay, flh, arch, lod)
    else:
        _volume(B, rnd, seed, 0, 0, w, d, 0, nF, ruin, bay, flh, arch, lod)
    # plinth: buildings are buried a few metres in the sand
    B.box_w(-w / 2 - 0.4, w / 2 + 0.4, -d / 2 - 0.4, d / 2 + 0.4, -6.0, 1.2, MAT_CONC)
    bmesh.ops.recalc_face_normals(B.bm, faces=B.bm.faces)
    me = bpy.data.meshes.new(name)
    B.bm.to_mesh(me)
    B.bm.free()
    for m in get_mats():
        me.materials.append(m)
    me.shade_flat()
    return obj_from_mesh(me, name, loc=loc, rot=(rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rot))
