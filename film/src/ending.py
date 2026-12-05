"""Ending: shots 8, 9 and 10 are ONE continuous timeline (master frame T = local frame + F0[shot]); every shot rebuilds the same world and keys
the same functions of T, so the cuts between them are seamless: the sun, the tree, the robot's rust, the lanterns and the camera never jump.

  8  (T   1-120)  macro on the reflection in the robot's eye -> pull back and orbit, time-lapse (days race, tree grows, valley turns green, houses rise)
  9  (T 121-228)  crane up over the living valley, time slows, comes down again on the old robot at blue hour (lanterns, windows, swing, birds)
  10 (T 229-372)  the one-armed robot shakes open the child's drawing, looks at it, raises it; the world falls dark, only the paper is lit (-> end card)
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler

from .core import *
from . import mats, sky, terrain as T, robot as R, tree as TR, aging, living, paper as PP
from .shots import SHOTS
from .shots_b import hill_world, SUMMIT, HOLE, sit_pose, fill_light

F0 = {8: 0, 9: 120, 10: 228}
NF = {8: 120, 9: 108, 10: 144}
T_END = 372
PHI0 = 0.448                                   # = the last light of shot 7 (elev 9, rot 30)
PHI_END = 3.125 + 4 * math.pi                  # third sunset: blue hour
YAW = -0.72
RLOC_REL = (-1.05, -0.91)                      # robot root relative to the hole (as in shot 7)
HAND7 = Vector((0.22, 0.24, 0.12))
LAP = Vector((0.17, 0.23, 0.17))               # where the folded drawing rests (also where the hand takes it)


# --------------------------------------------------------------------------------------------------------- master clock
def _phi_curve():
    Ts = np.arange(0, 420, dtype=np.float64)
    rate = np.zeros_like(Ts)
    for i, t in enumerate(Ts):
        if t < 14:
            r = 0.006
        elif t < 34:
            r = lerp(0.006, 0.125, smoothstep(14, 34, t))
        elif t <= 120:
            r = 0.125
        elif t < 228:
            r = 0.125 * (0.5 + 0.5 * math.cos(math.pi * (t - 120) / 108)) ** 1.2
        else:
            r = 0.0
        rate[i] = r
    cum = np.cumsum(rate)
    cum = np.concatenate([[0.0], cum[:-1]])
    cum *= (PHI_END - PHI0) / cum[228]
    return Ts, cum


_TS, _CUM = _phi_curve()


def phi(t):
    return PHI0 + float(np.interp(min(max(t, 0), 400), _TS, _CUM))


def sun_state(t):
    ph = phi(t)
    elev_raw = 30.0 * math.sin(ph) - 4.0
    elev = max(elev_raw, -6.0)
    rot = 30.0 + 70.0 * (ph - PHI0)
    return elev_raw, elev, rot


def lit_amount(t):
    e, _, _ = sun_state(t)
    return 1.0 - smoothstep(-4.5, 2.5, e)


def tree_scale(t):
    return 1.0 + 1.15 * smoothstep(6, 150, t)


def green_radius(t):
    return 42.0 + 700.0 * smoothstep(0, 170, t)


def robot_age(t):
    return 0.03 + 0.90 * smoothstep(6, 175, t)


# --------------------------------------------------------------------------------------------------------- helpers
def to_local(loc, yaw, w):
    """world point -> robot root-local"""
    d = Vector(w) - Vector(loc)
    c, s = math.cos(-yaw), math.sin(-yaw)
    return Vector((c * d.x - s * d.y, s * d.x + c * d.y, d.z))


def to_world(loc, yaw, p):
    c, s = math.cos(yaw), math.sin(yaw)
    p = Vector(p)
    return Vector((loc[0] + c * p.x - s * p.y, loc[1] + s * p.x + c * p.y, loc[2] + p.z))


def rot_local(yaw, v):
    c, s = math.cos(yaw), math.sin(yaw)
    return Vector((c * v.x - s * v.y, s * v.x + c * v.y, v.z))


# --------------------------------------------------------------------------------------------------------- the paper / hand script
def paper_script(T):
    """(openness a1, a2, pinch (u, v), hand local pos, paper roll/tilt, bow/sag/flutter amounts) as functions of the master clock."""
    a2 = lerp(math.pi, 0.30, smoothstep(246, 262, T))                      # flap swings open (fast, a shake)
    a1 = lerp(math.pi, 0.26, smoothstep(262, 281, T))                      # then the fold in half
    # hand: rests on the lap, picks, shakes, lifts
    rest = LAP
    up = Vector((0.13, 0.30, 0.44))
    show = Vector((0.11, 0.40, 0.52))
    lift = smoothstep(236, 250, T)
    h = rest.lerp(up, lift).lerp(show, smoothstep(286, 318, T))
    shake = smoothstep(244, 250, T) * (1 - smoothstep(262, 270, T))
    h = h + Vector((0.010 * math.sin(T * 1.9), 0.0, 0.020 * math.sin(T * 2.3 + 1.0))) * shake * 1.6
    pinch = (lerp(0.25, 0.5, smoothstep(290, 312, T)), 0.0)
    tilt = lerp(1.35, 0.12, smoothstep(236, 252, T)) + lerp(0.0, 0.16, smoothstep(290, 330, T))
    roll = 0.08 * math.sin(T * 0.21) * (1 - smoothstep(262, 300, T)) + 0.02 * math.sin(T * 0.53)
    wr = lerp(0.0022, 0.0011, smoothstep(262, 330, T))
    bow = lerp(0.0, 0.010, smoothstep(268, 300, T)) * (1 - 0.5 * smoothstep(330, 372, T))
    sag = lerp(0.0, 0.016, smoothstep(264, 296, T)) * (1 - smoothstep(318, 372, T))
    flut = 0.006 * math.sin(T * 0.9) * smoothstep(250, 258, T) * (1 - smoothstep(280, 340, T))
    return dict(a1=a1, a2=a2, pinch=pinch, hand=h, roll=roll, tilt=tilt, wr=wr, bow=bow, sag=sag, flutter=flut)


def paper_pose(rloc, yaw, S, shape_pts, pinch_idx, cam_pose=None, w_cam=0.0):
    """4x4 world matrix that puts the pinch vertex at the hand and orients the sheet to face the robot (and, at the end, the camera)."""
    # paper-local axes in robot-local space: x -> right, y -> up, normal -> back at the robot, then tilt (top leans to him) and roll
    base = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))                        # columns: X->(1,0,0), Y->(0,0,1), Z->(0,-1,0)
    Rt = Matrix.Rotation(-S['tilt'], 3, 'X') @ Matrix.Rotation(S['roll'], 3, 'Y')
    Rl = Rt @ base                                                           # paper -> robot-local
    Rz = Matrix.Rotation(yaw, 3, 'Z')
    Rw = Rz @ Rl                                                             # paper -> world
    pin = Vector(shape_pts[pinch_idx])
    hand_w = to_world(rloc, yaw, S['hand'])
    M = Matrix.Translation(hand_w - Rw @ pin) @ Rw.to_4x4()
    if cam_pose is not None and w_cam > 0:
        M = _blend_mats(M, cam_pose, w_cam)
    return M


def _blend_mats(A, B, w):
    qa, qb = A.to_quaternion(), B.to_quaternion()
    q = qa.slerp(qb, w)
    t = A.to_translation().lerp(B.to_translation(), w)
    return Matrix.Translation(t) @ q.to_matrix().to_4x4()


# --------------------------------------------------------------------------------------------------------- the builder
def build_ending(sc, shot):
    f0, n = F0[shot], NF[shot]
    fn, sk, M_sand = hill_world(sc, 'green', meadow=True)
    gfn = hill_world.gfn
    zg = fn(*SUMMIT)
    base = Vector((HOLE[0], HOLE[1], zg))
    rloc = Vector((HOLE[0] + RLOC_REL[0], HOLE[1] + RLOC_REL[1], zg))
    yaw = YAW
    frames = list(range(-40, n + 3))
    FR = lambda f: f + f0                                                   # local -> master

    # ---- sun / sky / clouds ------------------------------------------------------------------------------------------
    sun = sk['sun']
    sky_nodes = sk['sky_nodes']
    bg = sk['bg'].inputs['Strength']
    cloud_z = sk['cloud_z'].inputs['Z'] if sk.get('cloud_z') is not None else None
    for f in range(1, n + 1):
        T_ = FR(f)
        e_raw, e, rot = sun_state(T_)
        for sn in sky_nodes:
            sn.sun_elevation = math.radians(e)
            sn.sun_rotation = math.radians(rot)
            sn.keyframe_insert('sun_elevation', frame=f)
            sn.keyframe_insert('sun_rotation', frame=f)
        d = sky.sun_dir(e_raw if e_raw > -6 else -6, rot)
        sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        sun.data.energy = 8.0 * smoothstep(-2.5, 3.5, e_raw) * (0.55 + 0.45 * smoothstep(0, 14, e_raw))
        k = smoothstep(2, 22, e_raw)
        sun.data.color = (1.0, lerp(0.52, 0.92, k), lerp(0.26, 0.80, k))
        kf(sun, 'rotation_euler', f)
        sun.data.keyframe_insert('energy', frame=f)
        sun.data.keyframe_insert('color', frame=f)
        bg.default_value = 1.1
        bg.keyframe_insert('default_value', frame=f)
        if cloud_z is not None:
            cloud_z.default_value = 3.0 + 0.020 * T_
            cloud_z.keyframe_insert('default_value', frame=f)
        s_day = smoothstep(-3, 8, e_raw)
        FRAME_EXTRA[f] = dict(
            sun=list(sky.sun_dir(e_raw if e_raw > -6 else -6, rot)),
            fog_amb=[lerp(0.020, 0.060, s_day), lerp(0.028, 0.060, s_day), lerp(0.055, 0.035, s_day)],
            fog_sun=[0.12 * smoothstep(-1, 6, e_raw), 0.09 * smoothstep(-1, 6, e_raw), 0.04 * smoothstep(-1, 6, e_raw)],
            rays=smoothstep(-1.0, 5.0, e_raw))
    # ---- ground turns green (the whole valley) ------------------------------------------------------------------------
    gr = M_sand.node_tree.nodes['greenR'].outputs[0]
    for f in range(1, n + 1, 3):
        gr.default_value = green_radius(FR(f))
        gr.keyframe_insert('default_value', frame=f)

    # ---- the tree (same call as shot 7 -> identical at T = 0; grows with the root scale) ---------------------------------
    M_bark, M_leaf = mats.bark(), mats.leaf(color=(0.10, 0.34, 0.05), tint2=(0.32, 0.5, 0.07))
    td = TR.grow_tree((HOLE[0], HOLE[1], zg), 4, 6.2, -170, 86, M_bark, M_leaf, leaf_size=0.4, n_br=9)
    root = td['root']
    for f in range(1, n + 1, 2):
        s = tree_scale(FR(f))
        root.scale = (s, s, s)
        kf(root, 'scale', f)
    # the grass round the tree (as in shot 7) + flowers
    gm = lambda x, y: clamp(1.3 - math.hypot(x - HOLE[0], y - HOLE[1]) / 30.0) ** 0.7
    TR.grass('grass', (HOLE[0] - 34, HOLE[1] - 34, HOLE[0] + 34, HOLE[1] + 24), 52000, fn, gm, 3, TR.grass_mat())
    fm = [mats.petal('p1', (1.0, 0.82, 0.2)), mats.petal('p2', (1.0, 0.95, 0.9)), mats.petal('p3', (0.95, 0.4, 0.5))]
    TR.flowers(260, (HOLE[0] - 12, HOLE[1] - 12, HOLE[0] + 12, HOLE[1] + 8), fn, lambda x, y: 0.8 if math.hypot(x - HOLE[0], y - HOLE[1]) > 1.2 else 0.0, 5, -60, -10, fm, M_leaf)

    # ---- the living world: villages, copses, turbines ---------------------------------------------------------------------
    away = lambda x, y: math.hypot(x - SUMMIT[0], y - SUMMIT[1]) < 60                    # not on the hill
    face_hill = lambda x, y: math.atan2(SUMMIT[1] - y, SUMMIT[0] - x) + math.pi / 2
    living.village((75, 150), 22, 42, gfn, 21, f0, n, grow=(8, 92), avoid=away, yaw_to=face_hill)
    living.village((-70, 170), 15, 36, gfn, 22, f0, n, grow=(14, 100), avoid=away, yaw_to=face_hill)
    living.village((118, 78), 11, 26, gfn, 23, f0, n, grow=(20, 96), avoid=away, yaw_to=face_hill)
    living.village((-100, 72), 9, 26, gfn, 24, f0, n, grow=(26, 100), avoid=away, yaw_to=face_hill)
    for i, c in enumerate(((20, 150), (-20, 130), (100, 120), (-60, 100), (60, 190), (-30, 200), (140, 150), (-120, 130))):
        living.copse(c, 22, 30, gfn, 40 + i, f0, n, grow=(0, 80), avoid=away)
    living.copse((0, 40), 40, 28, gfn, 60, f0, n, grow=(6, 70), avoid=lambda x, y: math.hypot(x - SUMMIT[0], y - SUMMIT[1]) < 40)
    for i, (x, y) in enumerate(((150, 250), (200, 290), (255, 320), (-150, 250), (-210, 300), (30, 380))):
        living.turbine(f'tur{i}', (x, y, gfn(x, y)), 62, 34, f0, n, 30 + 9 * i, rpm_hz=0.30 + 0.03 * (i % 3), yaw=math.radians(20 + 7 * i))
    living.flock((HOLE[0] + 5, HOLE[1] + 4), 24, 16, f0, n, seed=2)
    # lights: windows follow the day cycle, lanterns come on at dusk in shot 9-10
    for f in range(1, n + 1):
        living.set_lit(f, lit_amount(FR(f)))
    swing_root = living.swing('swing', (HOLE[0] + 3.2, HOLE[1] - 3.0, zg), 0.6, f0, n, height=2.5)
    lan = []
    for (p0, p1, sag) in (((HOLE[0] + 3.2 + 0.7, HOLE[1] - 3.0 - 0.4, zg + 2.6), (HOLE[0] + 0.55, HOLE[1] - 0.35, zg + 2.3), 0.7),
                          ((HOLE[0] + 3.2 - 0.7, HOLE[1] - 3.0 + 0.4, zg + 2.6), (HOLE[0] - 2.8, HOLE[1] - 2.2, zg + 2.2), 0.8),
                          ((HOLE[0] - 2.8, HOLE[1] - 2.2, zg + 2.2), (HOLE[0] + 0.5, HOLE[1] + 0.4, zg + 2.5), 0.7)):
        lan += living.string_lights('str', p0, p1, sag, 9)
    living.lantern_mat()
    for f in range(1, n + 1):
        T_ = FR(f)
        v = 1.0 * smoothstep(150, 200, T_) * (1.0 - 0.9 * smoothstep(340, 368, T_))
        living.key_lanterns([(f, v)])

    # ---- robot ---------------------------------------------------------------------------------------------------------
    bot = R.Robot('Bot', arm='torn')
    bot.add_scarf()
    socks = aging.age_materials([bot.M[k] for k in ('paint', 'dark', 'brass', 'rust')])
    for f in range(1, n + 1, 2):
        aging.key_values(socks, [(f, robot_age(FR(f)))])
    paper = PP.Paper('Drawing')
    paper.vals['yellow'].default_value = 0.55
    paper.vals['dust'].default_value = 0.12
    cam_state = {}
    S_pose = {}

    def pose_at(f):
        T_ = FR(f)
        P = sit_pose(tuple(rloc), yaw=yaw)
        age = robot_age(T_)
        wake = smoothstep(-6, 4, T_)
        P['eye'] = 1.0 - 0.18 * smoothstep(300, 330, T_)
        P['pupil'] = 0.30
        P['eye_glow'] = lerp(3.8, 2.7, age) + 0.25 * math.sin(T_ * 0.31)
        P['led'] = 3.0 if age < 0.6 else 2.0 + 0.8 * math.sin(T_ * 0.2)
        P['ears'] = (lerp(0.0, 0.10, smoothstep(30, 120, T_)), lerp(-0.1, 0.05, smoothstep(30, 120, T_)))
        P['wind'] = 0.4
        P['blink'] = T_ > 12
        P['seed_glow'] = 0.2
        crown = to_local(rloc, yaw, base + Vector((0, 0, 4.6 * tree_scale(T_))))
        look_w = smoothstep(22, 70, T_) * (1 - smoothstep(228, 262, T_))
        P['look'] = crown
        P['look_share'] = 0.55 * look_w
        head = (lerp(-0.0, 0.10, smoothstep(30, 90, T_)), lerp(0.5, 0.35, smoothstep(30, 110, T_)), 0.0)
        # shake of the head down at the drawing while it unfolds, then up to meet it
        dn = smoothstep(244, 262, T_) * (1 - smoothstep(300, 326, T_))
        P['head'] = (head[0] - 0.22 * dn, head[1], head[2])
        if T_ >= 228:
            P['look'] = None
            P['look_share'] = 0.0
        # right hand: butterfly until 24, then to the lap where the drawing rests, then the paper script
        hl = HAND7
        if T_ > 24:
            hl = HAND7.lerp(LAP + Vector((0.0, 0.0, 0.03)), smoothstep(24, 40, T_))
        if T_ >= 232:
            S = paper_script(T_)
            hl = S['hand']
        P['handR'] = hl
        P['handR_w'] = 1.0
        P['gripR'] = 0.2 + 0.55 * smoothstep(34, 42, T_)
        return P

    for f in frames:
        bot.key_pose(f, pose_at(f))
    bot.key_scarf(sc, frames, wind_dir=(0.3, 1.0, 0.0), wind_speed=lambda f: 2.4 + 1.2 * math.sin(f * 0.08))

    # ---- butterfly on the hand (as in shot 7) until it flies off at 24 -----------------------------------------------------
    bf_m, body_m = TR.butterfly_mat(), mats.dark_metal('bfbody')
    land = to_world(rloc, yaw, HAND7 + Vector((0, 0, 0.035)))
    if f0 < 60:
        root_b, wings = TR.butterfly('bf', bf_m, body_m, scale=1.6)
        for f in range(1, min(n, 26) + 1):
            root_b.location = land
            for h, sd in wings:
                h.rotation_euler = (0, sd * (0.25 + 0.2 * max(0.0, math.sin(f * 0.22))), 0)
                kf(h, 'rotation_euler', f)
            kf(root_b, 'location', f)
            kf(root_b, 'rotation_euler', f)
        pts = [land, land + Vector((0.2, 0.3, 0.5)), land + Vector((0.9, 0.9, 1.3)), land + Vector((2.2, 1.5, 2.6)), land + Vector((4.0, 2.8, 4.4))]
        TR.fly(root_b, wings, pts, 26, min(n, 90), flap_hz=8.0, seed=3, wobble=0.05)

    # ---- the drawing ------------------------------------------------------------------------------------------------------
    pinch_idx_cache = {}

    def idx_of(u, v):
        key = (round(u, 3), round(v, 3))
        if key not in pinch_idx_cache:
            pinch_idx_cache[key] = int(np.argmin((paper.U - u) ** 2 + (paper.V - v) ** 2))
        return pinch_idx_cache[key]

    cam = Cam(sc, fstop=3.0)
    paper_ctx = dict(rloc=rloc, yaw=yaw, bot=bot, cam=cam)

    def paper_frame(frame):
        T_ = FR(frame)
        S = paper_script(T_)
        shp = paper.shape(a1=S['a1'], a2=S['a2'], wr=S['wr'], bow=S['bow'], sag=S['sag'], flutter=S['flutter'], ph=T_ * 0.6)
        pin = idx_of(*S['pinch'])
        Mp = paper_pose(rloc, yaw, S, shp, pin)
        # at the very end the sheet comes to rest square in front of the camera
        wc = smoothstep(338, 366, T_)
        if wc > 0:
            Mc = paper_ctx['cam_target_pose'](T_)
            Mp = _blend_mats(Mp, Mc, wc)
        return dict(a1=S['a1'], a2=S['a2'], wr=S['wr'] * (1 - 0.4 * wc), bow=S['bow'] * (1 - wc), sag=S['sag'] * (1 - wc), flutter=S['flutter'], ph=T_ * 0.6,
                    pose=Mp)

    # ---- camera ---------------------------------------------------------------------------------------------------------------
    # robot-local frame at the eye (measured once from the shot-8 pose at T=1; constant for the whole ending)
    E = to_world(rloc, yaw, Vector((-0.0408, -0.0381, 0.6300)))
    Fw = rot_local(yaw, Vector((-0.4794, 0.8564, 0.1915))).normalized()
    Zw = Vector((0, 0, 1))
    Rw_ = Fw.cross(Zw).normalized()
    paper_ctx['E'] = (E, Fw, Rw_)

    def sph(az, d, el):
        az, el = math.radians(az), math.radians(el)
        return E + d * (math.cos(el) * (math.cos(az) * Fw + math.sin(az) * Rw_) + math.sin(el) * Zw)

    def lerp_tab(tab, T_):
        return curve(tab, T_) if False else _curve(tab, T_)

    # camera script: (T, az, d, el, lens, fstop, aim_blend)
    tab = [(0, None), ]
    s7_pos = base + Vector((-0.9, 0.0, 0.56))
    s7_tgt = base + Vector((-1.05, -0.91, 0.62))

    def cam_at(T_):
        crown = base + Vector((0, 0, 3.4 * tree_scale(T_)))
        if shot == 8 and T_ < 12:
            k = smoothstep(0, 12, T_)
            p0, p1 = s7_pos, sph(-8, 0.30, 2)
            p = p0.lerp(p1, k)
            g = s7_tgt.lerp(E, k)
            return p, g, lerp(72, 100, k), lerp(2.0, 12.0, k)
        if T_ <= 26:
            wob = Vector((0.004 * math.sin(T_ * 0.4), 0, 0.003 * math.sin(T_ * 0.33)))
            return sph(-8 + 4 * smoothstep(12, 26, T_), 0.30 + 0.015 * (T_ - 12) / 14, 2) + wob, E, 100.0, 12.0
        def A0(T2):                                   # composition aim: robot (left) + trunk (right)
            return E.lerp(base + Vector((0, 0, 0.55 + 0.45 * tree_scale(T2))), 0.55)

        if T_ <= 120:
            # pull back and swing round the robot's LEFT side (away from the trunk): the cornea shrinks while its picture becomes the real background
            k = smoothstep(26, 120, T_)
            k2 = k * 0.7 + smoothstep(0, 1, k) * 0.3
            az = lerp(-4, -150, k2)
            d = lerp(0.31, 3.3, k2 ** 1.15)
            el = lerp(2, 9, k2)
            lens = lerp(100, 30, k2)
            aim = E.lerp(A0(T_), smoothstep(40, 120, T_))
            return sph(az, d, el), aim, lens, lerp(12.0, 3.2, smoothstep(26, 80, T_))
        if T_ <= 228:
            # crane: up and out over the valley, then back down to the old robot at blue hour (az continues from 210 = -150 deg)
            wps = [(120, 210, 3.3, 9, 30), (150, 196, 17.0, 26, 30), (178, 176, 24.0, 30, 26), (205, 126, 10.0, 14, 34), (228, 80, 3.8, 6, 40)]
            k = None
            for (t0, a0, d0, e0, l0), (t1, a1_, d1, e1, l1) in zip(wps[:-1], wps[1:]):
                if T_ <= t1:
                    u = smoothstep(t0, t1, T_) * 0.7 + (T_ - t0) / (t1 - t0) * 0.3
                    az, d, el, lens = lerp(a0, a1_, u), lerp(d0, d1, u), lerp(e0, e1, u), lerp(l0, l1, u)
                    break
            wide = smoothstep(125, 160, T_) * (1 - smoothstep(190, 226, T_))
            aim = A0(T_).lerp(E + Fw * 16 - Zw * 3.5 + Rw_ * 2.0, wide * 0.8).lerp(base + Vector((0, 0, 1.2)), (1 - wide) * 0.0)
            if T_ > 190:
                aim = aim.lerp(E, smoothstep(190, 228, T_))
            return sph(az, d, el), aim, lens, 3.2
        # shot 10: front-left on the hands -> arc to behind-right over the shoulder -> push in on the paper
        if T_ <= 372:
            pts = [(228, 80, 3.8, 6, 40), (238, 82, 1.45, 6, 52), (262, 95, 1.35, 8, 52), (300, 140, 1.5, 8, 48), (330, 162, 1.25, 7, 46)]
            az, d, el, lens = 162, 1.25, 7, 46
            for (t0, a0, d0, e0, l0), (t1, a1_, d1, e1, l1) in zip(pts[:-1], pts[1:]):
                if T_ <= t1:
                    u = smoothstep(t0, t1, T_) * 0.75 + (T_ - t0) / (t1 - t0) * 0.25
                    az, d, el, lens = lerp(a0, a1_, u), lerp(d0, d1, u), lerp(e0, e1, u), lerp(l0, l1, u)
                    break
            S = paper_script(T_)
            ph_ = to_world(rloc, yaw, S['hand'] + Vector((0, 0.0, 0.10)))
            aim = E.lerp(ph_, smoothstep(250, 300, T_) * 0.8)
            return sph(az, d, el), aim, lens, 3.2

    # final pose of the sheet in front of the camera, and the camera push-in that fills the frame
    def push(T_):
        return smoothstep(330, 372, T_)

    def cam_final(T_):
        S = paper_script(T_)
        Mh = Matrix.Identity(4)
        return None

    paper_ctx['cam_target_pose'] = lambda T_: _final_paper_pose(paper_ctx, cam_at, T_)

    for f in range(1, n + 1):
        T_ = FR(f)
        p, g, lens, fst = cam_at(T_)
        if T_ > 330:
            u = push(T_)
            # push towards the paper: the aim point becomes the sheet centre, the camera comes straight on and the lens tightens
            Mc = _final_paper_pose(paper_ctx, cam_at, T_)
            ctr = Mc @ Vector((0, 0, 0))
            nrm = (Mc.to_3x3() @ Vector((0, 0, 1))).normalized()
            p_end = ctr + nrm * 0.80
            p = p.lerp(p_end, u)
            g = g.lerp(ctr, u)
            lens = lerp(lens, 50.0, u)
        foc = (g - p).length
        cam.key(f, p, g, lens=lens, focus=foc, fstop=fst)
    cam.data.dof.use_dof = True
    fill = fill_light(cam, 2.5, 60.0, (1.0, 0.82, 0.62))
    fill.visible_glossy = False            # lights the face but never shows up as a white slab in the eye
    for f in range(1, n + 1):
        T_ = FR(f)
        fill.data.energy = (260.0 * (1 - smoothstep(26, 70, T_)) + 25.0) if T_ < 228 else 30.0
        fill.data.keyframe_insert('energy', frame=f)

    paper.animate(paper_frame)
    return dict(paper=paper, bot=bot, cam=cam, E=E, Fw=Fw, Rw=Rw_, base=base, sky=sk)


def _final_paper_pose(ctx, cam_at, T_):
    """Where the sheet ends up: square to the final camera, 0.8 m in front of it, upright."""
    p, g, lens, _ = cam_at(min(T_, 330))
    E, Fw, Rw_ = ctx['E']
    S = paper_script(330)
    hand_w = to_world(ctx['rloc'], ctx['yaw'], S['hand'])
    d = (g - p).normalized()
    # sheet normal faces the camera, up = world z projected
    n_ = -d
    up = Vector((0, 0, 1)) - n_ * Vector((0, 0, 1)).dot(n_)
    up.normalize()
    right = up.cross(n_).normalized()
    Rm = Matrix((right, up, n_)).transposed()
    ctr = hand_w + Vector((0, 0, 0.12))
    return Matrix.Translation(ctr) @ Rm.to_4x4()


def _curve(tab, f):
    if f <= tab[0][0]:
        return tab[0][1]
    for (f0, v0), (f1, v1) in zip(tab[:-1], tab[1:]):
        if f <= f1:
            return lerp(v0, v1, smoothstep(f0, f1, f))
    return tab[-1][1]


def shot8(sc):
    build_ending(sc, 8)
    return NF[8]


def shot9(sc):
    build_ending(sc, 9)
    return NF[9]


def shot10(sc):
    build_ending(sc, 10)
    return NF[10]


SHOTS.update({8: shot8, 9: shot9, 10: shot10})
