"""Shot definitions.  Every `shotN(sc)` builds its own mini-world, animates it and returns the frame count."""
import math
import random

import bpy
from mathutils import Vector

from .core import *
from . import mats, sky, terrain as T, robot as R

FPS_ = 24
GAIT_BETA_TRUDGE, GAIT_BETA_RUN = R.GAITS['trudge']['beta'], R.GAITS['run']['beta']


def _target_lerp(a, b, t):
    return Vector(a) * (1 - t) + Vector(b) * t


# =========================================================================== shared set: the dead road
def road_world(sc, cars=None, rocks=True):
    S = sky.make_sky(sc, elev=4.5, rot=10, sun_strength=7.0, sky_strength=0.9, sun_color=(1.0, 0.58, 0.28), air=1.2, dust=3.5,
                     haze=0.0)
    if float(__import__('os').environ.get('HAZE', '0')) > 0:
        sky.haze_box((0, 150, 55), (700, 500, 60), float(__import__('os').environ['HAZE']), (1.0, 0.66, 0.36), 0.55)
    M_sand = mats.sand()
    M_conc = mats.concrete(windows=True)
    M_asph = mats.asphalt()
    M_rust = mats.rust_metal()
    fn = T.dune_fn(seed=2.0, amp=3.2, corridor=(7.0, 12.0))
    T.heightfield('ground', 0, 150, 260, 300, 240, 300, fn, M_sand)
    box('road', (9.0, 420, 0.14), M_asph, loc=(0, 150, 0.0), bevel=0.02, segs=1)
    # skyline canyon: tall ruined towers far away, low-rise rubble close to the road
    gap = lambda x, y: abs(x) < 75 and y > 30
    T.skyline((-125, 230), (60, 150), 24, 11, M_conc, hmin=28, hmax=105, gap=gap)
    T.skyline((130, 240), (60, 150), 24, 23, M_conc, hmin=28, hmax=105, gap=gap)
    T.skyline((0, 420), (200, 20), 18, 31, M_conc, hmin=40, hmax=130, gap=lambda x, y: abs(x) < 10, lod_far=2)
    rb = random.Random(77)
    for i in range(34):
        side = -1 if i % 2 else 1
        x = side * rb.uniform(20, 62)
        y = rb.uniform(-60, 230)
        T.building(f'low{i}', rb.uniform(9, 22), rb.uniform(9, 20), rb.uniform(5, 22), M_conc, (x, y, -1.5), 900 + i, tilt=0.04, ruin=0.95, rot=rb.uniform(-0.2, 0.2))
    # wrecks along the road (slalom for the camera)
    CM = T.make_car_mats(4)
    rnd = random.Random(8)
    car_list = cars or [(-4.15, -28, 0.1), (2.9, -22, -0.25), (-3.1, -14, 3.3), (3.4, -9, 0.4), (-2.8, -3, -0.3), (3.0, 3, 2.9),
                                    (-3.4, 9, 0.2), (-3.5, 20, -0.2), (-2.9, 28, 0.5), (0.4, 44, 0.05), (-3.3, 40, 3.2), (3.1, 52, 0.3),
                                    (-2.2, -42, 0.2), (2.4, -38, -0.1), (-3.5, 60, 3.0), (2.8, 70, 0.1)]
    for i, (x, y, yaw) in enumerate(car_list):
        sink = rnd.uniform(0.0, 0.25)
        T.car(f'car{i}', CM, (x, y, ROAD_Z), yaw, rnd, sink=sink, pitch=rnd.uniform(-0.04, 0.04), roll=(math.pi if i == 5 else rnd.uniform(-0.05, 0.05)),
              covered=(i in (1, 4, 8, 11, 13)))
    # pylons + cables
    pm = mats.dark_metal('pylon', (0.08, 0.06, 0.05), 0.6)
    ys = [-60 + 45 * k for k in range(10)]
    for k, y in enumerate(ys):
        T.pylon(f'pyl{k}', (-8.5, y, 0), 16, pm, lean=0.02 * (k % 3 - 1))
        if k:
            T.droop_cable(f'cab{k}', (-8.5 + 1.2, ys[k - 1], 14.9), (-8.5 + 1.2, y, 14.9), 1.6, pm)
            T.droop_cable(f'cabb{k}', (-8.5 - 1.2, ys[k - 1], 14.9), (-8.5 - 1.2, y, 14.9), 1.6, pm)
    # sand drifts / rocks
    T.scatter_rocks((-16, -50, 16, 80), 60, mats.rock(), seed=5, rmin=0.15, rmax=1.1, zfn=fn, avoid=lambda x, y: abs(x) < 4.6)
    return {'fn': fn, 'sky': S}


# =========================================================================== helpers
ROAD_Z = 0.07


def road_ground(x, y):
    return ROAD_Z if abs(x) < 4.4 else 0.0


def integrate(f0, f1, v_fn, y0, f_ref=1):
    """Distance along the path from a speed function; y(f_ref) = y0."""
    d = {f0: 0.0}
    for f in range(f0 + 1, f1 + 110):
        d[f] = d[f - 1] + v_fn(f - 1) / FPS_
    base = d[f_ref]
    return lambda f: y0 + d[int(math.floor(f))] - base + (d[int(math.floor(f)) + 1] - d[int(math.floor(f))]) * (f - math.floor(f))


def key_robot(bot, tr, f0, f1, mode, mix=None, extra=None, over=None):
    for f in range(f0, f1 + 1):
        P = R.gait_pose(tr, f, mode, over=over, mix=mix)
        if extra:
            extra(f, P)
        bot.key_pose(f, P)


# =========================================================================== SHOT 1 — the dead world
def shot1(sc):
    n = 72
    road_world(sc)
    bot = R.Robot('Bot', arm='intact')
    bot.add_scarf()
    v = 0.78
    cad = R.speed_cad(v, 'trudge', 0.30)
    x0, y0 = 0.55, 17.0
    tr = R.Track(-40, n, lambda f: (x0, y0 + v * (f - 1) / FPS_), None, lambda f: cad, ground=road_ground)

    def extra(f, P):
        P.update(eye=0.8, brow=0.14, wind=0.8, ears=(0.6, 0.55), gaze=(0.0, -0.05), seed_glow=9.0, seed_light=12.0, eye_glow=2.4)
        h = P['head']
        P['head'] = (h[0] - 0.12, h[1], h[2])

    key_robot(bot, tr, -40, n, 'trudge', extra=extra)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=(0, -1, 0), wind_speed=1.5)

    cam = Cam(sc, fstop=3.2)
    pts = [(-2.6, -34, 1.8), (-1.9, -22, 1.4), (-0.8, -9, 1.1), (0.9, 3.5, 1.0), (1.7, 11.0, 0.98), (1.9, 13.2, 1.0)]     # glides in and settles BEHIND the walker
    for f in range(1, n + 1):
        u = (f - 1) / (n - 1)
        uu = 1.0 - (1.0 - u) ** 2.2                                   # long ease-out: the camera has slowed to walking pace when it arrives
        p = catmull(pts, uu) + shake(f, 0.012, 0.6, 1)
        rp = Vector((x0, y0 + v * ((f - 1) / FPS_), 0.62 + ROAD_Z))
        tgt = _target_lerp((1.0, 160, 9.0), rp + Vector((0, 0, 0.35)), smoothstep(0.25, 0.9, u))
        lens = lerp(30, 42, smoothstep(0.2, 1.0, u))
        focus = lerp(9.0, max(1.0, (rp - p).length), smoothstep(0.30, 0.92, u))
        cam.key(f, p, tgt + shake(f, 0.02, 0.5, 5), lens=lens, focus=focus, roll=0.03 * math.sin(u * 4.0) + 0.02)
    return n


# =========================================================================== SHOT 2 — the courier looks back and runs
def shot2(sc):
    n = 84
    road_world(sc, cars=[(-3.6, 2, 0.15), (3.4, 8, -0.2), (-3.0, 18, 3.2), (3.6, 24, 0.3), (-3.5, 31, 0.1), (3.2, 40, 2.9), (-3.2, 52, 0.2), (3.5, 60, 0.0),
                         (0.3, 70, 0.1), (-3.4, -8, 0.0), (3.3, -14, 0.2)])
    bot = R.Robot('Bot', arm='intact')
    bot.add_scarf()
    x0 = 0.55
    wrun = lambda f: smoothstep(56, 84, f)
    v_fn = lambda f: lerp(0.8, 2.6, wrun(f))
    ypos = integrate(-46, n, v_fn, 6.0)
    exc = 0.30

    def cad_fn(f):
        w = wrun(f)
        beta = lerp(GAIT_BETA_TRUDGE, GAIT_BETA_RUN, w)
        return v_fn(f) * beta / lerp(0.30, 0.40, w)

    tr = R.Track(-40, n, lambda f: (x0, ypos(f)), None, cad_fn, ground=road_ground)

    def extra(f, P):
        turn = smoothstep(34, 54, f) * (1 - 0.7 * smoothstep(66, 84, f))
        P['look'] = (-5.0, -25.0, 2.5) if turn > 0.02 else None
        P['look_share'] = 0.8 * turn
        P['eye'] = lerp(0.8, 1.0, turn)
        P['brow'] = lerp(0.14, -0.12, turn)
        P['wind'] = lerp(0.8, 1.8, smoothstep(40, 84, f))
        P['ears'] = (lerp(0.6, -0.3, turn), lerp(0.55, -0.25, turn))
        P['seed_glow'] = 10 + 3.5 * turn + 1.2 * math.sin(f * 0.5)
        P['eye_glow'] = lerp(2.6, 5.5, turn)
        P['pupil'] = lerp(0.30, 0.16, turn)
        if turn <= 0.02:
            h = P['head']
            P['head'] = (h[0] - 0.1, h[1], h[2])

    key_robot(bot, tr, -40, n, 'trudge', mix=('run', wrun), extra=extra)
    bot.key_scarf(sc, list(range(-40, n + 1)), wind_dir=lambda f: (0, lerp(-1.0, 1.0, smoothstep(44, 62, f)), 0),
                  wind_speed=lambda f: lerp(1.5, 8.0, smoothstep(44, 70, f)))
    cam = Cam(sc, fstop=2.0)
    rel = [(-1.1, -2.2, 0.35), (-1.7, -0.8, 0.55), (-2.0, 0.6, 0.78), (-1.5, 1.6, 0.95), (-1.0, 2.0, 1.05)]
    tgt_rel = [(0.0, 0.0, 0.25), (0.0, 0.0, 0.5), (0.0, 0.0, 0.7), (0.0, 0.0, 0.88), (0.0, 0.0, 1.0)]
    for f in range(1, n + 1):
        u = (f - 1) / (n - 1)
        uu = ease_in_out(u) * 0.35 + u * 0.65
        rp = Vector((x0, ypos(f), ROAD_Z))
        p = rp + catmull(rel, uu) + shake(f, 0.008, 0.5, 2)
        tg = rp + catmull(tgt_rel, uu) + Vector((0, 0.05, 0))
        lens = lerp(34, 52, smoothstep(0.1, 1.0, u))
        cam.key(f, p, tg + shake(f, 0.01, 0.4, 7), lens=lens, focus=(tg - p).length, roll=0.02 * math.sin(u * 5))
    fill = sky.area_light('fill', (0, 0, 0), (0, 1, 0), 2.0, 260.0, (1.0, 0.78, 0.55))
    fill.parent = cam.obj
    fill.location = (0.2, 0.0, 0.0)
    fill.rotation_euler = (0, 0, 0)
    return n


SHOTS = {1: shot1, 2: shot2}
