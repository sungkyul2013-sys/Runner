"""A sheet of paper with real fold mechanics, used for the child's drawing.

Geometry: a (u, v) grid, denser around the two creases (u = 0.5, v = 0.5).  Every frame the vertices are rebuilt in numpy:
  1. pre-fold relief: paper waviness (anisotropic fbm), cylindrical bow, gravity sag, travelling flutter
  2. crease 1 (vertical, u = 0.5) with fold angle a1, then crease 2 (horizontal, v = 0.5) with fold angle a2.
     A crease is a *rounded* hinge (radius r ~ 1.5 mm): the sheet follows a clothoid-like arc, so layers keep their thickness offset and never intersect.
Angles: 0 = flat, pi = folded flat onto itself (valley folds: the picture ends up inside).  Paper that has been folded never goes fully flat again: the caller
passes a residual angle (0.2-0.4 rad) when 'open', which is what makes it look handled.
Material: drawing colour + data map (R tooth/height, G wax, B alpha -> torn corner), wax-sheen roughness, translucent paper, blank ghosted back side,
keyed 'yellow' and 'dust' Values.
"""
import math
import os

import bpy
import numpy as np

from .core import MB, link, noise_tex, texcoord, math_node, maprange, mix_color, mix_shader, principled

GEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'gen')
PW, PH = 0.420, 0.297


def _crease(s, z0, a, r):
    """Rounded hinge at s = 0 folding the s > 0 side up by angle a.  Returns (s', z') for points at (s, z0)."""
    a = max(a, 1e-4)
    t = np.clip((s + r) / (2 * r), 0.0, 1.0)
    th = a * t
    k = 2 * r / a
    px_in = -r + k * np.sin(th)
    pz_in = k * (1 - np.cos(th))
    px_out = -r + k * math.sin(a) + (s - r) * math.cos(a)
    pz_out = k * (1 - math.cos(a)) + (s - r) * math.sin(a)
    px = np.where(s < -r, s, np.where(s > r, px_out, px_in))
    pz = np.where(s < -r, 0.0, np.where(s > r, pz_out, pz_in))
    return px - z0 * np.sin(th), pz + z0 * np.cos(th)


def _axis(n, power=1.55):
    s = np.linspace(-1.0, 1.0, n + 1)
    return 0.5 + 0.5 * np.sign(s) * np.abs(s) ** power


def _fbm2(shape, rng, scales, weights):
    import cv2
    h, w = shape
    out = np.zeros(shape, np.float32)
    for sc, wt in zip(scales, weights):
        out += wt * cv2.resize(rng.standard_normal((max(2, int(h / sc)), max(2, int(w / sc)))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return out / (np.abs(out).max() + 1e-6)


class Paper:
    def __init__(self, name='Drawing', nx=176, ny=124, w=PW, h=PH, seed=3, color='child_drawing_color.png', data='child_drawing_data.png'):
        self.name, self.w, self.h = name, w, h
        self.nx, self.ny = nx, ny
        u, v = _axis(nx), _axis(ny)
        U, V = np.meshgrid(u, v)
        self.U, self.V = U.ravel().astype(np.float32), V.ravel().astype(np.float32)
        rng = np.random.default_rng(seed)
        # waviness field on the (uniform) uv square, sampled at vertices
        fld = _fbm2((220, 312), rng, (30, 12, 5), (1.0, 0.55, 0.25))
        iu = np.clip((self.U * 311).astype(int), 0, 311)
        iv = np.clip((self.V * 219).astype(int), 0, 219)
        self.wav = fld[iv, iu].astype(np.float32)
        fld2 = _fbm2((220, 312), rng, (9, 4), (1.0, 0.6))
        self.wav2 = fld2[iv, iu].astype(np.float32)
        me = bpy.data.meshes.new(name)
        W = nx + 1
        faces = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(ny) for i in range(nx)]
        me.from_pydata(np.zeros((W * (ny + 1), 3)).tolist(), [], faces)
        uvl = me.uv_layers.new(name='UVMap')
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', vi)
        uv = np.stack([self.U[vi], self.V[vi]], 1).astype(np.float32).ravel()
        uvl.data.foreach_set('uv', uv)
        me.shade_smooth()
        self.me = me
        self.obj = bpy.data.objects.new(name, me)
        link(self.obj)
        self.mat, self.vals = self._material(color, data)
        me.materials.append(self.mat)
        self.shape_fn = None

    # ------------------------------------------------------------------------------------------------ material
    def _material(self, color, data):
        mb = MB(self.name + '_mat')
        ci = bpy.data.images.load(os.path.join(GEN, color))
        di = bpy.data.images.load(os.path.join(GEN, data))
        di.colorspace_settings.name = 'Non-Color'
        uv = mb.n('ShaderNodeUVMap')
        tc = mb.n('ShaderNodeTexImage', image=ci, interpolation='Cubic')
        td = mb.n('ShaderNodeTexImage', image=di, interpolation='Cubic')
        mb.l(uv.outputs[0], tc.inputs['Vector'])
        mb.l(uv.outputs[0], td.inputs['Vector'])
        sep = mb.n('ShaderNodeSeparateColor')
        mb.l(td.outputs['Color'], sep.inputs['Color'])
        yellow = mb.n('ShaderNodeValue')
        yellow.name = 'yellow'
        dust = mb.n('ShaderNodeValue')
        dust.name = 'dust'
        # ageing tint + dust speckle
        col = mix_color(mb, math_node(mb, 'MULTIPLY', yellow.outputs[0], 0.85), tc.outputs['Color'], (0.92, 0.70, 0.40), blend='MULTIPLY')
        nz = noise_tex(mb, 90.0, 6.0, 0.6, texcoord(mb).outputs['Object'])
        dm = math_node(mb, 'MULTIPLY', maprange(mb, nz.outputs['Fac'], 0.35, 0.8), dust.outputs[0], True)
        col = mix_color(mb, dm, col, (0.42, 0.34, 0.25))
        bump = mb.n('ShaderNodeBump', {'Strength': 0.45, 'Distance': 0.0006})
        mb.l(sep.outputs['Red'], bump.inputs['Height'])
        rough = maprange(mb, sep.outputs['Green'], 0.0, 1.0, 0.80, 0.42)
        rough = math_node(mb, 'MAXIMUM', rough, math_node(mb, 'MULTIPLY', dm, 0.95))
        front = principled(mb, **{'Specular IOR Level': 0.35})
        mb.l(col, front.inputs['Base Color'])
        mb.l(rough, front.inputs['Roughness'])
        mb.l(bump.outputs['Normal'], front.inputs['Normal'])
        tr = mb.n('ShaderNodeBsdfTranslucent')
        mb.l(col, tr.inputs['Color'])
        paper = mix_shader(mb, 0.22, front.outputs['BSDF'], tr.outputs['BSDF'])
        # back side: blank paper with the drawing ghosting through
        bk_col = mix_color(mb, 0.16, (0.93, 0.90, 0.82), tc.outputs['Color'])
        bk = principled(mb, **{'Roughness': 0.85})
        mb.l(mix_color(mb, math_node(mb, 'MULTIPLY', yellow.outputs[0], 0.8), bk_col, (0.9, 0.7, 0.42), blend='MULTIPLY'), bk.inputs['Base Color'])
        bk_s = mix_shader(mb, 0.25, bk.outputs['BSDF'], tr.outputs['BSDF'])
        mb.l(bk_col, tr.inputs['Color']) if False else None
        geo = mb.n('ShaderNodeNewGeometry')
        both = mix_shader(mb, geo.outputs['Backfacing'], paper, bk_s)
        tp = mb.n('ShaderNodeBsdfTransparent')
        a = maprange(mb, sep.outputs['Blue'], 0.35, 0.65)
        mb.finish(mix_shader(mb, a, tp.outputs['BSDF'], both))
        return mb.m, {'yellow': yellow.outputs[0], 'dust': dust.outputs[0]}

    # ------------------------------------------------------------------------------------------------ shape
    def shape(self, a1=0.0, a2=0.0, wr=0.0, bow=0.0, bow_y=0.0, sag=0.0, flutter=0.0, ph=0.0, r=0.0022, twist=0.0):
        U, V = self.U, self.V
        X = (U - 0.5) * self.w
        Y = (V - 0.5) * self.h
        Z = np.zeros_like(X)
        if wr:
            Z += wr * (0.8 * self.wav + 0.35 * self.wav2)
        if bow:
            Z += bow * (1.0 - (2 * U - 1) ** 2)
        if bow_y:
            Z += bow_y * (1.0 - (2 * V - 1) ** 2)
        if sag:
            Z += sag * (1.0 - V) ** 2.2
        if flutter:
            Z += flutter * np.sin(U * 5.2 + ph) * np.sin(V * 3.1 - ph * 0.7) * (0.35 + V)
        if twist:
            Z += twist * (U - 0.5) * (V - 0.5) * 2.0
        if a1 > 1e-4:
            X, Z = _crease(X, Z, a1, r)
        if a2 > 1e-4:
            Y, Z = _crease(Y, Z, a2, r)
        return np.stack([X, Y, Z], 1).astype(np.float32)

    def apply(self, **kw):
        p = self.shape(**kw)
        self.me.vertices.foreach_set('co', p.ravel())
        self.me.update()

    def animate(self, fn):
        """fn(frame) -> dict(shape kwargs) and optional 'pose': 4x4 Matrix (world).  Re-evaluated on every frame change (also by the renderer)."""
        self.shape_fn = fn

        def handler(scene, *a):
            d = dict(fn(scene.frame_current))
            pose = d.pop('pose', None)
            self.apply(**d)
            if pose is not None:
                self.obj.matrix_world = pose
        bpy.app.handlers.frame_change_pre.append(handler)
        self._handler = handler
        handler(bpy.context.scene)
