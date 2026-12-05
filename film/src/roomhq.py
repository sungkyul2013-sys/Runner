"""Cinematic set dressing for the prologue room.

Real PBR scans (Poly Haven, CC0) for floor / walls / fabrics, real furniture models, a conformed CRT screen mesh, floor-length drapes + sheer,
procedural books and family photographs.  Nothing here is a flat-colour primitive: every surface has measured roughness, bump and wear.
All layout constants come from the caller (`L` = the prologue module) so the room stays the single source of truth.
"""
import math
import os
import random

import bmesh
import bpy
import cv2
import numpy as np
from mathutils import Vector, Matrix

from .core import *
from . import shapes as S, vehicles as V, aging

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXDIR = os.path.join(HERE, 'assets', 'polyhaven', 'tex')
PHOTO_DIR = os.path.join(HERE, 'assets', 'gen', 'photos')


# ------------------------------------------------------------------------------------------------------------ materials
def _img(folder, kind, data=False):
    im = bpy.data.images.load(os.path.join(TEXDIR, folder, f'{folder}_{kind}.jpg'), check_existing=True)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    return im


def pbr(name, folder, scale, tint=(1, 1, 1), rough_gain=1.0, rough_min=0.0, bump=0.2, bump_dist=0.003, coat=0.0, coat_rough=0.1, sheen=0.0, spec=0.5,
        uv=None, rot=0.0, metallic=0.0):
    """Scanned PBR set.  World-space box projection (uv=None; `scale` = metres per tile) or the mesh UVs scaled by uv=(su, sv)."""
    mb = MB(name)
    if uv is None:
        geo = mb.n('ShaderNodeNewGeometry')
        mp = mb.n('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.0 / scale,) * 3
        mp.inputs['Rotation'].default_value = (0.0, 0.0, rot)
        mb.l(geo.outputs['Position'], mp.inputs['Vector'])
        kw = dict(projection='BOX', projection_blend=0.25)
    else:
        un = mb.n('ShaderNodeUVMap')
        mp = mb.n('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (uv[0], uv[1], 1.0)
        mb.l(un.outputs[0], mp.inputs['Vector'])
        kw = {}
    d = mb.n('ShaderNodeTexImage', image=_img(folder, 'diff'), interpolation='Cubic', **kw)
    r = mb.n('ShaderNodeTexImage', image=_img(folder, 'rough', True), interpolation='Cubic', **kw)
    mb.l(mp.outputs['Vector'], d.inputs['Vector'])
    mb.l(mp.outputs['Vector'], r.inputs['Vector'])
    col = mix_color(mb, 1.0, d.outputs['Color'], (*tint, 1.0), blend='MULTIPLY')
    rough = maprange(mb, r.outputs['Color'], 0.0, 1.0, rough_min, min(1.0, rough_min + (1.0 - rough_min) * rough_gain))
    p = principled(mb, Metallic=metallic)
    p.inputs['Specular IOR Level'].default_value = spec
    if coat:
        p.inputs['Coat Weight'].default_value = coat
        p.inputs['Coat Roughness'].default_value = coat_rough
    if sheen:
        p.inputs['Sheen Weight'].default_value = sheen
        p.inputs['Sheen Roughness'].default_value = 0.45
    mb.l(col, p.inputs['Base Color'])
    mb.l(rough, p.inputs['Roughness'])
    if bump:
        b = mb.n('ShaderNodeBump', {'Strength': bump, 'Distance': bump_dist})
        mb.l(d.outputs['Color'], b.inputs['Height'])
        mb.l(b.outputs['Normal'], p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


def paint(name, color, rough=0.4, peel=0.25):
    """Satin enamel: orange-peel micro bump, a thin clear coat, slightly warmer in the thin edges of the grain."""
    mb = MB(name)
    obj = texcoord(mb).outputs['Object']
    p = principled(mb, Roughness=rough)
    p.inputs['Coat Weight'].default_value = 0.25
    p.inputs['Coat Roughness'].default_value = 0.2
    nz = noise_tex(mb, 420.0, 3.0, 0.5, obj)
    nz2 = noise_tex(mb, 5.0, 4.0, 0.55, obj)
    mb.l(mix_color(mb, nz2.outputs['Fac'], tuple(c * 0.9 for c in color), tuple(c * 1.04 for c in color)), p.inputs['Base Color'])
    b = mb.n('ShaderNodeBump', {'Strength': peel, 'Distance': 0.0006})
    mb.l(nz.outputs['Fac'], b.inputs['Height'])
    mb.l(b.outputs['Normal'], p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


def brass(name='Brass'):
    mb = MB(name)
    obj = texcoord(mb).outputs['Object']
    p = principled(mb, Metallic=1.0)
    nz = noise_tex(mb, 90.0, 4.0, 0.6, obj)
    mb.l(mix_color(mb, nz.outputs['Fac'], (0.62, 0.42, 0.17), (0.82, 0.62, 0.28)), p.inputs['Base Color'])
    mb.l(maprange(mb, nz.outputs['Fac'], 0.2, 0.8, 0.22, 0.42), p.inputs['Roughness'])
    return mb.finish(p.outputs['BSDF'])


def sheer_mat():
    """Cream voile: fine weave, ~60 % see-through (shadow rays too, so the sun comes through softened), a little translucency."""
    mb = MB('Sheer')
    obj = texcoord(mb).outputs['Object']
    wv = mb.n('ShaderNodeTexWave', {'Scale': 160.0, 'Distortion': 1.2, 'Detail': 2.0}, wave_type='BANDS', bands_direction='X')
    mb.l(obj, wv.inputs['Vector'])
    nz = noise_tex(mb, 9.0, 3.0, 0.5, obj)
    tr = mb.n('ShaderNodeBsdfTranslucent', {'Color': (0.95, 0.90, 0.78, 1)})
    df = principled(mb, Roughness=0.9)
    df.inputs['Base Color'].default_value = (0.93, 0.88, 0.76, 1)
    cloth = mix_shader(mb, 0.55, df.outputs['BSDF'], tr.outputs['BSDF'])
    tp = mb.n('ShaderNodeBsdfTransparent')
    a = math_node(mb, 'ADD', 0.30, math_node(mb, 'MULTIPLY', maprange(mb, wv.outputs['Fac'], 0.0, 1.0, -0.12, 0.18), 1.0))
    a = math_node(mb, 'ADD', a, math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 0.20), True)
    return mb.finish(mix_shader(mb, a, tp.outputs['BSDF'], cloth))


def cloth(name, color, rough=0.9, weave=300.0, bump=0.5):
    mb = MB(name)
    obj = texcoord(mb).outputs['Object']
    p = principled(mb, Roughness=rough)
    p.inputs['Sheen Weight'].default_value = 0.6
    nz = noise_tex(mb, 6.0, 4.0, 0.55, obj)
    wv = mb.n('ShaderNodeTexMagic', {'Scale': weave, 'Distortion': 1.0}, turbulence_depth=1)
    mb.l(obj, wv.inputs['Vector'])
    mb.l(mix_color(mb, nz.outputs['Fac'], tuple(c * 0.82 for c in color), tuple(c * 1.12 for c in color)), p.inputs['Base Color'])
    b = mb.n('ShaderNodeBump', {'Strength': bump, 'Distance': 0.0008})
    mb.l(wv.outputs['Fac'], b.inputs['Height'])
    mb.l(b.outputs['Normal'], p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


# ------------------------------------------------------------------------------------------------------------ geometry helpers
def uvgrid(name, w, h, nx, ny, mat, z_fn=None):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [[bm.verts.new(((i / nx - 0.5) * w, (j / ny - 0.5) * h, z_fn((i / nx - 0.5) * w, (j / ny - 0.5) * h) if z_fn else 0.0)) for i in range(nx + 1)]
          for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for lp, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (u / nx, v / ny)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    if mat is not None:
        me.materials.append(mat)
    return obj_from_mesh(me, name)


def place(name, loc, yaw=0.0, scale=1.0, dust=None, anchor='floor'):
    """Instance a Poly Haven model.  anchor: 'floor' (bbox centre in XY, bottom on z=0) or 'wall' (back plane on y=0, bbox centre in X and Z, front towards -Y)."""
    a = V.load(name)
    mn, mx = a['mn'], a['mx']
    root = empty(name, loc, (0, 0, yaw), size=0.2)
    if anchor == 'wall':
        t = Vector((-(mn.x + mx.x) / 2, -mx.y, -(mn.z + mx.z) / 2))
    else:
        t = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    local = Matrix.Scale(scale, 4) @ Matrix.Translation(t)
    V._instance(a, name + '_i', root, local)
    if dust is not None:
        for me, _ in a['parts']:
            for m in me.materials:
                if m is not None and m.use_nodes and 'dust' not in m.node_tree.nodes:
                    s = aging.dust_material(m, strength=0.8)
                    if s is not None:
                        dust.append(s)
    return root, a, local


# ------------------------------------------------------------------------------------------------------------ photographs (procedural)
def _photo_family(w=720, h=960, seed=4):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = yy / h
    sky = np.stack([0.18 + 0.82 * np.clip(t * 1.5, 0, 1) ** 1.2, 0.30 + 0.45 * np.clip(t * 1.4, 0, 1), 0.52 - 0.12 * np.clip(t * 1.2, 0, 1)], -1)
    sun = np.exp(-(((xx - w * 0.68) / 120.0) ** 2 + ((yy - h * 0.58) / 110.0) ** 2))
    img = sky + sun[..., None] * np.array([0.55, 0.32, 0.05], np.float32)
    hill = h * (0.70 + 0.04 * np.sin(xx / w * 5.0) + 0.02 * np.sin(xx / w * 13.0 + 1.0))
    g = (yy > hill)[..., None]
    img = np.where(g, np.array([0.10, 0.12, 0.07], np.float32) * (1.0 - 0.3 * (yy - hill)[..., None] / (h * 0.3)), img)
    sil = np.zeros((h, w), np.uint8)
    base = int(h * 0.705)
    for cx, hh in ((w * 0.38, 330), (w * 0.52, 300), (w * 0.62, 190)):                      # father, mother, child
        cx, hh = int(cx), int(hh)
        cv2.ellipse(sil, (cx, base - hh + 28), (24, 30), 0, 0, 360, 255, -1, cv2.LINE_AA)
        cv2.fillPoly(sil, [np.array([[cx - 36, base - hh + 62], [cx + 36, base - hh + 62], [cx + 30, base - hh * 0.40], [cx - 30, base - hh * 0.40]], np.int32)], 255, cv2.LINE_AA)
        cv2.rectangle(sil, (cx - 26, int(base - hh * 0.42)), (cx - 6, base), 255, -1, cv2.LINE_AA)
        cv2.rectangle(sil, (cx + 6, int(base - hh * 0.42)), (cx + 26, base), 255, -1, cv2.LINE_AA)
    cv2.line(sil, (int(w * 0.38) + 34, int(base - 220)), (int(w * 0.52) - 34, int(base - 200)), 255, 12, cv2.LINE_AA)     # holding hands
    cv2.line(sil, (int(w * 0.52) + 34, int(base - 200)), (int(w * 0.62) - 14, int(base - 120)), 255, 12, cv2.LINE_AA)
    sm = cv2.GaussianBlur(sil.astype(np.float32) / 255.0, (0, 0), 1.2)[..., None]
    img = img * (1 - sm) + np.array([0.05, 0.045, 0.035], np.float32) * sm
    return _finish_photo(img, rng)


def _photo_lake(w=960, h=640, seed=5):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = yy / h
    hor = h * 0.56
    sky = np.stack([0.25 + 0.7 * np.clip(t / 0.56, 0, 1) ** 1.6, 0.32 + 0.4 * np.clip(t / 0.56, 0, 1) ** 1.3, 0.55 - 0.15 * np.clip(t / 0.56, 0, 1)], -1)
    ridge = hor - 70 - 60 * np.sin(xx / w * 4.0 + 0.5) - 25 * np.sin(xx / w * 11.0) - 15 * np.sin(xx / w * 29.0 + 2.0)
    img = np.where((yy > ridge)[..., None], np.array([0.12, 0.13, 0.17], np.float32), sky)
    water_mask = (yy > hor)[..., None]
    refl = img[np.clip((2 * hor - yy).astype(int), 0, h - 1), np.clip((xx + 6 * np.sin(yy / 5.0)).astype(int), 0, w - 1)]
    img = np.where(water_mask, refl * 0.82 + np.array([0.04, 0.05, 0.07], np.float32), img)
    return _finish_photo(img, rng)


def _finish_photo(img, rng):
    h, w = img.shape[:2]
    gray = img.mean(-1, keepdims=True)
    img = 0.55 * img + 0.45 * gray * np.array([1.08, 0.97, 0.80], np.float32)            # faded warm print
    img = cv2.GaussianBlur(img, (0, 0), 1.0)
    img += 0.025 * rng.standard_normal(img.shape).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img *= (1.0 - 0.35 * (((xx - w / 2) / (w * 0.7)) ** 2 + ((yy - h / 2) / (h * 0.7)) ** 2))[..., None]
    return np.clip(img, 0, 1)


def photo(kind):
    os.makedirs(PHOTO_DIR, exist_ok=True)
    path = os.path.join(PHOTO_DIR, f'{kind}.png')
    if not os.path.exists(path):
        img = _photo_family() if kind == 'family' else _photo_lake()
        cv2.imwrite(path, (img[..., ::-1] * 255 + 0.5).astype(np.uint8))
    return path


def framed_print(name, path, w, h, loc, yaw, frame_mat, border=0.035, mat_w=0.03):
    """Wooden frame + white mount + glossy print.  Origin on the wall, picture facing -Y (rotate with yaw)."""
    root = empty(name, loc, (0, 0, yaw), size=0.1)
    fw, fh = w + 2 * (border + mat_w), h + 2 * (border + mat_w)
    for sx, sz, dx, dz in ((fw, border, 0, (fh - border) / 2), (fw, border, 0, -(fh - border) / 2), (border, fh, (fw - border) / 2, 0), (border, fh, -(fw - border) / 2, 0)):
        box(name + '_f', (sx, 0.03, sz), frame_mat, loc=(dx, -0.015, dz), parent=root, bevel=0.003, segs=1)
    white = paint(name + '_mount', (0.80, 0.77, 0.70), 0.7, 0.05)
    box(name + '_m', (fw - 2 * border, 0.006, fh - 2 * border), white, loc=(0, -0.008, 0), parent=root)
    mb = MB(name + '_print')
    tx = mb.n('ShaderNodeTexImage', image=bpy.data.images.load(path, check_existing=True), interpolation='Cubic')
    mb.l(mb.n('ShaderNodeUVMap').outputs[0], tx.inputs['Vector'])
    p = principled(mb, Roughness=0.35)
    mb.l(tx.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Coat Weight'].default_value = 0.5
    p.inputs['Coat Roughness'].default_value = 0.06
    mb.finish(p.outputs['BSDF'])
    g = uvgrid(name + '_img', w, h, 1, 1, mb.m)
    g.parent = root
    g.location = (0, -0.0125, 0)
    g.rotation_euler = (math.pi / 2, 0, 0)
    g.scale = (1, -1, 1) if False else (1, 1, 1)
    return root


PANE = {}


# ------------------------------------------------------------------------------------------------------------ the shell
def shell(L, dust):
    plaster = pbr('Plaster', 'plastered_wall_04', 2.2, tint=(1.16, 1.08, 0.97), rough_min=0.55, bump=0.32, bump_dist=0.0016)
    ceil = pbr('Ceiling', 'ceiling_interior', 1.6, tint=(1.18, 1.10, 0.98), rough_min=0.7, bump=0.25)
    floor_m = pbr('Floor', 'laminate_floor_02', 1.5, tint=(0.88, 0.70, 0.56), rough_min=0.30, rough_gain=0.9, bump=0.22, coat=0.28, coat_rough=0.14, spec=0.55)
    trim = paint('Trim', (0.74, 0.71, 0.65), 0.42)
    wood = pbr('DoorWood', 'dark_wood', 0.9, tint=(0.62, 0.50, 0.42), rough_min=0.32, bump=0.15, coat=0.3, coat_rough=0.14)
    gold = brass()
    for m in (plaster, ceil, floor_m, trim):
        s = aging.dust_material(m, scale=30.0)
        if s is not None:
            dust.append(s)
    W, D, Z = L.RX1 - L.RX0, L.RY1 - L.RY0, L.RZ
    cx, cy = (L.RX0 + L.RX1) / 2, (L.RY0 + L.RY1) / 2
    box('floor', (W + 0.2, D + 0.2, 0.1), floor_m, loc=(cx, cy, -0.05))
    box('ceiling', (W + 0.2, D + 0.2, 0.1), ceil, loc=(cx, cy, Z + 0.05))
    box('wall_L', (0.1, D, Z), plaster, loc=(L.RX0 - 0.05, cy, Z / 2))
    box('wall_front', (W + 0.2, 0.1, Z), plaster, loc=(cx, L.RY0 - 0.05, Z / 2))
    dy0, dy1, dh = L.DOOR
    box('wall_R_a', (0.1, dy0 - L.RY0, Z), plaster, loc=(L.RX1 + 0.05, (L.RY0 + dy0) / 2, Z / 2))
    box('wall_R_b', (0.1, L.RY1 - dy1, Z), plaster, loc=(L.RX1 + 0.05, (dy1 + L.RY1) / 2, Z / 2))
    box('wall_R_c', (0.1, dy1 - dy0, Z - dh), plaster, loc=(L.RX1 + 0.05, (dy0 + dy1) / 2, dh + (Z - dh) / 2))
    x0, x1, z0, z1 = L.WIN
    box('wall_B_a', (x0 - L.RX0, 0.1, Z), plaster, loc=((L.RX0 + x0) / 2, L.RY1 + 0.05, Z / 2))
    box('wall_B_b', (L.RX1 - x1, 0.1, Z), plaster, loc=((x1 + L.RX1) / 2, L.RY1 + 0.05, Z / 2))
    box('wall_B_c', (x1 - x0, 0.1, z0), plaster, loc=((x0 + x1) / 2, L.RY1 + 0.05, z0 / 2))
    box('wall_B_d', (x1 - x0, 0.1, Z - z1), plaster, loc=((x0 + x1) / 2, L.RY1 + 0.05, z1 + (Z - z1) / 2))
    # window: casement frame, cross mullion, deep sill, inner reveal
    fw = 0.07
    for (px, pz, sx, sz) in ((x0 + fw / 2, (z0 + z1) / 2, fw, z1 - z0), (x1 - fw / 2, (z0 + z1) / 2, fw, z1 - z0), ((x0 + x1) / 2, z0 + fw / 2, x1 - x0, fw),
                             ((x0 + x1) / 2, z1 - fw / 2, x1 - x0, fw), ((x0 + x1) / 2, (z0 + z1) / 2, 0.045, z1 - z0), ((x0 + x1) / 2, (z0 + z1) / 2 + 0.1, x1 - x0, 0.045)):
        box('winframe', (sx, 0.08, sz), trim, loc=(px, L.RY1 - 0.02, pz), bevel=0.004, segs=2)
    gmb = MB('WindowGlass')
    gp = principled(gmb, Roughness=0.012)
    gp.inputs['Transmission Weight'].default_value = 1.0
    gp.inputs['IOR'].default_value = 1.45
    gp.inputs['Base Color'].default_value = (0.96, 0.98, 1.0, 1)
    gmb.finish(gp.outputs['BSDF'])
    PANE['obj'] = box('window_pane', (x1 - x0 - 0.06, 0.006, z1 - z0 - 0.06), gmb.m, loc=((x0 + x1) / 2, L.RY1 - 0.02, (z0 + z1) / 2))
    box('sill', (x1 - x0 + 0.20, 0.24, 0.05), trim, loc=((x0 + x1) / 2, L.RY1 - 0.08, z0 - 0.025), bevel=0.007, segs=2)
    box('apron', (x1 - x0 + 0.12, 0.03, 0.07), trim, loc=((x0 + x1) / 2, L.RY1 - 0.03, z0 - 0.085), bevel=0.005, segs=1)
    for sx_ in (x0 + 0.045, x1 - 0.045):                                                           # casement handles
        cyl('wh', 0.009, 0.009, 0.05, gold, loc=(sx_ + (0.055 if sx_ < 0 else -0.055) * 0 + 0.0, L.RY1 - 0.085, (z0 + z1) / 2 - 0.02), rot=(math.pi / 2, 0, 0), segs=12)
    # skirting boards with a cap + crown moulding
    for (px, py, sx, sy) in ((0, L.RY1 - 0.02, W, 0.04), (L.RX0 + 0.02, 0, 0.04, D), (0, L.RY0 + 0.02, W, 0.04), (L.RX1 - 0.02, 0, 0.04, D)):
        box('skirt', (sx, sy, 0.12), trim, loc=(px, py, 0.06), bevel=0.004, segs=1)
        box('skirt_cap', (sx + (0.012 if sx < 1 else 0), sy + (0.012 if sy < 1 else 0), 0.014), trim, loc=(px, py, 0.127), bevel=0.003, segs=1)
        box('crown', (sx + (0.04 if sx < 1 else 0), sy + (0.04 if sy < 1 else 0), 0.07), trim, loc=(px, py, Z - 0.035), bevel=0.006, segs=2)
        box('crown2', (sx + (0.015 if sx < 1 else 0), sy + (0.015 if sy < 1 else 0), 0.03), trim, loc=(px, py, Z - 0.085), bevel=0.004, segs=1)
    # door ajar (hinge on the far side): panelled leaf, brass handle, casing
    hinge = empty('door_hinge', (L.RX1 - 0.03, dy1 - 0.02, 0.0), (0, 0, math.radians(85)), size=0.2)
    lw, lh = dy1 - dy0 - 0.04, dh - 0.02
    box('door_leaf', (0.042, lw, lh), wood, loc=(0, -lw / 2, lh / 2), parent=hinge, bevel=0.004, segs=1)
    for pz0, ph in ((0.25, 0.70), (1.12, 0.78)):
        for sd in (-1, 1):
            box('door_panel', (0.012, lw - 0.30, ph), wood, loc=(sd * 0.026, -lw / 2, pz0 + ph / 2), parent=hinge, bevel=0.004, segs=2)
    for sd in (-1, 1):
        cyl('door_knob', 0.022, 0.022, 0.05, gold, loc=(sd * 0.05, -lw + 0.07, 1.0), rot=(0, math.pi / 2, 0), segs=24, parent=hinge, bevel=0.004)
        cyl('door_rose', 0.032, 0.032, 0.008, gold, loc=(sd * 0.026, -lw + 0.07, 1.0), rot=(0, math.pi / 2, 0), segs=24, parent=hinge)
    box('door_frame_t', (0.13, dy1 - dy0 + 0.16, 0.08), trim, loc=(L.RX1 - 0.03, (dy0 + dy1) / 2, dh + 0.04), bevel=0.005, segs=2)
    for yy in (dy0 - 0.04, dy1 + 0.04):
        box('door_frame_s', (0.13, 0.08, dh + 0.08), trim, loc=(L.RX1 - 0.03, yy, (dh + 0.08) / 2), bevel=0.005, segs=2)
    # switch + socket plates
    plate = paint('Plate', (0.80, 0.78, 0.72), 0.35, 0.05)
    box('switch', (0.012, 0.085, 0.125), plate, loc=(L.RX1 - 0.006, dy1 + 0.26, 1.18), bevel=0.003, segs=1)
    box('switch_t', (0.016, 0.02, 0.034), plate, loc=(L.RX1 - 0.014, dy1 + 0.26, 1.18), bevel=0.004, segs=1)
    box('socket', (0.085, 0.012, 0.085), plate, loc=(1.9, L.RY1 - 0.006, 0.30), bevel=0.003, segs=1)
    # floor-length drapes on a brass rod, plus two sheer panels that leave the middle of the window open
    drape = pbr('Drape', 'velour_velvet', 0.7, tint=(0.62, 1.05, 1.0), rough_min=0.62, bump=0.5, sheen=0.9, uv=(1.0, 3.4))
    rod_z, rod_y = 2.42, L.RY1 - 0.15
    cyl('rod', 0.012, 0.012, (x1 - x0) + 1.35, gold, loc=((x0 + x1) / 2, rod_y, rod_z), rot=(0, math.pi / 2, 0), segs=16)
    for sx_ in (-1, 1):
        S.sphere('finial', 0.026, gold, loc=((x0 + x1) / 2 + sx_ * ((x1 - x0) / 2 + 0.69), rod_y, rod_z), cuts=6)
        box('bracket', (0.02, 0.1, 0.02), gold, loc=((x0 + x1) / 2 + sx_ * ((x1 - x0) / 2 + 0.5), rod_y + 0.05, rod_z))
    piv_all = []
    for sx_, cxp in ((-1, x0 - 0.30), (1, x1 + 0.30)):
        piv = empty(f'drape_piv{sx_}', (cxp, rod_y, rod_z), (0, 0, 0), size=0.1)
        piv_all.append((piv, 'drape', sx_))
        g = uvgrid(f'drape{sx_}', 0.52, rod_z - 0.02, 64, 70, drape,
                   z_fn=lambda x, y: 0.042 * math.sin(x * 62.0 + sx_) * (0.8 + 0.2 * math.sin(y * 3.1)) + 0.012 * math.sin(y * 4.3 + x * 11.0))
        g.parent = piv
        g.location = (0, -0.045, -(rod_z - 0.02) / 2 + 0.02 - 0.0)
        g.rotation_euler = (math.pi / 2, 0, 0)
        for k in range(7):                                                                         # rings
            S.torus('ring', 0.018, 0.0035, gold, loc=(-0.24 + k * 0.08, 0, 0), rot=(math.pi / 2, 0, 0), nM=20, nm=6, parent=piv)
    sh = sheer_mat()
    for sx_, cxp in ((-1, x0 + 0.34), (1, x1 - 0.34)):
        piv = empty(f'sheer_piv{sx_}', (cxp, rod_y + 0.035, rod_z), (0, 0, 0), size=0.1)
        piv_all.append((piv, 'sheer', sx_))
        g = uvgrid(f'sheer{sx_}', 0.62, rod_z - 0.04, 60, 40, sh, z_fn=lambda x, y: 0.016 * math.sin(x * 105.0 + sx_ * 2.0) + 0.006 * math.sin(y * 6.0))
        g.parent = piv
        g.location = (0, 0, -(rod_z - 0.04) / 2 + 0.03 - 0.0)
        g.rotation_euler = (math.pi / 2, 0, 0)
    return piv_all


def rug(L, dust):
    m = pbr('Rug', 'floral_jacquard', 0.8, tint=(2.7, 0.95, 0.66), rough_min=0.9, bump=1.3, sheen=0.12, bump_dist=0.004)
    s = aging.dust_material(m, scale=30.0, strength=0.9)
    if s is not None:
        dust.append(s)
    rc, rs = L.RUG_C, L.RUG_S
    box('rug', (rs[0], rs[1], 0.014), m, loc=(rc[0], rc[1], 0.007), bevel=0.004, segs=2)
    rng = random.Random(8)
    fr = simple_mat('Fringe', (0.80, 0.74, 0.60), 0.95)
    for sd in (-1, 1):
        for i in range(70):
            x = rc[0] - rs[0] / 2 + (i + 0.5) * rs[0] / 70
            box('fr', (0.004, 0.07, 0.004), fr, loc=(x + rng.uniform(-0.003, 0.003), rc[1] + sd * (rs[1] / 2 + 0.03), 0.004), rot=(0, 0, rng.uniform(-0.12, 0.12)))


# ------------------------------------------------------------------------------------------------------------ CRT screen
def crt_screen(a, local, root, mat):
    """Re-mesh the glass of television_02 (front faces inside the bezel) with UVs 0..1 and a micro offset, so the picture follows the real curvature."""
    me, m = a['parts'][0]
    gx0, gx1, gz0, gz1 = -0.180, 0.160, 0.137, 0.380
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vmap = {}
    keep = []
    for p in me.polygons:
        n = (m.to_3x3() @ p.normal)
        if n.y > -0.5:
            continue
        ws = [m @ me.vertices[i].co for i in p.vertices]
        if all(gx0 <= w.x <= gx1 and gz0 <= w.z <= gz1 for w in ws):
            keep.append((p, ws))
    for p, ws in keep:
        vs = []
        for i, w in zip(p.vertices, ws):
            if i not in vmap:
                vmap[i] = bm.verts.new(w + Vector((0, -0.0006, 0)))
            vs.append(vmap[i])
        try:
            f = bm.faces.new(vs)
        except ValueError:
            continue
        for lp, w in zip(f.loops, ws):
            lp[uvl].uv = (0.03 + 0.94 * (w.x - gx0) / (gx1 - gx0), (w.z - gz0) / (gz1 - gz0))
    me2 = bpy.data.meshes.new('crt_glass')
    bm.to_mesh(me2)
    bm.free()
    me2.shade_smooth()
    me2.materials.append(mat)
    o = bpy.data.objects.new('tv_screen', me2)
    link(o, root)
    o.matrix_basis = local
    return o


# ------------------------------------------------------------------------------------------------------------ books
def books(name, mats, rng, centre, length, z, axis_len, depth_dir, depth, hmax=0.30, fill=0.85, lean=True):
    """Row of books on a shelf.  centre=(x,y) of the shelf; spines face `depth_dir` (unit XY vector)."""
    x = -length / 2 + 0.01
    end = length / 2 - 0.02
    n = 0
    made = []
    while x < end - 0.03:
        if rng.random() > fill:
            x += rng.uniform(0.03, 0.12)
            continue
        w = rng.uniform(0.022, 0.05)
        h = rng.uniform(0.17, hmax)
        d = rng.uniform(0.14, min(depth, 0.24))
        if x + w > end:
            break
        tilt = rng.uniform(-0.05, 0.05) if rng.random() < 0.15 else 0.0
        along = Vector((axis_len[0], axis_len[1], 0.0))
        outward = Vector((depth_dir[0], depth_dir[1], 0.0))
        pos = Vector((centre[0], centre[1], z)) + along * (x + w / 2) + outward * (depth / 2 - d / 2 - 0.015) + Vector((0, 0, h / 2))
        yaw = math.atan2(axis_len[1], axis_len[0])
        made.append(box(f'{name}{n}', (w, d, h), rng.choice(mats), loc=tuple(pos), rot=(0, tilt, yaw), bevel=0.0015, segs=1))
        x += w + rng.uniform(0.0, 0.004)
        n += 1
    return made


def book_mats():
    cols = [(0.32, 0.07, 0.06), (0.10, 0.18, 0.30), (0.12, 0.26, 0.15), (0.58, 0.46, 0.22), (0.30, 0.22, 0.14), (0.62, 0.60, 0.54), (0.42, 0.12, 0.16), (0.16, 0.16, 0.20), (0.70, 0.52, 0.30)]
    return [cloth(f'Book{i}', c, rough=0.7, weave=420.0, bump=0.4) for i, c in enumerate(cols)]


# ------------------------------------------------------------------------------------------------------------ entry hall behind the door
def hallway(L, dust):
    """What is behind the door: a small tiled entry hall with a bright glazed front door at the end (the light he walks into), coats on hooks,
    a child's yellow raincoat and tiny boots, a storage unit and a plant.  The door leaf swings outward into it."""
    dy0, dy1, dh = L.DOOR
    X0, X1 = L.RX1 + 0.10, L.RX1 + 2.75
    Y0, Y1 = dy0 - 0.62, dy1 + 0.62
    Z = L.RZ
    plaster = pbr('HallPlaster', 'plastered_wall_04', 2.0, tint=(1.12, 1.07, 0.99), rough_min=0.55, bump=0.15)
    tile = pbr('HallTile', 'floor_tiles_06', 1.2, tint=(0.95, 0.92, 0.88), rough_min=0.18, rough_gain=0.9, bump=0.3, coat=0.3, coat_rough=0.1)
    ceil = pbr('HallCeil', 'ceiling_interior', 1.6, tint=(1.15, 1.08, 1.0), rough_min=0.7, bump=0.2)
    trim = paint('HallTrim', (0.74, 0.71, 0.65), 0.42)
    for m in (plaster, tile):
        s = aging.dust_material(m, scale=30.0)
        if s is not None:
            dust.append(s)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    box('hall_floor', (X1 - X0, Y1 - Y0, 0.1), tile, loc=(cx, cy, -0.05))
    box('hall_ceiling', (X1 - X0, Y1 - Y0, 0.1), ceil, loc=(cx, cy, Z + 0.05))
    box('hall_wall_S', (X1 - X0, 0.1, Z), plaster, loc=(cx, Y0 - 0.05, Z / 2))
    box('hall_wall_N', (X1 - X0, 0.1, Z), plaster, loc=(cx, Y1 + 0.05, Z / 2))
    # end wall with the glazed front door: bright, slightly warm, a hint of mullions
    ew = 1.12
    box('hall_end_a', (0.1, (Y1 - Y0) / 2 - ew / 2 + 0.0, Z), plaster, loc=(X1 + 0.05, Y0 + ((Y1 - Y0) / 2 - ew / 2) / 2, Z / 2))
    box('hall_end_b', (0.1, (Y1 - Y0) / 2 - ew / 2 + 0.0, Z), plaster, loc=(X1 + 0.05, Y1 - ((Y1 - Y0) / 2 - ew / 2) / 2, Z / 2))
    box('hall_end_c', (0.1, ew, Z - 2.15), plaster, loc=(X1 + 0.05, cy, 2.15 + (Z - 2.15) / 2))
    glare = MB('HallGlare')
    em = glare.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.96, 0.88, 1)
    em.inputs['Strength'].default_value = 9.0
    PANE['glare_em'] = em
    glare.finish(em.outputs['Emission'])
    box('hall_glass', (0.04, ew - 0.10, 2.10), glare.m, loc=(X1 + 0.08, cy, 1.05))
    for yy in (cy - ew / 2 + 0.03, cy + ew / 2 - 0.03):
        box('hall_door_f', (0.09, 0.07, 2.17), trim, loc=(X1 + 0.045, yy, 1.085), bevel=0.004, segs=1)
    box('hall_door_t', (0.09, ew + 0.04, 0.08), trim, loc=(X1 + 0.045, cy, 2.17), bevel=0.004, segs=1)
    box('hall_door_mid', (0.06, 0.04, 2.10), trim, loc=(X1 + 0.05, cy, 1.05))
    box('hall_door_rail', (0.06, ew - 0.10, 0.04), trim, loc=(X1 + 0.05, cy, 1.05))
    # skirting
    for (px, py, sx, sy) in ((cx, Y0 + 0.02, X1 - X0, 0.04), (cx, Y1 - 0.02, X1 - X0, 0.04)):
        box('hall_skirt', (sx, sy, 0.10), trim, loc=(px, py, 0.05), bevel=0.004, segs=1)
    # doormat + child-sized things by the door
    mat = cloth('Coir', (0.30, 0.22, 0.13), rough=0.95, weave=700.0, bump=1.2)
    box('doormat', (0.55, 0.9, 0.014), mat, loc=(X1 - 0.55, cy, 0.007), bevel=0.003, segs=1)
    boot_m = cloth('BootRed', (0.62, 0.08, 0.07), rough=0.45, weave=80.0, bump=0.1)
    for k, (bx, by, yw) in enumerate(((X1 - 1.15, Y0 + 0.30, 0.3), (X1 - 1.04, Y0 + 0.42, 0.5))):
        S.squircle(f'boot{k}', (0.11, 0.21, 0.14), boot_m, loc=(bx, by, 0.07), rot=(0, 0, yw), p=3.0, cuts=8)
        S.squircle(f'bootn{k}', (0.10, 0.12, 0.10), boot_m, loc=(bx + 0.03 * math.cos(yw), by - 0.10 * math.cos(yw), 0.12), rot=(0, 0, yw), p=3.0, cuts=8)
    # coats on hooks along the south wall (the little yellow one is hers/his)
    wood = pbr('HallWood', 'dark_wood', 0.5, tint=(0.55, 0.45, 0.38), rough_min=0.3, bump=0.1, coat=0.25)
    box('hook_board', (1.7, 0.03, 0.12), wood, loc=(X0 + 1.55, Y0 + 0.015, 1.62), bevel=0.004, segs=1)
    gold = brass()
    coats = [(0.42, 0.62, (0.16, 0.20, 0.17), 0.46), (0.82, 0.60, (0.14, 0.16, 0.24), 0.40), (1.22, 0.55, (0.42, 0.34, 0.24), 0.36), (1.58, 0.36, (0.90, 0.68, 0.05), 0.20)]
    for k, (dx, hgt, col, wid) in enumerate(coats):
        hx = X0 + dx + 0.7
        S.sphere(f'hook{k}', 0.014, gold, loc=(hx, Y0 + 0.05, 1.62), cuts=4)
        cm = cloth(f'Coat{k}', col, rough=0.85, weave=260.0, bump=0.6)
        S.squircle(f'coat{k}', (wid, 0.17, hgt), cm, loc=(hx, Y0 + 0.11, 1.60 - hgt / 2), p=3.0, cuts=10)
        S.sphere(f'hood{k}', wid * 0.28, cm, loc=(hx, Y0 + 0.17, 1.58), scale=(1.0, 0.9, 0.8), cuts=6)
    # storage unit, plant, frame
    place('drawer_cabinet', (X0 + 1.6, Y1 - 0.26, 0.0), 0.0, 0.78, dust)
    place('potted_plant_01', (X1 - 0.35, Y1 - 0.30, 0.0), 0.9, 0.9, dust)
    place('hanging_picture_frame_03', (X0 + 0.95, Y1 - 0.004, 1.50), 0.0, 1.0, dust, anchor='wall')


# ------------------------------------------------------------------------------------------------------------ realism pass
_SKIP_ANY = ('glass', 'artwork', '_print')
_SKIP = ('city', 'out', 'mush', 'sky', 'pyro', 'hot', 'glow', 'jar', 'screen', 'glass', 'sheer', 'bot', 'paper', 'drawing', 'rim', 'cloud', 'dust_', 'air')


def _principled_of(m):
    out = next((n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None or not out.inputs['Surface'].is_linked:
        return None, None
    p = out.inputs['Surface'].links[0].from_node
    return (out, p) if p.type == 'BSDF_PRINCIPLED' else (None, None)


def realism(mats=None, arch_names=('Plaster', 'HallPlaster', 'Ceiling', 'HallCeil', 'Floor', 'HallTile')):
    """Breaks the 'moulded plastic' look: every opaque Principled gets (a) low-frequency albedo drift + hue wander, (b) oily/dusty roughness
    smudges, (c) a tiny edge bevel in the shading normal.  Architecture additionally gets floor-level scuffing, damp-free corner grime and
    broad stains.  Written into the existing inputs, so no extra closures."""
    mats = list(bpy.data.materials) if mats is None else list(mats)
    done = []
    for m in mats:
        if m is None or not m.use_nodes or m.get('real_done') or m.name.lower().startswith(_SKIP) or any(k in m.name.lower() for k in _SKIP_ANY):
            continue
        out, p = _principled_of(m)
        if p is None:
            continue
        if p.inputs['Transmission Weight'].default_value > 0.2:
            continue
        if p.inputs['Emission Strength'].default_value > 0.01 and (p.inputs['Emission Color'].is_linked or max(p.inputs['Emission Color'].default_value[:3]) > 0.02):
            continue
        arch = any(m.name.startswith(a) for a in arch_names)
        nt = m.node_tree
        mb = MB.__new__(MB)
        mb.m, mb.nt, mb.out = m, nt, out
        if arch:
            vec = mb.n('ShaderNodeNewGeometry').outputs['Position']              # world space: seamless across the separate wall boxes
        else:
            vec = texcoord(mb).outputs['Object']                                  # sticks to the object (books fly, frames fall)
        sc = 1.0 if arch else 2.2
        n1 = noise_tex(mb, 0.55 * sc if arch else 1.6, 5.0, 0.58, vec, distortion=0.6)
        n2 = noise_tex(mb, 2.6 * sc if arch else 9.0, 4.0, 0.62, vec)
        n3 = noise_tex(mb, 24.0 * sc if arch else 55.0, 3.0, 0.65, vec)
        # albedo: slow brightness drift + hue wander
        drift = maprange(mb, n1.outputs['Fac'], 0.28, 0.72, 0.95 if arch else 0.92, 1.05 if arch else 1.06)
        hue = mix_color(mb, maprange(mb, n2.outputs['Fac'], 0.3, 0.7), (0.97, 0.985, 1.03), (1.035, 1.0, 0.955))
        bc = p.inputs['Base Color']
        src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)[:3]
        c = mix_color(mb, 1.0, src, hue, blend='MULTIPLY')
        c = mix_color(mb, 1.0, c, drift, blend='MULTIPLY')
        if arch:
            g = mb.n('ShaderNodeNewGeometry')
            sep = mb.n('ShaderNodeSeparateXYZ')
            mb.l(g.outputs['Position'], sep.inputs['Vector'])
            z = sep.outputs['Z']
            scuff = math_node(mb, 'MULTIPLY', maprange(mb, z, 0.0, 0.55, 1.0, 0.0), maprange(mb, n3.outputs['Fac'], 0.35, 0.8, 0.25, 1.0))   # kicked-about lower wall
            high = maprange(mb, z, 1.9, 2.6, 0.0, 1.0)                                                                                              # smoke / grease near the ceiling
            gr = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', scuff, 0.20), math_node(mb, 'MULTIPLY', high, 0.10))
            stain = maprange(mb, n1.outputs['Fac'], 0.55, 0.85, 0.0, 0.05)
            dark = math_node(mb, 'SUBTRACT', 1.0, math_node(mb, 'ADD', gr, stain), True)
            c = mix_color(mb, 1.0, c, dark, blend='MULTIPLY')
        bv = None
        if not arch:
            bv = mb.n('ShaderNodeBevel', {'Radius': 0.0035, 'Samples': 3})
            ng = mb.n('ShaderNodeNewGeometry')
            dp = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
            mb.l(ng.outputs['Normal'], dp.inputs[0])
            mb.l(bv.outputs['Normal'], dp.inputs[1])
            edge = maprange(mb, dp.outputs['Value'], 0.992, 0.93, 0.0, 1.0)       # 1 on the rounded edges, 0 on flats
            lighter = mix_color(mb, 1.0, c, (1.75, 1.62, 1.48), blend='MULTIPLY')    # worn / burnished edges
            c = mix_color(mb, math_node(mb, 'MULTIPLY', edge, 0.55), c, lighter)
        nt.links.new(c, bc)
        # roughness: patches of oil (smoother) and dust (rougher)
        rs = p.inputs['Roughness']
        base = rs.links[0].from_socket if rs.is_linked else rs.default_value
        d = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', n2.outputs['Fac'], 0.5), 0.30),
                      math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', n3.outputs['Fac'], 0.5), 0.14))
        rr = math_node(mb, 'ADD', base, d, True)
        if bv is not None:
            rr = math_node(mb, 'ADD', rr, math_node(mb, 'MULTIPLY', edge, 0.18), True)
        nt.links.new(rr, rs)
        # edge bevel in the normal (catches light on corners instead of razor-sharp CG edges)
        if bv is not None:
            nn = p.inputs['Normal']
            if nn.is_linked and nn.links[0].from_node.type == 'BUMP':
                mb.l(bv.outputs['Normal'], nn.links[0].from_node.inputs['Normal'])
            elif not nn.is_linked:
                mb.l(bv.outputs['Normal'], nn)
        m['real_done'] = 1
        done.append(m.name)
    return done


def air(L, size=((-2.5, 2.5), (-3.4, 2.7), (0.0, 2.6)), density=0.03):
    """Participating medium filling the room (dust motes, light shafts); the returned Value socket is keyed for the blast dust cloud."""
    (x0, x1), (y0, y1), (z0, z1) = size
    mb = MB('Air')
    v = mb.n('ShaderNodeValue')
    v.name = 'airdens'
    v.outputs[0].default_value = density
    pv = mb.n('ShaderNodeVolumePrincipled', {'Color': (0.86, 0.80, 0.70, 1), 'Anisotropy': 0.55})
    mb.l(v.outputs[0], pv.inputs['Density'])
    mb.l(pv.outputs['Volume'], mb.out.inputs['Volume'])
    me = bpy.data.meshes.new('airbox')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mb.m)
    o = obj_from_mesh(me, 'airbox')
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    o.scale = (x1 - x0 - 0.02, y1 - y0 - 0.02, z1 - z0 - 0.02)
    o.visible_camera = True
    o.visible_shadow = False
    return v.outputs[0]
