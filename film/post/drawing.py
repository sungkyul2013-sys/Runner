"""The child's crayon drawing, painted procedurally (no image model): wax-crayon strokes on toothy paper.

    python post/drawing.py [--w 4096] [--out assets/gen]

Writes  child_drawing_color.png  (sRGB, A4 landscape, 1.414:1)
        child_drawing_data.png   (R = paper height / crayon-smoothed tooth, G = wax mask, B = paper alpha (torn corner))
Method: every colour is a *layer*.  Strokes (wobbly zig-zag scribbles, outlines, flicks) are drawn into a pressure canvas;
pigment only lands where  pressure - paper_tooth > threshold  (that is what makes crayon look like crayon), layers are
composited wax-over-paper, then fold wear, tape and a torn corner are baked.  Composition coordinates are fractions of the sheet height.
"""
import argparse
import math
import os

import cv2
import numpy as np

cv2.setNumThreads(2)
ASPECT = 1.4142


def fbm(w, h, scales, weights, rng):
    out = np.zeros((h, w), np.float32)
    for s, wt in zip(scales, weights):
        sw, sh = max(2, int(w / s)), max(2, int(h / s))
        out += wt * cv2.resize(rng.random((sh, sw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    out -= out.mean()
    return out / (out.std() + 1e-6)


class Sheet:
    def __init__(self, W, seed=5):
        self.W, self.H = W, int(round(W / ASPECT))
        self.rng = np.random.default_rng(seed)
        W, H = self.W, self.H
        r = self.rng
        # paper: tooth (what crayon catches on) = fine fibre + medium grain + soft blotches
        self.tooth = np.clip(0.5 + 0.20 * fbm(W, H, (1.6, 3.2, 7, 22), (0.55, 0.9, 0.7, 0.35), r), 0, 1)
        blot = fbm(W, H, (150, 420), (1.0, 0.7), r)
        fib = cv2.GaussianBlur(r.random((H, W)).astype(np.float32), (0, 0), 0.8)
        base = np.array([0.968, 0.950, 0.905], np.float32)
        self.img = np.ones((H, W, 3), np.float32) * base
        self.img *= (1.0 + 0.012 * blot[..., None] + 0.020 * (fib[..., None] - 0.5))
        self.wax = np.zeros((H, W), np.float32)
        self.u = H                                              # 1.0 sheet-height in px

    # ---------------------------------------------------------------- stroke geometry
    def P(self, x, y):
        return (x * self.u, y * self.u)

    def wob(self, pts, amp=0.004, step=0.004, freq=0.05, closed=False):
        """Resample a polyline and push it around with smooth low-frequency noise (hand tremor)."""
        pts = np.asarray(pts, np.float32)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        seg = np.hypot(*np.diff(pts, axis=0).T)
        L = np.concatenate([[0], np.cumsum(seg)])
        n = max(3, int(L[-1] / step))
        s = np.linspace(0, L[-1], n)
        x = np.interp(s, L, pts[:, 0])
        y = np.interp(s, L, pts[:, 1])
        k = max(3, int(L[-1] / freq) + 2)
        ph = self.rng.random((2, k)).astype(np.float32) * 2 - 1
        t = np.linspace(0, k - 1, n)
        ox = np.interp(t, np.arange(k), ph[0]) * amp
        oy = np.interp(t, np.arange(k), ph[1]) * amp
        ox += 0.35 * amp * np.sin(s * 37.0 + self.rng.random() * 6)
        oy += 0.35 * amp * np.sin(s * 41.0 + self.rng.random() * 6)
        if closed:
            ox[-1], oy[-1] = ox[0], oy[0]
        return np.stack([x + ox, y + oy], 1)

    def blob(self, c, rx, ry, n=36, jit=0.07, rot=0.0, seed_off=0):
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        k = self.rng.random(n) * 2 - 1
        k = np.convolve(np.r_[k, k, k], np.ones(5) / 5, 'same')[n:2 * n]
        rr = 1 + jit * k * 2.2
        x = c[0] + rx * rr * np.cos(a)
        y = c[1] + ry * rr * np.sin(a)
        if rot:
            dx, dy = x - c[0], y - c[1]
            x, y = c[0] + dx * math.cos(rot) - dy * math.sin(rot), c[1] + dx * math.sin(rot) + dy * math.cos(rot)
        return np.stack([x, y], 1)

    def mask(self, polys, minus=()):
        m = np.zeros((self.H, self.W), np.uint8)
        for p in polys:
            cv2.fillPoly(m, [(np.asarray(p) * self.u).astype(np.int32)], 255)
        for p in minus:
            cv2.fillPoly(m, [(np.asarray(p) * self.u).astype(np.int32)], 0)
        return m

    # ---------------------------------------------------------------- drawing into a layer
    def draw(self, canvas, pts, w, p0=0.85, p1=1.0, taper=True):
        """Poly-line with varying pressure; canvas is uint8 (0..255 = pressure), width w in sheet-height units."""
        pts = np.asarray(pts) * self.u
        n = len(pts)
        if n < 2:
            return
        ph = self.rng.random() * 6.28
        k = np.arange(n) / max(1, n - 1)
        pr = p0 + (p1 - p0) * (0.5 + 0.5 * np.sin(k * 9.0 * (0.5 + self.rng.random()) + ph))
        if taper:
            pr = pr * np.clip(np.minimum(k * n / 6.0, (1 - k) * n / 6.0) * 0.6 + 0.55, 0, 1)
        th = max(1, int(round(w * self.u)))
        for i in range(n - 1):
            col = int(np.clip(pr[i], 0, 1) * 255)
            cv2.line(canvas, (int(pts[i, 0]), int(pts[i, 1])), (int(pts[i + 1, 0]), int(pts[i + 1, 1])), col, th, cv2.LINE_AA)

    def scribble(self, canvas, region, angle, spacing, w, over=0.012, amp=0.003, p0=0.8, p1=1.0, jitter=6.0, zig=True):
        """Parallel zig-zag fill like a child colouring in; `region` is a uint8 mask; strokes may overshoot the edge."""
        ys, xs = np.nonzero(region[::8, ::8])
        if len(xs) == 0:
            return
        x0, x1, y0, y1 = xs.min() * 8, xs.max() * 8, ys.min() * 8, ys.max() * 8
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        R = math.hypot(x1 - x0, y1 - y0) / 2 + 20
        sp = spacing * self.u
        n = int(2 * R / sp) + 1
        path = []
        flip = False
        for i in range(n):
            off = -R + i * sp + self.rng.uniform(-0.25, 0.25) * sp
            a = angle + math.radians(self.rng.uniform(-jitter, jitter))
            dx, dy = math.cos(a), math.sin(a)
            nx, ny = -dy, dx
            t = np.arange(-R, R, 5.0)
            px = cx + dx * t + nx * off
            py = cy + dy * t + ny * off
            ix, iy = px.astype(int), py.astype(int)
            ok = (ix >= 0) & (ix < self.W) & (iy >= 0) & (iy < self.H)
            hit = np.zeros(len(t), bool)
            hit[ok] = region[iy[ok], ix[ok]] > 0
            if not hit.any():
                continue
            idx = np.nonzero(hit)[0]
            ta, tb = t[idx[0]], t[idx[-1]]
            ov = over * self.u
            ta += self.rng.uniform(-0.4, 1.0) * ov
            tb += self.rng.uniform(-0.4, 1.0) * ov
            A = (cx + dx * ta + nx * off, cy + dy * ta + ny * off)
            B = (cx + dx * tb + nx * off, cy + dy * tb + ny * off)
            path += [B, A] if flip else [A, B]
            flip = not flip if zig else flip
            if not zig:
                path += []
        if len(path) < 2:
            return
        pth = self.wob(np.array(path) / self.u, amp=amp, step=0.006, freq=0.10)
        self.draw(canvas, pth, w, p0, p1, taper=False)

    def layer(self, canvases, color, opac=0.93, gain=1.0, thr=0.30, soft=0.32, kt=1.25, wax=1.0, vary=0.06):
        """Composite pressure canvases (uint8 list, summed) with paper tooth: pigment only lands on the tooth peaks unless pressed hard."""
        Pm = np.zeros((self.H, self.W), np.float32)
        for c in canvases:
            Pm += c.astype(np.float32) / 255.0
        Pm = cv2.GaussianBlur(Pm, (0, 0), 0.7) * gain
        if not np.any(Pm > 0.02):
            return np.zeros_like(Pm)
        a = np.clip((Pm + (self.tooth - 0.5) * kt - thr) / soft, 0, 1)
        a = a * a * (3 - 2 * a) * opac * np.clip(Pm / 0.12, 0, 1)
        col = np.array(color, np.float32)
        # per-pixel colour drift (crayon is never even) + darker where pressed
        drift = 1.0 + vary * cv2.resize(self.rng.standard_normal((self.H // 90 + 2, self.W // 90 + 2)).astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_CUBIC)
        dark = 1.0 - 0.10 * np.clip(Pm - 1.0, 0, 1)
        c = np.clip(col[None, None, :] * (drift * dark)[..., None], 0, 1)
        sub = self.img * c * 1.06                                # subtractive-ish overprint
        tgt = 0.62 * c + 0.38 * np.clip(sub, 0, 1)
        self.img = self.img * (1 - a[..., None]) + tgt * a[..., None]
        self.wax = np.maximum(self.wax, a * wax)
        return a

    def canvas(self):
        return np.zeros((self.H, self.W), np.uint8)


def paint(W=4096, seed=5):
    S = Sheet(W, seed)
    rng = S.rng
    u = S.u
    asp = ASPECT

    def bend(pts, n=26):
        """Catmull-Rom through hand-placed control points: arms and limbs get a real, slightly lazy curve instead of a ruler line."""
        q = np.asarray(pts, np.float32)
        q = np.vstack([q[:1] * 2 - q[1], q, q[-1:] * 2 - q[-2]])
        out = []
        for i in range(1, len(q) - 2):
            for t in np.linspace(0, 1, n, endpoint=False):
                t2, t3 = t * t, t * t * t
                out.append(0.5 * ((2 * q[i]) + (-q[i - 1] + q[i + 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t2 + (-q[i - 1] + 3 * q[i] - 3 * q[i + 1] + q[i + 2]) * t3))
        out.append(q[-2])
        return np.asarray(out)

    def limb(pts, w, col, amp=0.0042, opac=0.95):
        """A child's arm: curved path, two slightly different strokes (the second one re-traces the first, a hair off), width changes along it."""
        path = bend(pts)
        outline(path, w, col, closed=False, amp=amp, opac=opac)
        outline(path + np.array([0.0016, -0.0012], np.float32), w * 0.72, col, closed=False, amp=amp * 0.8, p=(0.55, 0.85), opac=opac * 0.7)

    def outline(pts, w, col, closed=True, amp=0.003, p=(0.85, 1.0), opac=0.95, passes=1, sloppy=False):
        if sloppy and closed:                                         # a hand-drawn circle: the pen runs past the start and misses it a little
            pts = np.asarray(pts, np.float32)
            k = max(3, len(pts) // 7)
            c = pts.mean(0)
            pts = np.vstack([pts, pts[:k] + (pts[:k] - c) * 0.07 + np.array([0.0012, 0.001], np.float32)])
            closed = False
        cs = []
        for _ in range(passes):
            c = S.canvas()
            S.draw(c, S.wob(pts, amp=amp, step=0.004, freq=0.07, closed=closed), w, *p)
            cs.append(c)
        S.layer(cs, col, opac=opac, thr=0.2, wax=0.8)

    def union_contour(polys, eps=0.0012):
        m = S.mask(polys)
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        return [cv2.approxPolyDP(c, eps * S.u, True)[:, 0, :].astype(np.float32) / S.u for c in cnts if len(c) > 20]

    def cloud_polys(cx, cy, k):
        return [S.blob((cx + dx * k, cy + dy * k), r * k, r * k * 0.82, 20, 0.09)
                for dx, dy, r in ((0, 0.0, 0.62), (-0.85, 0.22, 0.46), (0.88, 0.20, 0.50), (-0.30, -0.38, 0.50), (0.38, -0.30, 0.44), (1.55, 0.28, 0.34), (-1.45, 0.30, 0.30))]

    # ---- tree geometry first (the sky leaves its crown blank) --------------------------------------------------------
    tx = 1.06
    can_c = (tx + 0.004, 0.335)
    puffs = [(0, 0, 0.150), (-0.115, 0.02, 0.105), (0.115, 0.0, 0.110), (-0.065, -0.105, 0.108), (0.075, -0.108, 0.104), (-0.13, -0.075, 0.080), (0.145, -0.065, 0.080),
             (-0.095, 0.105, 0.088), (0.09, 0.100, 0.090), (0.0, 0.125, 0.085), (0.0, -0.150, 0.075), (-0.18, 0.045, 0.066), (0.18, 0.045, 0.068), (-0.045, 0.02, 0.12), (0.05, -0.03, 0.12)]
    clusters = [S.blob((can_c[0] + dx, can_c[1] + dy), r * 1.06, r * 0.96, 26, 0.07) for dx, dy, r in puffs]

    # ---- sky: crayon blue all the way down to the hills, darker overhead, pale at the horizon, scalloped clouds left blank -------
    hor = [(x, 0.70 + 0.012 * math.sin(x * 6) + 0.008 * math.sin(x * 17 + 1)) for x in np.linspace(-0.05, asp + 0.05, 50)]
    sky_poly = [(-0.05, -0.05)] + hor + [(asp + 0.05, -0.05)]
    cloud_sets = [cloud_polys(0.66, 0.135, 0.075), cloud_polys(0.40, 0.31, 0.050), cloud_polys(1.28, 0.075, 0.062), cloud_polys(0.12, 0.46, 0.042), cloud_polys(0.60, 0.46, 0.036)]
    clouds = [b for cs_ in cloud_sets for b in cs_]
    sun_hole = S.blob((0.20, 0.150), 0.078, 0.078, 30, 0.07)
    sky_m = S.mask([sky_poly], minus=clouds + [sun_hole] + clusters)
    cs = []
    for ang in (0.04, -0.05, 0.12):
        c = S.canvas()
        S.scribble(c, sky_m, ang, 0.0125, 0.026, over=0.014, amp=0.0035, p0=0.55, p1=0.95)
        cs.append(c)
    S.layer(cs, (0.42, 0.70, 0.93), opac=0.88, thr=0.22, wax=0.85)
    def wavy_region(y_edge, amp, above=True):
        xs_ = np.linspace(-0.05, asp + 0.05, 40)
        edge = [(x, y_edge + amp * math.sin(x * 7.3 + y_edge * 11) + amp * 0.6 * math.sin(x * 19 + 1.3)) for x in xs_]
        poly = [(-0.05, -0.05 if above else 1.0)] + edge + [(asp + 0.05, -0.05 if above else 1.0)]
        return S.mask([poly])
    for y_edge, amp, col, op, angs in ((0.36, 0.045, (0.30, 0.55, 0.88), 0.50, (0.55, -0.45)), (0.20, 0.040, (0.22, 0.46, 0.84), 0.55, (-0.5, 0.45)),
                                       (0.47, 0.040, (0.74, 0.88, 0.97), 0.55, (0.20, -0.30)), (0.58, 0.030, (0.84, 0.93, 0.99), 0.65, (-0.15, 0.25))):
        m_ = cv2.bitwise_and(sky_m, wavy_region(y_edge, amp, above=(y_edge < 0.4)))
        cs = []
        for ang in angs:
            c = S.canvas()
            S.scribble(c, m_, ang, 0.024, 0.024, over=0.012, amp=0.004, p0=0.3, p1=0.7)
            cs.append(c)
        S.layer(cs, col, opac=op, thr=0.32, wax=0.7)
    for cset in cloud_sets:
        cm_ = S.mask(cset)
        ys_ = np.nonzero(cm_.any(1))[0]
        c = S.canvas()
        S.scribble(c, cm_, -0.25, 0.011, 0.020, over=0.004, amp=0.002, p0=0.45, p1=0.8)
        S.layer([c], (0.99, 0.99, 1.0), opac=0.92, thr=0.2, wax=0.5)
        low = cm_.copy()
        low[:int(ys_.min() + 0.55 * (ys_.max() - ys_.min()))] = 0
        c = S.canvas()
        S.scribble(c, low, 0.1, 0.012, 0.016, over=0.004, amp=0.002, p0=0.3, p1=0.5)
        S.layer([c], (0.80, 0.88, 0.97), opac=0.65, thr=0.25, wax=0.6)
        for cont in union_contour(cset):
            outline(cont, 0.006, (0.52, 0.72, 0.92), amp=0.0025, p=(0.4, 0.62), opac=0.7)

    # ---- sun -----------------------------------------------------------------------------------------------------------
    sc, sr = (0.20, 0.30 * 0.0 + 0.150), 0.070
    disc = S.blob(sc, sr, sr, 30, 0.085)
    sm = S.mask([disc])
    cs = []
    for ang in (0.5, -0.8, 1.6):
        c = S.canvas()
        S.scribble(c, sm, ang, 0.012, 0.022, over=0.007, amp=0.002, p0=0.8, p1=1.0)
        cs.append(c)
    S.layer(cs, (1.0, 0.84, 0.16), opac=0.97, thr=0.12, wax=1.0)
    outline(disc * 1.0, 0.010, (0.98, 0.52, 0.10), amp=0.0032, sloppy=True)
    for k in range(10):
        a = k / 10 * 2 * math.pi + 0.2
        r0, r1 = sr * 1.35, sr * (1.75 + 0.35 * rng.random())
        outline([(sc[0] + r0 * math.cos(a), sc[1] + r0 * math.sin(a)), (sc[0] + r1 * math.cos(a), sc[1] + r1 * math.sin(a))], 0.011, (1.0, 0.7, 0.12), closed=False, amp=0.0015)
    # sun face (child's thing)
    for ex in (-0.022, 0.022):
        outline(S.blob((sc[0] + ex, sc[1] - 0.012), 0.005, 0.005, 10, 0.2), 0.007, (0.55, 0.28, 0.08), amp=0.0012, p=(0.9, 1.0), sloppy=True)
    outline([(sc[0] - 0.03, sc[1] + 0.018), (sc[0], sc[1] + 0.034), (sc[0] + 0.03, sc[1] + 0.018)], 0.006, (0.75, 0.3, 0.08), closed=False, amp=0.0012)

    # ---- far hills, a village and small trees --------------------------------------------------------------------------
    def crest(base, a1, p1, a2, p2, ph=0.7):
        return [(x, base + a1 * math.sin(x * p1 + ph) + a2 * math.sin(x * p2 + 2.1)) for x in np.linspace(-0.05, asp + 0.05, 70)]

    def crest_y(pts, x):
        xs = [q[0] for q in pts]
        return float(np.interp(x, xs, [q[1] for q in pts]))

    far, mid = crest(0.612, 0.022, 4.2, 0.008, 11.0), crest(0.690, 0.020, 3.1, 0.007, 9.0, 2.4)
    for pts, col, op, ang in ((far, (0.44, 0.72, 0.66), 0.93, 0.25), (mid, (0.58, 0.80, 0.34), 0.95, -0.20)):
        hm_ = S.mask([pts + [(asp + 0.05, 1.05), (-0.05, 1.05)]])
        cs = []
        for a in (ang, ang + 0.9):
            c = S.canvas()
            S.scribble(c, hm_, a, 0.013, 0.024, over=0.012, amp=0.004, p0=0.55, p1=0.95)
            cs.append(c)
        S.layer(cs, col, opac=op, thr=0.2, wax=0.9)
        sh = S.mask([[(x, y + 0.012) for x, y in pts] + [(asp + 0.05, 1.05), (-0.05, 1.05)]])
        c = S.canvas()
        for x in np.linspace(0.0, asp, 40):                                                    # light grass flicks along each ridge
            y0 = crest_y(pts, x)
            S.draw(c, [(x, y0 + 0.012), (x + rng.uniform(-0.006, 0.006), y0 + 0.002)], 0.0055, 0.5, 0.8)
        S.layer([c], tuple(min(1.0, q * 1.18) for q in col), opac=0.7, thr=0.2, wax=0.8)
        outline(pts, 0.0045, tuple(0.72 * np.array(col)), closed=False, amp=0.003, p=(0.5, 0.8), opac=0.55)
    for (x_, hgt) in ((0.07, 1.0), (0.46, 0.8), (1.30, 0.85), (1.38, 1.0)):    # lollipop trees on the near hill
        yb = crest_y(mid, x_) + 0.006
        outline([(x_, yb), (x_ + 0.002, yb - 0.030 * hgt)], 0.007, (0.45, 0.26, 0.11), closed=False, amp=0.0012)
        crown = S.blob((x_ + 0.002, yb - 0.046 * hgt), 0.021 * hgt, 0.022 * hgt, 14, 0.12)
        c = S.canvas()
        S.scribble(c, S.mask([crown]), 0.8, 0.006, 0.011, over=0.003, amp=0.0012)
        S.layer([c], (0.22, 0.52, 0.26), opac=0.95, thr=0.12, wax=1.0)
        outline(crown, 0.0045, (0.10, 0.34, 0.14), amp=0.0016, sloppy=True)
    hx = 0.30
    hy = crest_y(mid, hx) + 0.014                                                            # a little house with smoking chimney
    wall = [(hx - 0.036, hy - 0.050), (hx + 0.036, hy - 0.050), (hx + 0.036, hy), (hx - 0.036, hy)]
    roof = [(hx - 0.048, hy - 0.048), (hx, hy - 0.094), (hx + 0.048, hy - 0.048)]
    chim = [(hx + 0.018, hy - 0.090), (hx + 0.032, hy - 0.090), (hx + 0.032, hy - 0.060), (hx + 0.018, hy - 0.066)]
    for poly, col, ang in ((wall, (0.98, 0.88, 0.55), 0.5), (chim, (0.62, 0.24, 0.16), 1.2), (roof, (0.84, 0.22, 0.18), 0.3)):
        c = S.canvas()
        S.scribble(c, S.mask([poly]), ang, 0.006, 0.011, over=0.002, amp=0.0012)
        S.layer([c], col, opac=0.96, thr=0.12, wax=1.0)
        outline(poly, 0.0048, tuple(0.45 * np.array(col)), amp=0.0016)
    outline([(hx - 0.009, hy), (hx - 0.009, hy - 0.028), (hx + 0.009, hy - 0.028), (hx + 0.009, hy)], 0.0045, (0.40, 0.22, 0.10), closed=False, amp=0.0012)
    win = [(hx + 0.014, hy - 0.041), (hx + 0.028, hy - 0.041), (hx + 0.028, hy - 0.027), (hx + 0.014, hy - 0.027)]
    c = S.canvas()
    S.scribble(c, S.mask([win]), 0.6, 0.004, 0.008, over=0.001, amp=0.0008)
    S.layer([c], (0.50, 0.76, 0.96), opac=0.95, thr=0.1, wax=1.0)
    outline(win, 0.0038, (0.30, 0.20, 0.12), amp=0.0010)
    outline([(hx + 0.021, hy - 0.041), (hx + 0.021, hy - 0.027)], 0.003, (0.30, 0.20, 0.12), closed=False, amp=0.0006)
    for k in range(3):                                                                        # smoke curls
        outline(S.blob((hx + 0.028 + k * 0.014, hy - 0.108 - k * 0.020), 0.010 + 0.003 * k, 0.008 + 0.003 * k, 10, 0.16), 0.0042, (0.62, 0.64, 0.70), amp=0.0012, sloppy=True, opac=0.8)

    # ---- grass band -----------------------------------------------------------------------------------------------------
    g_edge = [(x, 0.745 + 0.012 * math.sin(x * 13 + 2) + 0.006 * math.sin(x * 41)) for x in np.linspace(-0.05, asp + 0.05, 60)]
    grass_poly = g_edge + [(asp + 0.05, 1.05), (-0.05, 1.05)]
    gm = S.mask([grass_poly])
    for ang, col, op in ((math.radians(78), (0.34, 0.66, 0.24), 0.9), (math.radians(104), (0.22, 0.52, 0.2), 0.75), (math.radians(90), (0.62, 0.78, 0.26), 0.55)):
        c = S.canvas()
        S.scribble(c, gm, ang, 0.014, 0.024, over=0.012, amp=0.004, p0=0.5, p1=0.95)
        S.layer([c], col, opac=op, thr=0.22, wax=0.9)
    # blade flicks along the top edge
    cs = []
    c = S.canvas()
    for x in np.linspace(0.0, asp, 150):
        y0 = 0.745 + 0.012 * math.sin(x * 13 + 2)
        h = rng.uniform(0.018, 0.04)
        lean = rng.uniform(-0.012, 0.012)
        S.draw(c, [(x, y0 + 0.012), (x + lean * 0.5, y0 - h * 0.5), (x + lean, y0 - h)], 0.006, 0.7, 1.0)
    S.layer([c], (0.18, 0.5, 0.18), opac=0.9, thr=0.2, wax=0.8)

    # ---- the tree ------------------------------------------------------------------------------------------------------
    shadow = S.blob((tx + 0.03, 0.838), 0.17, 0.020, 30, 0.1)
    c = S.canvas()
    S.scribble(c, S.mask([shadow]), 0.05, 0.010, 0.018, over=0.01, amp=0.002, p0=0.5, p1=0.8)
    S.layer([c], (0.14, 0.38, 0.13), opac=0.55, thr=0.2, wax=0.8)
    trunk_l = bend([(tx - 0.064, 0.826), (tx - 0.040, 0.792), (tx - 0.031, 0.70), (tx - 0.026, 0.58), (tx - 0.027, 0.50), (tx - 0.020, 0.44)])
    trunk_r = bend([(tx + 0.068, 0.826), (tx + 0.044, 0.792), (tx + 0.036, 0.70), (tx + 0.028, 0.60), (tx + 0.031, 0.50), (tx + 0.022, 0.44)])
    trunk_poly = [tuple(q) for q in trunk_l] + [tuple(q) for q in trunk_r[::-1]]
    tm = S.mask([trunk_poly])
    right = tm.copy()
    right[:, :int((tx + 0.002) * S.u)] = 0
    left = tm.copy()
    left[:, int((tx - 0.012) * S.u):] = 0
    for m_, ang, col, op in ((tm, math.radians(86), (0.70, 0.40, 0.17), 0.96), (tm, math.radians(94), (0.56, 0.31, 0.12), 0.55), (right, math.radians(88), (0.40, 0.21, 0.08), 0.60), (left, math.radians(84), (0.88, 0.60, 0.32), 0.50)):
        c = S.canvas()
        S.scribble(c, m_, ang, 0.008, 0.016, over=0.003, amp=0.0018, p0=0.7, p1=1.0)
        S.layer([c], col, opac=op, thr=0.18, wax=1.0)
    outline(trunk_l, 0.008, (0.30, 0.16, 0.07), closed=False, amp=0.0026)
    outline(trunk_r, 0.008, (0.30, 0.16, 0.07), closed=False, amp=0.0026)
    for k in range(8):                                                                          # wavy bark furrows
        x_ = tx + rng.uniform(-0.020, 0.024)
        y_ = rng.uniform(0.50, 0.70)
        ln = rng.uniform(0.07, 0.15)
        outline(bend([(x_, y_), (x_ + rng.uniform(-0.008, 0.008), y_ + ln * 0.35), (x_ + rng.uniform(-0.008, 0.008), y_ + ln * 0.7), (x_ + rng.uniform(-0.006, 0.006), y_ + ln)]),
                0.0052, (0.32, 0.17, 0.07), closed=False, amp=0.0014, p=(0.6, 0.9), opac=0.85)
    knot = S.blob((tx - 0.004, 0.655), 0.009, 0.015, 12, 0.14)
    c = S.canvas()
    S.scribble(c, S.mask([knot]), 1.4, 0.004, 0.008, over=0.001, amp=0.0008)
    S.layer([c], (0.20, 0.10, 0.04), opac=0.95, thr=0.1, wax=1.0)
    outline(knot, 0.0045, (0.30, 0.16, 0.07), amp=0.0012, sloppy=True)
    for sgn in (-1, 1):                                                                          # roots creeping out
        outline(bend([(tx + sgn * 0.045, 0.796), (tx + sgn * 0.075, 0.822), (tx + sgn * 0.108, 0.830)]), 0.0085, (0.52, 0.29, 0.12), closed=False, amp=0.0018)
    cm = S.mask(clusters)
    for ang, col, op in ((math.radians(35), (0.28, 0.62, 0.22), 0.97), (math.radians(-40), (0.20, 0.52, 0.19), 0.72)):
        c = S.canvas()
        S.scribble(c, cm, ang, 0.011, 0.024, over=0.008, amp=0.0035, p0=0.6, p1=1.0)
        S.layer([c], col, opac=op, thr=0.18, wax=1.0)
    for i, pf in enumerate(sorted(clusters, key=lambda q: q[:, 1].mean())):                      # puff by puff: shaded crescent, light cap, scalloped outline
        ctr = pf.mean(0)
        big = (pf - ctr) * 0.92 + ctr + np.array([-0.014, -0.016])
        cap = (pf - ctr) * 0.58 + ctr + np.array([-0.020, -0.024])
        c = S.canvas()
        S.scribble(c, S.mask([pf], minus=[big]), math.radians(30), 0.007, 0.013, over=0.002, amp=0.0015, p0=0.6, p1=1.0)
        S.layer([c], (0.09, 0.36, 0.14), opac=0.62, thr=0.15, wax=1.0)
        c = S.canvas()
        S.scribble(c, S.mask([cap]), math.radians(60), 0.009, 0.016, over=0.003, amp=0.002, p0=0.55, p1=0.9)
        S.layer([c], (0.60, 0.82, 0.30), opac=0.55, thr=0.18, wax=1.0)
        outline(pf, 0.0052, (0.10, 0.40, 0.15), amp=0.0030, p=(0.55, 0.9), opac=0.62, sloppy=True)
    for col, op, n_ in (((0.66, 0.85, 0.32), 0.80, 70), ((0.14, 0.46, 0.17), 0.70, 90), ((0.82, 0.90, 0.36), 0.55, 45)):             # leaf dabs: curved commas, all leaning the same way
        c = S.canvas()
        for _ in range(n_):
            pf = clusters[int(rng.integers(0, len(clusters)))]
            ctr = pf.mean(0)
            a_, r_ = rng.uniform(0, 6.28), math.sqrt(rng.random()) * 0.80
            px, py = ctr[0] + (pf[:, 0].max() - pf[:, 0].min()) * 0.5 * r_ * math.cos(a_), ctr[1] + (pf[:, 1].max() - pf[:, 1].min()) * 0.5 * r_ * math.sin(a_)
            ang = math.radians(-65 + rng.uniform(-45, 45))
            ln = rng.uniform(0.014, 0.026)
            d = np.array([math.cos(ang), math.sin(ang)])
            nrm = np.array([-d[1], d[0]])
            S.draw(c, bend([(px, py), (px + d[0] * ln * 0.5 + nrm[0] * ln * 0.18, py + d[1] * ln * 0.5 + nrm[1] * ln * 0.18), (px + d[0] * ln, py + d[1] * ln)], 6), 0.0085, 0.6, 1.0)
        S.layer([c], col, opac=op, thr=0.2, wax=0.9)
    for cont in union_contour(clusters):
        outline(cont, 0.0095, (0.09, 0.34, 0.14), amp=0.0035, p=(0.8, 1.0))
    for (bx_, by_, ex_, ey_, mx_) in ((tx - 0.004, 0.47, tx - 0.095, 0.375, -0.03), (tx + 0.004, 0.47, tx + 0.100, 0.355, 0.02), (tx, 0.45, tx + 0.012, 0.250, -0.02), (tx - 0.01, 0.50, tx - 0.16, 0.43, -0.02)):
        outline(bend([(bx_, by_), ((bx_ + ex_) / 2 + mx_, (by_ + ey_) / 2), (ex_, ey_)]), 0.0105, (0.46, 0.26, 0.10), closed=False, amp=0.0018, p=(0.7, 0.95), opac=0.82)
    for (ax, ay) in ((-0.12, -0.01), (0.10, 0.07), (-0.02, 0.12), (0.17, -0.06), (-0.16, 0.09), (0.03, -0.10), (-0.01, 0.01), (0.13, 0.15), (-0.08, 0.10)):   # a few apples
        ap_ = S.blob((can_c[0] + ax, can_c[1] + ay), 0.0125, 0.0125, 12, 0.14)
        c = S.canvas()
        S.scribble(c, S.mask([ap_]), 0.7, 0.0045, 0.009, over=0.0015, amp=0.0008)
        S.layer([c], (0.88, 0.14, 0.12), opac=0.97, thr=0.1, wax=1.0)
        outline(ap_, 0.0042, (0.50, 0.04, 0.05), amp=0.0012, sloppy=True)
        S.draw(c := S.canvas(), [(can_c[0] + ax - 0.004, can_c[1] + ay - 0.004), (can_c[0] + ax - 0.002, can_c[1] + ay - 0.007)], 0.0035, 0.9, 1.0)
        S.layer([c], (1.0, 0.85, 0.85), opac=0.7, thr=0.1, wax=1.0)
        outline([(can_c[0] + ax, can_c[1] + ay - 0.012), (can_c[0] + ax + 0.003, can_c[1] + ay - 0.018)], 0.0035, (0.30, 0.18, 0.06), closed=False, amp=0.0004)

    # ---- the boy ------------------------------------------------------------------------------------------------------
    bx, fy = 0.665, 0.835
    skin, skin_o = (0.97, 0.74, 0.58), (0.55, 0.28, 0.16)
    legs = [[(bx - 0.016, 0.700), (bx - 0.024, fy)], [(bx + 0.016, 0.700), (bx + 0.026, fy)]]
    for lg in legs:
        outline(lg, 0.017, (0.20, 0.25, 0.45), closed=False, amp=0.002)
    for sx in (-0.03, 0.034):
        outline(S.blob((bx + sx, fy + 0.01), 0.022, 0.011, 14, 0.12), 0.008, (0.18, 0.12, 0.1), amp=0.0016)
    body = [(bx - 0.042, 0.592), (bx + 0.042, 0.592), (bx + 0.048, 0.705), (bx - 0.048, 0.705)]
    bm = S.mask([body])
    for ang, col, op in ((math.radians(60), (0.24, 0.40, 0.86), 0.95), (math.radians(-30), (0.18, 0.30, 0.72), 0.55)):
        c = S.canvas()
        S.scribble(c, bm, ang, 0.009, 0.018, over=0.005, amp=0.002, p0=0.7, p1=1.0)
        S.layer([c], col, opac=op, thr=0.18, wax=1.0)
    outline(body, 0.0075, (0.12, 0.18, 0.45), amp=0.0022)
    limb([(bx - 0.042, 0.606), (bx - 0.068, 0.616), (bx - 0.088, 0.600), (bx - 0.094, 0.572)], 0.015, skin)      # free arm: waving
    outline(S.blob((bx - 0.095, 0.564), 0.011, 0.012, 10, 0.16), 0.006, skin_o, amp=0.0014, sloppy=True)
    limb([(bx + 0.042, 0.606), (bx + 0.064, 0.636), (bx + 0.086, 0.646), (bx + 0.108, 0.672)], 0.015, skin)   # arm to the robot
    hc, hrx, hry, hn = (bx, 0.525), 0.056, 0.058, 36
    head = S.blob(hc, hrx, hry, hn, 0.085)
    hm = S.mask([head])
    c = S.canvas()
    S.scribble(c, hm, 0.4, 0.010, 0.02, over=0.004, amp=0.002, p0=0.65, p1=0.95)
    S.layer([c], skin, opac=0.95, thr=0.15, wax=0.9)
    # hair: a cap that sits on the head (own outline, tufted fringe); the face line is an open arc that disappears under it
    ang_h = np.linspace(0, 2 * math.pi, hn, endpoint=False)
    top = (np.sin(ang_h) < -0.30)                                      # upper part of the head (y is down)
    order = np.argsort(np.where(top, (ang_h - math.pi) % (2 * math.pi), 99.0))
    upper = [head[i] for i in order if top[i]]                          # left -> right over the top
    outer = [np.array(hc) + (q - np.array(hc)) * (1.10 + 0.07 * rng.random()) + np.array([0.0, -0.004]) for q in upper]
    side_l = np.array([upper[0][0] - 0.004, hc[1] + 0.012])
    side_r = np.array([upper[-1][0] + 0.004, hc[1] + 0.012])
    fringe = []
    for k in range(9):                                                  # zig-zag bangs from right to left
        t = k / 8.0
        x = side_r[0] + (side_l[0] - side_r[0]) * t
        y = hc[1] - 0.030 + (0.014 if k % 2 else -0.004) + 0.006 * math.sin(t * 5.0)
        fringe.append(np.array([x, y]))
    hair = [side_l] + outer + [side_r] + fringe
    idx_face = [i for i in range(hn) if not top[i]]
    # rotate so the arc is contiguous (it wraps around index 0)
    gaps = np.where(np.diff(idx_face) > 1)[0]
    if len(gaps):
        idx_face = idx_face[gaps[0] + 1:] + idx_face[:gaps[0] + 1]
    face_pts = np.array([head[i] for i in idx_face])
    hrm = S.mask([hair])
    c = S.canvas()
    S.scribble(c, hrm, 1.2, 0.007, 0.016, over=0.003, amp=0.002, p0=0.8, p1=1.0)
    S.layer([c], (0.38, 0.22, 0.10), opac=0.97, thr=0.15, wax=1.0)
    outline(face_pts, 0.006, skin_o, closed=False, amp=0.0026)
    outline(hair, 0.0058, (0.20, 0.10, 0.04), amp=0.0030)
    for ex in (-0.02, 0.02):
        outline(S.blob((bx + ex, 0.528), 0.004, 0.005, 8, 0.2), 0.006, (0.12, 0.08, 0.06), amp=0.0010, p=(0.95, 1.0), sloppy=True)
        outline(S.blob((bx + ex * 1.6, 0.553), 0.010, 0.007, 8, 0.2), 0.010, (0.98, 0.55, 0.55), amp=0.0016, p=(0.5, 0.7), opac=0.6)
    outline([(bx - 0.02, 0.552), (bx, 0.563), (bx + 0.02, 0.551)], 0.0048, (0.7, 0.2, 0.18), closed=False, amp=0.0008)

    # ---- the robot (teal, round head, two antennae, red scarf) -------------------------------------------------------
    rx_ = 0.815
    teal, teal_d = (0.10, 0.66, 0.64), (0.04, 0.34, 0.36)
    for sx in (-0.022, 0.022):
        outline([(rx_ + sx, 0.715), (rx_ + sx, fy - 0.005)], 0.020, (0.52, 0.58, 0.60), closed=False, amp=0.0016)
        outline(S.blob((rx_ + sx * 1.15, fy + 0.008), 0.026, 0.010, 14, 0.12), 0.007, (0.20, 0.25, 0.28), amp=0.0016)
    rbody = [(rx_ - 0.050, 0.600), (rx_ + 0.050, 0.600), (rx_ + 0.052, 0.722), (rx_ - 0.052, 0.722)]
    rm = S.mask([rbody])
    for ang, col, op in ((math.radians(55), teal, 0.96), (math.radians(-35), (0.06, 0.52, 0.52), 0.55)):
        c = S.canvas()
        S.scribble(c, rm, ang, 0.009, 0.018, over=0.005, amp=0.002, p0=0.7, p1=1.0)
        S.layer([c], col, opac=op, thr=0.18, wax=1.0)
    outline(rbody, 0.0075, teal_d, amp=0.002)
    outline(S.blob((rx_, 0.665), 0.016, 0.016, 12, 0.13), 0.007, (1.0, 0.8, 0.2), amp=0.0018, sloppy=True)       # chest light
    rhead = S.blob((rx_, 0.545), 0.058, 0.050, 30, 0.075, 0.0)
    rhm = S.mask([rhead])
    for ang, col, op in ((math.radians(15), teal, 0.96), (math.radians(80), (0.07, 0.56, 0.56), 0.5)):
        c = S.canvas()
        S.scribble(c, rhm, ang, 0.009, 0.018, over=0.004, amp=0.002, p0=0.7, p1=1.0)
        S.layer([c], col, opac=op, thr=0.16, wax=1.0)
    outline(rhead, 0.0075, teal_d, amp=0.0030, sloppy=True)
    for sx in (-0.03, 0.03):                                                                          # antennae
        outline([(rx_ + sx * 0.7, 0.498), (rx_ + sx * 1.2, 0.438)], 0.0055, teal_d, closed=False, amp=0.0012)
        ball = S.blob((rx_ + sx * 1.25, 0.428), 0.011, 0.011, 12, 0.13)
        c = S.canvas()
        S.scribble(c, S.mask([ball]), 0.7, 0.006, 0.012, over=0.002, amp=0.001)
        S.layer([c], (1.0, 0.82, 0.18), opac=0.96, thr=0.1, wax=1.0)
        outline(ball, 0.005, (0.65, 0.42, 0.05), amp=0.0012, sloppy=True)
    for sx in (-0.022, 0.022):                                                                        # eyes
        outline(S.blob((rx_ + sx, 0.545), 0.013, 0.015, 12, 0.13), 0.006, (0.12, 0.2, 0.22), amp=0.0016, sloppy=True)
        outline(S.blob((rx_ + sx, 0.547), 0.005, 0.007, 8, 0.15), 0.007, (0.08, 0.08, 0.1), amp=0.0010)
    outline([(rx_ - 0.015, 0.578), (rx_, 0.585), (rx_ + 0.015, 0.577)], 0.0045, (0.1, 0.25, 0.27), closed=False, amp=0.0008)
    # arm joining the boy's hand, other arm down
    limb([(rx_ - 0.050, 0.628), (rx_ - 0.070, 0.645), (rx_ - 0.080, 0.662), (rx_ - 0.092, 0.672)], 0.016, (0.52, 0.58, 0.60))
    limb([(rx_ + 0.050, 0.628), (rx_ + 0.074, 0.652), (rx_ + 0.086, 0.690), (rx_ + 0.078, 0.726)], 0.016, (0.52, 0.58, 0.60))
    outline(S.blob((bx + 0.113, 0.673), 0.011, 0.011, 10, 0.14), 0.006, skin_o, amp=0.0014, sloppy=True)         # held hands
    # red scarf: band round the neck and a tail that flutters
    scarf = [(rx_ - 0.056, 0.585), (rx_ + 0.056, 0.585), (rx_ + 0.052, 0.608), (rx_ - 0.054, 0.610)]
    tail = [(rx_ + 0.02, 0.605), (rx_ + 0.075, 0.598), (rx_ + 0.115, 0.575), (rx_ + 0.112, 0.600), (rx_ + 0.070, 0.634), (rx_ + 0.03, 0.628)]
    scm = S.mask([scarf, tail])
    for ang, op in ((math.radians(20), 0.96), (math.radians(-60), 0.7)):
        c = S.canvas()
        S.scribble(c, scm, ang, 0.007, 0.016, over=0.003, amp=0.0015, p0=0.8, p1=1.0)
        S.layer([c], (0.88, 0.12, 0.12), opac=op, thr=0.12, wax=1.0)
    outline(scarf, 0.005, (0.5, 0.05, 0.06), amp=0.0015)
    outline(tail, 0.005, (0.5, 0.05, 0.06), amp=0.002)

    # ---- details: flowers, birds, grass tufts ---------------------------------------------------------------------------
    for (fx, fy_, col) in ((0.12, 0.90, (0.95, 0.35, 0.6)), (0.30, 0.94, (1.0, 0.85, 0.2)), (0.46, 0.89, (0.65, 0.4, 0.85)),
                           (0.93, 0.93, (0.95, 0.35, 0.6)), (1.24, 0.90, (1.0, 0.85, 0.2)), (0.58, 0.95, (0.95, 0.35, 0.6))):
        outline([(fx, fy_ + 0.05), (fx + 0.004, fy_)], 0.006, (0.2, 0.5, 0.2), closed=False, amp=0.0012)
        for k in range(5):
            a = k / 5 * 6.28
            outline(S.blob((fx + 0.016 * math.cos(a), fy_ + 0.016 * math.sin(a)), 0.011, 0.011, 10, 0.2), 0.011, col, amp=0.0020, p=(0.7, 0.9))
        outline(S.blob((fx, fy_), 0.008, 0.008, 8, 0.2), 0.008, (1.0, 0.8, 0.1), amp=0.0014, sloppy=True)
    for (bx2, by2) in ((0.40, 0.085), (0.46, 0.125), (0.95, 0.075)):
        outline([(bx2 - 0.025, by2 - 0.006), (bx2, by2 + 0.01), (bx2 + 0.025, by2 - 0.008)], 0.0042, (0.18, 0.22, 0.4), closed=False, amp=0.0012)

    # ---- pencil outline pass over everything (graphite-grey wobble, thin) ---------------------------------------------
    return S


def finish(S, seed=9):
    """Age / handling: crumple-free flat texture work (fold wear, tape, stains, torn corner) -> color rgb, data map."""
    rng = np.random.default_rng(seed)
    W, H = S.W, S.H
    img = S.img
    # soft yellowing near edges + a few brown foxing stains
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ed = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / H
    edge = np.clip(1 - ed / 0.07, 0, 1) ** 2
    nz = fbm(W, H, (60, 200), (1.0, 0.8), rng)
    stain = np.clip(0.5 + 0.5 * nz, 0, 1) ** 4 * 0.10 + edge * (0.09 + 0.04 * nz)
    img = img * (1 - stain[..., None] * np.array([0.10, 0.20, 0.45], np.float32)[None, None, :])
    # fold wear: two creases (half, half) = how it sat folded in the pack; light fibre-break line with dark shoulders
    wear = np.zeros((H, W), np.float32)
    for pos, vert in ((W // 2, True), (H // 2, False)):
        d = (np.abs(xx - pos) if vert else np.abs(yy - pos)) / H
        jitter = cv2.resize(rng.standard_normal((9, 9)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * 0.0012
        d = np.abs(d + jitter)
        line = np.exp(-(d / 0.0011) ** 2) * (0.55 + 0.45 * np.clip(rng.random((H, W)).astype(np.float32) * 2 - 0.2, 0, 1))
        shoulder = np.exp(-(d / 0.010) ** 2) - np.exp(-(d / 0.004) ** 2)
        wear += line * 0.55 - shoulder * 0.10
    img = np.clip(img + wear[..., None] * 0.10 * (1 - 0.65 * S.wax[..., None]), 0, 1)
    # tape ghosts on the two top corners (it hung on a wall)
    tape = np.zeros((H, W), np.float32)
    for cx in (0.040, ASPECT - 0.040):
        for k in range(1):
            a = rng.uniform(-0.3, 0.3) + (0.785 if cx < 1 else -0.785)
            m = np.zeros((H, W), np.uint8)
            c = np.array([cx * S.u, 0.036 * S.u])
            hw, hh = 0.050 * S.u, 0.0235 * S.u
            R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            rect = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]])
            rect += rng.uniform(-0.002, 0.002, rect.shape) * S.u
            cv2.fillPoly(m, [((rect @ R.T) + c).astype(np.int32)], 255)
            tape = np.maximum(tape, cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2))
    tcol = np.array([0.93, 0.86, 0.62], np.float32)
    img = img * (1 - 0.22 * tape[..., None]) + tcol * 0.22 * tape[..., None] * 1.0
    # torn top-right corner: ragged diagonal, fibrous edge (alpha < 1 there)
    alpha = np.ones((H, W), np.float32)
    px, py = (ASPECT - 0.002) * S.u, 0.0
    rr = np.hypot(xx - px, yy - py) / S.u
    ang = np.arctan2(yy - py, xx - px)
    edge_r = 0.070 + 0.012 * np.sin(ang * 9 + 1.0) + 0.006 * np.sin(ang * 23) + 0.004 * cv2.resize(rng.standard_normal((1, 64)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    alpha = np.where(rr < edge_r, 0.0, 1.0).astype(np.float32)
    fib = np.clip((rr - edge_r) / 0.006, 0, 1)
    alpha = np.where(rr < edge_r, 0.0, np.clip(fib + 0.4 * (1 - fib) * rng.random((H, W)), 0, 1)).astype(np.float32)
    img = img * (0.93 + 0.07 * fib[..., None])
    # height map: paper tooth smoothed where wax sits, plus the crease relief
    height = S.tooth * (1 - 0.55 * S.wax) + 0.08 * S.wax
    height = np.clip(height - wear * 0.12, 0, 1)
    return np.clip(img, 0, 1), np.stack([height, S.wax, alpha], -1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--w', type=int, default=4096)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'gen'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    S = paint(a.w)
    rgb, data = finish(S)
    cv2.imwrite(os.path.join(a.out, 'child_drawing_color.png'), (rgb[..., ::-1] * 255 + 0.5).astype(np.uint8))
    cv2.imwrite(os.path.join(a.out, 'child_drawing_data.png'), (data[..., ::-1] * 255 + 0.5).astype(np.uint8))
    print('wrote', rgb.shape)


if __name__ == '__main__':
    main()
