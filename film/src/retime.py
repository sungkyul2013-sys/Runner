"""Slow the action of a shot down and make its camera move continuously.

`SPEC[shot]` is a list of (anim_frame_a, anim_frame_b, factor): the animation between a and b is stretched by `factor` (1.5 = 50 % slower).
Everything keyed in the shot (robot, props, lights, materials, camera) is retimed by moving the keyframes, so the result is a true
slow-down of the 3D scene (motion blur included), not interpolated video.  Afterwards the camera is re-sampled at every output frame and
low-pass filtered, which removes velocity jumps between waypoints and any residual shake: the move becomes one continuous glide.
"""
import math

import numpy as np

# default factor and per-shot overrides (anim-frame ranges that are stretched more: the seed hand-over, the planting)
BASE = 1.5
SPEC = {
    1: [(-1000, 1000, 1.6)],
    2: [(-1000, 1000, 1.5)],
    3: [(-1000, 1000, 1.5)],
    4: [(-1000, 1000, 1.5)],
    5: [(-1000, 30, 1.5), (30, 62, 2.4), (62, 1000, 1.5)],
    6: [(-1000, 1000, 1.5)],
    7: [(-1000, 1000, 1.5)],
}
SIGMA = {1: 6.0, 2: 5.0, 3: 5.0, 4: 5.0, 5: 6.0, 6: 6.0, 7: 8.0}      # camera low-pass (output frames)
SHUTTER = 0.65


def knots(shot, n):
    """[(anim_frame, out_frame)] piecewise-linear map, and the output length."""
    spec = SPEC.get(shot)
    if not spec:
        return [(1.0, 1.0), (float(n), float(n))], n
    pts = [(1.0, 1.0)]
    cur_a, cur_o = 1.0, 1.0
    cuts = sorted({float(a) for a, b, f in spec} | {float(b) for a, b, f in spec} | {float(n)})
    cuts = [c for c in cuts if 1.0 < c <= n]
    for c in cuts:
        mid = (cur_a + c) / 2.0
        fac = next((f for a, b, f in spec if a <= mid < b), BASE)
        cur_o += (c - cur_a) * fac
        cur_a = c
        pts.append((cur_a, cur_o))
    return pts, int(math.floor(cur_o + 1e-6))


def out_len(shot, n):
    return knots(shot, n)[1]


def _map(x, pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if x <= xs[0]:
        s = (ys[1] - ys[0]) / (xs[1] - xs[0])
        return ys[0] + (x - xs[0]) * s
    if x >= xs[-1]:
        s = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
        return ys[-1] + (x - xs[-1]) * s
    return float(np.interp(x, xs, ys))


def _fcurves(act):
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def warp_keys(bpy, pts):
    """Move every keyframe of every action through the time map."""
    for act in bpy.data.actions:
        for fc in _fcurves(act):
            for k in fc.keyframe_points:
                k.co.x = _map(k.co.x, pts)
                k.handle_left.x = _map(k.handle_left.x, pts)
                k.handle_right.x = _map(k.handle_right.x, pts)
            fc.update()


def _gauss(a, sigma):
    r = int(math.ceil(sigma * 3.0))
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    w /= w.sum()
    n = len(a)
    head = 2 * a[0] - a[1:r + 1][::-1] if n > r else np.repeat(a[:1], r, 0)
    tail = 2 * a[-1] - a[-r - 1:-1][::-1] if n > r else np.repeat(a[-1:], r, 0)
    pad = np.concatenate([head, a, tail], 0)
    return np.stack([np.convolve(pad[:, i], w, mode='valid') for i in range(a.shape[1])], 1)


def smooth_camera(bpy, sc, n, sigma):
    cam = sc.camera
    od, dd = cam, cam.data
    rows, fs = [], []
    for f in range(1, n + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        e = ce.rotation_euler
        rows.append([*ce.location, e.x, e.y, e.z, ce.data.lens, ce.data.dof.focus_distance, ce.data.dof.aperture_fstop])
    a = np.array(rows, np.float64)
    # keep continuity of the Euler angles (no 2*pi jumps) before filtering
    for c in (3, 4, 5):
        a[:, c] = np.unwrap(a[:, c])
    b = _gauss(a, sigma)
    # re-key
    od.animation_data_clear()
    dd.animation_data_clear()
    dd.dof.aperture_fstop = float(a[0, 8])
    vary_fstop = float(np.ptp(a[:, 8])) > 1e-4
    for i, f in enumerate(range(1, n + 1)):
        od.location = tuple(b[i, 0:3])
        od.rotation_euler = tuple(b[i, 3:6])
        dd.lens = float(b[i, 6])
        dd.dof.focus_distance = float(max(0.05, b[i, 7]))
        od.keyframe_insert('location', frame=f)
        od.keyframe_insert('rotation_euler', frame=f)
        dd.keyframe_insert('lens', frame=f)
        dd.dof.keyframe_insert('focus_distance', frame=f)
        if vary_fstop:
            dd.dof.aperture_fstop = float(b[i, 8])
            dd.dof.keyframe_insert('aperture_fstop', frame=f)
    sc.frame_set(1)


def apply(bpy, sc, shot, n):
    """Called by render.py after the shot is built.  Returns the new frame count."""
    if shot not in SPEC:
        return n
    pts, n2 = knots(shot, n)
    warp_keys(bpy, pts)
    smooth_camera(bpy, sc, n2, SIGMA.get(shot, 5.0))
    sc.render.motion_blur_shutter = SHUTTER
    return n2
