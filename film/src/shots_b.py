"""Shots 3-7: the storm & highway leap, the climb & the torn arm, planting the seed, the tree grows, the reveal."""
import math
import random

import bpy
from mathutils import Vector

from .core import *
from . import mats, sky, terrain as T, robot as R, fx, tree as TR
from .shots import FPS_, integrate, key_robot, _target_lerp

AH = R.AH


def curve(table, f):
    """Smoothly interpolated value from [(frame, value), ...]."""
    if f <= table[0][0]:
        return table[0][1]
    for (f0, v0), (f1, v1) in zip(table[:-1], table[1:]):
        if f <= f1:
            return lerp(v0, v1, smoothstep(f0, f1, f))
    return table[-1][1]


def cam_rig(cam, f, wps, rp, fstop=None, shake_amp=0.006, seed=1, focus_off=0.0, extra_shake=0.0):
    """wps = [(frame, rel_pos, rel_target, lens), ...] -> keyed camera relative to the moving subject point rp."""
    fr = [w[0] for w in wps]
    i = 0
    while i < len(wps) - 2 and f > fr[i + 1]:
        i += 1
    t = clamp((f - fr[i]) / max(1, fr[i + 1] - fr[i]))
    te = smoothstep(0, 1, t) * 0.6 + t * 0.4
    P = [Vector(w[1]) for w in wps]
    G = [Vector(w[2]) for w in wps]
    k = lambda arr: catmull([a for a in arr], (i + te) / (len(arr) - 1))
    p = Vector(k(P)) + rp
    g = Vector(k(G)) + rp
    lens = lerp(wps[i][3], wps[i + 1][3], te)
    p = p + shake(f, shake_amp + extra_shake, 0.7, seed) + shake(f, shake_amp * 0.6, 1.9, seed + 3)
    g = g + shake(f, shake_amp * 0.7, 0.5, seed + 5)
    cam.key(f, p, g, lens=lens, focus=max(0.2, (g - p).length + focus_off), fstop=fstop)
    return p, g


def fill_light(cam, size=2.0, energy=260.0, color=(1.0, 0.78, 0.55), off=(0.2, 0, 0)):
    fill = sky.area_light('fill', (0, 0, 0), (0, 1, 0), size, energy, color)
    fill.parent = cam.obj
    fill.location = off
    fill.rotation_euler = (0, 0, 0)
    return fill


# =========================================================================== SHOT 3 — the storm, the highway, the leap
def highway_world(sc, gap):
    sky.make_sky(sc, elev=6.0, rot=10, sun_strength=6.0, sky_strength=0.9, sun_color=(1.0, 0.55, 0.25), air=1.2, dust=5.0,
                 clouds=0.85, cloud_color=(0.95, 0.55, 0.28), cloud_dark=(0.06, 0.04, 0.035), cloud_scale=1.8)
    M_sand, M_conc, M_asph, M_rust = mats.sand(), mats.concrete(), mats.asphalt(), mats.rust_metal()
    fn = T.dune_fn(seed=3.0, amp=2.6)
    T.heightfield('ground', 0, 40, 160, 210, 160, 210, fn, M_sand)
    gp = lambda x, y: abs(x) < 70 and y > -30
    nr = lambda x, y: abs(x) < 125 and -40 < y < 190
    T.skyline((-135, 90), (60, 150), 22, 11, M_conc, hmin=28, hmax=100, gap=gp, near=nr)
    T.skyline((135, 90), (60, 150), 22, 23, M_conc, hmin=28, hmax=100, gap=gp, near=nr)
    T.skyline((0, 300), (200, 20), 16, 31, M_conc, hmin=40, hmax=130, gap=lambda x, y: abs(x) < 10, lod_far=2)
    rb = random.Random(19)
    for i in range(18):
        side = -1 if i % 2 else 1
        T.building(f'low{i}', rb.uniform(9, 20), rb.uniform(9, 18), rb.uniform(12, 30), M_conc, (side * rb.uniform(16, 50), rb.uniform(-60, 140), -1.5), 700 + i, tilt=0.04, ruin=0.85, rot=rb.uniform(-0.2, 0.2), lod=0)
    T.highway('hw', -120, 150, 12.0, 7.0, gap=gap, mats_={'asphalt': M_asph, 'concrete': M_conc, 'rust': M_rust}, pillar_every=18.0)
    CM = T.make_car_mats(5)
    rnd = random.Random(14)
    for i, (x, y, yaw) in enumerate([(-3.6, -60, 0.1), (3.5, -40, -0.2), (-3.4, -10, 3.3), (3.6, 12, 0.3), (-4.0, 18, 0.2), (3.3, 64, 0.1), (-3.5, 80, 3.0), (3.7, 100, -0.1),
                                     (-4.1, 33.5, 0.04), (3.8, 36.5, 0.10)]):
        T.car(f'car{i}', CM, (x, y, 7.0), yaw, rnd, sink=0.0, pitch=rnd.uniform(-0.03, 0.03), roll=rnd.uniform(-0.04, 0.04), covered=(i in (5, 9)))
    T.scatter_rocks((-20, -30, 20, 120), 30, mats.rock(), seed=7, zfn=fn, rmin=0.2, rmax=1.4, avoid=lambda x, y: abs(x) < 8)
    return fn


def shot3(sc):
    n = 96
    G0, G1 = 40.0, 43.4
    highway_world(sc, (G0, G1))
    bot = R.Robot('Bot', arm='intact')
    bot.add_scarf()
    ZD = 7.0
    F0, F1 = 46, 77
    v_run, v_air = 2.6, 3.0
    yL = G0 - 0.30
    yLand = yL + v_air * (F1 - F0) / 24.0
    gv = 6.0
    vz = gv * ((F1 - F0) / 24.0) / 2
    y_of = lambda f: (yL + v_run * (f - F0) / 24.0) if f <= F0 else ((yL + v_air * (f - F0) / 24.0) if f < F1 else (yLand + v_run * (f - F1) / 24.0))
    h_of = lambda f: (vz * ((f - F0) / 24.0) - 0.5 * gv * ((f - F0) / 24.0) ** 2) if F0 < f < F1 else 0.0
    deck = lambda x, y: ZD
    beta = R.GAITS['run']['beta']
    cad = R.speed_cad(v_run, 'run', 0.30)
    fA = -40
    trA = R.Track(fA, n, lambda f: (0.0, yL + v_run * (f - F0) / 24.0), None, lambda f: cad, ground=deck, ph0=(beta - cad * (F0 - (fA - 2)) / 24.0) % 1.0)
    fB = F0 - 2
    trB = R.Track(fB, n, lambda f: (0.0, yLand + v_run * (f - F1) / 24.0), None, lambda f: cad, ground=deck, ph0=(-cad * (F1 - (fB - 2)) / 24.0) % 1.0)

    def poseA(f):
        w = smoothstep(F0 - 7, F0, f)
        return R.gait_pose(trA, f, 'run', over={'pz': lerp(0.44, 0.395, w), 'lean': lerp(0.22, 0.34, w), 'chest': lerp(0.10, 0.2, w)})

    air = dict(pz=0.45, lean=0.26, chest=0.14, px=0.0, proll=0.0, pyaw=-0.1, twist=0.25,
               footL=(-0.105, 0.30, 0.16, 0.55, 0.0), footR=(0.105, -0.34, 0.32, -1.0, 0.0), toeL=-0.3, toeR=0.7,
               armL=(-0.9, 0.8, 0.5, 0.0), armR=(1.7, 0.9, 0.4, 0.0), head=(0.14, 0.0, 0.0), gripL=0.0, gripR=0.0)
    sq_t = [(F0 - 8, 1.0), (F0 - 1, 0.90), (F0 + 3, 1.13), (F0 + 10, 1.03), (F1 - 8, 1.02), (F1 - 1, 1.0), (F1 + 3, 0.84), (F1 + 9, 1.05), (F1 + 15, 1.0)]
    for f in range(-40, n + 1):
        if f <= F0:
            P = poseA(f)
        elif f < F1:
            wa = 1 - smoothstep(F0, F0 + 6, f)
            wb = smoothstep(F1 - 7, F1, f)
            P = R.lerp_pose(R.lerp_pose(air, poseA(f), wa), R.gait_pose(trB, f, 'run'), wb)
        else:
            P = R.gait_pose(trB, f, 'run')
        P['loc'] = (0.0, y_of(f), ZD + h_of(f))
        P['yaw'] = 0.0
        P['squash'] = curve(sq_t, f)
        air_w = smoothstep(F0 - 2, F0 + 4, f) * (1 - smoothstep(F1 - 5, F1, f))
        P['look'] = (0.0, 5.0, 0.4)
        P['look_share'] = 0.6
        P['eye'] = lerp(0.9, 1.0, air_w)
        P['lift'] = 0.25 * air_w
        P['pupil'] = lerp(0.2, 0.14, air_w)
        P['brow'] = lerp(-0.18, -0.1, air_w)
        P['ears'] = (lerp(-0.2, -0.6, air_w), lerp(-0.2, -0.6, air_w))
        P['wind'] = 1.6
        P['seed_glow'] = 14 + 3 * air_w
        P['seed_light'] = 22
        P['eye_glow'] = 6.0
        bot.key_pose(f, P)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0.1, 1.0, 0.15), wind_speed=9.0)
    cam = Cam(sc, fstop=2.2)
    wps = [(1, (-2.6, -1.2, 0.45), (0, 0.3, 0.45), 26), (24, (-2.3, 0.6, 0.35), (0, 0.5, 0.5), 28),
           (42, (-2.3, -0.1, 0.18), (0, 0.9, 0.55), 22), (54, (-3.2, 0.9, 0.0), (0, 0.6, 0.5), 21),
           (66, (-2.6, 2.2, 0.05), (0, 0.4, 0.45), 24), (74, (1.1, 2.6, 0.55), (0, 0.3, 0.88), 20),
           (86, (1.5, -1.9, 0.6), (0, 0.9, 0.62), 26), (96, (1.6, -4.4, 1.1), (0, 2.0, 0.6), 38)]
    for f in range(1, n + 1):
        rp = Vector((0.0, y_of(f), ZD + h_of(f) * 0.8))
        cam_rig(cam, f, wps, rp, shake_amp=0.012, seed=3, extra_shake=0.05 * max(0, 1 - abs(f - F0) / 5.0) + 0.04 * max(0, 1 - abs(f - F1) / 5.0))
    fill_light(cam, 2.4, 300.0)
    fx.debris(46, (-8, -30, ZD + 0.2), (8, 60, ZD + 6), (0, 17, 1.0), 1, n, seed=5)
    fx.dust_wall(0, -110, 900, 150, n=6, depth=120, color=(0.45, 0.22, 0.10), density=1.0, drift=(0, 16), f0=1, f1=n, z0=-10)
    return n


# =========================================================================== hill world (shots 4-7)
SUMMIT = (0.0, 86.0)
HOLE = (0.0, 86.36)


def hill_fn():
    return T.dune_fn(seed=5.0, amp=2.2, hill=(0, 85, 48, 16.0), flat=(SUMMIT[0], SUMMIT[1], 7.0, 16.6))


def hill_world(sc, stage, rkey=None, meadow=False, sky_over=None):
    S = dict(
        storm=dict(elev=6.0, rot=10, sun_strength=4.5, sky_strength=0.85, sun_color=(1.0, 0.55, 0.25), dust=6.0, clouds=0.95, cloud_color=(0.9, 0.5, 0.25), cloud_dark=(0.05, 0.035, 0.03)),
        calm=dict(elev=5.0, rot=25, sun_strength=7.5, sky_strength=1.0, sun_color=(1.0, 0.6, 0.3), dust=3.0, clouds=0.45, cloud_color=(1.0, 0.62, 0.35), cloud_dark=(0.18, 0.11, 0.09)),
        rain=dict(elev=14.0, rot=20, sun_strength=0.8, sky_strength=0.30, sun_color=(0.75, 0.8, 0.9), dust=1.5, clouds=1.0, cloud_color=(0.42, 0.47, 0.53), cloud_dark=(0.06, 0.07, 0.085)),
        green=dict(elev=9.0, rot=30, sun_strength=8.0, sky_strength=1.1, sun_color=(1.0, 0.72, 0.42), dust=1.6, clouds=0.4, cloud_color=(1.0, 0.8, 0.6), cloud_dark=(0.3, 0.25, 0.25)),
    )[stage]
    if sky_over:
        S.update(sky_over)
    sk = sky.make_sky(sc, air=1.0, **S)
    fn = hill_fn()

    def gmask(mb, obj):
        sep = mb.n('ShaderNodeSeparateXYZ')
        mb.l(obj, sep.inputs['Vector'])
        dx = math_node(mb, 'SUBTRACT', sep.outputs['X'], HOLE[0])
        dy = math_node(mb, 'SUBTRACT', sep.outputs['Y'], HOLE[1])
        d = math_node(mb, 'POWER', math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', dx, dx), math_node(mb, 'MULTIPLY', dy, dy)), 0.5)
        nz = noise_tex(mb, 0.09, 4.0, 0.6, obj)
        d = math_node(mb, 'SUBTRACT', d, math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 14.0))
        rv = mb.n('ShaderNodeValue')
        rv.name = 'greenR'
        rv.outputs[0].default_value = {'storm': -50.0, 'calm': -50.0, 'rain': 0.0, 'green': 42.0}[stage]
        return maprange(mb, math_node(mb, 'SUBTRACT', d, rv.outputs[0]), 3.0, -3.0, 0.0, 1.0)

    wet = {'storm': 0.0, 'calm': 0.0, 'rain': 0.8, 'green': 0.15}[stage]
    M_sand = mats.sand(wet=wet, green=gmask, meadow=meadow)
    edge = lambda x, y: max(abs(x) / 50.0, abs(y - 70) / 50.0)

    def gfn(x, y):
        e = edge(x, y)
        near = fn(x, y) * (1.0 - smoothstep(0.62, 0.98, e))
        far = smoothstep(1.1, 9.0, e) * 30.0 * T.fbm(x / 420.0, y / 420.0, 4.0, 4)
        return near + far

    xs = T.stretch_axis(0.0, 50.0, 286)
    ys = T.stretch_axis(70.0, 50.0, 286)
    T.heightfield_nu('ground', xs, ys, gfn, M_sand)
    hill_world.gfn = gfn
    M_conc = mats.concrete(windows=True)
    gp = lambda x, y: False
    T.skyline((0, -160), (180, 30), 20, 41, M_conc, hmin=30, hmax=95)
    T.skyline((-160, -60), (30, 90), 8, 43, M_conc, hmin=25, hmax=80)
    T.scatter_rocks((-45, 15, 45, 125), 60, mats.rock(), seed=9, zfn=fn, rmin=0.15, rmax=1.3, avoid=lambda x, y: math.hypot(x - SUMMIT[0], y - SUMMIT[1]) < 6)
    return fn, sk, M_sand


# =========================================================================== SHOT 4 — the climb, the torn arm
def shot4(sc):
    n = 96
    fn, sk, _ = hill_world(sc, 'storm')
    bot = R.Robot('Bot', arm='tearable')
    bot.add_scarf()
    F_T = 52
    v_fn = lambda f: 0.72 * (1 - 0.82 * smoothstep(F_T - 2, F_T + 2, f) * (1 - smoothstep(F_T + 14, F_T + 34, f)))
    ypos = integrate(-46, n, v_fn, 38.0)
    cad_fn = lambda f: max(1.0, v_fn(f) * R.GAITS['trudge']['beta'] / 0.30)
    tr = R.Track(-40, n, lambda f: (0.0, ypos(f)), None, cad_fn, ground=fn)
    shock = lambda f: smoothstep(F_T, F_T + 4, f) * (1 - 0.7 * smoothstep(F_T + 24, F_T + 40, f))

    def extra(f, P):
        sh = shock(f)
        P['lean'] += 0.30
        P['chest'] += 0.06
        P.update(wind=2.0, seed_light=14, seed_glow=11, led=4.0)
        P['eye'] = lerp(0.5, 1.0, sh) if f > F_T else 0.5
        P['pupil'] = lerp(0.32, 0.12, sh)
        P['brow'] = lerp(0.1, 0.28, sh)
        P['ears'] = (lerp(0.9, 1.0, sh), lerp(0.9, 1.0, sh))
        P['eye_glow'] = lerp(2.8, 6.5, sh)
        if f >= F_T:
            P['look'] = (-0.4, 0.2, 0.9)
            P['look_share'] = 0.7 * smoothstep(F_T, F_T + 3, f) * (1 - smoothstep(F_T + 22, F_T + 36, f))
            P['handR'] = bot.torso_pt(P, (-0.24, 0.1, 0.30)) + Vector((0, 0, 0))
            P['handR_w'] = smoothstep(F_T + 2, F_T + 9, f) * (1 - smoothstep(F_T + 28, F_T + 40, f))
            P['gripR'] = 0.6
            P['pz'] = P['pz'] - 0.05 * sh
            P['lean'] = P['lean'] + 0.12 * sh
            P['squash'] = 1.0 - 0.09 * pulse(f, F_T, F_T + 10) + 0.05 * pulse(f, F_T + 8, F_T + 18)
        else:
            P['squash'] = 1.0
            P['look'] = None
            h = P['head']
            P['head'] = (h[0] - 0.1, h[1], h[2])

    for f in range(-40, n + 1):
        P = R.gait_pose(tr, f, 'trudge', over={'pz': 0.462, 'lean': 0.12, 'chest': 0.10})
        extra(f, P)
        bot.key_pose(f, P)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0.1, 1.0, 0.2), wind_speed=11.0)
    loc = bot.tear_arm(sc, F_T, kick=(-1.5, 3.6, 3.4), ground=fn, f_end=n)
    fx.sparks(loc, F_T, n=34, life=16, seed=2, speed=3.6, dir_bias=(0, 0.4, 0.8))
    cam = Cam(sc, fstop=2.0)
    wps = [(1, (-6.5, -12.0, 1.0), (0, 0.5, 0.5), 30), (30, (-3.6, -2.0, 0.40), (0, 0.2, 0.52), 32), (F_T, (-2.5, 0.7, 0.50), (0, 0.0, 0.52), 30),
           (72, (-2.0, 2.3, 0.55), (0, 0.1, 0.55), 34), (96, (-2.8, -3.2, 1.3), (0, 0.8, 0.6), 30)]
    for f in range(1, n + 1):
        rp = Vector((0.0, ypos(f), fn(0.0, ypos(f))))
        cam_rig(cam, f, wps, rp, shake_amp=0.012, seed=6, extra_shake=0.16 * max(0, 1 - abs(f - F_T - 1) / 8.0))
    fill_light(cam, 2.2, 240.0)
    z0 = fn(0, 50)
    fx.debris(70, (-14, 15, z0 - 1), (14, 40, z0 + 5), (0, 15, 1.5), 1, n, seed=8)
    return n


def pulse(f, a, b):
    m = (a + b) / 2
    return smoothstep(a, m, f) * (1 - smoothstep(m, b, f))


# =========================================================================== SHOT 5 — planting the seed, the light passes on
def shot5(sc):
    n = 96
    fn, sk, M_sand = hill_world(sc, 'calm')
    zg = fn(*SUMMIT)
    bot = R.Robot('Bot', arm='torn')
    bot.add_scarf()
    LOC = (SUMMIT[0], SUMMIT[1], zg)
    hole = Vector((HOLE[0] - SUMMIT[0], HOLE[1] - SUMMIT[1], 0.0))      # root-local
    base = dict(loc=LOC, yaw=0.0, footL=(-0.12, -0.02, AH, 0.0, 0.0), footR=(0.12, 0.04, AH, 0.0, 0.0), armL=(0.35, 0.15, 0.5, 0.0), wind=0.5)
    F_TAKE, F_REL, F_SEED = 38, 58, 58
    # materials/objects for the seed hand-off
    seed_g_mat = mats.seed_glow('seedg', (1.0, 0.62, 0.18), 14.0)
    seed_g = TR_sphere('seed_ground', 0.036, seed_g_mat, (HOLE[0], HOLE[1], zg + 0.02), (0.82, 0.8, 1.15))
    seed_l = sky.point_light('seed_l', (HOLE[0], HOLE[1] - 0.04, zg + 0.09), 0.0, (1.0, 0.62, 0.22), 0.03)
    mound = TR_sphere('mound', 0.13, M_sand, (HOLE[0], HOLE[1], zg - 0.015), (1.0, 0.8, 0.38))
    mound.scale = (0.001,) * 3
    kf(mound, 'scale', 62)
    mound.scale = (1.0, 0.8, 0.38)
    kf(mound, 'scale', 76)
    fx.vis(seed_g, 1, False)
    fx.vis(seed_g, F_SEED, True)
    kf_light(seed_l, [(1, 0), (F_SEED - 1, 0), (F_SEED + 2, 32), (F_SEED + 10, 22), (68, 9), (78, 3.5), (96, 3.0)])
    fx.vis(bot.hand_seed, 1, False)
    fx.vis(bot.hand_seed, F_TAKE, True)
    fx.vis(bot.hand_seed, F_REL, False)
    fx.vis(bot.seed, 1, True)
    fx.vis(bot.seed, F_TAKE, False)
    for f in range(-40, n + 1):
        P = dict(base)
        pw = smoothstep(80, 96, f)
        P['pz'] = lerp(0.30, 0.22, pw)
        P['lean'] = lerp(0.40, 0.55, pw)
        P['chest'] = 0.1
        # hand path
        if f < 30:
            ph = f * 0.7
            hand = Vector((0.07, 0.27 + 0.07 * math.sin(ph), 0.07 + 0.05 * (0.5 - 0.5 * math.cos(ph))))
        elif f < F_TAKE + 2:
            a = smoothstep(30, F_TAKE, f)
            ch = bot.torso_pt(P, (0.0, 0.17, 0.17))
            hand = Vector((0.07, 0.30, 0.07)) * (1 - a) + ch * a
        elif f < F_REL:
            a = smoothstep(F_TAKE + 2, F_REL, f)
            ch = bot.torso_pt(P, (0.0, 0.17, 0.17))
            tg = Vector((hole.x, hole.y, 0.09))
            hand = ch * (1 - a) + tg * a + Vector((0, 0, 0.07 * math.sin(a * math.pi)))
        elif f < 62:
            hand = Vector((hole.x, hole.y, 0.09)) + Vector((0, 0.05, 0.06)) * smoothstep(F_REL, 62, f)
        elif f < 78:
            ph = (f - 62) * 0.75
            hand = Vector((0.05 * math.sin(ph) + 0.0, hole.y + 0.0, 0.09 + 0.01 * math.cos(ph * 2)))
        else:
            hand = Vector((0.10, 0.20, 0.10))
        P['handR'] = hand
        P['handR_w'] = 1.0 - smoothstep(80, 90, f)
        P['armR'] = (0.5, 0.2, 0.6, 0.0)
        P['gripR'] = 0.2 if f < F_TAKE else (0.85 if f < F_REL else 0.1)
        # face
        sc_ = smoothstep(80, 94, f)
        P['eye'] = 1.0 - sc_ * 0.97
        P['pupil'] = lerp(0.3, 0.5, sc_)
        P['eye_glow'] = 3.8 * (1 - smoothstep(82, 96, f))
        P['led'] = 3.0 * (1 - smoothstep(84, 96, f))
        P['ears'] = (lerp(0.2, 1.1, sc_), lerp(0.2, 1.1, sc_))
        P['look'] = (hole.x, hole.y, 0.05)
        P['look_share'] = 0.8 * (1 - sc_)
        h = (-0.5 * sc_, 0.0, 0.0)
        P['head'] = h
        P['seed_glow'] = 12 if f < F_TAKE - 4 else lerp(12, 0.3, smoothstep(F_TAKE - 4, F_TAKE + 2, f))
        P['seed_light'] = 18 if f < F_TAKE - 4 else lerp(18, 0.5, smoothstep(F_TAKE - 4, F_TAKE + 2, f))
        P['blink'] = f < 78
        bot.key_pose(f, P)
        fx.key_value(bot.M['seed_hand'], 'strength', f, 14.0 + 5 * math.sin(f * 0.6))
        fx.key_value(seed_g_mat, 'strength', f, 16.0 + 4 * math.sin(f * 0.5) if f < 62 else lerp(16, 4, smoothstep(62, 80, f)))
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0.1, 1.0, 0.1), wind_speed=lambda f: 2.5 - 1.8 * smoothstep(70, 92, f))
    # light transfer: motes streaming from the chest to the soil
    rnd = random.Random(4)
    m_mat = emission_mat('mote', (1.0, 0.7, 0.3), 9.0)
    me = sphere_mesh('mote')
    me.materials.append(m_mat)
    chest = Vector(LOC) + bot.torso_pt(dict(base, pz=0.30, lean=0.40, chest=0.1), (0.0, 0.14, 0.17))
    tgt = Vector((HOLE[0], HOLE[1], zg + 0.05))
    for k in range(26):
        t0 = F_TAKE - 2 + k * 0.8
        o = obj_from_mesh(me, f'mote{k}', loc=chest)
        s = rnd.uniform(0.006, 0.014)
        mid = (chest + tgt) / 2 + Vector((rnd.uniform(-0.14, 0.14), rnd.uniform(-0.05, 0.12), rnd.uniform(0.1, 0.24)))
        pts = [chest, chest + Vector((0, 0.1, 0.1)), mid, tgt + Vector((0, 0, 0.03)), tgt]
        o.scale = (0.0001,) * 3
        kf(o, 'scale', int(t0) - 1)
        for fr in range(int(t0), int(t0) + 14):
            u = (fr - t0) / 13.0
            o.location = catmull(pts, clamp(u))
            o.scale = (s * math.sin(math.pi * clamp(u)) + 0.0001,) * 3
            kf(o, 'location', fr)
            kf(o, 'scale', fr)
    cam = Cam(sc, fstop=1.8)
    root = Vector(LOC)
    wps = [(1, (1.5, -1.6, 0.6), (0, 0.1, 0.42), 24), (30, (1.2, -0.95, 0.45), (0, 0.2, 0.32), 28), (48, (-1.0, 1.2, 0.42), (0, 0.30, 0.28), 30),
           (62, (-0.8, 1.0, 0.30), (0, 0.34, 0.20), 38), (80, (-1.1, 1.1, 0.42), (0, 0.1, 0.30), 30), (96, (-2.3, 2.5, 0.9), (0, 0.0, 0.45), 40)]
    for f in range(1, n + 1):
        cam_rig(cam, f, wps, root, shake_amp=0.004, seed=9)
    fill_light(cam, 1.2, 60.0, (1.0, 0.7, 0.45))
    return n


def TR_sphere(name, r, mat, loc, scale=(1, 1, 1)):
    from . import shapes as S
    return S.sphere(name, r, mat, loc=loc, scale=scale, cuts=8)


def sphere_mesh(name):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def kf_light(lobj, table):
    for f, e in table:
        lobj.data.energy = e
        lobj.data.keyframe_insert('energy', frame=f)


# =========================================================================== SIT pose (shots 6, 7)
def sit_pose(loc, yaw=0.0, droop=1.0):
    return dict(loc=loc, yaw=yaw, pz=0.118, lean=-0.12, chest=-0.1, footL=(-0.12, 0.30, AH - 0.004, 0.12, 0.12), footR=(0.12, 0.28, AH - 0.004, 0.12, -0.12),
                armL=(0.55, 0.25, 0.7, 0.0), armR=(0.5, 0.3, 0.8, 0.0), head=(-0.42 * droop, 0.15, 0.0), eye=0.0, ears=(1.1 * droop, 1.1 * droop), seed_glow=0.2, seed_light=0.3,
                eye_glow=0.0, led=0.0, wind=0.15, blink=False, gripL=0.2, gripR=0.2)


# =========================================================================== SHOT 6 — rain, the sprout, the tree
def shot6(sc):
    n = 108
    fn, sk, M_sand = hill_world(sc, 'rain')
    zg = fn(*SUMMIT)
    sun = sk['sun']
    # the sun breaks through at the end
    for f, e, c in ((1, 0.6, (0.75, 0.8, 0.9)), (62, 0.8, (0.8, 0.82, 0.9)), (84, 3.5, (1.0, 0.82, 0.55)), (108, 6.0, (1.0, 0.72, 0.4))):
        sun.data.energy = e
        sun.data.color = c
        sun.data.keyframe_insert('energy', frame=f)
        sun.data.keyframe_insert('color', frame=f)
    bgs = sk['bg'].inputs['Strength']
    for f, v in ((1, 0.30), (50, 0.42), (70, 0.70), (90, 0.85), (108, 0.9)):
        bgs.default_value = v
        bgs.keyframe_insert('default_value', frame=f)
    gr = M_sand.node_tree.nodes['greenR'].outputs[0]
    for f, v in ((1, -6.0), (30, -4.0), (62, 6.0), (108, 36.0)):
        gr.default_value = v
        gr.keyframe_insert('default_value', frame=f)
    bot = R.Robot('Bot', arm='torn')
    bot.add_scarf()
    rloc = (SUMMIT[0] - 1.05, SUMMIT[1] - 0.55, zg)
    P0 = sit_pose(rloc, yaw=-0.72)
    for f in range(-40, n + 1):
        P = dict(P0)
        P['wind'] = 0.25
        bot.key_pose(f, P)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0.2, 1.0, 0.0), wind_speed=lambda f: 3.0 + 4.0 * smoothstep(60, 108, f))
    M_bark, M_leaf = mats.bark(), mats.leaf(color=(0.10, 0.34, 0.05), tint2=(0.32, 0.5, 0.07))
    TR.sprout((HOLE[0], HOLE[1], zg), 6, 24, mats.leaf(color=(0.1, 0.3, 0.04)), M_leaf)
    td = TR.grow_tree((HOLE[0], HOLE[1], zg), 4, 6.2, 20, 86, M_bark, M_leaf, leaf_size=0.55, n_br=14)
    # flowers pop up as the green spreads
    fm = [mats.petal('p1', (1.0, 0.82, 0.2)), mats.petal('p2', (1.0, 0.95, 0.9)), mats.petal('p3', (0.95, 0.4, 0.5))]
    TR.flowers(90, (HOLE[0] - 9, HOLE[1] - 9, HOLE[0] + 9, HOLE[1] + 6), fn, lambda x, y: 0.7 if math.hypot(x - HOLE[0], y - HOLE[1]) > 1.2 else 0.0, 12, 60, 108, fm, M_leaf)
    cam = Cam(sc, fstop=2.0)
    base = Vector((HOLE[0], HOLE[1], zg))
    wps = [(1, (1.15, -2.0, 0.38), (-0.45, -0.5, 0.22), 30), (40, (1.5, -2.7, 0.75), (-0.3, -0.2, 0.7), 28), (80, (2.8, -5.2, 2.2), (-0.2, 0, 2.7), 26),
           (108, (3.9, -9.2, 3.0), (0, 0.0, 3.0), 24)]
    for f in range(1, n + 1):
        cam_rig(cam, f, wps, base, shake_amp=0.004, seed=11)
    fill_light(cam, 3.0, 90.0, (0.8, 0.85, 1.0))
    return n


# =========================================================================== SHOT 7 — the reveal
def shot7(sc):
    n = 108
    fn, sk, M_sand = hill_world(sc, 'green')
    zg = fn(*SUMMIT)
    bot = R.Robot('Bot', arm='torn')
    bot.add_scarf()
    rloc = (SUMMIT[0] - 1.05, SUMMIT[1] - 0.55, zg)
    F_L, F_OPEN = 80, 86
    hand_local = Vector((0.22, 0.24, 0.12))
    for f in range(-40, n + 1):
        P = sit_pose(rloc, yaw=-0.72)
        op = smoothstep(F_OPEN, F_OPEN + 16, f)
        P['eye'] = op
        P['pupil'] = lerp(0.5, 0.3, op)
        P['eye_glow'] = 3.8 * op
        P['led'] = 3.0 * op
        P['ears'] = (lerp(1.1, 0.0, op), lerp(1.1, -0.1, op))
        P['head'] = (lerp(-0.42, 0.02, smoothstep(F_OPEN + 4, F_OPEN + 22, f)), lerp(0.15, 0.5, op), 0.0)
        P['handR'] = hand_local
        P['handR_w'] = 1.0
        P['wind'] = 0.4
        P['blink'] = f > F_OPEN + 20
        P['seed_glow'] = 0.2
        bot.key_pose(f, P)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0.3, 1.0, 0.0), wind_speed=3.0)
    M_bark, M_leaf = mats.bark(), mats.leaf(color=(0.10, 0.34, 0.05), tint2=(0.32, 0.5, 0.07))
    TR.grow_tree((HOLE[0], HOLE[1], zg), 4, 6.2, -170, 86, M_bark, M_leaf, leaf_size=0.4, n_br=9)
    gm = lambda x, y: clamp(1.3 - math.hypot(x - HOLE[0], y - HOLE[1]) / 30.0) ** 0.7
    TR.grass('grass', (HOLE[0] - 34, HOLE[1] - 34, HOLE[0] + 34, HOLE[1] + 24), 52000, fn, gm, 3, TR.grass_mat())
    fm = [mats.petal('p1', (1.0, 0.82, 0.2)), mats.petal('p2', (1.0, 0.95, 0.9)), mats.petal('p3', (0.95, 0.4, 0.5))]
    TR.flowers(260, (HOLE[0] - 12, HOLE[1] - 12, HOLE[0] + 12, HOLE[1] + 8), fn, lambda x, y: 0.8 if math.hypot(x - HOLE[0], y - HOLE[1]) > 1.2 else 0.0, 5, -60, -10, fm, M_leaf)
    bf_m, body_m = TR.butterfly_mat(), mats.dark_metal('bfbody')
    cy_, sy_ = math.cos(-0.72), math.sin(-0.72)
    land = Vector(rloc) + Vector((cy_ * hand_local.x - sy_ * hand_local.y, sy_ * hand_local.x + cy_ * hand_local.y, hand_local.z + 0.035))
    for k, (seed, off) in enumerate(((1, 0.0), (2, 14.0))):
        root, wings = TR.butterfly(f'bf{k}', bf_m, body_m, scale=1.6 if k == 0 else 1.2)
        if k == 0:
            pts = [land + Vector((3.2, 3.5, 2.8)), land + Vector((1.8, 1.6, 1.5)), land + Vector((0.6, 1.1, 0.9)), land + Vector((-0.3, 0.5, 0.45)), land + Vector((0.15, 0.1, 0.12)), land]
            TR.fly(root, wings, pts, 1, F_L + 8, flap_hz=8.0, seed=seed, wobble=0.05, land_at=F_L)
            # after landing: stay (fold slowly)
            for f in range(F_L + 9, n + 1):
                root.location = land
                for h, sd in wings:
                    h.rotation_euler = (0, sd * (0.25 + 0.7 * max(0.0, math.sin(f * 0.22)) * (0.35 if f > F_L + 14 else 1.0)), 0)
                    kf(h, 'rotation_euler', f)
                kf(root, 'location', f)
                kf(root, 'rotation_euler', f)
        else:
            pts = [land + Vector((-4, 5, 3.8)), land + Vector((-2.6, 3.4, 2.4)), land + Vector((-1.2, 2.0, 1.6)), land + Vector((-2.2, 1.0, 2.2)), land + Vector((-3.5, 2.5, 3.0))]
            TR.fly(root, wings, pts, 1, n, flap_hz=7.0, seed=seed, wobble=0.07)
    cam = Cam(sc, fstop=2.0)
    base = Vector((HOLE[0], HOLE[1], zg))
    face = (-1.05, -0.91, 0.62)
    wps = [(1, (-22.0, -30.0, 13.0), (0, 0, 3.5), 26), (44, (-9.0, -12.0, 3.4), (-0.8, -0.4, 1.8), 28), (70, (-2.6, -2.4, 1.0), face, 40),
           (96, (-0.95, 0.05, 0.58), face, 62), (108, (-0.9, 0.0, 0.56), face, 72)]
    for f in range(1, n + 1):
        cam_rig(cam, f, wps, base, shake_amp=0.003, seed=13)
    fill_light(cam, 3.0, 120.0, (1.0, 0.8, 0.6))
    return n


from .shots import SHOTS  # noqa: E402
SHOTS.update({3: shot3, 4: shot4, 5: shot5, 6: shot6, 7: shot7})
