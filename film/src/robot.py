"""The hero (v2): a small, weathered, one-eyed courier robot with a glowing seed in its chest and a red scarf.

* clean all-quad squircle shells, ball-joint housings with overlapping collars (no gaps when joints bend)
* mechanical eye: eyeball sphere with gaze, hex-blade iris + pupil dilation, spherical-shell eyelids, tilt (brows)
* drooping ears + whip antenna driven by damped springs (follow-through / overlap)
* every limb solved with analytic 2-bone IK; feet roll heel -> flat -> ball -> toe, world-planted (no skating)
* squash & stretch on a dedicated empty, automatic blinks, look-at with eye-leads-head lag
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, Euler, Matrix

from .core import (MB, empty, kf, link, math_node, maprange, mix_color, mix_shader, noise_tex, principled, texcoord, add_mod,
                   lerp, clamp, obj_from_mesh, smoothstep, ease_in_out)
from . import mats, shapes as S
from .sky import point_light

FPS = 24
# ---------------------------------------------------------------- dimensions (metres, robot local)
HIP_H = 0.485          # pelvis joint height, standing
HIP_X, HIP_DROP = 0.105, 0.045
THIGH, SHIN = 0.18, 0.21
UPPER, FORE = 0.15, 0.15
SH_X, SH_Z = 0.225, 0.30
AH = 0.058             # ankle height above the sole
HEEL, TOEJ, TOEJ_Z = 0.075, 0.07, 0.016       # ankle->heel (back), ankle->toe joint (fwd), toe joint above sole
HEAD_Z = 0.40
EYE_R = 0.062
EYE_C = (0.0, 0.085, 0.108)  # eye centre in head frame


# ---------------------------------------------------------------- IK
def ik2(S_, T, l1, l2, fwd, bend_sign):
    """Analytic 2-bone IK.  Returns (M_upper 3x3 in parent frame, bend angle about local X, reach ratio).
    The mid joint bulges away from `fwd` when bend_sign=+1 (elbow) and toward it when -1 (knee)."""
    d = T - S_
    D = d.length
    Dc = min(max(D, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-4)
    e = d / D if D > 1e-6 else Vector((0, 0, -1))
    w = fwd - e * fwd.dot(e)
    if w.length < 1e-5:
        w = Vector((1, 0, 0)).cross(e)
    w.normalize()
    al = math.acos(clamp((l1 * l1 + Dc * Dc - l2 * l2) / (2 * l1 * Dc), -1.0, 1.0))
    E = S_ + l1 * (math.cos(al) * e - bend_sign * math.sin(al) * w)
    d1 = (E - S_).normalized()
    d2 = (S_ + e * Dc - E).normalized()
    z_ = -d1
    y_ = fwd - z_ * fwd.dot(z_)
    y_.normalize()
    x_ = y_.cross(z_)
    M = Matrix(((x_.x, y_.x, z_.x), (x_.y, y_.y, z_.y), (x_.z, y_.z, z_.z)))
    d2l = M.transposed() @ d2
    return M, math.atan2(d2l.y, -d2l.z), D / (l1 + l2)


def rx(a):
    return Matrix.Rotation(a, 3, 'X')


class Spring:
    def __init__(self, k=60.0, c=4.0):
        self.x = self.v = 0.0
        self.k, self.c = k, c

    def step(self, drive, dt=1 / FPS, sub=6):
        h = dt / sub
        for _ in range(sub):
            a = -self.k * self.x - self.c * self.v + drive
            self.v += a * h
            self.x += self.v * h
        return self.x


# ---------------------------------------------------------------- eye material (iris + hex aperture on a sphere)
def eye_material():
    mb = MB('EyeBall')
    tc = texcoord(mb)
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(tc.outputs['Object'], sep.inputs['Vector'])
    X, Y, Z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    rr = math_node(mb, 'DIVIDE', math_node(mb, 'POWER', math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', X, X), math_node(mb, 'MULTIPLY', Z, Z)), 0.5), EYE_R)
    ang = math_node(mb, 'ARCTAN2', Z, X)
    front = maprange(mb, Y, 0.0, 0.015)
    # hexagonal aperture
    t = math_node(mb, 'SUBTRACT', math_node(mb, 'FLOORED_MODULO', math_node(mb, 'ADD', ang, math.pi), math.pi / 3), math.pi / 6)
    pv = mb.n('ShaderNodeValue')
    pv.outputs[0].default_value = 0.30
    pv.name = 'pupil'
    hexr = math_node(mb, 'DIVIDE', math_node(mb, 'MULTIPLY', pv.outputs[0], 0.866), math_node(mb, 'COSINE', t))
    rn = math_node(mb, 'DIVIDE', rr, hexr)
    pupil = maprange(mb, rn, 1.0, 1.06, 1.0, 0.0)
    # radial fibres (seamless: noise over direction + radius)
    rs = math_node(mb, 'MAXIMUM', math_node(mb, 'MULTIPLY', rr, EYE_R), 1e-4)
    comb = mb.n('ShaderNodeCombineXYZ')
    mb.l(math_node(mb, 'MULTIPLY', math_node(mb, 'DIVIDE', X, rs), 5.0), comb.inputs['X'])
    mb.l(math_node(mb, 'MULTIPLY', math_node(mb, 'DIVIDE', Z, rs), 5.0), comb.inputs['Y'])
    mb.l(math_node(mb, 'MULTIPLY', rr, 1.3), comb.inputs['Z'])
    fib = noise_tex(mb, 3.0, 5.0, 0.7, comb.outputs['Vector'])
    fibers = maprange(mb, fib.outputs['Fac'], 0.25, 0.75, 0.35, 1.0)
    # blade lines
    lines = maprange(mb, math_node(mb, 'ABSOLUTE', math_node(mb, 'SUBTRACT', math.pi / 6, math_node(mb, 'ABSOLUTE', t))), 0.0, 0.05, 0.35, 1.0)
    iris_in = maprange(mb, rr, 0.56, 0.50, 0.0, 1.0)
    rim = maprange(mb, rn, 1.0, 1.55, 1.0, 0.0)
    limb = maprange(mb, rr, 0.44, 0.52, 1.0, 0.45)
    bright = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', fibers, lines), limb)
    bright = math_node(mb, 'ADD', bright, math_node(mb, 'MULTIPLY', rim, 1.6))
    bright = math_node(mb, 'MULTIPLY', bright, math_node(mb, 'SUBTRACT', 1.0, pupil))
    mask = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', iris_in, front), math_node(mb, 'SUBTRACT', 1.0, pupil))
    em = mb.n('ShaderNodeEmission')
    col = mb.n('ShaderNodeRGB')
    col.outputs[0].default_value = (1.0, 0.50, 0.10, 1)
    col.name = 'color'
    hot = mix_color(mb, maprange(mb, rim, 0.3, 1.0), col.outputs[0], (1.0, 0.85, 0.5))
    mb.l(hot, em.inputs['Color'])
    sv = mb.n('ShaderNodeValue')
    sv.outputs[0].default_value = 3.5
    sv.name = 'strength'
    mb.l(math_node(mb, 'MULTIPLY', bright, sv.outputs[0]), em.inputs['Strength'])
    dark = principled(mb, **{'Base Color': (0.003, 0.003, 0.004, 1), 'Roughness': 0.06, 'Metallic': 0.0, 'Coat Weight': 1.0, 'Coat Roughness': 0.02})
    return mb.finish(mix_shader(mb, mask, dark.outputs['BSDF'], em.outputs['Emission']))


def led_material(name='LED'):
    mb = MB(name)
    em = mb.n('ShaderNodeEmission')
    col = mb.n('ShaderNodeRGB')
    col.outputs[0].default_value = (1.0, 0.45, 0.08, 1)
    col.name = 'color'
    mb.l(col.outputs[0], em.inputs['Color'])
    sv = mb.n('ShaderNodeValue')
    sv.outputs[0].default_value = 4.0
    sv.name = 'strength'
    mb.l(sv.outputs[0], em.inputs['Strength'])
    return mb.finish(em.outputs['Emission'])


class Robot:
    def __init__(self, name='Bot', arm='intact', scale=1.0, paint=(0.022, 0.115, 0.125)):
        self.name = name
        self.arm_state = arm
        M = self.M = {}
        M['paint'] = mats.robot_paint(name + '_paint', paint, dust=0.8, wear=1.35)
        M['dark'] = mats.dark_metal(name + '_dark')
        M['brass'] = mats.brass(name + '_brass')
        M['rubber'] = mats.rubber(name + '_rubber')
        M['rust'] = mats.rust_metal(name + '_rust')
        M['glass'] = mats.glass(name + '_glass', rough=0.02)
        M['seed'] = mats.seed_glow(name + '_seed', (1.0, 0.62, 0.18), 12.0)
        M['eye'] = eye_material()
        M['led'] = led_material(name + '_led')
        M['scarf'] = mats.cloth(name + '_scarf')
        M['scarf_tail'] = mats.cloth(name + '_scarftail', fray=True)
        self.J = {}
        self.root = empty(name + '_root', size=0.2)
        self.root.scale = (scale,) * 3
        self.scale = scale
        self.sq = self._j('sq', (0, 0, 0), self.root)
        self.pelvis = self._j('pelvis', (0, 0, HIP_H), self.sq)
        self._build_pelvis()
        self._build_torso()
        self._build_head()
        self._build_legs()
        self._build_arms()
        self._build_pack()
        self.scarf = None
        # animation state
        self._prev = {}
        self._pos_hist = []
        self.spr = {k: Spring(*v) for k, v in dict(ax=(110.0, 3.4), ay=(95.0, 3.0), a2x=(150.0, 3.5), a3x=(210.0, 3.8), a2y=(150.0, 3.5), a3y=(210.0, 3.8),
                                                    earL=(70.0, 4.2), earR=(64.0, 4.0), headx=(90.0, 12.0), heady=(90.0, 12.0), hp=(80.0, 14.0), hy=(80.0, 14.0)).items()}
        self._look = None
        self._rng = random.Random(11)
        self._blinks = []
        t = 30
        while t < 2400:
            self._blinks.append(t)
            t += self._rng.randint(52, 130)

    # -------------------------------------------------------------- builders
    def _j(self, name, loc, parent):
        e = empty(f'{self.name}_{name}', loc, parent=parent, size=0.04)
        self.J[name] = e
        return e

    def _build_pelvis(self):
        M = self.M
        p = self.pelvis
        S.squircle('pelvis_blk', (0.27, 0.20, 0.09), M['dark'], loc=(0, 0, -0.045), parent=p, p=3.4, cuts=14)
        S.squircle('pelvis_cover', (0.20, 0.205, 0.05), M['paint'], loc=(0, -0.002, -0.02), parent=p, p=3.6, cuts=12)
        S.bellows('waist', 0.082, 0.07, 5, 0.006, M['rubber'], loc=(0, 0, 0.012), parent=p)
        for sx in (-1, 1):
            S.tube('hip_bolt', 0.011, 0.011, 0.012, M['brass'], loc=(sx * 0.136, 0, -0.01), rot=(0, math.pi / 2, 0), parent=p, rr=0.003, segs=16)

    def _build_torso(self):
        M = self.M
        p = self.pelvis
        tor = self._j('torso', (0, 0, 0), p)
        dims = (0.30, 0.23, 0.30)
        S.squircle('torso_main', dims, M['paint'], loc=(0, 0, 0.19), parent=tor, p=3.1, cuts=24)
        S.band('torso_belt', dims, 3.1, -0.09, 0.04, M['dark'], loc=(0, 0, 0.19), parent=tor, lift=0.0045)
        S.band('torso_seam', dims, 3.1, 0.025, 0.006, M['dark'], loc=(0, 0, 0.19), parent=tor, lift=0.0025)
        S.squircle('yoke', (0.405, 0.205, 0.07), M['paint'], loc=(0, -0.005, 0.30), parent=tor, p=3.4, cuts=18)
        for sx in (-1, 1):
            S.sphere('shoulder_hsg', 0.056, M['dark'], loc=(sx * SH_X, 0, SH_Z), parent=tor, cuts=10)
            S.tube('sh_cap', 0.034, 0.034, 0.014, M['brass'], loc=(sx * (SH_X + 0.049), 0, SH_Z), rot=(0, math.pi / 2, 0), parent=tor, rr=0.004, segs=32)
            for k in range(6):
                a = k / 6 * math.tau
                S.tube('bolt', 0.0042, 0.0042, 0.006, M['dark'], loc=(sx * (SH_X + 0.056), math.cos(a) * 0.024, SH_Z + math.sin(a) * 0.024), rot=(0, math.pi / 2, 0), parent=tor, rr=0.0015, segs=6)
        # chest window
        cy = 0.1125
        S.torus('win_bezel', 0.083, 0.0125, M['brass'], loc=(0, cy, 0.17), rot=(math.pi / 2, 0, 0), parent=tor, nM=72, nm=16)
        S.torus('win_gasket', 0.072, 0.007, M['rubber'], loc=(0, cy + 0.004, 0.17), rot=(math.pi / 2, 0, 0), parent=tor, nM=72, nm=12)
        S.lathe('win_back', [(0.0, 0.0), (0.074, 0.0), (0.074, 0.012)], M['dark'], loc=(0, cy - 0.016, 0.17), rot=(-math.pi / 2, 0, 0), parent=tor, segs=48)
        S.sphere('win_glass', 0.074, M['glass'], loc=(0, cy + 0.003, 0.17), scale=(1.0, 0.26, 1.0), parent=tor, cuts=14)
        self.seed = S.sphere('seed', 0.043, M['seed'], loc=(0, cy - 0.016, 0.17), scale=(0.82, 0.8, 1.15), parent=tor, cuts=12)
        for i in range(10):
            a = i / 10 * math.tau
            S.tube('bolt', 0.0065, 0.0055, 0.011, M['brass'], loc=(math.cos(a) * 0.0985, cy + 0.002, 0.17 + math.sin(a) * 0.0985), rot=(math.pi / 2, 0, 0), parent=tor, rr=0.002, segs=10)
        self.seed_light = point_light(self.name + '_seedlight', (0, cy + 0.035, 0.17), 18.0, (1.0, 0.62, 0.22), 0.025, tor)
        self.seed_light.data.use_shadow = True
        # vents + side plates + panel details
        for i in range(5):
            S.squircle('vent', (0.11, 0.008, 0.007), M['dark'], loc=(0, 0.1135, 0.068 + i * 0.0125 - 0.0), parent=tor, p=6.0, cuts=4)
        S.squircle('plate_l', (0.062, 0.012, 0.11), M['rust'], loc=(-0.107, 0.1135, 0.17), parent=tor, p=5.0, cuts=8)
        S.squircle('plate_r', (0.05, 0.011, 0.07), M['dark'], loc=(0.112, 0.113, 0.21), parent=tor, p=5.0, cuts=8)
        for sx in (-1, 1):
            for k in range(2):
                S.tube('rivet', 0.0055, 0.005, 0.008, M['brass'], loc=(sx * 0.107, 0.12, 0.13 + k * 0.08), rot=(math.pi / 2, 0, 0), parent=tor, rr=0.002, segs=10)
        # neck: stalk + collar (telescoping)
        S.tube('neck_collar', 0.058, 0.052, 0.03, M['dark'], loc=(0, 0, 0.335), parent=tor, rr=0.006, segs=40)
        S.tube('neck_stalk', 0.030, 0.030, 0.09, M['brass'], loc=(0, 0, 0.375), parent=tor, rr=0.004, segs=32)
        # scarf wrap at the neck
        S.torus('scarf_wrap', 0.062, 0.027, M['scarf'], loc=(0, 0.004, 0.348), parent=tor, nM=60, nm=16, squash=0.8)
        S.sphere('scarf_knot', 0.034, M['scarf'], loc=(-0.058, 0.052, 0.335), parent=tor, scale=(1.1, 1, 0.9), cuts=8)

    def _build_head(self):
        M = self.M
        tor = self.J['torso']
        h = self._j('head', (0, 0, HEAD_Z), tor)
        dims = (0.30, 0.235, 0.215)
        S.squircle('head_shell', dims, M['paint'], loc=(0, 0, 0.108), parent=h, p=2.9, cuts=28)
        S.band('head_seam', dims, 2.9, 0.052, 0.006, M['dark'], loc=(0, 0, 0.108), parent=h, lift=0.0025)
        S.band('head_belt', dims, 2.9, -0.07, 0.022, M['dark'], loc=(0, 0, 0.108), parent=h, lift=0.0035)
        S.bellows('neck_boot', 0.052, 0.045, 3, 0.005, M['rubber'], loc=(0, 0, 0.012), parent=h)
        # visor panel + eye socket
        S.squircle('visor', (0.215, 0.02, 0.150), M['dark'], loc=(0, 0.1195, 0.108), parent=h, p=4.2, cuts=16)
        ec = self._j('eyec', EYE_C, h)
        S.torus('socket_gasket', 0.066, 0.0125, M['rubber'], loc=(0, 0.0445, 0.0), rot=(math.pi / 2, 0, 0), parent=ec, nM=72, nm=16)
        S.torus('socket_bezel', 0.0775, 0.0055, M['brass'], loc=(0, 0.0475, 0.0), rot=(math.pi / 2, 0, 0), parent=ec, nM=72, nm=12)
        for k in range(8):
            a = k / 8 * math.tau
            S.tube('socket_bolt', 0.004, 0.004, 0.006, M['dark'], loc=(math.cos(a) * 0.092, 0.0465, math.sin(a) * 0.092), rot=(math.pi / 2, 0, 0), parent=ec, rr=0.0015, segs=8)
        eye = self._j('eye', (0, 0, 0), ec)
        self.eyeball = S.sphere('eyeball', EYE_R, M['eye'], parent=eye, cuts=18)
        # cornea dome (specular catch-lights)
        dome = [(0.0, EYE_R * 1.025)] + [(EYE_R * 1.025 * math.sin(a), EYE_R * 1.025 * math.cos(a)) for a in [i / 10 * math.radians(62) for i in range(1, 11)]]
        S.lathe('cornea', dome, M['glass'], rot=(-math.pi / 2, 0, 0), parent=eye, segs=48)
        # eyelids: spherical shells that retract into the head
        Rl = EYE_R + 0.0105
        self.lid_top = self._j('lid_top', (0, 0, 0), ec)
        self.lid_bot = self._j('lid_bot', (0, 0, 0), ec)
        S.lid_cap('lid_t', Rl, 0.0045, math.radians(101), M['paint'], parent=self.lid_top, sign=1)
        S.lid_cap('lid_b', Rl, 0.0045, math.radians(92), M['paint'], parent=self.lid_bot, sign=-1)
        S.torus('lid_rim_t', Rl * math.sin(math.radians(101)), 0.0035, M['dark'], loc=(0, 0, Rl * math.cos(math.radians(101))), parent=self.lid_top, nM=64, nm=8)
        S.torus('lid_rim_b', Rl * math.sin(math.radians(92)), 0.0035, M['dark'], loc=(0, 0, -Rl * math.cos(math.radians(92))), parent=self.lid_bot, nM=64, nm=8)
        # status LED on the forehead
        self.led = S.sphere('led', 0.0075, M['led'], loc=(0.075, 0.075, 0.2), parent=h, cuts=4)
        # ears: hinged speaker cups
        for s, sx in (('L', -1), ('R', 1)):
            ej = self._j('ear' + s, (sx * 0.146, -0.005, 0.118), h)
            S.tube('ear_arm', 0.014, 0.014, 0.05, M['dark'], loc=(sx * 0.022, 0, 0), rot=(0, math.pi / 2, 0), parent=ej, rr=0.004, segs=20)
            S.tube('ear_cup', 0.057, 0.052, 0.034, M['paint'], loc=(sx * 0.052, 0, 0), rot=(0, math.pi / 2, 0), parent=ej, rr=0.009, segs=48)
            S.torus('ear_rim', 0.053, 0.0065, M['brass'], loc=(sx * 0.072, 0, 0), rot=(0, math.pi / 2, 0), parent=ej, nM=56, nm=10)
            S.lathe('ear_grille', [(0.0, -0.006)] + [(0.048 * i / 8, -0.006 + 0.006 * (i / 8) ** 2) for i in range(1, 9)], M['dark'], loc=(sx * 0.0715, 0, 0), rot=(0, sx * math.pi / 2, 0), parent=ej, segs=40)
            for k in range(3):
                S.torus('ear_ring', 0.013 + 0.014 * k, 0.0022, M['brass'], loc=(sx * 0.0745, 0, 0), rot=(0, math.pi / 2, 0), parent=ej, nM=40, nm=6)
        # antenna: base, three whip segments, glowing tip
        a1 = self._j('ant1', (-0.085, -0.045, 0.2), h)
        S.torus('ant_gasket', 0.017, 0.007, M['rubber'], loc=(0, 0, 0.0), parent=a1, nM=32, nm=10)
        S.tube('ant_base', 0.014, 0.011, 0.04, M['dark'], loc=(0, 0, 0.02), parent=a1, rr=0.004, segs=20)
        S.helix('ant_coil', 0.011, 0.0042, 5.0, 0.0011, M['brass'], loc=(0, 0, 0.0525), parent=a1, base=False)
        S.tube('ant_a', 0.0048, 0.0036, 0.11, M['dark'], loc=(0, 0, 0.1), parent=a1, rr=0.0015, segs=14)
        a2 = self._j('ant2', (0, 0, 0.155), a1)
        S.tube('ant_b', 0.0036, 0.0028, 0.095, M['dark'], loc=(0, 0, 0.0475), parent=a2, rr=0.001, segs=12)
        a3 = self._j('ant3', (0, 0, 0.095), a2)
        S.tube('ant_c', 0.0028, 0.0018, 0.08, M['dark'], loc=(0, 0, 0.04), parent=a3, rr=0.001, segs=10)
        self.tip = S.sphere('ant_tip', 0.0105, M['led'], loc=(0, 0, 0.088), parent=a3, cuts=5)

    def _build_legs(self):
        M = self.M
        for s, sx in (('L', -1), ('R', 1)):
            hip = self._j('hip' + s, (sx * HIP_X, 0, -HIP_DROP), self.pelvis)
            S.sphere('hip_ball', 0.054, M['dark'], parent=hip, cuts=10)
            S.tube('thigh_collar', 0.047, 0.047, 0.03, M['dark'], loc=(0, 0, -0.03), parent=hip, rr=0.006, segs=40)
            S.tube('thigh', 0.037, 0.043, 0.13, M['paint'], loc=(0, 0, -0.09), parent=hip, rr=0.008, segs=44)
            S.squircle('thigh_plate', (0.05, 0.016, 0.07), M['rust'], loc=(sx * 0.0, 0.039, -0.09), parent=hip, p=5.0, cuts=8)
            knee = self._j('knee' + s, (0, 0, -THIGH), hip)
            S.sphere('knee_ball', 0.045, M['dark'], parent=knee, cuts=10)
            for k in (-1, 1):
                S.tube('knee_cap', 0.024, 0.024, 0.011, M['brass'], loc=(k * 0.0445, 0, 0), rot=(0, math.pi / 2, 0), parent=knee, rr=0.003, segs=28)
                for b in range(4):
                    a = b / 4 * math.tau + 0.4
                    S.tube('bolt', 0.0035, 0.0035, 0.005, M['dark'], loc=(k * 0.05, math.cos(a) * 0.015, math.sin(a) * 0.015), rot=(0, math.pi / 2, 0), parent=knee, rr=0.001, segs=6)
            S.bellows('knee_boot', 0.038, 0.05, 3, 0.004, M['rubber'], loc=(0, 0, -0.045), parent=knee)
            S.tube('shin', 0.031, 0.037, 0.17, M['paint'], loc=(0, 0, -0.115), parent=knee, rr=0.008, segs=44)
            S.helix('shin_coil', 0.0125, 0.0105, 6.0, 0.0018, M['dark'], loc=(0, 0.047, -0.12), parent=knee)
            S.tube('shin_rod', 0.0045, 0.0045, 0.09, M['brass'], loc=(0, 0.047, -0.12), parent=knee, rr=0.001, segs=10)
            ank = self._j('ankle' + s, (0, 0, -SHIN), knee)
            S.sphere('ankle_ball', 0.037, M['dark'], parent=ank, cuts=9)
            S.bellows('ankle_boot', 0.033, 0.036, 3, 0.004, M['rubber'], loc=(0, 0, 0.022), parent=ank)
            # foot: heel block + rubber sole, toe plate on its own joint
            S.squircle('heel', (0.112, 0.162, 0.078), M['paint'], loc=(0, -0.004, -0.019), parent=ank, p=3.4, cuts=14)
            S.squircle('heel_sole', (0.118, 0.168, 0.02), M['rubber'], loc=(0, -0.004, -AH + 0.0095), parent=ank, p=4.0, cuts=12)
            S.band('foot_belt', (0.112, 0.162, 0.078), 3.4, 0.0, 0.012, M['dark'], loc=(0, -0.004, -0.019), parent=ank, lift=0.002, n=72)
            toe = self._j('toe' + s, (0, TOEJ, -AH + TOEJ_Z), ank)
            S.squircle('toe_plate', (0.108, 0.088, 0.05), M['paint'], loc=(0, 0.034, 0.009), parent=toe, p=3.4, cuts=12)
            S.squircle('toe_sole', (0.114, 0.094, 0.02), M['rubber'], loc=(0, 0.034, -TOEJ_Z + 0.0095), parent=toe, p=4.0, cuts=10)
            S.squircle('toe_cap', (0.096, 0.02, 0.036), M['dark'], loc=(0, 0.075, 0.004), parent=toe, p=3.6, cuts=8)

    def _build_arms(self):
        M = self.M
        for s, sx in (('L', -1), ('R', 1)):
            sh = self._j('sh' + s, (sx * SH_X, 0, SH_Z), self.J['torso'])
            S.sphere('sh_ball', 0.05, M['dark'], parent=sh, cuts=9)
            S.tube('sh_collar', 0.043, 0.043, 0.028, M['dark'], loc=(0, 0, -0.035), parent=sh, rr=0.005, segs=36)
            S.tube('upper', 0.029, 0.034, 0.105, M['paint'], loc=(0, 0, -0.082), parent=sh, rr=0.007, segs=40)
            S.torus('upper_ring', 0.0335, 0.0042, M['brass'], loc=(0, 0, -0.075), parent=sh, nM=40, nm=8)
            el = self._j('el' + s, (0, 0, -UPPER), sh)
            S.sphere('el_ball', 0.0345, M['dark'], parent=el, cuts=8)
            for k in (-1, 1):
                S.tube('el_cap', 0.0185, 0.0185, 0.009, M['brass'], loc=(k * 0.0345, 0, 0), rot=(0, math.pi / 2, 0), parent=el, rr=0.0025, segs=24)
            S.bellows('el_boot', 0.029, 0.036, 3, 0.0035, M['rubber'], loc=(0, 0, -0.034), parent=el)
            torn = (s == 'L' and self.arm_state == 'torn')
            tearable = (s == 'L' and self.arm_state == 'tearable')
            if torn:
                self._torn_stump(el)
                continue
            before = set(bpy.data.objects)
            S.tube('fore', 0.026, 0.031, 0.105, M['paint'], loc=(0, 0, -0.082), parent=el, rr=0.006, segs=40)
            S.squircle('fore_plate', (0.032, 0.012, 0.055), M['rust'], loc=(0, 0.029, -0.08), parent=el, p=5.0, cuts=6)
            wr = self._j('wr' + s, (0, 0, -FORE), el)
            S.torus('wrist_ring', 0.026, 0.0065, M['brass'], loc=(0, 0, 0.0), parent=wr, nM=40, nm=10)
            S.sphere('wrist_ball', 0.024, M['dark'], loc=(0, 0, -0.006), parent=wr, cuts=6)
            S.squircle('palm', (0.056, 0.034, 0.046), M['dark'], loc=(0, 0, -0.034), parent=wr, p=3.4, cuts=8)
            for fx, name in ((-0.0165, 'f1'), (0.0165, 'f2')):
                f = self._j(f'{name}{s}', (fx, 0.011, -0.054), wr)
                S.sphere('knuckle', 0.0092, M['dark'], parent=f, cuts=4)
                S.squircle('phal1', (0.0145, 0.0145, 0.042), M['paint'], loc=(0, 0, -0.019), parent=f, p=3.0, cuts=6)
                g = self._j(f'{name}b{s}', (0, 0, -0.038), f)
                S.sphere('knuckle2', 0.0075, M['dark'], parent=g, cuts=4)
                S.squircle('phal2', (0.0125, 0.0125, 0.036), M['dark'], loc=(0, 0, -0.016), parent=g, p=3.0, cuts=6)
            th = self._j(f'th{s}', (0, -0.012, -0.046), wr)
            S.sphere('knuckle', 0.0092, M['dark'], parent=th, cuts=4)
            S.squircle('thumb', (0.0155, 0.0145, 0.044), M['paint'], loc=(0, 0, -0.02), parent=th, p=3.0, cuts=6)
            if tearable:
                self.fore_parts = [o for o in bpy.data.objects if o not in before and (o.parent is el)]
                b2 = set(bpy.data.objects)
                self._torn_stump(el)
                self.stump_parts = [o for o in bpy.data.objects if o not in b2 and (o.parent is el)]
            if s == 'R':
                from . import mats as _m
                self.M['seed_hand'] = _m.seed_glow(self.name + '_seedhand', (1.0, 0.62, 0.18), 12.0)
                self.hand_seed = S.sphere('hand_seed', 0.036, self.M['seed_hand'], loc=(0, 0.012, -0.052), scale=(0.82, 0.8, 1.15), parent=wr, cuts=6)

    def _torn_stump(self, el):
        """Forearm snapped off: ragged shell, dark interior, loose wires."""
        import bmesh
        M = self.M
        rnd = random.Random(5)
        bm = bmesh.new()
        n = 28
        rows = []
        for zk, r in ((-0.03, 0.031), (-0.07, 0.030), (-0.1, 0.0305)):
            rows.append([bm.verts.new((r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), zk)) for i in range(n)])
        jag = []
        for i in range(n):
            tooth = (i % 4) / 4.0
            jag.append(-0.1 - 0.035 * (abs(((i * 5) % n) / n - 0.5) * 2) - 0.012 * rnd.random() - 0.02 * (1 - tooth))
        rows.append([bm.verts.new((0.0293 * math.cos(i / n * math.tau), 0.0293 * math.sin(i / n * math.tau), jag[i])) for i in range(n)])
        for r0, r1 in zip(rows[:-1], rows[1:]):
            for i in range(n):
                i2 = (i + 1) % n
                bm.faces.new((r0[i], r0[i2], r1[i2], r1[i]))
        me = bpy.data.meshes.new('stump')
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.materials.append(M['paint'])
        o = obj_from_mesh(me, 'stump', parent=el)
        sm = o.modifiers.new('thick', 'SOLIDIFY')
        sm.thickness = 0.004
        sm.offset = -1
        S.tube('stump_core', 0.024, 0.024, 0.09, M['dark'], loc=(0, 0, -0.06), parent=el, rr=0.002, segs=20)
        # frayed wires
        for i in range(9):
            a = i / 9 * math.tau + rnd.random() * 0.4
            cur = bpy.data.curves.new('wire', 'CURVE')
            cur.dimensions = '3D'
            cur.bevel_depth = 0.0028 + 0.0012 * (i % 3)
            cur.bevel_resolution = 2
            sp = cur.splines.new('BEZIER')
            sp.bezier_points.add(2)
            x0, y0 = math.cos(a) * 0.014, math.sin(a) * 0.014
            ln = 0.07 + 0.06 * rnd.random()
            pts = [(x0, y0, -0.1), (x0 + math.cos(a) * 0.03, y0 + math.sin(a) * 0.03, -0.1 - ln * 0.55), (x0 + math.cos(a) * 0.045 + 0.02 * rnd.random(), y0 + math.sin(a) * 0.045, -0.1 - ln)]
            for bp, c in zip(sp.bezier_points, pts):
                bp.co = c
                bp.handle_left_type = bp.handle_right_type = 'AUTO'
            co = bpy.data.objects.new('wire', cur)
            co.data.materials.append(M['brass'] if i % 3 == 0 else (M['rust'] if i % 3 == 1 else M['rubber']))
            link(co, el)

    def _build_pack(self):
        M = self.M
        t = self.J['torso']
        S.squircle('pack', (0.19, 0.088, 0.23), M['rust'], loc=(0, -0.158, 0.17), parent=t, p=3.6, cuts=16)
        S.squircle('pack_lid', (0.2, 0.094, 0.032), M['dark'], loc=(0, -0.158, 0.29), parent=t, p=3.6, cuts=10)
        S.squircle('pack_strap', (0.03, 0.245, 0.02), M['rubber'], loc=(0.06, -0.04, 0.28), parent=t, p=4.0, cuts=8)
        S.squircle('pack_strap', (0.03, 0.245, 0.02), M['rubber'], loc=(-0.06, -0.04, 0.28), parent=t, p=4.0, cuts=8)
        S.tube('exhaust', 0.017, 0.017, 0.1, M['dark'], loc=(0.055, -0.17, 0.335), parent=t, rr=0.004, segs=20)
        S.tube('exhaust2', 0.0125, 0.0125, 0.07, M['dark'], loc=(-0.05, -0.18, 0.325), rot=(0.2, 0, 0.1), parent=t, rr=0.003, segs=16)
        for k in range(3):
            S.squircle('latch', (0.02, 0.01, 0.012), M['brass'], loc=(-0.05 + k * 0.05, -0.208, 0.285), parent=t, p=4.0, cuts=4)
        cab = bpy.data.curves.new('cable', 'CURVE')
        cab.dimensions = '3D'
        cab.bevel_depth = 0.0065
        cab.bevel_resolution = 3
        sp = cab.splines.new('BEZIER')
        sp.bezier_points.add(2)
        for bp, c in zip(sp.bezier_points, [(0.07, -0.19, 0.27), (0.17, -0.1, 0.30), (0.1, 0.0, 0.325)]):
            bp.co = c
            bp.handle_left_type = bp.handle_right_type = 'AUTO'
        co = bpy.data.objects.new('cable', cab)
        co.data.materials.append(M['rubber'])
        link(co, t)

    # -------------------------------------------------------------- scarf (own Verlet cloth -> shape keys)
    def add_scarf(self, length=0.95, width=0.15, nl=46, nw=6, pre=36):
        from . import scarf as SC
        self.pre = pre
        self.sim = SC.ScarfSim(length, width, nl, nw)
        self.scarf = True
        return self.sim

    def key_scarf(self, sc, frames, wind_dir=(0, -1, 0), wind_speed=2.0, **kw):
        """frames = every frame that has a pose key (incl. pre-roll, ascending).  Wind = apparent wind in world space."""
        from . import scarf as SC
        if not getattr(self, 'scarf', None):
            self.add_scarf()
        frames = sorted(frames)

        def Mt_of(f):
            f = min(max(f, frames[0]), frames[-1])
            return np.array(self.Mt_hist[f])

        def wind_of(f):
            wd = Vector(wind_dir(f) if callable(wind_dir) else wind_dir)
            ws = wind_speed(f) if callable(wind_speed) else wind_speed
            if wd.length < 1e-6:
                wd = Vector((0, -1, 0))
            return tuple(wd.normalized() * ws)

        pos = self.sim.run(frames, Mt_of, wind_of, **kw)
        me = SC.build_mesh(self.sim, self.M['scarf_tail'], self.name + '_scarf')
        so = obj_from_mesh(me, self.name + '_scarf')
        SC.bake_shape_keys(so, frames, pos, keep=lambda f: f >= 0)
        add_mod(so, 'SOLIDIFY', thickness=0.004, offset=0)
        self.scarf = so
        return so

    # -------------------------------------------------------------- posing
    def _euler(self, name, M3):
        prev = self._prev.get(name)
        e = M3.to_euler('XYZ', prev) if prev is not None else M3.to_euler('XYZ')
        self._prev[name] = e
        return e

    def _set(self, name, rot, f, loc=None):
        o = self.J[name]
        o.rotation_euler = rot
        kf(o, 'rotation_euler', f)
        if loc is not None:
            o.location = loc
            kf(o, 'location', f)

    def key_pose(self, f, P):
        """Apply a pose dict and keyframe everything.  See module docstring / P keys below.

        root: loc, yaw, pitch, roll, squash | pelvis: pz, px, py, lean(+fwd), proll, pyaw | torso: chest(+fwd), croll, twist
        head: head=(pitch,yaw,roll) or look=(x,y,z) root-local (+look_lag) | eye: gaze=(yaw,pitch), eye(0..1), brow(lid tilt),
        lift, pupil | ears=(L,R) droop | feet: footL/footR=(x,y,z,pitch[,yaw]) ankle target, toeL/toeR |
        arms: armL/armR=(pitch, spread, elbow[, twist]) FK or handL/handR=(x,y,z) IK, wristL/R, gripL/R | glow: eye_glow, seed_glow, seed_light, seed_color, led
        """
        J = self.J
        r = self.root
        loc = Vector(P.get('loc', (0, 0, 0)))
        yaw = P.get('yaw', 0.0)
        r.location = loc
        r.rotation_euler = (P.get('pitch', 0.0), P.get('roll', 0.0), yaw)
        kf(r, 'location', f)
        kf(r, 'rotation_euler', f)
        sq = P.get('squash', 1.0)
        hs = 1.0 / math.sqrt(sq)
        self.sq.scale = (hs, hs, sq)
        kf(self.sq, 'scale', f)
        # ---- pelvis / torso
        pz, px, py = P.get('pz', HIP_H), P.get('px', 0.0), P.get('py', 0.0)
        pel_rot = Euler((-P.get('lean', 0.0), P.get('proll', 0.0), P.get('pyaw', 0.0)), 'XYZ')
        self.pelvis.location = (px, py, pz)
        self.pelvis.rotation_euler = pel_rot
        kf(self.pelvis, 'location', f)
        kf(self.pelvis, 'rotation_euler', f)
        Mp = Matrix.Translation((px, py, pz)) @ pel_rot.to_matrix().to_4x4()
        Mp_inv = Mp.inverted()
        tor_rot = Euler((-P.get('chest', 0.0), P.get('croll', 0.0), P.get('twist', 0.0)), 'XYZ')
        J['torso'].rotation_euler = tor_rot
        kf(J['torso'], 'rotation_euler', f)
        Mt = Mp @ tor_rot.to_matrix().to_4x4()
        Mt_inv = Mt.inverted()
        Rw = Matrix.Translation(loc) @ Euler((P.get('pitch', 0.0), P.get('roll', 0.0), yaw), 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((self.scale,) * 3).to_4x4()
        Sq = Matrix.Diagonal((hs, hs, sq, 1.0))
        if not hasattr(self, 'Mt_hist'):
            self.Mt_hist = {}
        self.Mt_hist[f] = [list(r) for r in (Rw @ Sq @ Mt)]

        def to_sq(v):                      # root-local world-ish target -> squash-local
            return Vector((v[0] / hs, v[1] / hs, v[2] / sq))

        # ---- legs
        reach = 0.0
        for s, sx in (('L', -1), ('R', 1)):
            T = P.get('foot' + s)
            if T is None:
                T = (sx * HIP_X, 0.0, AH, 0.0)
            ptch = T[3]
            fyaw = T[4] if len(T) > 4 else 0.0
            A = Mp_inv @ to_sq(T[:3])
            Hs = Vector((sx * HIP_X, 0.0, -HIP_DROP))
            M_up, th, rc = ik2(Hs, A, THIGH, SHIN, Vector((0, 1, 0)), -1)
            reach = max(reach, rc)
            self._set('hip' + s, self._euler('hip' + s, M_up), f)
            self._set('knee' + s, (th, 0, 0), f)
            M_foot = Mp.to_3x3().inverted() @ Euler((ptch, 0.0, fyaw), 'XYZ').to_matrix()
            M_ank = (M_up @ rx(th)).inverted() @ M_foot
            self._set('ankle' + s, self._euler('ankle' + s, M_ank), f)
            self._set('toe' + s, (P.get('toe' + s, 0.0), 0, 0), f)
        self.last_reach = reach
        # ---- arms
        for s, sx in (('L', -1), ('R', 1)):
            hand = P.get('hand' + s)
            if 'wr' + s not in J and s == 'L' and self.arm_state == 'torn':
                arm = P.get('arm' + s, (0.0, 0.0, 0.0))
                self._set('sh' + s, (arm[0], -sx * arm[1], arm[3] if len(arm) > 3 else 0.0), f)
                self._set('el' + s, (arm[2], 0, 0), f)
                continue
            if hand is not None:
                Ssh = Vector((sx * SH_X, 0.0, SH_Z))
                T = Mt_inv @ to_sq(hand)
                M_up, th, _ = ik2(Ssh, T, UPPER, FORE, Vector((0, 1, 0)), +1)
                e_ik = self._euler('sh' + s, M_up)
                wgt = P.get('hand' + s + '_w', 1.0)
                if wgt < 0.999:
                    arm = P.get('arm' + s, (0.0, 0.0, 0.0))
                    fk = (arm[0], -sx * arm[1], arm[3] if len(arm) > 3 else 0.0)
                    self._set('sh' + s, tuple(lerp(fk[i], e_ik[i], wgt) for i in range(3)), f)
                    self._set('el' + s, (lerp(arm[2], th, wgt), 0, 0), f)
                else:
                    self._set('sh' + s, e_ik, f)
                    self._set('el' + s, (th, 0, 0), f)
            else:
                arm = P.get('arm' + s, (0.0, 0.0, 0.0))
                self._set('sh' + s, (arm[0], -sx * arm[1], arm[3] if len(arm) > 3 else 0.0), f)
                self._set('el' + s, (arm[2], 0, 0), f)
            if 'wr' + s in J:
                self._set('wr' + s, P.get('wrist' + s, (0.0, 0.0, 0.0)), f)
                grip = P.get('grip' + s, 0.3)
                for n in ('f1', 'f2'):
                    self._set(f'{n}{s}', (-grip * 0.9, 0, 0), f)
                    self._set(f'{n}b{s}', (-grip * 1.1, 0, 0), f)
                self._set(f'th{s}', (grip * 0.8, 0, 0), f)
        # ---- history for secondary motion
        wpos = loc + Vector((math.cos(yaw) * px - math.sin(yaw) * py, math.sin(yaw) * px + math.cos(yaw) * py, 0)) + Vector((0, 0, pz * 1.0))
        self._pos_hist.append(wpos)
        acc = Vector((0, 0, 0))
        if len(self._pos_hist) >= 3:
            a = (self._pos_hist[-1] - 2 * self._pos_hist[-2] + self._pos_hist[-3]) * FPS * FPS
            c, s_ = math.cos(-yaw), math.sin(-yaw)
            acc = Vector((c * a.x - s_ * a.y, s_ * a.x + c * a.y, a.z))
            acc *= 1.0 / self.scale
        acc.x = clamp(acc.x, -14, 14)
        acc.y = clamp(acc.y, -14, 14)
        acc.z = clamp(acc.z, -22, 22)
        # ---- head / gaze
        gz = P.get('gaze', (0.0, 0.0))
        hp, hy, hr = P.get('head', (0.0, 0.0, 0.0))
        if 'look' in P and P['look'] is not None:
            tgt = Mt_inv @ to_sq(P['look'])
            e0 = Vector((0.0, EYE_C[1], HEAD_Z + EYE_C[2]))
            dv = tgt - e0
            ty = math.atan2(-dv.x, dv.y)
            tp = math.atan2(dv.z, math.hypot(dv.x, dv.y))
            lag = P.get('look_lag', 1.0)
            share = P.get('look_share', 0.75)
            if self._look is None:
                self._look = [ty * share, tp * share, 0.0, 0.0]
            k = 55.0 * lag
            hy_t, hp_t = ty * share, tp * share
            self._look[2] += ((hy_t - self._look[0]) * k - self._look[2] * 2 * math.sqrt(k) * 0.95) / FPS
            self._look[3] += ((hp_t - self._look[1]) * k - self._look[3] * 2 * math.sqrt(k) * 0.95) / FPS
            self._look[0] += self._look[2] / FPS
            self._look[1] += self._look[3] / FPS
            hy, hp = hy + self._look[0], hp + self._look[1]
            gz = (clamp(ty - self._look[0], -0.5, 0.5) + gz[0], clamp(tp - self._look[1], -0.4, 0.4) + gz[1])
        else:
            self._look = None
        # follow-through of the head on body accelerations (tiny nod)
        hp += self.spr['hp'].step(clamp(-acc.z * 0.012, -0.25, 0.25) + clamp(-acc.y * 0.004, -0.2, 0.2))
        hy += self.spr['hy'].step(clamp(-acc.x * 0.006, -0.2, 0.2))
        self._set('head', (hp, hr, hy), f)
        self._set('eye', (gz[1], 0, gz[0]), f)
        # ---- eyelids
        o = P.get('eye', 1.0)
        if P.get('blink', True):
            bl = 0.0
            for b0 in self._blinks:
                d = f - b0
                if 0 <= d < 7:
                    bl = [0.45, 1.0, 1.0, 0.8, 0.5, 0.25, 0.1][d]
                    break
            o = o * (1.0 - bl)
        c = 1.0 - clamp(o)
        brow = P.get('brow', 0.0)
        lift = P.get('lift', 0.0)           # + raises upper lid a bit more (surprise) / squint with negative
        up = lerp(1.9, 0.02, smoothstep(0.0, 1.0, c)) + lift - 0.3 * max(0.0, -gz[1])
        lo = lerp(1.75, 0.02, smoothstep(0.0, 1.0, c)) - 1.1 * P.get('smile', 0.0)
        self._set('lid_top', (clamp(up, 0.0, 1.95), brow, 0), f)
        self._set('lid_bot', (-clamp(lo, 0.0, 1.95), -brow * 0.35, 0), f)
        self.M['eye'].node_tree.nodes['pupil'].outputs[0].default_value = P.get('pupil', 0.30)
        self.M['eye'].node_tree.nodes['pupil'].outputs[0].keyframe_insert('default_value', frame=f)
        # ---- ears + antenna (springs)
        e_l, e_r = P.get('ears', (0.0, 0.0))
        w = P.get('wind', 0.5)
        flut = math.sin(f * 0.43) * 0.5 + math.sin(f * 0.97 + 1.3) * 0.5
        eL = e_l + self.spr['earL'].step(acc.z * 0.045 + 3.0 * w * flut)
        eR = e_r + self.spr['earR'].step(acc.z * 0.045 - 3.0 * w * flut * 0.8)
        self._set('earL', (0.25 * eL, -eL, 0.0), f)
        self._set('earR', (0.25 * eR, eR, 0.0), f)
        ax = self.spr['ax'].step(acc.y * 0.060 + 2.0 * w * flut)
        ay = self.spr['ay'].step(-acc.x * 0.050 + 1.5 * w * math.sin(f * 0.71))
        a2x = self.spr['a2x'].step(acc.y * 0.075 + 2.5 * w * math.sin(f * 0.6 + 0.8))
        a2y = self.spr['a2y'].step(-acc.x * 0.060 + 1.8 * w * math.sin(f * 0.83 + 2.0))
        a3x = self.spr['a3x'].step(acc.y * 0.09 + 3.0 * w * math.sin(f * 0.77 + 1.9))
        a3y = self.spr['a3y'].step(-acc.x * 0.07 + 2.0 * w * math.sin(f * 0.92 + 0.5))
        base = 0.05 + 0.1 * w
        self._set('ant1', (clamp(ax, -0.5, 0.5) + base, clamp(ay, -0.5, 0.5), 0), f)
        self._set('ant2', (clamp(a2x, -0.7, 0.7) + 0.05, clamp(a2y, -0.7, 0.7), 0), f)
        self._set('ant3', (clamp(a3x, -0.9, 0.9) + 0.06, clamp(a3y, -0.9, 0.9), 0), f)
        # ---- light / emission
        self.set_glow(f, P.get('eye_glow', 3.5), P.get('seed_glow', 12.0), P.get('seed_light', 18.0), P.get('led', 3.0 + 3.0 * (math.sin(f * 0.21) > 0.6)))
        if 'seed_color' in P:
            self.set_seed_color(f, P['seed_color'])
        self.M['led'].node_tree.nodes['strength'].outputs[0].keyframe_insert('default_value', frame=f)

    def tear_arm(self, sc, f_tear, kick=(1.2, 2.6, 3.4), spin=(7.0, 3.0, 11.0), ground=None, gravity=9.5, f_end=None):
        """Left forearm snaps off at f_tear and tumbles away.  Call after all key_pose calls.  Returns world pos at the break."""
        from . import fx
        el = self.J['elL']
        sc.frame_set(f_tear)
        bpy.context.view_layer.update()
        mw = el.matrix_world.copy()
        loc, quat, scl = mw.decompose()
        fly = empty(self.name + '_flyarm', size=0.1)
        clones = {}
        for o in self.fore_parts:
            stack = [(o, fly)]
            while stack:
                src, par = stack.pop()
                c = src.copy()
                if src.data is not None and src.type == 'CURVE':
                    c.data = src.data
                link(c, par)
                for ch in src.children:
                    stack.append((ch, c))
        con = fly.constraints.new('COPY_TRANSFORMS')
        con.target = el
        con.influence = 1.0
        con.keyframe_insert('influence', frame=f_tear - 1)
        con.influence = 0.0
        con.keyframe_insert('influence', frame=f_tear)
        # free flight
        rp0 = self.root.location.copy()
        v = Vector(kick)
        p = loc.copy()
        rot = quat.to_euler('XYZ')
        sp = Vector(spin)
        f_end = f_end or sc.frame_end
        hit = False
        for f in range(f_tear, f_end + 1):
            t = (f - f_tear) / FPS
            fly.location = p
            fly.rotation_euler = rot
            fly.scale = scl
            kf(fly, 'location', f)
            kf(fly, 'rotation_euler', f)
            kf(fly, 'scale', f)
            v.z -= gravity / FPS
            p = p + v / FPS
            gz = ground(p.x, p.y) + 0.03 if ground else 0.03
            if p.z < gz and v.z < 0:
                p.z = gz
                v = Vector((v.x * 0.55, v.y * 0.55, -v.z * 0.35))
                sp *= 0.55
            rot = Euler((rot[0] + sp.x / FPS, rot[1] + sp.y / FPS, rot[2] + sp.z / FPS))
        fx.vis(fly, 1, False)
        fx.vis(fly, f_tear, True)
        for o in self.fore_parts:
            fx.vis(o, 1, True)
            fx.vis(o, f_tear, False)
        for o in self.stump_parts:
            fx.vis(o, 1, False)
            fx.vis(o, f_tear, True)
        return loc

    def set_glow(self, f, eye, seed, light, led=3.0):
        n = self.M['eye'].node_tree.nodes['strength']
        n.outputs[0].default_value = eye
        n.outputs[0].keyframe_insert('default_value', frame=f)
        n = self.M['seed'].node_tree.nodes['strength']
        n.outputs[0].default_value = seed
        n.outputs[0].keyframe_insert('default_value', frame=f)
        self.M['led'].node_tree.nodes['strength'].outputs[0].default_value = led
        self.seed_light.data.energy = light
        self.seed_light.data.keyframe_insert('energy', frame=f)

    def set_seed_color(self, f, col):
        n = self.M['seed'].node_tree.nodes['color']
        n.outputs[0].default_value = (*col, 1)
        n.outputs[0].keyframe_insert('default_value', frame=f)
        self.seed_light.data.color = col
        self.seed_light.data.keyframe_insert('color', frame=f)

    def torso_pt(self, P, p):
        """Point given in torso-local coords -> root-local coords for pose P (for aiming IK hands at the chest etc.)."""
        sq = P.get('squash', 1.0)
        hs = 1.0 / math.sqrt(sq)
        pel = Matrix.Translation((P.get('px', 0.0), P.get('py', 0.0), P.get('pz', HIP_H))) @ Euler((-P.get('lean', 0.0), P.get('proll', 0.0), P.get('pyaw', 0.0)), 'XYZ').to_matrix().to_4x4()
        Mt = pel @ Euler((-P.get('chest', 0.0), P.get('croll', 0.0), P.get('twist', 0.0)), 'XYZ').to_matrix().to_4x4()
        v = Mt @ Vector(p)
        return Vector((v.x * hs, v.y * hs, v.z * sq))

    def world_pos(self, joint, local=(0, 0, 0)):
        return self.J[joint].matrix_world @ Vector(local)


# =============================================================================== gait
class Track:
    """Body path + integrated gait phase.  pos_fn(f)->(x,y), yaw_fn(f), cad_fn(f) cycles/s (a cycle = two steps)."""

    def __init__(self, f0, f1, pos_fn, yaw_fn=None, cad_fn=lambda f: 1.7, ground=None, ph0=0.0):
        self.f0, self.f1 = f0, f1
        self.ground = ground or (lambda x, y: 0.0)
        self.pos, self.yaw, self.ph = {}, {}, {}
        ph = ph0
        for f in range(f0 - 2, f1 + 90):
            self.pos[f] = Vector(pos_fn(f))
            self.yaw[f] = yaw_fn(f) if yaw_fn else 0.0
            self.ph[f] = ph
            ph += cad_fn(f) / FPS

    def _lerp(self, d, t):
        f = int(math.floor(t))
        u = t - f
        return d[f] * (1 - u) + d[f + 1] * u

    def pos_t(self, t):
        return self._lerp(self.pos, t)

    def yaw_t(self, t):
        return self._lerp(self.yaw, t)

    def time_of_phase(self, p):
        lo, hi = self.f0 - 2, self.f1 + 88
        if p <= self.ph[lo]:
            return float(lo)
        if p >= self.ph[hi]:
            return float(hi)
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.ph[m] <= p:
                lo = m
            else:
                hi = m
        return lo + (p - self.ph[lo]) / max(1e-9, self.ph[hi] - self.ph[lo])


GAITS = dict(
    walk=dict(beta=0.60, pz=0.468, pz_amp=0.014, uhigh=0.60, phi0=0.32, phi1=-0.62, step_h=0.045, lean=0.05, arm=0.50, elbow=0.30,
              twist=0.10, pyaw=0.07, sway=0.010, proll=0.03, chest=0.02, hip_fwd=0.0),
    trudge=dict(beta=0.66, pz=0.462, pz_amp=0.011, uhigh=0.60, phi0=0.22, phi1=-0.45, step_h=0.032, lean=0.12, arm=0.22, elbow=0.16,
                twist=0.05, pyaw=0.04, sway=0.014, proll=0.04, chest=0.10, hip_fwd=0.0),
    run=dict(beta=0.38, pz=0.440, pz_amp=0.030, uhigh=0.85, phi0=0.10, phi1=-0.70, step_h=0.13, lean=0.22, arm=0.85, elbow=1.25,
             twist=0.20, pyaw=0.12, sway=0.008, proll=0.04, chest=0.10, hip_fwd=0.0),
)


def _R2(phi, a, b):
    """rotate (forward a, up b) by pitch phi (toe-up positive)."""
    c, s = math.cos(phi), math.sin(phi)
    return a * c - b * s, a * s + b * c


def _foot_pose(g, gn, C, fwd, gnd, s, nxt):
    """Ankle target for one leg at phase s in [0,1).  g = params of this step, gn = params of the next step.
    C = ground contact (flat-foot ankle point) of this step, nxt = of the next, fwd = unit xy heading."""
    beta, ph0, ph1 = g['beta'], g['phi0'], g['phi1']

    def frame(fw, grad):
        gs = math.atan(grad)
        u = Vector((fw.x * math.cos(gs), fw.y * math.cos(gs), math.sin(gs)))
        n = Vector((-fw.x * math.sin(gs), -fw.y * math.sin(gs), math.cos(gs)))
        return u, n, gs

    u, n, gs = frame(fwd, gnd)
    h_end = 0.2 * beta
    lift_s = 0.62 * beta

    def stance_pose(ss):
        if ss < h_end:
            k = ss / h_end
            phi = ph0 * (1 - ease_in_out(k))
            ay, az = _R2(phi, HEEL, AH)
            ay -= HEEL
            toe = -0.18 * (1 - k)
        elif ss < lift_s:
            phi, ay, az, toe = 0.0, 0.0, AH, 0.0
        else:
            k = (ss - lift_s) / (beta - lift_s)
            phi = ph1 * (k * k * (3 - 2 * k))
            ay0, az0 = _R2(phi, -TOEJ, AH - TOEJ_Z)
            ay, az = ay0 + TOEJ, az0 + TOEJ_Z
            toe = -phi
        return C + u * ay + n * az, phi + gs, toe

    if s < beta:
        p, phi, toe = stance_pose(s)
        return p, phi, toe
    k = (s - beta) / (1.0 - beta)
    p0, phi_0, toe0 = stance_pose(beta - 1e-6)
    ph0n = gn['phi0']
    u2, n2, gs2 = frame(fwd, gnd)
    ay, az = _R2(ph0n, HEEL, AH)
    p1 = nxt + u2 * (ay - HEEL) + n2 * az
    phi_1 = ph0n + gs2
    e = k * k * (3 - 2 * k)
    p = p0 * (1 - e) + p1 * e
    lift = g['step_h'] * math.sin(math.pi * min(1.0, k ** 0.8)) ** 1.15
    p = p + Vector((0, 0, lift))
    phi = lerp(phi_0, phi_1, smoothstep(0.0, 0.55, k)) + 0.18 * math.sin(math.pi * k) * (1 - k)
    toe = lerp(toe0, -0.18, smoothstep(0.0, 0.45, k))
    return p, phi, toe


def _blend_g(a, b, w):
    return {k: lerp(a[k], b[k], w) for k in a}


def gait_pose(tr, f, mode='walk', over=None, mix=None):
    """Full-body walk/run pose at frame f for Track `tr`.  mix=(modeB, w_fn(frame)) blends gait parameters step by step
    (per-step quantised so planted feet never slide).  Returns a pose dict for Robot.key_pose."""
    def g_at(t):
        g = dict(GAITS[mode])
        if mix:
            g = _blend_g(g, GAITS[mix[0]], clamp(mix[1](t)))
        if over:
            g.update(over)
        return g

    ph = tr.ph[f]
    g = g_at(f)
    pos = tr.pos[f]
    yaw = tr.yaw[f]
    gx = tr.ground(pos.x, pos.y)
    P = {'loc': (pos.x, pos.y, gx), 'yaw': yaw}
    for s_, sx, off in (('L', -1, 0.0), ('R', 1, 0.5)):
        sp = (ph + off) % 1.0
        k = math.floor(ph + off)

        def contact(kk):
            gk = g_at(tr.time_of_phase(kk - off))
            tm = tr.time_of_phase(kk + gk['beta'] / 2 - off)
            pm = tr.pos_t(tm)
            ym = tr.yaw_t(tm)
            lat = Vector((sx * HIP_X * math.cos(ym), sx * HIP_X * math.sin(ym)))
            xy = pm + lat
            return Vector((xy.x, xy.y, tr.ground(xy.x, xy.y))), Vector((-math.sin(ym), math.cos(ym))), ym, gk

        C, fwd, ym, gk = contact(k)
        Cn, _, _, gn = contact(k + 1)
        gnd = (tr.ground(C.x + fwd.x * 0.1, C.y + fwd.y * 0.1) - tr.ground(C.x - fwd.x * 0.1, C.y - fwd.y * 0.1)) / 0.2
        p, phi, toe = _foot_pose(gk, gn, C, fwd, gnd, sp, Cn)
        d = Vector((p.x - pos.x, p.y - pos.y))
        c, s2 = math.cos(-yaw), math.sin(-yaw)
        lx, ly = c * d.x - s2 * d.y, s2 * d.x + c * d.y
        P['foot' + s_] = (lx, ly, p.z - gx, phi, ym - yaw)
        P['toe' + s_] = toe
    beta = g['beta']
    u = (ph * 2.0) % 1.0
    P['pz'] = g['pz'] + g['pz_amp'] * math.cos(math.tau * (u - g['uhigh']))
    P['px'] = -g['sway'] * math.cos(math.tau * (ph - beta / 2))
    P['proll'] = g['proll'] * math.cos(math.tau * (ph - beta / 2))
    P['pyaw'] = -g['pyaw'] * math.cos(math.tau * ph)
    P['twist'] = g['twist'] * math.cos(math.tau * ph)
    P['lean'] = g['lean']
    P['chest'] = g['chest']
    a = g['arm']
    aR = a * math.cos(math.tau * (ph - 0.07))
    aL = -aR
    el = g['elbow']
    P['armR'] = (aR, 0.06, el + 0.25 * max(0.0, aR) * (1 + el), 0.0)
    P['armL'] = (aL, 0.06, el + 0.25 * max(0.0, aL) * (1 + el), 0.0)
    P['wristL'] = P['wristR'] = (0.0, 0.0, 0.0)
    P['head'] = (g['lean'] * 0.75 + g['chest'] * 0.5 + 0.03 * math.sin(math.tau * 2 * ph), 0.0, -P['twist'] * 0.8 - P['pyaw'] * 0.5)
    P['gripL'] = P['gripR'] = lerp(0.35, 0.8, clamp((g['beta'] - 0.6) / -0.22))
    return P


def speed_cad(v, mode='walk', excursion=0.27):
    """Cadence (cycles/s) that gives a natural step length at ground speed v."""
    return v * GAITS[mode]['beta'] / excursion


def lerp_pose(A, B, w):
    """Blend two pose dicts (floats / tuples); keys missing in one side take the other's value."""
    out = {}
    for k in set(A) | set(B):
        a, b = A.get(k, B.get(k)), B.get(k, A.get(k))
        if isinstance(a, (tuple, list)):
            out[k] = tuple(lerp(x, y, w) for x, y in zip(a, b)) if len(a) == len(b) else (b if w > 0.5 else a)
        elif isinstance(a, (int, float)):
            out[k] = lerp(a, b, w)
        else:
            out[k] = b if w > 0.5 else a
    return out
