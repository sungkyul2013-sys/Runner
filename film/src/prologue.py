"""Prologue THE LAST BROADCAST - shots 20-23 share ONE master clock TP (master frame = local frame + F0P[shot]) and one room.

  20  TP   1-60    evening news on the CRT (only text: the tag); the little robot sits on the floor in front of the sofa, drawing on the wall
  21  TP  61-120   the camera arcs round to his face: macro on the eye, the broadcast reflected in the cornea (answers the shot-8 reflection)
  22  TP 121-156   countdown on the TV, the window goes white, the shockwave: drawing torn from the wall, mugs slide, robot thrown back
  23  TP 157-474   one slow wide shot: dust, days and nights, he reboots, takes the drawing, folds it, takes the seed, walks into the light

Every prop keeps its place between shots (layout constants below are the single source of truth).
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, Matrix

from .core import *
from . import mats, sky, terrain as T, robot as R, aging, paper as PP, vehicles as V, shapes as S, roomhq as RH, blast as BL
from .shots import SHOTS
from .shots_b import sit_pose

F0P = {20: 0, 21: 60, 22: 120, 23: 156}
NP = {20: 60, 21: 60, 22: 36, 23: 318}
TP_END = 474
TV_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'gen', 'tv')
TV_LAST = 155
F_FLASH = 133                                   # master frame of the white-out (TV frames 132-135)

# ---- timeline of the long shot (master frames) ----------------------------------------------------------------------------
T_TL0, T_REB, T_UP, T_W1, T_CR, T_FOLD, T_TUCK, T_W2, T_JAR, T_W3 = 175, 250, 262, 280, 312, 330, 352, 362, 384, 418

# ---- room layout ----------------------------------------------------------------------------------------------------------
RX0, RX1, RY0, RY1, RZ = -2.5, 2.5, -3.4, 2.7, 2.6
WIN = (-2.0, -0.55, 0.92, 2.25)                 # x0, x1, z0, z1 on the back wall
DOOR = (0.15, 1.15, 2.08)                       # y0, y1, height on the right wall
TV_POS = Vector((0.55, 2.35, 0.0))
SOFA_POS = Vector((-0.10, -0.66, 0.0))
SOFA_SC = 1.25
ROBOT0 = Vector((-0.05, 0.15, 0.0))             # seat on the floor, facing +Y (the TV)
ROBOT_DEAD = Vector((-0.05, -0.04, 0.0))        # slumped against the sofa after the blast
TABLE_POS = Vector((1.50, 1.58, 0.0))
TABLE_SC = 0.70
TABLE_TOP = 0.525 * TABLE_SC
JAR_POS = Vector((1.14, 1.58, TABLE_TOP))
MUGS = [Vector((1.55, 1.42, TABLE_TOP)), Vector((1.78, 1.70, TABLE_TOP)), Vector((1.34, 1.80, TABLE_TOP))]
DRAW_WALL = Vector((1.82, RY1 - 0.012, 1.55))
DRAW_FLOOR = Vector((0.82, 1.02, 0.014))
YAW_LAND = 0.55
EXIT = Vector((3.85, 0.62, 0.0))
RUG_C = (0.40, 0.85)
RUG_S = (2.8, 2.0)
TV_SCR_Z = 0.85                                 # centre of the CRT picture above the floor
P_UP = Vector((-0.05, 0.02, 0.0))
P_PAP = Vector((0.60, 0.70, 0.0))
P_TAB = Vector((0.72, 1.52, 0.0))
P_MID = Vector((1.10, 0.92, 0.0))
HOLD = Vector((0.0, 0.26, 0.64))                # where he holds the sheet to fold it (robot-local)


# ---- materials ------------------------------------------------------------------------------------------------------------
def _mat(name, color, rough=0.6, noise=None, bump=0.0):
    mb = MB(name)
    obj = texcoord(mb).outputs['Object']
    p = principled(mb, Roughness=rough)
    if noise:
        nz = noise_tex(mb, noise, 5.0, 0.6, obj)
        mb.l(mix_color(mb, nz.outputs['Fac'], tuple(c * 0.72 for c in color), tuple(color)), p.inputs['Base Color'])
    else:
        p.inputs['Base Color'].default_value = (*color, 1)
    if bump:
        nz2 = noise_tex(mb, 160.0, 3.0, 0.5, obj)
        b = mb.n('ShaderNodeBump', {'Strength': bump, 'Distance': 0.002})
        mb.l(nz2.outputs['Fac'], b.inputs['Height'])
        mb.l(b.outputs['Normal'], p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


def wood_mat(name, c1, c2, rough=0.42, bw=1.4, rh=0.16):
    mb = MB(name)
    obj = texcoord(mb).outputs['Object']
    br = mb.n('ShaderNodeTexBrick', {'Scale': 1.0, 'Mortar Size': 0.003, 'Mortar Smooth': 0.1, 'Bias': 0.0, 'Brick Width': bw, 'Row Height': rh,
                                     'Color1': (*c1, 1), 'Color2': (*c2, 1), 'Mortar': (0.01, 0.006, 0.004, 1)})
    br.offset = 0.5
    br.offset_frequency = 2
    mb.l(obj, br.inputs['Vector'])
    mp = mb.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3.0, 60.0, 60.0)
    mb.l(obj, mp.inputs['Vector'])
    gr = noise_tex(mb, 3.0, 6.0, 0.6, mp.outputs['Vector'])
    tone = mix_color(mb, math_node(mb, 'MULTIPLY', gr.outputs['Fac'], 0.55), br.outputs['Color'], (0.02, 0.01, 0.005), blend='MULTIPLY')
    p = principled(mb, Roughness=rough)
    mb.l(tone, p.inputs['Base Color'])
    b = mb.n('ShaderNodeBump', {'Strength': 0.3, 'Distance': 0.002})
    mb.l(gr.outputs['Fac'], b.inputs['Height'])
    mb.l(b.outputs['Normal'], p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


def glass_mat(name, color=(1, 1, 1), rough=0.02):
    mb = MB(name)
    p = principled(mb, Roughness=rough)
    p.inputs['Transmission Weight'].default_value = 1.0
    p.inputs['IOR'].default_value = 1.45
    p.inputs['Base Color'].default_value = (*color, 1)
    return mb.finish(p.outputs['BSDF'])


def tower_mat():
    """Intact dusk city: dark glass slabs with amber windows (random lit cells of a brick grid)."""
    mb = MB('CityTower')
    obj = texcoord(mb).outputs['Object']
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(obj, sep.inputs['Vector'])
    comb = mb.n('ShaderNodeCombineXYZ')
    mb.l(math_node(mb, 'ADD', sep.outputs['X'], sep.outputs['Y']), comb.inputs['X'])
    mb.l(sep.outputs['Z'], comb.inputs['Y'])
    br = mb.n('ShaderNodeTexBrick', {'Scale': 0.30, 'Mortar Size': 0.22, 'Mortar Smooth': 0.0, 'Bias': 0.0, 'Brick Width': 1.0, 'Row Height': 1.2,
                                     'Color1': (0.05, 0.05, 0.05, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (0, 0, 0, 1)})
    mb.l(comb.outputs[0], br.inputs['Vector'])
    lit = maprange(mb, br.outputs['Color'], 0.52, 0.60)
    em = mb.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.62, 0.28, 1)
    mb.l(math_node(mb, 'MULTIPLY', lit, 3.5), em.inputs['Strength'])
    p = principled(mb, Roughness=0.25, Metallic=0.2)
    p.inputs['Base Color'].default_value = (0.05, 0.065, 0.09, 1)
    return mb.finish(mix_shader(mb, lit, p.outputs['BSDF'], em.outputs['Emission']))


def uv_plane(name, w, h, nx, ny, mat, z_fn=None):
    """Centred XY grid with UVs (u along x, v along y), optional z displacement."""
    import bmesh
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


TV_IMG = {}


def screen_material():
    """CRT picture: one image whose file is swapped per frame by a handler + a glossy glass skin; Value 'tv' scales the picture (0 = dead glass)."""
    mb = MB('TVScreen')
    img = bpy.data.images.load(os.path.join(TV_DIR, 'tv_0000.png'))
    img.colorspace_settings.name = 'sRGB'
    tex = mb.n('ShaderNodeTexImage', image=img, interpolation='Linear')
    uv = mb.n('ShaderNodeUVMap')
    mb.l(uv.outputs[0], tex.inputs['Vector'])
    tv = mb.n('ShaderNodeValue')
    tv.name = 'tv'
    tv.outputs[0].default_value = 1.0
    em = mb.n('ShaderNodeEmission')
    mb.l(tex.outputs['Color'], em.inputs['Color'])
    mb.l(math_node(mb, 'MULTIPLY', tv.outputs[0], 2.4), em.inputs['Strength'])
    glass = principled(mb, Roughness=0.04)
    glass.inputs['Base Color'].default_value = (0.008, 0.01, 0.01, 1)
    glass.inputs['Coat Weight'].default_value = 1.0
    glass.inputs['Coat Roughness'].default_value = 0.02
    fres = mb.n('ShaderNodeFresnel', {'IOR': 1.5})
    mb.finish(mix_shader(mb, math_node(mb, 'MULTIPLY', fres.outputs[0], 0.5), em.outputs['Emission'], glass.outputs['BSDF']))
    TV_IMG['img'] = img
    return mb.m, tv.outputs[0]


def install_tv_handler(f0):
    def handler(scene, *a):
        tp = int(min(TV_LAST, max(0, scene.frame_current + f0)))
        path = os.path.join(TV_DIR, f'tv_{tp:04d}.png')
        img = TV_IMG['img']
        if img.filepath != path:
            img.filepath = path
            img.reload()
    bpy.app.handlers.frame_change_pre.append(handler)
    handler(bpy.context.scene)


# ---- builders ---------------------------------------------------------------------------------------------------------------
def asset(name, loc, yaw=0.0, scale=1.0, dust=None):
    a = V.load(name)
    mn, mx = a['mn'], a['mx']
    root = empty(name, loc, (0, 0, yaw), size=0.2)
    local = Matrix.Scale(scale, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
    V._instance(a, name + '_i', root, local)
    if dust is not None:
        for me, _ in a['parts']:
            for m in me.materials:
                if m is not None and m.use_nodes and 'dust' not in m.node_tree.nodes:
                    s = aging.dust_material(m)
                    if s is not None:
                        dust.append(s)
    return root


W_ROOM = {}


def build_room(dust):
    L = sys.modules[__name__]
    piv = RH.shell(L, dust)
    RH.rug(L, dust)
    W_ROOM['curtains'] = piv
    W_ROOM['hall'] = RH.hallway(L, dust)


def build_tv(dust):
    """Low sideboard + 90s CRT (real models); the picture is a conformed mesh over the glass."""
    RH.place('modern_wooden_cabinet', (TV_POS.x, TV_POS.y, 0), 0.0, 0.75, dust)
    root, a, local = RH.place('television_02', (TV_POS.x - 0.04, TV_POS.y, 0.51), 0.0, 1.3, dust)
    mat, tvval = screen_material()
    RH.crt_screen(a, local, root, mat)
    return root, tvval


def dress(dust, W):
    """Everything that makes it a lived-in living room: shelves of books, plants, prints, lamp, basket."""
    L = sys.modules[__name__]
    rng = random.Random(21)
    sc = 0.95
    P = W['props'] = {}
    W['books'] = []
    bx, by = RX0 + 0.29 * sc + 0.012, 0.95
    RH.place('wooden_bookshelf_worn', (bx, by, 0.0), math.pi / 2, sc, dust)
    bm = RH.book_mats()
    for zz, fill in ((0.11, 0.9), (0.39, 0.85), (0.67, 0.55), (0.96, 0.8), (1.28, 0.7), (1.66, 0.5)):
        W['books'] += RH.books('bk', bm, rng, (bx, by), 1.22 * sc, zz * sc, (0, 1), (1, 0), 0.54 * sc, hmax=0.30 if zz < 1.5 else 0.26, fill=fill)
    RH.place('book_encyclopedia_set_01', (bx - 0.02, by - 0.28, 0.67 * sc), math.pi / 2, 0.78, dust)
    P['vase_s'] = RH.place('ceramic_vase_01', (bx, by + 0.45, 1.28 * sc), 0.0, 0.7, dust)[0]
    P['plant_s'] = RH.place('potted_plant_02', (bx, by - 0.30, 2.06 * sc), 0.5, 0.42, dust)[0]
    RH.place('wooden_bowl_01', (bx, by + 0.30, 1.66 * sc), 0.0, 1.0, dust) if False else None
    # plants by the window
    P['plant_w1'] = RH.place('potted_plant_01', (-0.74, 2.33, 0.0), 0.5, 0.82, dust)[0]
    P['plant_w2'] = RH.place('potted_plant_02', (-2.12, 2.30, 0.0), -0.4, 0.8, dust)[0]
    # TV sideboard dressing
    P['vase_tv'] = RH.place('ceramic_vase_02', (TV_POS.x - 0.80, TV_POS.y, 0.51), 0.0, 0.75, dust)[0]
    # sofa side: table + oil lamp (a warm practical that dies with the power)
    RH.place('side_table_01', (1.20, -0.58, 0.0), 0.0, 1.0, dust)
    P['lamp'] = RH.place('vintage_oil_lamp', (1.20, -0.58, 0.55), 0.0, 0.62, dust)[0]
    ll = bpy.data.lights.new('lamplight', 'POINT')
    ll.energy = 38.0
    ll.color = (1.0, 0.62, 0.30)
    ll.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('lamplight', ll)
    lo.location = (1.20, -0.58, 0.55 + 0.42)
    link(lo)
    W['lamp_light'] = ll
    P['basket'] = RH.place('wicker_basket_02', (-1.30, -0.78, 0.0), 0.5, 1.5, dust)[0]
    # walls
    wood = RH.pbr('FrameWood', 'dark_wood', 0.5, tint=(0.52, 0.42, 0.36), rough_min=0.3, bump=0.1, coat=0.3)
    P['frame_tv'] = RH.place('hanging_picture_frame_03', (TV_POS.x - 0.04, RY1 - 0.004, 1.72), 0.0, 1.0, dust, anchor='wall')[0]
    P['clock_w'] = RH.place('wall_clock', (RX1 - 0.004, 2.08, 1.88), -math.pi / 2, 1.0, dust, anchor='wall')[0]
    P['print_family'] = RH.framed_print('print_family', RH.photo('family'), 0.30, 0.40, (RX0 + 0.001, -1.55, 1.52), math.pi / 2, wood)
    P['print_lake'] = RH.framed_print('print_lake', RH.photo('lake'), 0.50, 0.33, (RX0 + 0.001, -2.28, 1.46), math.pi / 2, wood)


def mug(name, loc, color):
    prof = [(0.0, 0.0), (0.032, 0.0), (0.036, 0.004), (0.038, 0.09), (0.034, 0.092), (0.032, 0.012), (0.0, 0.010)]
    cer = simple_mat(name + '_cer', color, 0.25)
    o = S.lathe(name, prof, cer, loc=loc, segs=36)
    S.torus(name + '_h', 0.026, 0.0045, cer, loc=(0.042, 0, 0.055), rot=(math.pi / 2, 0, 0), parent=o, nM=22, nm=8)
    return o


def build_jar():
    gl = glass_mat('JarGlass')
    soil = _mat('Soil', (0.05, 0.03, 0.02), 0.95, noise=30.0)
    cot = _mat('Cotton', (0.85, 0.83, 0.78), 0.95, noise=60.0)
    prof = [(0.0, 0.0), (0.045, 0.0), (0.048, 0.004), (0.048, 0.11), (0.042, 0.125), (0.04, 0.13), (0.036, 0.13), (0.038, 0.12), (0.044, 0.105), (0.044, 0.008), (0.0, 0.005)]
    root = empty('jar', JAR_POS, (0, 0, 0), size=0.1)
    S.lathe('jar_glass', prof, gl, parent=root, segs=36)
    S.sphere('jar_cotton', 0.036, cot, loc=(0, 0, 0.05), scale=(1, 1, 0.8), parent=root, cuts=8)
    S.sphere('jar_soil', 0.034, soil, loc=(0, 0, 0.020), scale=(1, 1, 0.4), parent=root, cuts=8)
    mb = MB('SeedGlow')
    sv = mb.n('ShaderNodeValue')
    sv.name = 'glow'
    em = mb.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.62, 0.18, 1)
    mb.l(math_node(mb, 'MULTIPLY', sv.outputs[0], 30.0), em.inputs['Strength'])
    bean = principled(mb, Roughness=0.5)
    bean.inputs['Base Color'].default_value = (0.35, 0.22, 0.10, 1)
    mb.finish(mix_shader(mb, math_node(mb, 'MINIMUM', sv.outputs[0], 1.0), bean.outputs['BSDF'], em.outputs['Emission']))
    S.sphere('jar_seed', 0.012, mb.m, loc=(0.008, 0.004, 0.055), scale=(1.0, 0.7, 0.7), parent=root, cuts=8)
    gl_l = bpy.data.lights.new('jarlight', 'POINT')
    gl_l.energy = 4.0
    gl_l.color = (1.0, 0.62, 0.22)
    gl_l.shadow_soft_size = 0.02
    jl = bpy.data.objects.new('jarlight', gl_l)
    jl.location = (0.008, 0.004, 0.07)
    link(jl, root)
    return root, sv.outputs[0], gl_l


def mushroom():
    """Distant pyrocumulus seen through the window (only built for the shots that contain the blast)."""
    mb = MB('Pyro')
    obj = texcoord(mb).outputs['Object']
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(obj, sep.inputs['Vector'])
    nz = noise_tex(mb, 0.012, 7.0, 0.62, obj, 0.4)
    hot = mb.n('ShaderNodeValue')
    hot.name = 'hot'
    glow = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', maprange(mb, nz.outputs['Fac'], 0.45, 0.75), maprange(mb, sep.outputs['Z'], 400.0, 0.0)), hot.outputs[0])
    em = mb.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.38, 0.08, 1)
    mb.l(math_node(mb, 'MULTIPLY', glow, 6.0), em.inputs['Strength'])
    p = principled(mb, Roughness=1.0)
    p.inputs['Base Color'].default_value = (0.05, 0.035, 0.03, 1)
    mb.finish(mix_shader(mb, math_node(mb, 'MINIMUM', glow, 1.0), p.outputs['BSDF'], em.outputs['Emission']))
    root = empty('pyro', (-150.0, 760.0, -3.0), (0, 0, 0), size=5.0)
    cyl('stalk', 45, 85, 420, mb.m, loc=(0, 0, 210), segs=24, parent=root)
    sphere('cap', 210, mb.m, loc=(0, 0, 470), scale=(1.0, 1.0, 0.62), segs=32, rings=18, parent=root)
    S.torus('ring', 190, 62, mb.m, loc=(0, 0, 395), parent=root, nM=40, nm=14)
    sphere('skirt', 120, mb.m, loc=(0, 0, 40), scale=(1.8, 1.8, 0.35), segs=28, rings=12, parent=root)
    return root, hot.outputs[0]


def city(intact):
    objs = []
    rnd = random.Random(33)
    tm = tower_mat() if intact else None
    cm = None if intact else mats.concrete(windows=True)
    for i in range(46):
        x = rnd.uniform(-260, 260)
        y = rnd.uniform(220, 520)
        w, d = rnd.uniform(14, 36), rnd.uniform(14, 36)
        h = rnd.uniform(40, 150) * (1 + 0.4 * rnd.random() ** 3)
        rt = rnd.uniform(0.5, 0.95)
        rr = rnd.uniform(-0.1, 0.1)
        if intact:
            objs.append(box(f'cityI{i}', (w, d, h), tm, loc=(x, y, h / 2 - 3), rot=(0, 0, rr)))
        else:
            objs.append(T.building(f'cityR{i}', w, d, h, cm, (x, y, -3), 700 + i, tilt=0.04, ruin=rt, rot=rr, lod=1))
    return objs


# ---- timeline functions ---------------------------------------------------------------------------------------------------
def sun_state(tp):
    """Low warm sun through the window; after the blast days pass (the sun sweeps the room), then one last warm afternoon."""
    if tp < T_TL0 - 15:
        return lerp(5.5, 3.2, tp / 160.0), lerp(-18, -10, tp / 160.0)
    if tp < T_REB:
        t = clamp((tp - (T_TL0 - 15)) / float(T_REB - T_TL0 + 15))
        ph = 0.55 + 16.0 * smoothstep(0, 1.0, t) ** 0.95
        return 26.0 * math.sin(ph) - 5.0, -14.0 + 52.0 * math.sin(ph * 0.5)
    return 9.0 - 3.0 * smoothstep(T_REB, TP_END, tp), 20.0


def flash(tp):
    if tp < F_FLASH - 1:
        return 0.0
    if tp < F_FLASH + 6:
        return 1.0
    return max(0.0, 1.0 - (tp - F_FLASH - 6) / 24.0) ** 1.7


def tv_level(tp):
    if tp < F_FLASH + 2:
        return 1.0
    return 0.0 if tp > F_FLASH + 12 else 1.0 - smoothstep(F_FLASH + 2, F_FLASH + 12, tp)


def impulse(tp, t0=F_FLASH + 2, tau=9.0):
    return math.exp(-(tp - t0) / tau) * smoothstep(t0 - 1, t0, tp) if tp >= t0 - 1 else 0.0


def to_local(loc, yaw, w):
    d = Vector(w) - Vector(loc)
    c, s = math.cos(-yaw), math.sin(-yaw)
    return Vector((c * d.x - s * d.y, s * d.x + c * d.y, d.z))


def to_world(loc, yaw, p):
    c, s = math.cos(yaw), math.sin(yaw)
    p = Vector(p)
    return Vector((loc[0] + c * p.x - s * p.y, loc[1] + s * p.x + c * p.y, loc[2] + p.z))


def yaw_to(src, dst):
    d = Vector(dst) - Vector(src)
    return math.atan2(-d.x, d.y)


# ---- robot path -----------------------------------------------------------------------------------------------------------
def _seg(T_, t0, t1, a, b):
    u = clamp((T_ - t0) / float(t1 - t0))
    u = smoothstep(0, 1, u) * 0.45 + u * 0.55
    return a.lerp(b, u)


def robot_xy(T_):
    if T_ < T_W1:
        return P_UP
    if T_ < T_CR:
        return _seg(T_, T_W1, T_CR, P_UP, P_PAP)
    if T_ < T_W2:
        return P_PAP
    if T_ < T_JAR - 6:
        return _seg(T_, T_W2, T_JAR - 6, P_PAP, P_TAB)
    if T_ < T_W3:
        return P_TAB
    if T_ < T_W3 + 18:
        return _seg(T_, T_W3, T_W3 + 18, P_TAB, P_MID)
    return _seg(T_, T_W3 + 18, TP_END - 4, P_MID, EXIT)


def robot_yaw(T_):
    pap_yaw = yaw_to(P_PAP, DRAW_FLOOR)
    tab_yaw = -math.pi / 2 + 0.05
    if T_ < T_W1:
        return 0.0
    if T_ < T_CR:
        return lerp(lerp(0.0, yaw_to(P_UP, P_PAP), smoothstep(T_W1, T_W1 + 8, T_)), pap_yaw, smoothstep(T_CR - 8, T_CR, T_))
    if T_ < T_W2:
        return pap_yaw
    if T_ < T_JAR - 6:
        return lerp(lerp(pap_yaw, yaw_to(P_PAP, P_TAB), smoothstep(T_W2, T_W2 + 10, T_)), tab_yaw, smoothstep(T_JAR - 14, T_JAR - 6, T_))
    if T_ < T_W3:
        return tab_yaw
    return lerp(lerp(tab_yaw, yaw_to(P_TAB, P_MID), smoothstep(T_W3, T_W3 + 8, T_)), yaw_to(P_MID, EXIT), smoothstep(T_W3 + 18, T_W3 + 26, T_))


def stand_pose(loc, yaw):
    return dict(loc=tuple(loc), yaw=yaw, pz=0.468, lean=0.03, chest=0.02, footL=(-R.HIP_X, 0.0, R.AH, 0.0, 0.0), footR=(R.HIP_X, 0.0, R.AH, 0.0, 0.0),
                armL=(0.06, 0.10, 0.28, 0.0), armR=(0.06, 0.10, 0.28, 0.0), head=(0.0, 0.0, 0.0), gripL=0.35, gripR=0.35, eye=1.0, ears=(0.0, 0.0),
                wristL=(0, 0, 0), wristR=(0, 0, 0))


FLAT = Matrix.Rotation(YAW_LAND, 3, 'Z') @ Matrix.Rotation(-math.pi / 2, 3, 'X') @ Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
WALLQ = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_quaternion()


def paper_flight(T_):
    """Free flight of the torn sheet: (centre, rotation matrix 3x3, 'air' 0..1)."""
    t = clamp((T_ - (F_FLASH + 1)) / 40.0)
    p0, p1, p2 = DRAW_WALL, Vector((0.9, 0.2, 2.1)), DRAW_FLOOR
    c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    s = smoothstep(0.0, 0.85, t)
    tumble = Matrix.Rotation(1.6 * (1 - s) * math.sin(t * 5.0), 3, 'Z') @ Matrix.Rotation(1.2 * (1 - s) * math.sin(t * 7.0 + 1), 3, 'Y')
    q = WALLQ.slerp(FLAT.to_quaternion(), s)
    return c, q.to_matrix() @ tumble, (1 - s)


def build_prologue(sc, shot):
    f0, n = F0P[shot], NP[shot]
    FR = lambda f: f + f0
    dust = []
    sk = sky.make_sky(sc, elev=5.5, rot=-18, sun_strength=7.5, sky_strength=1.0, sun_color=(1.0, 0.55, 0.26), air=1.0, dust=3.0, clouds=0.55,
                      cloud_color=(1.0, 0.55, 0.3), cloud_dark=(0.25, 0.12, 0.10))
    W = dict(sk=sk, dust=dust)
    build_room(dust)
    box('ground_out', (3000, 3000, 0.5), _mat('OutGround', (0.14, 0.11, 0.09), 0.95, noise=2.0), loc=(0, 1000, -3.2))
    has_pre, has_post = FR(1) < F_FLASH + 1, FR(n) > F_FLASH
    W['city_i'] = city(True) if has_pre else []
    W['city_r'] = city(False) if has_post else []
    if has_post:
        W['pyro'], W['hot'] = mushroom()
    # furniture (Poly Haven CC0): sofa behind the robot, table with mugs and the seed jar, chair, duck, mantel clock on the TV cabinet
    W['sofa'] = asset('Sofa_01', (SOFA_POS.x, SOFA_POS.y, 0), 0.0, SOFA_SC, dust)
    W['table'] = asset('CoffeeTable_01', (TABLE_POS.x, TABLE_POS.y, 0), 0.0, TABLE_SC, dust)
    W['pillows'] = asset('throw_pillows_01', (-0.62, -0.62, 0.50), 0.4, 0.8, dust)
    W['duck'] = asset('rubber_duck_toy', (-1.45, -0.35, 0), 0.8, 0.8, dust)
    W['clock'] = asset('mantel_clock_01', (TV_POS.x + 0.52, TV_POS.y, 0.51), math.pi, 1.0, dust)
    W['chair'] = asset('WoodenChair_01', (-1.70, 1.75, 0), 2.3, 0.42, dust)
    W['mugs'] = [mug(f'mug{i}', m, c) for i, (m, c) in enumerate(zip(MUGS, ((0.75, 0.2, 0.15), (0.85, 0.82, 0.75), (0.2, 0.35, 0.5))))]
    W['jar'], W['jar_glow'], W['jar_light'] = build_jar()
    W['tv'], W['tv_val'] = build_tv(dust)
    dress(dust, W)
    install_tv_handler(f0)
    names = RH.realism()
    if os.environ.get('REAL_DEBUG'):
        print('REALISM', names)
    W['air'] = RH.air(sys.modules[__name__], density=float(os.environ.get('AIRD', '0.004')))
    # lights
    W['tvlight'] = sky.area_light('tvlight', (TV_POS.x - 0.04, TV_POS.y - 0.55, TV_SCR_Z), (TV_POS.x - 0.04, -1.0, 0.55), 0.7, 40.0, (0.72, 0.82, 1.0), size_y=0.5)
    W['winlight'] = sky.area_light('winlight', (-1.28, RY1 + 0.25, 1.55), (-0.8, 0.6, 0.7), 1.45, 90.0, (1.0, 0.62, 0.34), size_y=1.3)
    W['doorlight'] = sky.area_light('doorlight', (RX1 + 0.9, 0.62, 1.1), (RX1 - 1.2, 0.62, 0.55), 1.0, 60.0, (0.70, 0.82, 1.0), size_y=1.9)
    W['fill'] = sky.area_light('ceilfill', (0.2, 0.2, RZ - 0.1), (0.2, 0.2, 0.0), 3.0, 18.0, (1.0, 0.78, 0.55), size_y=2.5)
    W['sofafill'] = sky.area_light('sofafill', (-0.10, -2.15, 2.35), (-0.10, -3.40, 1.15), 2.4, 15.0, (1.0, 0.88, 0.74), size_y=1.0)      # a soft wash on the wall / back of the sofa only
    ww = bpy.data.lights.new('wallwash', 'SPOT')                                   # window light raking along the TV wall: reveals plaster relief, gives a falloff gradient
    ww.energy = float(os.environ.get('WWE', '260'))
    ww.color = (1.0, 0.74, 0.50)
    ww.spot_size = math.radians(62)
    ww.spot_blend = 0.9
    ww.shadow_soft_size = 0.25
    W['wallwash'] = bpy.data.objects.new('wallwash', ww)
    W['wallwash'].location = (-1.10, RY1 - 0.55, 1.95)
    W['wallwash'].rotation_euler = (Vector((1.9, 0.52, -0.62))).normalized().to_track_quat('-Z', 'Y').to_euler()
    link(W['wallwash'])
    fs = bpy.data.lights.new('flashsun', 'SUN')
    fs.energy = 0.0
    fs.angle = math.radians(1.2)
    fs.color = (1.0, 0.95, 0.85)
    W['flashsun'] = bpy.data.objects.new('flashsun', fs)
    W['flashsun'].rotation_euler = Vector((0.18, 0.97, 0.22)).normalized().to_track_quat('Z', 'Y').to_euler()
    link(W['flashsun'])
    # the drawing on the wall + the pieces of tape that stay behind
    tape = simple_mat('Tape', (0.85, 0.78, 0.55), 0.4)
    for sx, sy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        box('tape', (0.035, 0.0015, 0.016), tape, loc=(DRAW_WALL.x + sx * 0.205, RY1 - 0.007, DRAW_WALL.z + sy * 0.14), rot=(0, sx * sy * 0.7, 0))
    W['pap'] = PP.Paper('Drawing', w=PP.PW, h=PP.PH, nx=120, ny=86)
    bot = R.Robot('Bot', arm='intact', paint=(0.022, 0.115, 0.125))
    bot.add_scarf()
    W['bot'] = bot
    return W


# ---- animation ------------------------------------------------------------------------------------------------------------------
def key_environment(sc, W, shot):
    f0, n = F0P[shot], NP[shot]
    sun, bg, sk = W['sk']['sun'], W['sk']['bg'].inputs['Strength'], W['sk']
    for f in range(1, n + 1):
        tp = f + f0
        e, rot = sun_state(tp)
        fl = flash(tp)
        dd = 3.0 + 11.0 * smoothstep(F_FLASH, F_FLASH + 14, tp) * (1 - 0.55 * smoothstep(F_FLASH + 40, 300, tp))
        for sn in sk['sky_nodes']:
            sn.sun_elevation = math.radians(e)
            sn.sun_rotation = math.radians(rot)
            sn.aerosol_density = dd
            sn.keyframe_insert('sun_elevation', frame=f)
            sn.keyframe_insert('sun_rotation', frame=f)
            sn.keyframe_insert('aerosol_density', frame=f)
        d = sky.sun_dir(e, rot)
        sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        k = smoothstep(2, 20, e)
        sun.data.energy = (7.5 + 2.0 * k) * smoothstep(-1.5, 3.0, e) * (1.0 - 0.45 * smoothstep(F_FLASH + 14, F_FLASH + 60, tp))
        sun.data.color = (1.0, lerp(0.55, 0.88, k), lerp(0.26, 0.74, k))
        kf(sun, 'rotation_euler', f)
        sun.data.keyframe_insert('energy', frame=f)
        sun.data.keyframe_insert('color', frame=f)
        bg.default_value = 1.0 + 40.0 * fl
        bg.keyframe_insert('default_value', frame=f)
        W['flashsun'].data.energy = 260.0 * fl
        W['flashsun'].data.keyframe_insert('energy', frame=f)
        tl = tv_level(tp) * (1.0 + 0.10 * math.sin(tp * 1.7) * math.sin(tp * 0.53))
        W['tv_val'].default_value = tl
        W['tv_val'].keyframe_insert('default_value', frame=f)
        W['tvlight'].data.energy = 40.0 * tl
        W['tvlight'].data.keyframe_insert('energy', frame=f)
        sky_k = smoothstep(-6, 4, e)
        W['winlight'].data.energy = 90.0 * sky_k * (1.0 - 0.5 * smoothstep(F_FLASH + 10, F_FLASH + 60, tp))
        W['winlight'].data.keyframe_insert('energy', frame=f)
        W['lamp_light'].energy = 38.0 * (1.0 - smoothstep(F_FLASH, F_FLASH + 3, tp))
        W['lamp_light'].keyframe_insert('energy', frame=f)
        W['fill'].data.energy = 7.0 * (1.0 - smoothstep(F_FLASH, F_FLASH + 4, tp)) + 3.0 * smoothstep(F_FLASH + 4, F_FLASH + 30, tp)
        W['air'].default_value = float(os.environ.get('AIRD', '0.004')) + 0.10 * smoothstep(F_FLASH - 1, F_FLASH + 6, tp) * (1.0 - 0.85 * smoothstep(F_FLASH + 8, F_FLASH + 150, tp))
        W['air'].keyframe_insert('default_value', frame=f)
        W['fill'].data.keyframe_insert('energy', frame=f)
        W['sofafill'].data.energy = 15.0 * (1.0 - smoothstep(F_FLASH, F_FLASH + 4, tp)) + 5.0 * smoothstep(F_FLASH + 4, F_FLASH + 30, tp)
        W['sofafill'].data.keyframe_insert('energy', frame=f)
        W['wallwash'].data.energy = float(os.environ.get('WWE', '260')) * sky_k * (1.0 - smoothstep(F_FLASH, F_FLASH + 4, tp)) + 60.0 * sky_k * smoothstep(F_FLASH + 4, F_FLASH + 40, tp)
        W['wallwash'].data.keyframe_insert('energy', frame=f)
        W['doorlight'].data.energy = 60.0 + 900.0 * smoothstep(T_W3 + 6, TP_END - 8, tp) + 25.0 * smoothstep(T_REB - 8, T_REB + 6, tp)
        W['doorlight'].data.keyframe_insert('energy', frame=f)
        ge = RH.PANE.get('glare_em')
        if ge is not None:                                                  # the front door: from a bright pane to a blinding opening
            ge.inputs['Strength'].default_value = 7.0 + 320.0 * smoothstep(T_W3 + 14, TP_END - 4, tp) ** 1.6
            ge.inputs['Strength'].keyframe_insert('default_value', frame=f)
        dv = smoothstep(T_TL0 - 15, T_REB, tp) * 0.92
        for s in W['dust']:
            s.default_value = dv
            s.keyframe_insert('default_value', frame=f)
        if W['city_i'] and W['city_r']:
            for o in W['city_i']:
                o.hide_render = tp >= F_FLASH + 1
                o.keyframe_insert('hide_render', frame=f)
            for o in W['city_r']:
                o.hide_render = tp < F_FLASH + 1
                o.keyframe_insert('hide_render', frame=f)
        if 'pyro' in W:
            g = smoothstep(F_FLASH + 1, F_FLASH + 70, tp) * 0.85 + 0.15 * smoothstep(F_FLASH + 1, F_FLASH + 8, tp)
            W['pyro'].scale = (g, g, g)
            kf(W['pyro'], 'scale', f)
            W['hot'].default_value = 1.0 - smoothstep(F_FLASH + 20, T_REB, tp) * 0.85
            W['hot'].keyframe_insert('default_value', frame=f)
        jg = 1.0 if tp < T_JAR + 22 else 1.0 - smoothstep(T_JAR + 22, T_JAR + 30, tp)
        W['jar_glow'].default_value = jg
        W['jar_glow'].keyframe_insert('default_value', frame=f)
        W['jar_light'].energy = 4.0 * jg
        W['jar_light'].keyframe_insert('energy', frame=f)
        s = impulse(tp, F_FLASH + 2, 8.0)
        W['tv'].rotation_euler = (0.05 * s * math.sin(tp * 2.9), 0.06 * s * math.sin(tp * 3.7 + 1), 0.04 * s * math.sin(tp * 2.3))
        kf(W['tv'], 'rotation_euler', f)
    if W['city_i'] and W['city_r']:
        for o in W['city_i'] + W['city_r']:
            set_interp(o, 'CONSTANT')
def key_blast(sc, W, shot):
    """Shock wave through the living room: pane shatters, books / frames / plants / mugs / cushions are thrown, curtains whip, plaster rains."""
    f0, n = F0P[shot], NP[shot]
    T0 = F_FLASH + 2
    if f0 + n < T0:
        return
    rng = random.Random(77)
    P = W['props']
    # window pane breaks at the wave
    pane = RH.PANE.get('obj')
    if pane is not None:
        for fr in range(1, n + 1):
            pane.hide_render = (fr + f0) >= T0
            if fr in (1, n) or (fr + f0) in (T0 - 1, T0):
                pane.keyframe_insert('hide_render', frame=fr)
    BL.whip_curtains(W_ROOM['curtains'], T0, f0, n)
    glass = glass_mat('ShardGlass', (0.92, 0.97, 1.0), 0.02)
    BL.make_shards(80, T0, f0, n, rng, glass, ((WIN[0] + 0.05, WIN[1] - 0.05), (WIN[2] + 0.05, WIN[3] - 0.05)), RY1 - 0.02)
    chip = simple_mat('PlasterChip', (0.72, 0.69, 0.63), 0.92)
    BL.make_chips(45, T0, f0, n, rng, chip, ((RX0 + 0.3, RX1 - 0.3), (RY0 + 0.5, RY1 - 0.4), RZ))
    # loose things: (handle, kwargs)
    th = lambda o, **k: BL.throw(o, T0, f0, n, rng, **k)
    th(P['vase_s'], cap=(0.10, 0.30), rest=(rng.choice((-1.5, 1.5)), 0.0), side=(1.1, 0.0), push=0.9)
    th(P['plant_s'], cap=(0.13, 0.36), rest=(1.45, 0.0), side=(1.0, 0.0), push=0.9)
    th(P['plant_w1'], cap=(0.20, 0.55), rest=(-1.40, 0.0), push=1.1, up=1.2)
    th(P['plant_w2'], cap=(0.20, 0.55), rest=(1.40, 0.0), push=1.0, up=1.0)
    th(P['vase_tv'], cap=(0.08, 0.28), rest=(1.5, 0.0), push=0.8)
    th(P['lamp'], cap=(0.09, 0.34), rest=(-1.5, 0.0), push=0.7)
    th(P['basket'], cap=(0.26, 0.30), rest=(0.0, 0.0), push=0.35, up=0.1, spin=0.6)
    th(P['frame_tv'], dims=(0.5, 0.05, 0.4), push=0.06, up=0.0, spin=1.5, bounce=0.2)
    th(P['clock_w'], dims=(0.3, 0.05, 0.3), push=0.25, up=0.1, spin=2.0, side=(-0.6, 0.0))
    th(P['print_family'], dims=(0.4, 0.05, 0.5), push=0.4, up=0.2, spin=2.0, side=(1.0, 0.0), bounce=0.2)
    th(P['print_lake'], dims=(0.5, 0.05, 0.4), push=0.4, up=0.2, spin=2.0, side=(0.9, 0.0), bounce=0.2)
    th(W['pillows'], cap=(0.22, 0.2), push=0.9, up=1.3, spin=7.0)
    th(W['duck'], cap=(0.06, 0.11), push=1.0, up=1.0, spin=9.0)
    th(W['clock'], cap=(0.08, 0.22), rest=(1.5, 0.0), push=0.9)
    th(W['chair'], cap=(0.22, 0.60), rest=(1.45, 0.0), push=0.5, up=0.4)
    for m in W['mugs']:
        th(m, cap=(0.036, 0.09), rest=(rng.choice((1.5, 0.0, -1.5)), 0.0), push=0.55, up=1.0)
    for bk in W['books']:
        if rng.random() < 0.42:
            th(bk, dims=tuple(bk.dimensions), side=(1.4, 0.0), push=0.8, up=1.4, spin=8.0, bounce=0.28)


def key_paper_and_robot(sc, W, shot):
    f0, n = F0P[shot], NP[shot]
    pap, bot = W['pap'], W['bot']
    idx_cache = {}

    def idx_of(u, v):
        key = (round(u, 3), round(v, 3))
        if key not in idx_cache:
            idx_cache[key] = int(np.argmin((pap.U - u) ** 2 + (pap.V - v) ** 2))
        return idx_cache[key]

    frames = list(range(-40, n + 3))

    def pos_fn(f):
        p = robot_xy(f + f0)
        return (p.x, p.y)

    def spd(f):
        return (robot_xy(f + f0 + 1) - robot_xy(f + f0 - 1)).length * 12.0

    tr_t = R.Track(-40, n + 2, pos_fn, lambda f: robot_yaw(f + f0), lambda f: R.speed_cad(spd(f), 'trudge', 0.22) if spd(f) > 0.03 else 0.0, ground=lambda x, y: 0.0)
    tr_w = R.Track(-40, n + 2, pos_fn, lambda f: robot_yaw(f + f0), lambda f: R.speed_cad(spd(f), 'walk', 0.27) if spd(f) > 0.03 else 0.0, ground=lambda x, y: 0.0)

    def watch(T_):
        thrown = smoothstep(F_FLASH, F_FLASH + 7, T_)
        settle = smoothstep(F_FLASH + 8, F_FLASH + 24, T_)
        loc = ROBOT0.lerp(ROBOT_DEAD, thrown)
        droop = smoothstep(F_FLASH + 6, F_FLASH + 44, T_)
        P = sit_pose(tuple(loc), 0.0, droop)
        s_blast = math.sin(math.pi * thrown) * (1 - settle * 0.2)
        P['loc'] = (loc.x, loc.y, loc.z + 0.16 * math.sin(math.pi * thrown) * (1 - settle))
        P['pitch'] = 0.65 * s_blast + 0.12 * thrown * settle
        P['roll'] = 0.10 * thrown
        P['squash'] = 1.0 - 0.14 * max(0.0, math.sin(math.pi * clamp((T_ - F_FLASH - 6) / 6.0)))
        P['armL'] = (lerp(0.55, -1.1, s_blast), lerp(0.25, 1.3, s_blast), 0.5, 0.0)
        P['armR'] = (lerp(0.5, -1.3, s_blast), lerp(0.3, 1.2, s_blast), 0.5, 0.0)
        tvp = to_local(ROBOT0, 0.0, Vector((TV_POS.x, TV_POS.y - 0.4, TV_SCR_Z - 0.1)))
        door = to_local(ROBOT0, 0.0, Vector((RX1, 0.65, 0.7)))
        alert = smoothstep(86, 126, T_)
        dlook = smoothstep(80, 90, T_) * (1 - smoothstep(98, 108, T_))
        if T_ < F_FLASH + 1:
            P['look'] = tvp.lerp(door, dlook)
            P['look_share'] = 0.9
            P['head'] = (0.0, 0.0, 0.0)
            P['lean'] = -0.12 + 0.20 * alert
            P['chest'] = -0.10 + 0.22 * alert
            P['ears'] = (lerp(0.0, -0.55, alert), lerp(0.0, -0.55, alert))
            P['eye'] = 1.0
            P['lift'] = 0.30 * alert
            P['pupil'] = lerp(0.30, 0.20, alert)
            P['eye_glow'] = 3.4
            P['led'] = 3.0 + 3.0 * alert * (math.sin(T_ * 0.8) > 0)
        else:
            dead = smoothstep(F_FLASH + 1, F_FLASH + 5, T_)
            flick = 0.6 * max(0.0, math.sin(T_ * 2.3)) * (1 - smoothstep(F_FLASH + 5, F_FLASH + 18, T_))
            P['look'] = None
            P['look_share'] = 0.0
            P['eye'] = lerp(1.0, 0.45, dead)
            P['eye_glow'] = lerp(3.4, 0.0, dead) + flick * 2.0
            P['led'] = 0.0
            P['ears'] = (lerp(-0.55, 1.1, dead), lerp(-0.55, 1.1, dead))
            P['blink'] = False
        P['seed_glow'] = 0.0
        P['seed_light'] = 0.0
        P['wind'] = 0.25 + 1.8 * impulse(T_)
        return P

    def reboot(P, T_):
        t = T_ - T_REB
        on = 0.0
        for a, b, v in ((0, 4, 1.0), (7, 9, 0.7)):
            on = max(on, v * smoothstep(a - 0.5, a + 0.5, t) * (1 - smoothstep(b - 0.5, b + 0.5, t)))
        on = max(on, smoothstep(13, 15, t))
        P['eye_glow'] = 3.4 * on
        P['eye'] = lerp(0.45, 1.0, smoothstep(10, 20, t))
        P['led'] = 3.0 * smoothstep(12, 16, t)
        up = smoothstep(14, 26, t)
        P['head'] = (lerp(-0.42, 0.0, up), 0.25 * math.sin(clamp((t - 18) / 12.0) * math.pi), 0.0)
        P['ears'] = (lerp(1.1, 0.0, up), lerp(1.1, 0.0, up))
        P['blink'] = t > 20
        return P

    def standing(T_, f):
        loc, yaw = robot_xy(T_), robot_yaw(T_)
        ww = smoothstep(0.04, 0.22, spd(f))
        G = R.gait_pose(tr_t if T_ < T_W3 else tr_w, f, 'trudge' if T_ < T_W3 else 'walk')
        P = R.lerp_pose(stand_pose(loc, yaw), G, ww)
        P['loc'] = (loc.x, loc.y, 0.0)
        P['yaw'] = yaw
        su = smoothstep(T_UP, T_W1 - 2, T_)
        if su < 1.0:                                     # up out of the slump
            B = reboot(watch(T_REB + 40), T_REB + 40)
            B.update(loc=(loc.x, loc.y, 0.0), yaw=0.0, pitch=0.0, roll=0.0, squash=1.0)
            Q = R.lerp_pose(B, P, su)
            bump = math.sin(math.pi * su)
            Q['lean'] = Q.get('lean', 0.0) + 0.30 * bump
            Q['chest'] = Q.get('chest', 0.0) + 0.30 * bump
            P = Q
        P.update(eye=1.0, eye_glow=3.4, led=3.0, ears=(0.0, 0.0), blink=True, pupil=0.30, seed_glow=0.0, seed_light=0.0, look_share=0.8)
        if T_ < T_W1:
            tgt = Vector((TV_POS.x, TV_POS.y - 0.5, 0.45))
        elif T_ < T_FOLD:
            tgt = DRAW_FLOOR
        elif T_ < T_TUCK + 6:
            tgt = to_world(loc, yaw, Vector((0.0, 0.26, 0.60)))
        elif T_ < T_W3:
            tgt = JAR_POS + Vector((0, 0, 0.08))
        else:
            tgt = Vector((RX1, 0.65, 0.9))
        P['look'] = to_local(loc, yaw, tgt)
        # picking up the sheet, folding it, tucking it away
        if T_CR <= T_ < T_TUCK + 20:
            crouch = smoothstep(T_CR, T_CR + 10, T_) * (1 - smoothstep(T_CR + 12, T_CR + 20, T_))
            P['pz'] = lerp(P['pz'], 0.30, crouch)
            P['lean'] = lerp(P.get('lean', 0.0), 0.50, crouch)
            P['chest'] = lerp(P.get('chest', 0.0), 0.40, crouch)
            P['footL'] = (-R.HIP_X, -0.05 * crouch, R.AH, 0.0, 0.0)
            P['footR'] = (R.HIP_X, 0.06 * crouch, R.AH, 0.0, 0.0)
            gl = to_local(loc, yaw, DRAW_FLOOR + Vector((0.10, -0.05, 0.02)))
            hr, hl = HOLD + Vector((0.12, 0, 0)), HOLD - Vector((0.12, 0, 0))
            if T_ < T_FOLD:
                P['handR'] = gl.lerp(hr, smoothstep(T_CR + 14, T_FOLD - 4, T_))
                P['handR_w'] = smoothstep(T_CR + 6, T_CR + 12, T_)
                P['gripR'] = 0.2 + 0.7 * smoothstep(T_CR + 12, T_CR + 16, T_)
            elif T_ < T_TUCK:
                P['handR'], P['handL'] = hr, hl
                P['handR_w'], P['handL_w'] = 1.0, smoothstep(T_FOLD - 4, T_FOLD, T_)
                P['gripL'] = P['gripR'] = 0.85
            else:
                u = smoothstep(T_TUCK, T_TUCK + 10, T_)
                ch = Vector((0.0, 0.14, 0.60))
                P['handR'], P['handL'] = hr.lerp(ch, u), hl.lerp(ch, u)
                P['handR_w'], P['handL_w'] = 1.0 - smoothstep(T_TUCK + 8, T_TUCK + 18, T_), 1.0 - smoothstep(T_TUCK + 6, T_TUCK + 12, T_)
                P['gripL'] = P['gripR'] = 0.85
        # the jar
        if T_JAR - 6 <= T_ < T_W3 + 4:
            ja = to_local(loc, yaw, JAR_POS + Vector((0.0, 0.0, 0.07)))
            u_reach = smoothstep(T_JAR - 6, T_JAR + 4, T_)
            u_chest = smoothstep(T_JAR + 10, T_JAR + 20, T_)
            u_back = smoothstep(T_JAR + 30, T_JAR + 40, T_)
            P['handR'] = ja.lerp(Vector((0.0, 0.16, 0.58)), u_chest).lerp(ja, u_back)
            P['handR_w'] = u_reach * (1 - smoothstep(T_W3 - 2, T_W3 + 4, T_))
            P['gripR'] = 0.25 + 0.65 * smoothstep(T_JAR + 4, T_JAR + 7, T_) * (1 - smoothstep(T_JAR + 38, T_JAR + 41, T_))
            P['lean'] = P.get('lean', 0.0) + 0.22 * math.sin(math.pi * u_reach) * (1 - u_chest)
            P['chest'] = P.get('chest', 0.0) + 0.18 * math.sin(math.pi * u_reach) * (1 - u_chest)
        sg = smoothstep(T_JAR + 22, T_JAR + 34, T_)
        P['seed_glow'] = 12.0 * sg
        P['seed_light'] = 16.0 * sg
        return P

    for f in frames:
        T_ = f + f0
        if T_ < T_UP:
            P = watch(T_)
            if T_ >= T_REB - 2:
                P = reboot(P, T_)
        else:
            P = standing(T_, f)
        bot.key_pose(f, P)
    bot.key_scarf(sc, frames, wind_dir=(0.3, -1.0, 0.0), wind_speed=lambda f: 0.8 + 6.0 * impulse(f + f0) + 0.5 * math.sin(f * 0.07))

    # ---- the jar follows the hand while it is held --------------------------------------------------------------------------
    jar = W['jar']
    for f in range(1, n + 1):
        T_ = f + f0
        loc, yaw = robot_xy(T_), robot_yaw(T_)
        if T_JAR + 4 <= T_ < T_JAR + 41:
            ja = to_local(loc, yaw, JAR_POS)
            h = ja.lerp(Vector((0.02, 0.17, 0.50)), smoothstep(T_JAR + 10, T_JAR + 20, T_)).lerp(ja, smoothstep(T_JAR + 30, T_JAR + 40, T_))
            jar.location = tuple(to_world(loc, yaw, h))
        else:
            jar.location = tuple(JAR_POS)
        kf(jar, 'location', f)

    # ---- the drawing -------------------------------------------------------------------------------------------------------
    def paper_fn(f):
        T_ = f + f0
        shape = dict(a1=0.0, a2=0.0, wr=0.0022, bow=0.0, sag=0.0, flutter=0.0, ph=T_ * 0.6)
        loc, yaw = robot_xy(T_), robot_yaw(T_)
        if T_ < F_FLASH + 1:
            shape.update(wr=0.0016, bow=0.003)
            return dict(shape, pose=Matrix.Translation(DRAW_WALL) @ Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4())
        if T_ < T_CR + 8:
            c, Rm, air = paper_flight(T_)
            shape.update(wr=0.0022 + 0.004 * air, bow=0.012 * air, flutter=0.02 * air)
            if T_ < F_FLASH + 41:
                return dict(shape, pose=Matrix.Translation(c) @ Rm.to_4x4())
            return dict(shape, pose=Matrix.Translation(DRAW_FLOOR) @ FLAT.to_4x4())
        # lifted, folded and stowed behind the scarf
        g = smoothstep(T_CR + 14, T_FOLD - 4, T_)
        u = clamp((T_ - T_FOLD) / float(T_TUCK - T_FOLD))
        if T_ < T_FOLD:
            shape.update(wr=0.0022, sag=0.02 * math.sin(math.pi * g), flutter=0.004 * math.sin(T_ * 0.8) * g, bow=0.01 * g)
            hand = to_world(loc, yaw, to_local(loc, yaw, DRAW_FLOOR + Vector((0.10, -0.05, 0.02))).lerp(HOLD + Vector((0.12, 0, 0)), g))
        else:
            shape.update(a1=math.pi * smoothstep(0.08, 0.50, u), a2=math.pi * smoothstep(0.50, 0.90, u), wr=0.0014, bow=0.004 * math.sin(math.pi * u), sag=0.006 * (1 - u))
            tk = smoothstep(T_TUCK, T_TUCK + 10, T_)
            hand = to_world(loc, yaw, (HOLD + Vector((0.12, 0, 0))).lerp(Vector((0.0, 0.14, 0.60)), tk))
        rw = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        Xp, Yp = rw, Vector((0, 0, 1))
        Rm = Matrix((Xp, Yp, Xp.cross(Yp))).transposed() @ Matrix.Rotation(lerp(-math.pi / 2 + 0.2, -0.12, g), 3, 'X')
        Rm = FLAT.to_quaternion().slerp(Rm.to_quaternion(), smoothstep(T_CR + 12, T_CR + 26, T_)).to_matrix()
        shp = pap.shape(**{k: v for k, v in shape.items() if k != 'ph'}, ph=T_ * 0.6)
        pin = idx_of(0.9, 0.12)
        return dict(shape, pose=Matrix.Translation(Vector(hand) - Rm @ Vector(shp[pin])) @ Rm.to_4x4())

    pap.animate(paper_fn)
    for f in range(1, n + 1):
        T_ = f + f0
        pap.vals['yellow'].default_value = 0.85 * smoothstep(T_TL0 - 15, T_REB, T_)
        pap.vals['yellow'].keyframe_insert('default_value', frame=f)
        pap.vals['dust'].default_value = 0.8 * smoothstep(T_TL0, T_REB, T_) * (1 - smoothstep(T_CR + 14, T_FOLD, T_))
        pap.vals['dust'].keyframe_insert('default_value', frame=f)
        pap.obj.hide_render = T_ >= T_TUCK + 11
        pap.obj.keyframe_insert('hide_render', frame=f)
    set_interp(pap.obj, 'CONSTANT')

    socks = aging.age_materials([bot.M[k] for k in ('paint', 'dark', 'brass', 'rust')])
    for f in range(1, n + 1):
        aging.key_values(socks, [(f, 0.03 + 0.42 * smoothstep(F_FLASH + 4, T_REB, f + f0))])


def cam_at(T_):
    """Master camera (position, target, lens, fstop)."""
    ER = Vector((-0.05, 0.28, 0.58))                    # robot eye, sitting (calibrate with test stills)
    TV_C = Vector((TV_POS.x - 0.04, TV_POS.y - 0.24, TV_SCR_Z))
    _dbg = os.environ.get('PCAM')
    if _dbg:
        v = [float(q) for q in _dbg.split(',')]
        return Vector(v[0:3]), Vector(v[3:6]), v[6], 2.4
    WIDE_P, WIDE_T, WIDE_L = Vector((-2.15, -2.55, 1.30)), Vector((0.20, 1.05, 0.70)), 26.0
    if T_ <= 60:
        # open on the CRT picture filling the frame, then pull back and up through the room until the whole living room is revealed
        u = smoothstep(1, 60, T_)
        P0, P1, P2 = Vector((0.47, 1.40, 0.88)), Vector((-0.25, 0.10, 0.84)), WIDE_P
        pos = (P0 * (1 - u) ** 2) + (P1 * (2 * u * (1 - u))) + (P2 * (u * u))
        tgt = TV_C.lerp(WIDE_T, smoothstep(4, 58, T_))
        return pos, tgt, lerp(58.0, WIDE_L, smoothstep(2, 56, T_)), lerp(2.4, 4.5, u)
    if T_ <= 120:
        a = smoothstep(60, 84, T_)
        b = smoothstep(84, 120, T_)
        th = math.radians(lerp(150.0, 108.0, a) + lerp(0.0, -10.0, b))
        r = lerp(1.55, 1.30, a) * (1.0 - 0.60 * b)
        pos = Vector((ROBOT0.x + r * math.cos(th), ROBOT0.y + r * math.sin(th), lerp(0.50, 0.60, a)))
        tgt = TV_C.lerp(ER, a).lerp(ER, b)
        lens = lerp(40, 52, a) + 44 * b
        w = 1.0 - smoothstep(60, 92, T_)                  # glide in from the wide at the end of shot 20
        return pos.lerp(WIDE_P, w), tgt.lerp(WIDE_T, w), lerp(lens, WIDE_L, w), lerp(lerp(2.4, 9.0, b), 4.5, w)
    # S22 + S23: one wide from the right-hand wall - window, TV, robot and the sofa in profile; at the end it swings round to follow him out of the door
    u = smoothstep(121, T_W3, T_)
    pos = Vector((2.30, -0.55, 1.45)).lerp(Vector((2.05, -0.20, 1.38)), u)
    tgt = Vector((-0.45, 1.2, 0.65))
    if T_ >= T_W1:
        p = robot_xy(T_)
        tgt = tgt.lerp(Vector((p.x, p.y + 0.2, 0.45)), 0.40 * smoothstep(T_W1, T_W1 + 40, T_))
    lens = lerp(24.0, 30.0, u)
    if T_ >= T_W3 - 12:
        k = smoothstep(T_W3 - 12, T_W3 + 40, T_)
        p = robot_xy(T_)
        pos = pos.lerp(Vector((0.25, 0.72, 1.28)), k)
        lead = Vector((p.x + 0.35, p.y, 0.62)).lerp(Vector((3.4, 0.65, 0.95)), smoothstep(T_W3 + 18, T_W3 + 60, T_))
        tgt = tgt.lerp(lead, k)
        lens = lerp(lens, 32.0, k)
    return pos, tgt, lens, 4.0


def key_camera(sc, W, shot):
    f0, n = F0P[shot], NP[shot]
    cam = Cam(sc, fstop=2.8)
    for f in range(1, n + 1):
        T_ = f + f0
        pos, tgt, lens, fs = cam_at(T_)
        s = impulse(T_, F_FLASH + 1, 7.0) * 0.045 + 0.003
        pos = pos + Vector((s * math.sin(T_ * 2.7), s * math.sin(T_ * 3.3 + 1.3), 0.6 * s * math.sin(T_ * 4.1 + 2.0)))
        tgt = tgt + Vector((s * 0.7 * math.sin(T_ * 3.9), s * 0.7 * math.sin(T_ * 2.1), 0.5 * s * math.sin(T_ * 3.1)))
        cam.key(f, pos, tgt, lens, (tgt - pos).length, fs)
    return cam


def shot_prologue(sc, shot):
    W = build_prologue(sc, shot)
    key_environment(sc, W, shot)
    key_blast(sc, W, shot)
    key_paper_and_robot(sc, W, shot)
    key_camera(sc, W, shot)
    return NP[shot]


SHOTS.update({20: lambda sc: shot_prologue(sc, 20), 21: lambda sc: shot_prologue(sc, 21), 22: lambda sc: shot_prologue(sc, 22), 23: lambda sc: shot_prologue(sc, 23)})
