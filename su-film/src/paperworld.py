"""The land on the letter. One millimetre of paper is four metres of ground, so a cellulose fibre is as thick as a branch
and a pen stroke is a trench a man can walk through. Everything follows the real handwriting from letter53.py."""
import bpy, os, sys, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import fields as F
from actor import G, nodes

K = 4.0                                                     # metres of land per millimetre of paper
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Land:
    def __init__(s, folder, pencil=False, depth=2.7, seed=3, wear=0., last=False, pool=.34):
        z = np.load(folder + '/l53.npz'); s.dots, s.ppm = z['dots'], float(z['ppm']); s.o = s.dots[-1, :2].copy(); s.glyph = json.loads(str(z['glyph']));  s.path = z['path'].copy(); s.path[:, :2] = s.w(s.path[:, 0], s.path[:, 1]); s.first_added = int(z['first_added']); s.tail = z['tail']
        m = cv2.imread(folder + '/l53_ink.png', 0) > 127; s.pool = pool; s.last = last
        if not last: cx, cy, r = s.dots[-1]; cv2.circle(q := m.astype(np.uint8), (int(cx * s.ppm), int(cy * s.ppm)), int((r + .35) * s.ppm), 0, -1); m = q > 0
        p = cv2.imread(folder + '/l53_pencil.png', 0) > 127; f = K / s.ppm; s.m = m; d = lambda q: ((cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~q).astype(np.uint8), cv2.DIST_L2, 5)) * f).astype(np.float32); s.S = d(m); s.P = d(p) if pencil else None; s.depth, s.seed = depth, seed; s.dotw = np.array([s.w(a, b) for a, b, _ in s.dots]); s.h, s.wd = m.shape
        s.fold = (74. - s.o[0]) * K, -(98. - s.o[1]) * K; s.wear = wear
    def w(s, x, y): return np.stack([(np.asarray(x) - s.o[0]) * K, -(np.asarray(y) - s.o[1]) * K], -1)
    def samp(s, I, x, y):
        u, v = (np.asarray(x) / K + s.o[0]) * s.ppm - .5, (-np.asarray(y) / K + s.o[1]) * s.ppm - .5; sh = u.shape; return cv2.remap(I, u.reshape(1, -1).astype(np.float32) if u.size < 32000 else u.reshape(-1, 1024).astype(np.float32) if u.size % 1024 == 0 else _pad(u), v.reshape(1, -1).astype(np.float32) if u.size < 32000 else v.reshape(-1, 1024).astype(np.float32) if u.size % 1024 == 0 else _pad(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1)[:u.size].reshape(sh)
    def sd(s, x, y):
        """Signed distance to the ink in metres, positive inside a trench."""
        return s.samp(s.S, x, y)
    def noise(s, x, y, wave, octv, k): P = np.stack([np.ravel(x), np.ravel(y), np.zeros(np.size(x))], -1).astype(np.float64); return F.fbm(P, 1. / wave, octv, s.seed * 17 + k).reshape(np.shape(x))
    calm = ()                       # (x, y, radius, strength): places where the sheet lies flat
    press = ()                      # (x, y, radius, strength): places where the felt has been trodden down
    def pile(s, x, y):
        k = np.ones(np.shape(x))
        for a, b, r, q in s.press: k = np.minimum(k, 1 - q * (1 - ss(.55 * r, r, np.hypot(np.asarray(x) - a, np.asarray(y) - b))))
        return k
    def hill(s, x, y):
        h = s.hill0(x, y)
        for a, b, r, k in s.calm: w = k * (1 - ss(.45 * r, r, np.hypot(np.asarray(x, float) - a, np.asarray(y, float) - b))); h = h * (1 - w) + s.hill0(np.array([a]), np.array([b]))[0] * w
        return h
    def hill0(s, x, y):
        """Cockled sheet and its two folds, without the writing."""
        x, y = np.asarray(x, float), np.asarray(y, float); z = 3.4 * s.noise(x, y, 150., 2, 1) + .95 * s.noise(x, y, 41., 2, 2) + .20 * s.noise(x, y, 9., 2, 3); fx, fy = s.fold; wob = 1.6 * s.noise(x, y, 30., 2, 4); dx, dy = np.abs(x - fx + wob), np.abs(y - fy + wob); low = ss(-60, 60, fy - y) * 2 - 1
        return z + low * 10.5 * np.exp(-dx / 34.) - 8.5 * np.exp(-dy / 40.) + (np.exp(-dx / 1.6) * .7 * np.maximum(low, 0) + np.exp(-dy / 1.6) * .5) * s.noise(x, y, 2.2, 3, 5)
    def cut(s, d, wall=.85, k=1.): return -s.depth * k * ss(-.05, wall, d) + .42 * np.exp(-((d + .42) / .40) ** 2)
    def near_dot(s, x, y):
        """1 inside the soaked ring of a full stop, 0 elsewhere."""
        o = np.zeros(np.shape(x), np.float32)
        for a, b in s.dotw[:None if s.last else -1]: o = np.maximum(o, 1 - ss(5.0, 6.5, np.hypot(np.asarray(x) - a, np.asarray(y) - b)))
        return o
    def z(s, x, y, d=None):
        d = s.sd(x, y) if d is None else d; r = d + .22 * s.noise(x, y, 1.7, 2, 6); k = s.near_dot(x, y); h = s.hill(x, y); c = np.full(np.shape(x), 0., np.float32)
        if np.any(k > 0):
            for a, b in s.dotw[:None if s.last else -1]: c = np.where(np.hypot(np.asarray(x) - a, np.asarray(y) - b) < 7, s.hill(np.array([a]), np.array([b]))[0], c)
            h = np.where(k > 0, h * (1 - k * ss(-1.2, .3, r)) + c * k * ss(-1.2, .3, r), h)
        w = s.cut(r, k=1 - k * (1 - s.pool / s.depth)); return h + np.where(w > 0, w * (1 - .75 * k), w)


class Lid:
    """The other half of the folded sheet, resting just above this one. It is described upside down; flip z to hang it."""
    def __init__(s, land, gap=2.7, depth=2.7): s.l, s.gap, s.depth, s.fy = land, gap, depth, land.fold[1]; s.dotw = land.dotw; s.last = True
    def sd(s, x, y): return s.l.sd(x, 2 * s.fy - np.asarray(y))
    def noise(s, *a): return s.l.noise(*a)
    def near_dot(s, x, y): return np.zeros(np.shape(x), np.float32)
    def hill(s, x, y): return -(s.l.hill(x, y) + s.gap + .35 * s.l.noise(x, y, 6., 2, 21) + .5 * s.l.noise(x, y, 23., 2, 22))
    def z(s, x, y, d=None): d = s.sd(x, y) if d is None else d; return s.hill(x, y) + s.l.cut(d + .22 * s.l.noise(x, y, 1.7, 2, 26))


def _pad(u): n = int(np.ceil(u.size / 1024)) * 1024; o = np.zeros(n, np.float32); o[:u.size] = np.ravel(u); return o.reshape(-1, 1024)


def grid(land, x0, x1, y0, y1, step, name, mat, detail=True, hole=None, sink=0., flip=False):
    """Ground mesh. Trench floors break into curled black plates like dried ink."""
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1; X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); d = land.sd(X, Y); z = land.z(X, Y, d) - sink; ink = ss(-.25, .25, d + .30 * land.noise(X, Y, 1.1, 3, 7)); tone = np.zeros_like(z)
    if detail:
        z = z + (.070 * land.noise(X, Y, .55, 3, 8) + .05 * land.noise(X, Y, .16, 2, 9)) * (1 - .8 * ink); m = d > .25
        if m.any():
            rng = np.random.default_rng(5); c = .80; gx, gy = np.meshgrid(np.arange(x0 - c, x1 + c, c), np.arange(y0 - c, y1 + c, c)); P = np.c_[(gx + rng.uniform(-.46, .46, gx.shape) * c).ravel(), (gy + rng.uniform(-.46, .46, gx.shape) * c).ravel(), np.zeros(gx.size)]; Q = np.c_[X[m] + .10 * land.noise(X[m], Y[m], .9, 2, 11), Y[m] + .10 * land.noise(X[m], Y[m], .9, 2, 12), np.zeros(m.sum())]
            keep = land.sd(P[:, 0], P[:, 1]) > -1.5; P = P[keep]; d1, d2, idx = F.nearest2(Q, P, c, *F.grid_build(P, c), np.ones(3)); e = d2 - d1; nx_, ny_ = rng.normal(0, .075, (2, len(P))); fl = ss(.45, 1.0, d[m]) * (1 - land.near_dot(X[m], Y[m])); h = nx_[idx] * (Q[:, 0] - P[idx, 0]) + ny_[idx] * (Q[:, 1] - P[idx, 1]) + .055 * np.exp(-e / .10) - .20 * (1 - ss(.015, .055, e)) + .03 * rng.normal(0, 1, len(P))[idx]; z[m] += h * fl; tone[m] = rng.random(len(P))[idx] * fl; crack = np.zeros_like(z); crack[m] = (1 - ss(.015, .07, e)) * fl
        else: crack = np.zeros_like(z)
    else: crack = np.zeros_like(z)
    V = np.stack([X, Y, -z if flip else z], -1).reshape(-1, 3).astype(np.float32); i = np.arange(nx * ny).reshape(ny, nx); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); q = q[:, ::-1] if flip else q
    if hole: cx, cy = (X[:-1, :-1] + X[1:, 1:]).ravel() / 2, (Y[:-1, :-1] + Y[1:, 1:]).ravel() / 2; q = q[~((cx > hole[0]) & (cx < hole[1]) & (cy > hole[2]) & (cy < hole[3]))]
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32)); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
    for k, v in (('ink', ink), ('plate', tone), ('crack', crack)): a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.ravel().astype(np.float32))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


class Curves:
    """Hair curves with per-point ink and tone. P: (n, m, 3)."""
    def __init__(s, name, P, rad, mat, ink=None, tone=None):
        n, m = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([m] * n); s.c, s.n, s.m = c, n, m; s.o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(s.o); c.materials.append(mat); s.put('radius', np.broadcast_to(rad, (n, m)))
        if ink is not None: s.put('ink', ink)
        if tone is not None: s.put('tone', np.broadcast_to(np.asarray(tone)[:, None] if np.ndim(tone) == 1 else tone, (n, m)))
        s.set(P)
    def put(s, k, v): a = s.c.attributes.get(k) or s.c.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.ascontiguousarray(v, np.float32).ravel())
    def set(s, P): s.c.position_data.foreach_set('vector', np.ascontiguousarray(P, np.float32).ravel()); s.o.data.update_tag()


def scatter(rng, n, eye, rmax, near=14., arc=None):
    """Ground positions around the viewer, denser close by. arc: (heading, half angle) in radians."""
    u = rng.random(n); r = near * np.sqrt(np.expm1(u * np.log1p((rmax / near) ** 2))); a = rng.uniform(-np.pi, np.pi, n) if arc is None else arc[0] + rng.uniform(-arc[1], arc[1], n); return eye[0] + r * np.cos(a), eye[1] + r * np.sin(a), r


def mat_fibres(land, rng, n, eye, rmax, near=14., arc=None, m=18, length=(13., .45), rad=(.060, .38), loft=.42, grow=.006, wavy=.50, floor=.5):
    """The felt of fibres lying on the ground. Those that meet a trench are torn off and hang over its edge, soaked black."""
    x, y, r = scatter(rng, n, eye, rmax, near, arc); L = np.clip(length[0] * np.exp(rng.normal(0, length[1], n)), 2., 34.) * (1 + r * grow); th = rng.uniform(0, 2 * np.pi, n); t = np.linspace(-.5, .5, m); kn = rng.normal(0, 1, (n, 4)); bend = np.stack([np.sin(np.pi * (k + 1) * (t + .5) + 0 * t) for k in range(4)], 0) * np.array([1.1, .8, .5, .35])[:, None]; H = th[:, None] + kn @ bend * wavy; st = L[:, None] / (m - 1); dx, dy = np.cos(H) * st, np.sin(H) * st; X = np.cumsum(dx, 1); Y = np.cumsum(dy, 1); X += x[:, None] - X.mean(1, keepdims=True); Y += y[:, None] - Y.mean(1, keepdims=True)
    d = land.sd(X, Y); R = np.clip(rad[0] * np.exp(rng.normal(0, rad[1], n)), .018, .16) * (1 + r * grow * .45); u = np.linspace(0, 1, m); taper = np.clip(np.minimum(u, 1 - u) * 9 + .35, 0, 1)
    # tear at the brink: keep the longer dry end, let a little of it hang
    wet = d > .15; allwet = wet.all(1); X2, Y2 = X.copy(), Y.copy(); i = np.nonzero(wet.any(1) & ~allwet)[0]
    if len(i):
        D = np.pad((~wet[i]).astype(np.int8), ((0, 0), (1, 1))); s0, s1 = np.zeros(len(i)), np.zeros(len(i)); g = np.diff(D, axis=1)
        for k in range(len(i)): a, b = np.nonzero(g[k] == 1)[0], np.nonzero(g[k] == -1)[0] - 1; j = np.argmax(b - a); s0[k], s1[k] = a[j], b[j]
        st_ = L[i] / (m - 1); s0 = np.where(s0 > 0, s0 - np.clip(rng.uniform(.0, .75, len(i)) / st_, 0, .95), 0); s1 = np.where(s1 < m - 1, s1 + np.clip(rng.uniform(.0, .75, len(i)) / st_, 0, .95), m - 1); s1 = np.maximum(s1, s0 + .4); q = s0[:, None] + (s1 - s0)[:, None] * np.linspace(0, 1, m)[None]; k = np.clip(q.astype(int), 0, m - 2); w = q - k; g = lambda Z: np.take_along_axis(Z, k, 1) * (1 - w) + np.take_along_axis(Z, k + 1, 1) * w; X2[i], Y2[i] = g(X[i]), g(Y[i])
    X, Y = X2, Y2; d = land.sd(X, Y); base = land.hill(X, Y); over = ss(-.3, .5, d); lay = rng.random(n) ** 2.2 * loft; weave = (.55 * np.sin(u[None] * rng.uniform(5, 16, n)[:, None] + rng.uniform(0, 6.3, n)[:, None])) * lay[:, None]; ground = base + .42 * np.exp(-((np.minimum(d, -.0) + .42) / .40) ** 2); droop = np.where(d > 0, np.minimum(d, 1.4) ** 1.5 * rng.uniform(.2, 1.4, n)[:, None], 0.); pk = land.pile(X, Y) if hasattr(land, 'pile') else 1.; Z = ground + R[:, None] * (.35 + .65 * pk) + (lay[:, None] + weave) * pk - droop
    deep = allwet; Z[deep] = land.z(X[deep], Y[deep], d[deep]) + R[deep][:, None] * .3; reach = rng.exponential(1.1, n) * (rng.random(n) < .75); ink = ss(-.35, .15, d + reach[:, None] * ss(-4., 0, d.max(1))[:, None] + .25 * rng.normal(0, 1, n)[:, None] * .5); keep = ~deep | (rng.random(n) < floor)
    return np.stack([X, Y, Z], -1)[keep], (R[:, None] * taper[None])[keep], ink[keep], rng.random(n)[keep]


def fuzz(land, rng, n, eye, rmax, near=10., arc=None, m=22, rad=(.021, .42), length=(5.5, .5), clear=(), curl=.55, grow=.003):
    """Loose fibres. Gravity means nothing at this size: they coil and loop like threads, and many are held at both ends."""
    x, y, r = scatter(rng, n, eye, rmax, near, arc); d = land.sd(x, y); k = d < .1; x, y, r, d = x[k], y[k], r[k], d[k]; n = len(x); L = np.clip(length[0] * np.exp(rng.normal(0, length[1], n)), .8, 16.) * (1 + r * grow); st = L / (m - 1); el, th = np.radians(rng.uniform(8, 78, n)), rng.uniform(0, 2 * np.pi, n); D = np.stack([np.cos(el) * np.cos(th), np.cos(el) * np.sin(th), np.sin(el)], -1); w = rng.normal(0, 1, (n, 3)) * curl; w[:, 2] *= .5; dw = rng.normal(0, 1, (n, 3)) * curl * .5; hold = rng.random(n) < .62; P = np.empty((n, m, 3)); z0 = land.z(x, y); P[:, 0] = np.stack([x, y, z0 - .05], -1)
    for i in range(1, m):
        o = w + dw * np.sin(i * .45 + th)[:, None]; D = nrm(D + np.cross(o, D) * st[:, None] * .75 - np.where(hold, .10 + .035 * i, .02)[:, None] * st[:, None] * np.array([0, 0, 1.])); q = P[:, i - 1] + D * st[:, None]; g = land.z(q[:, 0], q[:, 1]) + .04 + .12 * (i % 3) / 3; lo = q[:, 2] < g; q[lo, 2] = g[lo]; D[lo, 2] = np.abs(D[lo, 2]) * .15; D = nrm(D); P[:, i] = q
    keep = np.ones(n, bool)
    for cx, cy, cr in clear: keep &= (np.hypot(P[..., 0] - cx, P[..., 1] - cy) > cr).all(1)
    u = np.linspace(0, 1, m)[None]; R = np.clip(rad[0] * np.exp(rng.normal(0, rad[1], n)), .007, .055) * (1 + r * grow); R = R[:, None] * (1 + .18 * np.sin(u * rng.uniform(6, 22, n)[:, None] + th[:, None])) * np.clip((1 - u) * 14 + .45, 0, 1); ink = ss(-1.6, -.2, d + rng.normal(0, .5, n))[:, None] * np.ones(m); return P[keep], R[keep], ink[keep], rng.random(n)[keep]


def resample(P, m):
    """Smooth curves through the given points (Catmull-Rom), m points each."""
    n, k = P.shape[:2]; t = np.linspace(0, k - 1, m); i = np.clip(t.astype(int), 0, k - 2); f = (t - i)[None, :, None] if P.ndim == 3 else (t - i)[None]; g = lambda j: P[:, np.clip(j, 0, k - 1)]; a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


class Tubes:
    """Close-up fibres as real meshes: collapsed, twisted straws with their own surface."""
    def __init__(s, name, P, R, mat, ink, tone, m=44, sides=12, seed=0):
        rng = np.random.default_rng(seed); n = len(P); s.m, s.k = m, sides; s.R = np.maximum(resample(R, m), .004); tw = rng.uniform(-1.6, 1.6, n)[:, None] * np.linspace(0, 1, m)[None] * 2.2 + rng.uniform(0, 6.3, n)[:, None] + .35 * np.sin(np.linspace(0, 9, m)[None] + rng.uniform(0, 6.3, n)[:, None]); s.tw = tw; s.fl = np.clip(rng.normal(.52, .16, n), .25, .95)[:, None] * (1 + .22 * np.sin(np.linspace(0, 1, m)[None] * rng.uniform(4, 15, n)[:, None])); s.dent = rng.uniform(0, .5, n)[:, None]; V, L = s.shape(resample(P, m)); i = np.arange(n * m * sides).reshape(n, m, sides); j = np.roll(i, -1, 2); q = np.stack([i[:, :-1], j[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 4); from actor import mesh_obj, set_attr
        u = np.broadcast_to(L[:, :, None], (n, m, sides)); v = np.broadcast_to(np.arange(sides)[None, None] / sides, (n, m, sides)); v1 = np.broadcast_to((np.arange(sides)[None, None] + 1) / sides, (n, m, sides)); off = np.arange(n)[:, None, None] * 7.31; U = np.stack([np.stack([u[:, :-1] + off, v[:, :-1]], -1), np.stack([u[:, :-1] + off, v1[:, :-1]], -1), np.stack([u[:, 1:] + off, v1[:, 1:]], -1), np.stack([u[:, 1:] + off, v[:, 1:]], -1)], 3).reshape(-1, 2)
        s.o = mesh_obj(name, V.reshape(-1, 3), q, mat, U); set_attr(s.o, 'ink', np.repeat(resample(ink, m).reshape(-1), sides)); set_attr(s.o, 'tone', np.repeat(tone, m * sides)); s.o.data.shade_smooth()
    def shape(s, C):
        T = nrm(np.gradient(C, axis=1)); up = np.zeros_like(T); up[..., 2] = 1.; A = nrm(np.cross(T, up) + 1e-6); 
        for i in range(1, s.m): a = A[:, i - 1] - T[:, i] * (A[:, i - 1] * T[:, i]).sum(1, keepdims=True); A[:, i] = nrm(a)
        B = np.cross(T, A); c, d = np.cos(s.tw)[..., None], np.sin(s.tw)[..., None]; U, V = A * c + B * d, -A * d + B * c; th = np.arange(s.k) / s.k * 2 * np.pi; x = np.cos(th)[None, None] * (s.R * 1.28)[..., None]; y = np.sin(th)[None, None] * (s.R * s.fl)[..., None]; y = y * (1 - s.dent[..., None] * np.exp(-(np.cos(th)[None, None] / .42) ** 2)); L = np.c_[np.zeros(len(C)), np.cumsum(np.linalg.norm(np.diff(C, axis=1), axis=2), 1)]; return C[:, :, None] + U[:, :, None] * x[..., None] + V[:, :, None] * y[..., None], L
    def set(s, P): from actor import set_co; set_co(s.o, s.shape(resample(P, s.m))[0].reshape(-1, 3))


def grit(land, rng, n, eye, rmax, mat, near=3., size=(.030, .55), arc=None, lift=.10, on=None):
    """Mineral specks and torn crumbs lying on the felt; one merged mesh of small broken crystals."""
    if on is None: x, y, r = scatter(rng, n, eye, rmax, near, arc); z = land.z(x, y) + rng.random(n) ** 1.5 * lift; C = np.stack([x, y, z], -1); keep = land.sd(x, y) < 0; C = C[keep]
    else: P, R = on; i, j = rng.integers(0, len(P), n), rng.integers(0, P.shape[1], n); d = nrm(rng.normal(0, 1, (n, 3)) + [0, 0, .9]); C = P[i, j] + d * R[i, j][:, None] * 1.02
    n = len(C); t = (1 + 5 ** .5) / 2; I = nrm(np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)); F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]); from scipy.spatial.transform import Rotation as Rn; Q = Rn.random(n, random_state=int(rng.integers(1 << 30))).as_matrix(); s = np.clip(size[0] * np.exp(rng.normal(0, size[1], n)), .006, .16); V = I[None] * rng.uniform(.55, 1.15, (n, 12, 1)) * (s[:, None] * rng.uniform(.45, 1.2, (n, 3)))[:, None]; V = np.einsum('nij,nkj->nki', Q, V) + C[:, None]; from actor import mesh_obj, set_attr
    o = mesh_obj('grit', V.reshape(-1, 3), (F[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3), mat, smooth=False); set_attr(o, 'ink', np.zeros(n * 12)); set_attr(o, 'tone', np.repeat(rng.random(n), 12)); return o


# ---- materials ---------------------------------------------------------------------------------------------------

def beat(g, base):
    v = g.new('Value'); v.name = 'beat'; v.outputs[0].default_value = 0.; tc = g.new('TexCoord'); gm = g.new('NewGeometry'); d = g.new('VectorMath', {'operation': 'DISTANCE'}); g.set(d, 0, gm.outputs['Position']); c = g.new('CombineXYZ'); c.name = 'heart'; g.set(d, 1, c.outputs[0]); f = g.m('MULTIPLY', v.outputs[0], g.m('POWER', 2.718, g.m('MULTIPLY', d.outputs['Value'], -.16))); return f


def soaked(g, soft=.22):
    v = g.new('Value'); v.name = 'blood'; v.outputs[0].default_value = 0.; q = g.m('SUBTRACT', v.outputs[0], g.m('SUBTRACT', 100., g.attr('early').outputs['Fac'])); return g.ramp(q, 0., soft), g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', q, soft)), .30, .0)


def leaded(g):
    v = g.new('Value'); v.name = 'lead'; v.outputs[0].default_value = 0.; q = g.m('SUBTRACT', v.outputs[0], g.m('SUBTRACT', 100., g.attr('mark').outputs['Fac'])); return g.ramp(q, 0., .06)


GRAPHITE = (.030, .031, .035, 1)

BLOOD, BRIM = (.30, .0042, .0030, 1), (.115, .0012, .0011, 1)


def quiet():
    """The glow of the sheet is seen by the camera but never sampled as a lamp: millions of fibres would each become one."""
    for m in bpy.data.materials:
        if m.use_nodes and 'beat' in m.node_tree.nodes: m.cycles.emission_sampling = 'NONE'


def set_value(name, x):
    for m in bpy.data.materials:
        if m.use_nodes and name in m.node_tree.nodes: m.node_tree.nodes[name].outputs[0].default_value = x


def set_heart(p):
    for m in bpy.data.materials:
        if m.use_nodes and 'heart' in m.node_tree.nodes: n = m.node_tree.nodes['heart']; [setattr(n.inputs[i], 'default_value', float(p[i])) for i in range(3)]


def fibre_material(name='fibre', white=(.83, .805, .75), red=False, glow=.30):
    m, t, out = nodes(name); g = G(t); ink = g.attr('ink').outputs['Fac']; tone = g.attr('tone').outputs['Fac']; tc = g.new('TexCoord'); n = g.new('TexNoise', Scale=9., Detail=3.); g.set(n, 'Vector', tc.outputs['Object']); w = tuple(white); base = g.mix(g.ramp(tone, 0., 1.), (*[c * .80 for c in w], 1), (*[min(1, c * 1.08) for c in w], 1)); base = g.mix(g.ramp(n.outputs[0], .40, .72, 0, .30), base, (*[c * a for c, a in zip(w, (.72, .68, .60))], 1)); col = g.mix(ink, base, (.0065, .0080, .0135, 1))
    rd = None
    if red: rd, br = soaked(g); col = g.mix(rd, col, g.mix(br, BLOOD, BRIM)); ink = g.m('MAXIMUM', ink, g.m('MULTIPLY', rd, .55))
    ld = leaded(g); col = g.mix(ld, col, GRAPHITE); ink = g.m('MAXIMUM', ink, g.m('MULTIPLY', ld, .9)); bp = g.new('Bump', Strength=.55, Distance=.02, Height=n.outputs[0]); p = g.new('BsdfPrincipled'); g.set(p, 'Metallic', g.m('MULTIPLY', ld, .5)); g.set(p, 'Base Color', col); g.set(p, 'Roughness', g.mix(ink, (.62,) * 3 + (1,), (.30,) * 3 + (1,))); g.set(p, 'Specular IOR Level', .45); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Emission Color', (1., .16, .035, 1)); g.set(p, 'Emission Strength', g.m('MULTIPLY', beat(g, col), g.m('SUBTRACT', 1., ink))); tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', col); mx = g.new('MixShader'); g.set(mx, 0, g.m('MULTIPLY', g.m('SUBTRACT', 1., ink), glow)); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def ground_material(name='ground', white=(.70, .675, .62), red=False, far=False):
    m, t, out = nodes(name); g = G(t); ink = g.attr('ink').outputs['Fac']; plate = g.attr('plate').outputs['Fac']; crack = g.attr('crack').outputs['Fac']; tc = g.new('TexCoord'); w = tuple(white); n = g.new('TexNoise', Scale=2.2, Detail=6., Roughness=.62); g.set(n, 'Vector', tc.outputs['Object']); f = g.new('TexNoise', Scale=26., Detail=4., Roughness=.6); g.set(f, 'Vector', tc.outputs['Object'])
    base = g.mix(g.ramp(n.outputs[0], .30, .75), (*[c * .62 for c in w], 1), (*w, 1)); black = g.mix(plate, (.0045, .0055, .0095, 1), (.010, .0125, .021, 1)); black = g.mix(crack, black, (.0012, .0012, .0016, 1)); col = g.mix(ink, base, black)
    if red: rd, br = soaked(g); col = g.mix(rd, col, g.mix(br, BLOOD, BRIM)); ink = g.m('MAXIMUM', ink, g.m('MULTIPLY', rd, .8))
    bp = g.new('Bump', Strength=.5, Distance=.03, Height=g.m('ADD', g.m('MULTIPLY', n.outputs[0], .6), g.m('MULTIPLY', f.outputs[0], .35))); rgh = g.mix(ink, (.88,) * 3 + (1,), g.mix(g.ramp(f.outputs[0], .35, .75), (.10,) * 3 + (1,), (.34,) * 3 + (1,)))
    if far:      # beyond the real fibres the felt is drawn as stretched noise
        a = g.new('Mapping'); g.set(a, 'Vector', tc.outputs['Object']); a.inputs['Scale'].default_value = (.30, 2.4, 1.); a.inputs['Rotation'].default_value = (0, 0, .5); b = g.new('Mapping'); g.set(b, 'Vector', tc.outputs['Object']); b.inputs['Scale'].default_value = (2.2, .28, 1.); b.inputs['Rotation'].default_value = (0, 0, -.35); v1, v2 = g.new('TexNoise', Scale=1., Detail=5.), g.new('TexNoise', Scale=1., Detail=5.); g.set(v1, 'Vector', a.outputs[0]); g.set(v2, 'Vector', b.outputs[0]); hh = g.m('ADD', v1.outputs[0], v2.outputs[0]); bp = g.new('Bump', Strength=.9, Distance=.35, Height=hh); col = g.mix(ink, g.mix(g.ramp(hh, .75, 1.25), (*[c * .66 for c in w], 1), (*[min(1, c * 1.12) for c in w], 1)), black)
    ld = leaded(g); col = g.mix(ld, col, GRAPHITE); rgh = g.mix(ld, rgh, (.34, .34, .34, 1)); p = g.new('BsdfPrincipled'); g.set(p, 'Metallic', g.m('MULTIPLY', ld, .5)); g.set(p, 'Base Color', col); g.set(p, 'Roughness', rgh); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Specular IOR Level', .5); g.set(p, 'Coat Weight', g.m('MULTIPLY', ink, .6)); g.set(p, 'Coat Roughness', .07); g.set(p, 'Emission Color', (1., .13, .025, 1)); g.set(p, 'Emission Strength', g.m('MULTIPLY', beat(g, col), g.m('SUBTRACT', 1.25, ink))); t.links.new(p.outputs[0], out.inputs[0]); return m


def straw_material(name='straw', white=(.83, .805, .75), glow=.26, red=False):
    """Surface of one cellulose fibre seen close: long wrinkles, fibrils peeling off, small pits."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap').outputs[0]; ink = g.attr('ink').outputs['Fac']; tone = g.attr('tone').outputs['Fac']; w = tuple(white)
    def lay(sx, sy, sc, det, rough=.6): a = g.new('Mapping'); g.set(a, 'Vector', uv); a.inputs['Scale'].default_value = (sx, sy, 1); n = g.new('TexNoise', Scale=sc, Detail=det, Roughness=rough); g.set(n, 'Vector', a.outputs[0]); return n.outputs[0]
    wr, fb, sp = lay(.8, 7., 2.2, 6., .62), lay(1.6, 30., 2.4, 4., .7), lay(6., 6., 3., 5., .7); v = g.new('Mapping'); g.set(v, 'Vector', uv); v.inputs['Scale'].default_value = (3.2, 2.2, 1); vo = g.new('TexVoronoi', Scale=2.); g.set(vo, 'Vector', v.outputs[0]); pit = g.ramp(vo.outputs['Distance'], .03, .16)
    h = g.m('ADD', g.m('ADD', g.m('MULTIPLY', wr, 1.5), g.m('MULTIPLY', fb, .55)), g.m('ADD', g.m('MULTIPLY', sp, .35), g.m('MULTIPLY', pit, .25))); base = g.mix(tone, (*[c * .84 for c in w], 1), (*[min(1, c * 1.06) for c in w], 1)); base = g.mix(g.ramp(wr, .30, .62, .42, 0.), base, (*[c * a for c, a in zip(w, (.60, .55, .46))], 1)); base = g.mix(g.ramp(sp, .56, .80, 0., .35), base, (.95, .94, .90, 1)); col = g.mix(ink, base, g.mix(g.ramp(wr, .3, .7), (.0045, .0055, .010, 1), (.012, .014, .022, 1)))
    if red: rd, br = soaked(g); col = g.mix(rd, col, g.mix(br, BLOOD, BRIM)); ink = g.m('MAXIMUM', ink, g.m('MULTIPLY', rd, .6))
    ld = leaded(g); col = g.mix(ld, col, GRAPHITE); ink = g.m('MAXIMUM', ink, g.m('MULTIPLY', ld, .9)); bp = g.new('Bump', Strength=.75, Distance=.022, Height=h); p = g.new('BsdfPrincipled'); g.set(p, 'Metallic', g.m('MULTIPLY', ld, .5)); g.set(p, 'Base Color', col); g.set(p, 'Roughness', g.mix(ink, (.58,) * 3 + (1,), g.mix(g.ramp(fb, .35, .7), (.18,) * 3 + (1,), (.42,) * 3 + (1,)))); g.set(p, 'Specular IOR Level', .5); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Sheen Weight', g.m('MULTIPLY', g.m('SUBTRACT', 1., ink), .25)); g.set(p, 'Emission Color', (1., .16, .035, 1)); g.set(p, 'Emission Strength', g.m('MULTIPLY', beat(g, col), g.m('SUBTRACT', 1., ink))); tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', col); g.set(tr, 'Normal', bp.outputs[0]); mx = g.new('MixShader'); g.set(mx, 0, g.m('MULTIPLY', g.m('SUBTRACT', 1., ink), glow)); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def grit_material(): m, t, out = nodes('grit'); g = G(t); p = g.new('BsdfPrincipled', Roughness=.45); g.set(p, 'Base Color', g.mix(g.attr('tone').outputs['Fac'], (.55, .53, .48, 1), (.92, .91, .88, 1))); g.set(p, 'Subsurface Weight', 0.); t.links.new(p.outputs[0], out.inputs[0]); return m


def pool(land, i, level=.40, name='pool'):
    """The still ink around a man who has taken his place: a black mirror. Returns the object; key its ripples with ripple()."""
    a, b = land.dotw[i]; c = land.hill(np.array([a]), np.array([b]))[0] - land.pool + level; n = 260; R = 5.0; g = np.linspace(-R, R, n); X, Y = np.meshgrid(g, g); from actor import mesh_obj; q = np.arange(n * n).reshape(n, n); f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4); f = f[np.hypot(X, Y).ravel()[f].max(1) < 4.75]; m, t, out = nodes('ink mirror'); g_ = G(t); p = g_.new('BsdfPrincipled', Roughness=.015); g_.set(p, 'Base Color', (.0016, .0019, .0032, 1)); g_.set(p, 'IOR', 1.42); g_.set(p, 'Specular IOR Level', .62); t.links.new(p.outputs[0], out.inputs[0]); o = mesh_obj(name, np.stack([X, Y, 0 * X], -1).reshape(-1, 3), f, m); o.location = (a, b, c); o['n'] = n; return o


def ripple(o, waves, amp=.012, foot=.42):
    """waves: ages in seconds of rings that left the centre."""
    from actor import set_co; n = o['n']; g = np.linspace(-5, 5, n); X, Y = np.meshgrid(g, g); r = np.hypot(X, Y); z = .035 * np.exp(-np.maximum(r - foot, 0) / .07) * (r > 0)
    for t in waves:
        if t > 0: c = 2.1 * t; w = .16 + .10 * t; z = z + amp * np.exp(-((r - c) / (w * 1.7)) ** 2) * np.cos((r - c) / w * 2.6) / (1 + .9 * t) / np.sqrt(np.maximum(r, .4))
    set_co(o, np.stack([X, Y, z], -1).reshape(-1, 3))


class Dust:
    """Specks that lie on the ground and jump whenever the heart beats, and finer ones that hang in the air."""
    def __init__(s, land, rng, n, centre, R, air=2500, ceil=3.2, size=.011, flat=None):
        r = R * np.sqrt(rng.random(n)); a = rng.uniform(0, 6.283, n); x, y = centre[0] + r * np.cos(a), centre[1] + r * np.sin(a); z = land.z(x, y) + .10 + .22 * rng.random(n); s.C = np.stack([x, y, z], -1); s.v = np.clip(rng.exponential(.55, n), .05, 2.6) * (1.25 - .7 * r / R); s.g = np.clip(rng.normal(1.15, .4, n), .35, 3.); s.d = rng.normal(0, .10, (n, 2)); m = air; b = np.stack([centre[0] + rng.uniform(-R, R, m), centre[1] + rng.uniform(-R, R, m), np.zeros(m)], -1); b[:, 2] = land.z(b[:, 0], b[:, 1]) + rng.random(m) * ceil; s.A = b; s.ph = rng.uniform(0, 6.3, (m, 3)); s.n, s.m = n, m; N = n + m; t = (1 + 5 ** .5) / 2; I = nrm(np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)); Fc = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]); q = np.clip(size * np.exp(rng.normal(0, .6, N)), .003, .05); q[n:] *= .45; s.I = I[None] * rng.uniform(.5, 1.2, (N, 12, 1)) * q[:, None, None]; from actor import mesh_obj; mt, tr, out = nodes('dust'); g = G(tr); p = g.new('BsdfPrincipled', Roughness=.8); g.set(p, 'Base Color', (.86, .84, .78, 1)); tr.links.new(p.outputs[0], out.inputs[0]); s.o = mesh_obj('dust', (s.I + np.r_[s.C, s.A][:, None]).reshape(-1, 3), (Fc[None] + 12 * np.arange(N)[:, None, None]).reshape(-1, 3), mt, smooth=False)
    def set(s, t, beats, wind=(0., 0., 0.), gone=0.):
        from actor import set_co
        C = s.C.copy()
        for b, k in beats:
            u = t - b
            if u > 0: v = s.v * k; h = np.maximum(v * u - .5 * s.g * u * u, 0); C[:, 2] = np.maximum(C[:, 2], s.C[:, 2] + h); w = np.minimum(u, 2 * v / s.g); C[:, :2] += s.d * w[:, None] * k
        A = s.A + .10 * np.sin(s.ph + t * np.array([.5, .37, .61])) + [0, 0, 0]; W_ = np.asarray(wind, float); C += W_ * gone; A = A + W_ * gone * 1.4; set_co(s.o, (s.I + np.r_[C, A][:, None]).reshape(-1, 3))


class Barley:
    """Thin fibres standing like ripe grain. bend(t, wave) lays them down where the wave passes."""
    def __init__(s, land, rng, n, eye, rmax, mat, near=16., arc=None, height=(1.75, .28), clear=(), m=8, r0=(.0125, .35)):
        x, y, r = scatter(rng, n, eye, rmax, near, arc); k = land.sd(x, y) < -.3
        for a, b, c in clear: k &= np.hypot(x - a, y - b) > c
        x, y, r = x[k], y[k], r[k]; n = len(x); s.b = np.stack([x, y, land.z(x, y) - .05], -1); s.L = np.clip(height[0] * np.exp(rng.normal(0, height[1], n)), .6, 3.4); s.az = rng.uniform(0, 2 * np.pi, n); s.lean = np.abs(rng.normal(.10, .16, n)); s.droop = rng.uniform(.25, 1.05, n); s.ph = rng.uniform(0, 6.3, n); s.stiff = np.clip(rng.normal(1, .22, n), .5, 1.6); s.m = m; u = np.linspace(0, 1, m); R = np.clip(r0[0] * np.exp(rng.normal(0, r0[1], n)), .006, .03)[:, None] * (1 + r[:, None] * .010) * (1.15 - .55 * u)[None]; s.c = Curves('barley', np.zeros((n, m, 3)), R, mat, np.zeros((n, m)), rng.random(n))
    def bend(s, ang, direction, flutter=0., t=0.):
        """ang: extra lean in radians per stalk, along a ground direction."""
        m = s.m; u = np.linspace(0, 1, m); d = np.asarray(direction, float); a0 = np.stack([np.cos(s.az), np.sin(s.az)], -1) * s.lean[:, None] + d[None] * (ang / s.stiff)[:, None]; f = flutter * np.sin(t * 7.3 + s.ph) * (ang > .05); a0 = a0 + np.stack([-d[1] * f, d[0] * f], -1); A = np.linalg.norm(a0, axis=1) + 1e-6; h = a0 / A[:, None]; th = np.minimum(A[:, None] * (.25 + .75 * u[None] ** .7) + s.droop[:, None] * u[None] ** 3, 1.53); st = s.L[:, None] / (m - 1); H = np.cumsum(np.sin(th) * st, 1); Z = np.cumsum(np.cos(th) * st, 1); H, Z = np.c_[np.zeros(len(H)), H[:, :-1]], np.c_[np.zeros(len(Z)), Z[:, :-1]]; s.c.set(s.b[:, None] + np.concatenate([h[:, None] * H[..., None], Z[..., None]], -1))
