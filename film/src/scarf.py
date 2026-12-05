"""Scarf tail: our own Verlet cloth (numpy), played back through shape keys (so Cycles motion blur just works).

Why not Blender's cloth: animated force fields reset its cache every frame.  Here wind is any python function of time,
the neck anchor follows the real rig transform and the body is a handful of collision boxes."""
import math

import bpy
import numpy as np
from mathutils import Vector, Matrix

from .core import obj_from_mesh

FPS = 24


class ScarfSim:
    def __init__(self, length=0.95, width=0.15, nl=46, nw=6, taper=0.38, anchor=(0.0, -0.07, 0.348), pin_rows=2):
        self.nl, self.nw = nl, nw
        self.length, self.width = length, width
        rest = []
        for j in range(nl + 1):
            t = j / nl
            w = width * (1.0 - taper * t)
            for i in range(nw + 1):
                u = i / nw - 0.5
                rest.append((u * w + anchor[0], anchor[1] - t * length, anchor[2]))
        self.rest_local = np.array(rest, dtype=np.float64)          # torso-local rest layout
        self.n = len(rest)
        self.pin_rows = pin_rows
        idx = lambda j, i: j * (nw + 1) + i
        cons = []
        for j in range(nl + 1):
            for i in range(nw + 1):
                if i < nw:
                    cons.append((idx(j, i), idx(j, i + 1), 1.0))
                if j < nl:
                    cons.append((idx(j, i), idx(j + 1, i), 1.0))
                if i < nw and j < nl:
                    cons.append((idx(j, i), idx(j + 1, i + 1), 0.8))
                    cons.append((idx(j, i + 1), idx(j + 1, i), 0.8))
                if j + 2 <= nl:
                    cons.append((idx(j, i), idx(j + 2, i), 0.18))      # bending
                if i + 2 <= nw:
                    cons.append((idx(j, i), idx(j, i + 2), 0.10))
        self.ci = np.array([c[0] for c in cons])
        self.cj = np.array([c[1] for c in cons])
        self.cw = np.array([c[2] for c in cons])[:, None]
        self.crest = np.linalg.norm(self.rest_local[self.ci] - self.rest_local[self.cj], axis=1)[:, None]
        # faces for normals
        faces = []
        for j in range(nl):
            for i in range(nw):
                faces.append((idx(j, i), idx(j, i + 1), idx(j + 1, i + 1), idx(j + 1, i)))
        self.faces = faces
        self.P = None
        self.V = None

    # ---- helpers
    def normals(self, P):
        g = P.reshape(self.nl + 1, self.nw + 1, 3)
        du = np.zeros_like(g)
        dv = np.zeros_like(g)
        du[:, 1:-1] = g[:, 2:] - g[:, :-2]
        du[:, 0] = g[:, 1] - g[:, 0]
        du[:, -1] = g[:, -1] - g[:, -2]
        dv[1:-1] = g[2:] - g[:-2]
        dv[0] = g[1] - g[0]
        dv[-1] = g[-1] - g[-2]
        n = np.cross(du, dv)
        l = np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
        return (n / l).reshape(-1, 3)

    def collide(self, P, Mt, Mt_inv, margin=0.011):
        """Push particles out of torso / pack / head boxes (defined in torso-local space)."""
        L = (Mt_inv[:3, :3] @ P.T).T + Mt_inv[:3, 3]
        out = np.zeros_like(L)
        for (cx, cy, cz, hx, hy, hz) in ((0.0, 0.0, 0.19, 0.155, 0.12, 0.155), (0.0, -0.158, 0.17, 0.095, 0.044, 0.115),
                                         (0.0, 0.0, 0.50, 0.155, 0.12, 0.115), (0.0, -0.005, 0.30, 0.20, 0.10, 0.035)):
            d = L - np.array([cx, cy, cz])
            half = np.array([hx + margin, hy + margin, hz + margin])
            inside = (np.abs(d) < half).all(axis=1)
            if not inside.any():
                continue
            pen = half - np.abs(d)                       # penetration depth along each axis
            ax = np.argmin(pen, axis=1)
            sgn = np.sign(d[np.arange(len(d)), ax])
            sgn[sgn == 0] = 1.0
            push = np.zeros_like(L)
            push[np.arange(len(d)), ax] = sgn * pen[np.arange(len(d)), ax]
            L = L + push * inside[:, None]
        return (Mt[:3, :3] @ L.T).T + Mt[:3, 3]

    def run(self, frames, Mt_of, wind_of, gravity=5.5, k_n=7.0, k_d=0.9, sub=6, iters=14, damp=0.996, pin_rows=None, gust=1.0):
        """frames: ascending ints.  Mt_of(f) -> 4x4 world matrix of torso (numpy).  wind_of(f) -> world wind velocity (3,).
        Returns {f: positions (n,3)} (world)."""
        pin_rows = self.pin_rows if pin_rows is None else pin_rows
        npin = pin_rows * (self.nw + 1)
        f0 = frames[0]
        Mt = Mt_of(f0)
        P = (Mt[:3, :3] @ self.rest_local.T).T + Mt[:3, 3]
        # start hanging (not straight out)
        self.P = P.copy()
        self.V = np.zeros_like(P)
        prev = P.copy()
        out = {}
        h = 1.0 / FPS / sub
        for fi, f in enumerate(frames):
            Mt = Mt_of(f)
            Mt_inv = np.linalg.inv(Mt)
            Mt_n = Mt_of(f + 1) if (f + 1) in frames or True else Mt
            for s in range(sub):
                tt = (f + s / sub) / FPS
                u = s / sub
                Mcur = Mt * (1 - u) + Mt_n * u
                pins = (Mcur[:3, :3] @ self.rest_local[:npin].T).T + Mcur[:3, 3]
                P = self.P
                vel = (P - prev) / h
                n = self.normals(P)
                w = np.array(wind_of(f + u))
                # gusty, spatially varying wind
                gx = np.sin(P[:, 1] * 3.1 + tt * 7.3) * np.cos(P[:, 2] * 2.3 + tt * 5.1)
                gy = np.sin(P[:, 0] * 4.1 + tt * 6.1 + 1.3)
                gz = np.cos(P[:, 1] * 2.7 - tt * 8.9)
                wl = w[None, :] * (1.0 + 0.35 * gust * gx[:, None]) + gust * 0.9 * np.stack([gy, 0.5 * gx, gz], axis=1) * (np.linalg.norm(w) * 0.12 + 0.05)
                rv = wl - vel
                acc = np.zeros_like(P)
                acc[:, 2] -= gravity
                acc += k_n * np.sum(n * rv, axis=1, keepdims=True) * n + k_d * rv * 0.25
                newP = P + (P - prev) * damp + acc * h * h
                newP[:npin] = pins
                prev = P
                for it in range(iters):
                    d = newP[self.cj] - newP[self.ci]
                    l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                    corr = (l - self.crest) / l * d * 0.5 * self.cw
                    acc_c = np.zeros_like(newP)
                    cnt = np.zeros((len(newP), 1))
                    np.add.at(acc_c, self.ci, corr)
                    np.add.at(acc_c, self.cj, -corr)
                    np.add.at(cnt, self.ci, self.cw)
                    np.add.at(cnt, self.cj, self.cw)
                    newP += acc_c / np.maximum(cnt, 1.0) * 1.35
                    newP[:npin] = pins
                newP = self.collide(newP, Mcur, np.linalg.inv(Mcur))
                newP[:npin] = pins
                self.P = newP
            out[f] = self.P.copy()
        return out


def build_mesh(sim, mat, name='scarf'):
    nl, nw = sim.nl, sim.nw
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in sim.rest_local], [], sim.faces)
    me.update()
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            j, i = divmod(vi, nw + 1)
            uv.data[li].uv = (i / nw, j / nl * sim.length / sim.width)
    me.shade_smooth()
    me.materials.append(mat)
    return me


def bake_shape_keys(obj, frames, positions, keep=None):
    """positions {f: (n,3)}; one absolute shape key per frame, value 1 on its frame (linear), 0 elsewhere."""
    obj.shape_key_add(name='Basis', from_mix=False)
    frames = [f for f in frames if keep is None or keep(f)]
    for k, f in enumerate(frames):
        sk = obj.shape_key_add(name=f'f{f}', from_mix=False)
        sk.data.foreach_set('co', positions[f].astype(np.float32).ravel())
        sk.value = 0.0
        sk.slider_max = 1.0
        for ff, val in ((f - 1, 0.0), (f, 1.0), (f + 1, 0.0)):
            sk.value = val
            sk.keyframe_insert('value', frame=ff)
        fc = None
    # linear interpolation on all shape-key value curves
    ad = obj.data.shape_keys.animation_data
    act = ad.action
    fcs = []
    if hasattr(act, 'fcurves'):
        fcs = list(act.fcurves)
    else:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs.extend(cb.fcurves)
    for fc in fcs:
        for p in fc.keyframe_points:
            p.interpolation = 'LINEAR'
