"""The lie that grows out of the page. While the teacher says "a good harvest" for "burned down", the sheet cuts and folds itself into
a golden field, thatched houses, hills and a persimmon tree. Everything is the same paper, stood up along its folds like a pop-up book.
Letter-world metres (0.8 m per millimetre of paper, so the sheet itself is about 8 cm thick). `open` 0..1: how far it has risen."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree
from actor import G, nodes, mesh_obj, set_attr
import sheet as S

ss = S.ss
THICK = .075
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def dress(o, at, crease=0., stain=.05, ink=-9.):
    """Tell the paper shader what this piece needs to know: where on the sheet it was cut, where it was folded, whether it is inked."""
    n = len(o.data.vertices)
    for k, v in (('ink', ink), ('crease', crease), ('stain', stain), ('tide', 0.), ('lod', 0.), ('lead', -9.), ('leadt', 9.)): set_attr(o, k, np.broadcast_to(np.asarray(v, np.float32), (n,)))
    S.vec(o, 'inkg', np.tile([1., 0, 0], (n, 1))); S.vec(o, 'at', np.asarray(at, np.float32).reshape(-1, 3)); return o


class Builder:
    """Collects flat pieces of paper: every piece is a polygon strip with thickness, its own patch of pulp and soft fold lines."""
    def __init__(s, rng): s.V, s.F, s.A, s.C, s.n, s.r = [], [], [], [], 0, rng
    def grid(s, P, uv, crease=None, thick=THICK, two=True):
        """P (a, b, 3) points of a bent sheet, uv (a, b, 2) the same points on the flat sheet (metres)."""
        a, b = P.shape[:2]; du = np.gradient(P, axis=0) if a > 1 else P * 0; dv = np.gradient(P, axis=1); N = nrm(np.cross(du, dv)); off = np.r_[s.r.uniform(-40, 40, 2)]; i = np.arange(a * b).reshape(a, b); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); T = np.concatenate([uv + off, np.zeros((a, b, 1))], -1); c = np.zeros((a, b)) if crease is None else np.broadcast_to(crease, (a, b)); m = a * b
        V = [P + N * thick / 2]; F = [q]; A_ = [T]; C_ = [c]
        if two:
            V.append(P - N * thick / 2); F.append(q[:, ::-1] + m); A_.append(T + [.3, .2, 0]); C_.append(c); e = np.r_[i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]; e2 = np.roll(e, -1); F.append(np.stack([e2, e, e + m, e2 + m], 1))
        s.V.append(np.concatenate([v.reshape(-1, 3) for v in V])); s.F.append(np.concatenate(F) + s.n); s.A.append(np.concatenate([x.reshape(-1, 3) for x in A_])); s.C.append(np.concatenate([x.ravel() for x in C_])); s.n += len(s.V[-1])
    def panel(s, o, u, v, nu=2, nv=2, thick=THICK, fold=(), skew=None):
        """Flat rectangle from corner o along the vectors u and v. fold: sides ('l', 'r', 'b', 't') that end in a crease."""
        o, u, v = (np.asarray(k, float) for k in (o, u, v)); a, b = np.linspace(0, 1, nu), np.linspace(0, 1, nv); lu, lv = np.linalg.norm(u), np.linalg.norm(v); P = o + a[:, None, None] * u + b[None, :, None] * v; uv = np.stack(np.broadcast_arrays(a[:, None] * lu, b[None] * lv), -1); c = np.zeros((nu, nv))
        for f in fold: d = {'l': a[:, None] * lu, 'r': (1 - a[:, None]) * lu, 'b': b[None] * lv, 't': (1 - b[None]) * lv}[f]; c = np.maximum(c, np.exp(-(d / .10) ** 2))
        s.grid(P, uv, c, thick)
    def out(s, name, mat, place=lambda P: P, **k): V = place(np.concatenate(s.V)); o = mesh_obj(name, V, np.concatenate(s.F), mat, smooth=False); dress(o, np.concatenate(s.A), np.concatenate(s.C), **k); return o


def rise(o, yaw, at, z0):
    """A pop-up moves like a parallelogram: heights lean over from lying flat to upright while the feet stay where they are."""
    th = math.radians(90. * o); c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.]])
    def f(P): Q = np.stack([P[:, 0], P[:, 1] + P[:, 2] * math.cos(th), np.maximum(P[:, 2] * math.sin(th), .02 * P[:, 2])], 1); return Q @ R.T + [at[0], at[1], z0]
    return f


# ---- rice ------------------------------------------------------------------------------------------------------------

def tuft(rng, H=1.35, lean=.35):
    """One planted hill of rice: narrow leaves with a fold along the middle, stalks bowed by ears of small cut-out grains."""
    V, F, A, C, n = [], [], [], [], 0
    def add(P, f, a, c):
        nonlocal n; V.append(P); F.append(f + n); A.append(a); C.append(c); n += len(P)
    for k in range(9):       # leaves
        m = 8; t = np.linspace(0, 1, m); L = H * rng.uniform(.62, 1.05); az = rng.uniform(0, 6.28); b = rng.uniform(.25, 1.25); el = np.pi / 2 - .10 - b * t ** 1.5; st = L / (m - 1); r = np.cumsum(np.cos(el)) * st; z = np.cumsum(np.sin(el)) * st; d = np.array([math.cos(az), math.sin(az), 0]); sd = np.array([-math.sin(az), math.cos(az), 0]); w = rng.uniform(.026, .046) * np.interp(t, [0, .25, .7, 1], [.7, 1., .75, .06]); ce = np.stack([d[0] * r, d[1] * r, z], 1) + np.r_[rng.normal(0, .035, 2), 0]; up = np.stack([-d[0] * np.sin(el), -d[1] * np.sin(el), np.cos(el)], 1); P = np.stack([ce - sd * w[:, None] + up * (w * .45)[:, None], ce, ce + sd * w[:, None] + up * (w * .45)[:, None]], 1).reshape(-1, 3); i = np.arange(m * 3).reshape(m, 3); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); add(P, f, np.stack([np.tile([-.04, 0, .04], m), np.repeat(t * L, 3), 0 * P[:, 0]], 1) + rng.uniform(-9, 9, 3) * [1, 1, 0], np.tile([0, .55, 0], m) * np.repeat(1 - .5 * t, 3))
    for k in range(4):       # stalks and ears
        m = 12; t = np.linspace(0, 1, m); L = H * rng.uniform(1.02, 1.28); az = rng.normal(0, .9); b = rng.uniform(1.7, 2.5); el = np.pi / 2 - .06 - b * ss(.52, 1.05, t); st = L / (m - 1); r = np.cumsum(np.cos(el)) * st; z = np.cumsum(np.sin(el)) * st; d = np.array([math.cos(az), math.sin(az), 0]); sd = np.array([-math.sin(az), math.cos(az), 0]); w = np.full(m, .0085); ce = np.stack([d[0] * r, d[1] * r, z], 1) + np.r_[rng.normal(0, .03, 2), 0]; P = np.stack([ce - sd * w[:, None], ce + sd * w[:, None]], 1).reshape(-1, 3); i = np.arange(m * 2).reshape(m, 2); f = np.stack([i[:-1, 0], i[:-1, 1], i[1:, 1], i[1:, 0]], -1); add(P, f, np.stack([np.tile([0, .02], m), np.repeat(t * L, 2), 0 * P[:, 0]], 1) + rng.uniform(-9, 9, 3) * [1, 1, 0], np.zeros(m * 2))
        g = 26; q = np.linspace(.60, 1., g); c = np.stack([np.interp(q, t, ce[:, j]) for j in range(3)], 1); tg = nrm(np.gradient(c, axis=0)); sg = np.where(np.arange(g) % 2, 1., -1.)[:, None]; ax = nrm(tg * .85 + sd * sg * rng.uniform(.25, .75, (g, 1)) + rng.normal(0, .22, (g, 3))); wd = nrm(np.cross(ax, rng.normal(0, 1, (g, 3)))); up = np.cross(ax, wd); l = rng.uniform(.040, .058, (g, 1)); h = l * .33; c0 = c + sd * sg * .010
        P = np.stack([c0, c0 + ax * l * .5 + wd * h, c0 + ax * l, c0 + ax * l * .5 - wd * h, c0 + ax * l * .5 + up * h * .7], 1).reshape(-1, 3); i = np.arange(g)[:, None] * 5; f = np.concatenate([i + [0, 1, 4, 4], i + [1, 2, 4, 4], i + [2, 3, 4, 4], i + [3, 0, 4, 4]])[:, :3]; f = np.c_[f, f[:, 2]]; add(P, f, np.tile(np.array([[0, 0, 0], [.02, .02, 0], [0, .05, 0], [-.02, .02, 0], [0, .025, 0]]), (g, 1)) + np.repeat(rng.uniform(-9, 9, (g, 3)) * [1, 1, 0], 5, 0), np.tile([0, 0, 0, 0, .5], g))
    return np.concatenate(V), np.concatenate(F), np.concatenate(A), np.concatenate(C)


def tri_or_quad(name, V, F, mat):
    """Mesh from quads some of which are triangles (last corner repeated)."""
    q = F[F[:, 2] != F[:, 3]]; t = F[F[:, 2] == F[:, 3]][:, :3]; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], q.tolist() + t.tolist()); me.materials.append(mat); me.update(); o = bpy.data.objects.new(name, me); return o


def rice(q, rng, mats, area, clear, gap=(.40, .52), open_=1., wind=(.28, 200.), eye=None, hill=None, kinds=10, edge=None, raw=None):
    """Hills of rice in planted rows. area (x0, x1, y0, y1); clear(x, y) -> 0..1 how likely a spot is left bare."""
    sc = bpy.context.scene; lib = []
    for k in range(kinds):
        V, F, A, C = tuft(rng, H=rng.uniform(1.15, 1.40)); m = mats[k % len(mats)]; o = tri_or_quad(f'tuft{k}', V, F, m); dress(o, A, C, stain=float(rng.uniform(0, .25))); lib.append(o.data)
    for k in range(4 if raw is not None else 0): V, F, A, C = tuft(rng, H=rng.uniform(1.0, 1.25)); o = tri_or_quad(f'raw{k}', V, F, raw); dress(o, A, C); lib.append(o.data)
    x0, x1, y0, y1 = area; X, Y = np.meshgrid(np.arange(x0, x1, gap[0]), np.arange(y0, y1, gap[1])); X = X.ravel() + rng.normal(0, .055, X.size); Y = Y.ravel() + rng.normal(0, .045, Y.size); keep = rng.random(len(X)) > clear(X, Y); X, Y = X[keep], Y[keep]; Z = hill(X, Y); w = math.radians(wind[1]); gust = np.sin(X * .33 + Y * .21) * .5 + np.sin(X * .11 - Y * .17 + 1.) * .5; late = np.clip((Y - y0) / max(y1 - y0, 1.) * .5 + rng.uniform(0, .35, len(X)), 0, 1); up = ss(0, 1, np.clip((open_ * 1.75 - late) / .8, 0, 1)); white = np.zeros(len(X), bool)
    if edge: g_ = np.clip((edge(X, Y) + .9 * np.sin(X * .9) * np.cos(X * .37) + rng.normal(0, .7, len(X))) / 4.2, 0, 1); up = up * (.16 + .84 * ss(0, 1, g_)); white = (raw is not None) & (rng.random(len(X)) > ss(.12, .62, g_))
    col = bpy.data.collections.new('rice'); sc.collection.children.link(col); n = 0
    for x, y, z, g, u, wh in zip(X, Y, Z, gust, up, white):
        if u < .02: continue
        o = bpy.data.objects.new('r', lib[kinds + int(rng.integers(4))] if wh else lib[int(rng.integers(kinds))]); a = rng.uniform(-.5, .5) + (math.pi if rng.random() < .25 else 0); k = float(rng.uniform(.84, 1.14)) * (.35 + .65 * u); lie = (1 - u) * 1.45 + max(0., wind[0] * (.55 + .6 * g)) * u; ax = Vector((-math.sin(w), math.cos(w), 0)); M = Matrix.Translation((x, y, z - .02)) @ Matrix.Rotation(lie, 4, ax) @ Matrix.Rotation(w + a, 4, 'Z') @ Matrix.Scale(k, 4); o.matrix_world = M; col.objects.link(o); n += 1
    print('hills of rice', n, 'faces each', len(lib[0].polygons), flush=True); return np.stack([X, Y], 1)


def flaps(q, rng, mat, area, edge, n=2600, open_=1., wind=200., eye=None):
    """Where the lie has only just begun: strips cut on three sides, bending up out of the sheet, with the slit they came from."""
    x0, x1, y0, y1 = area; X, Y = rng.uniform(x0, x1, n * 6), rng.uniform(y0, y1, n * 6); g = edge(X, Y); k = np.nonzero((g > -.9) & (g < 3.6) & (rng.random(len(X)) < np.exp(-((g - 1.0) / 1.25) ** 2)) & (True if eye is None else np.hypot(X - eye[0], Y - eye[1]) > 13.))[0][:n]; b = Builder(rng); D, F, m = [], [], 0; w0 = math.radians(wind)
    for i in k:
        L, w = rng.uniform(.45, 1.45), rng.uniform(.022, .075) * rng.choice([1., 1., 1.7]); a = w0 + math.pi + rng.normal(0, .28); d = np.array([math.cos(a), math.sin(a)]); sd = np.array([-d[1], d[0]]); up = np.clip(.25 + .30 * g[i] + rng.normal(0, .16), .06, 1.) * open_; el = up * 1.45; t = np.linspace(0, 1, 9); bend = rng.uniform(-1.5, 1.1) * up; th = el * ss(0, .12, t) + bend * t ** 1.5; r = np.concatenate([[0], np.cumsum(np.cos((th[1:] + th[:-1]) / 2))]) * L / 8; z = np.concatenate([[0], np.cumsum(np.sin((th[1:] + th[:-1]) / 2))]) * L / 8; o = np.array([X[i], Y[i]]); twist = rng.normal(0, .25) * t; h0 = float(q.hill(np.array([o[0]]), np.array([o[1]]))[0]); tip = rng.uniform(.06, .75); P = np.stack([np.stack([o[0] + d[0] * r + sd[0] * u * w * np.interp(t, [0, .6, 1], [1, 1, tip]) * np.cos(twist), o[1] + d[1] * r + sd[1] * u * w * np.interp(t, [0, .6, 1], [1, 1, tip]) * np.cos(twist), h0 + .012 + z + u * w * np.sin(twist)], -1) for u in (-1., 0., 1.)], 0) * 1.
        b.grid(P, np.stack(np.broadcast_arrays(np.array([-w, 0, w])[:, None], (t * L)[None]), -1), np.exp(-(t[None] * L / .06) ** 2) * np.ones((3, 1)), .022)
        c = np.array([o + sd * w, o - sd * w, o - sd * w * tip + d * L, o + sd * w * tip + d * L]); s1 = np.array([[(c[j] * (1 - v) + c[(j + 1) % 4] * v) for v in (0, 1 / 3, 2 / 3)] for j in range(4)]).reshape(-1, 2); hz = q.hill(s1[:, 0], s1[:, 1]) + .006; D.append(np.c_[s1, hz]); F.append(np.array([[0, 1, 10, 11], [1, 2, 9, 10], [2, 3, 8, 9], [3, 4, 7, 8], [4, 5, 6, 7]]) + m); m += 12
    b.out('flaps', mat, stain=.05); h, t_, out = nodes('slit'); g_ = G(t_); e = g_.new('BsdfDiffuse', Color=(.030, .024, .018, 1)); t_.links.new(e.outputs[0], out.inputs[0]); mesh_obj('slits', np.concatenate(D), np.concatenate(F), h, smooth=False); print('flaps', len(k), flush=True)


# ---- houses ------------------------------------------------------------------------------------------------------------

def thatch(b, rng, L, D, z0, h, over=.55, rows=9):
    """Straw roof: soft hipped dome covered with overlapping rows of fringe cut into paper strips."""
    X, Y = L / 2 + over, D / 2 + over; r = min(X, Y)
    def surf(e, f):      # e 0 at the eave .. 1 at the ridge, f runs once round the roof
        rx, ry = X - (Y * .92) * e, Y * (1 - e) ** .86 + .02; p = 2.9; a = f * 2 * np.pi; c, s_ = np.cos(a), np.sin(a); x = np.sign(c) * np.abs(c) ** (2 / p) * rx; y = np.sign(s_) * np.abs(s_) ** (2 / p) * ry; return np.stack([x, y, z0 + h * (1 - (1 - e) ** 1.55) - .10 * (1 - e) ** 6], -1)
    per = 2 * (X + Y) * 1.75
    for k in range(rows):
        e0 = k / rows * .98; n = int(per * (1 - .62 * e0) / .105); f = (np.arange(n) + rng.uniform(-.25, .25, n)) / n; ln = rng.uniform(1.35, 1.75, n) / rows; e1 = np.minimum(e0 + ln, .995); m = 4; t = np.linspace(0, 1, m); w = rng.uniform(.38, .62, n) / n; E = np.maximum(e0 + (e1 - e0)[:, None] * t[None] - .012 * (k > 0), -.02); a = surf(E, (f - w * .5)[:, None] + 0 * E); c = surf(E, (f + w * .5)[:, None] + 0 * E); du = c - a; dv = np.gradient(a, axis=1); N = nrm(np.cross(du, dv)); N *= np.sign(N[..., 2:3] + 1e-6); lift = (.030 + .055 * (1 - t) ** 1.5 * rng.uniform(.3, 1.6, (n, 1)))[..., None]; a, c = a + N * lift, c + N * lift; mid = (a + c) / 2 + N * .012; nar = np.interp(t, [0, .3, 1], [.42, .92, 1.])[None, :, None]; a, c = mid + (a - mid) * nar, mid + (c - mid) * nar; P = np.stack([a, mid, c], 2)
        if k == 0: P[:, 0, :, 2] -= rng.uniform(.02, .16, (n, 1))
        i = (np.arange(n)[:, None, None] * (m * 3) + np.arange(m * 3).reshape(m, 3)[None]); q = np.stack([i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]], -1).reshape(-1, 4); uv = np.broadcast_to(np.stack(np.broadcast_arrays(np.array([-.04, 0, .04])[None, None], t[None, :, None] * .5, 0.), -1), (n, m, 3, 3)) + rng.uniform(-30, 30, (n, 1, 1, 3)) * [1, 1, 0]; b.V.append(P.reshape(-1, 3)); b.F.append(q + b.n); b.A.append(uv.reshape(-1, 3)); b.C.append(np.broadcast_to(np.array([0, .7, 0]) * np.interp(t, [0, 1], [1., .4])[:, None], (n, m, 3)).ravel()); b.n += n * m * 3
    # the skin under the fringe, so that no light falls through
    e, f = np.linspace(0, .995, 14), np.linspace(0, 1, 72); P = surf(e[:, None] + 0 * f, f[None] + 0 * e[:, None]); b.grid(P, np.stack(np.broadcast_arrays(e[:, None] * 2, f[None] * per), -1), 0., .03, two=False)
    # ridge plait: short strips folded over the top, crossing each other
    R = max(X - Y * .92, .3); n = int(2 * R / .085)
    for j in range(n): x = -R + 2 * R * (j + .5) / n; y = np.linspace(-1, 1, 7) * .34; sk = (.10 if j % 2 else -.10); P0 = np.stack([x + sk * y / .34 * .9, y, z0 + h + .10 - .75 * y ** 2 + .012 * (j % 3)], 1); d = np.array([.052, 0, 0]); b.grid(np.stack([P0 - d, P0 + d], 1), np.stack(np.broadcast_arrays(y[:, None], np.array([0., .1])[None]), -1), np.exp(-(y / .10) ** 2)[:, None], .035)


def house(q, rng, at, yaw, mats, L=5.2, D=2.9, H=2.05, open_=1., door=.0, glow=70., wing=False):
    """A farmhouse as a pop-up: walls folded up from the page with their glue flaps, lattice doors with thin paper, straw roof."""
    z0 = float(q.hill(np.array([at[0]]), np.array([at[1]]))[0]) - .03; pl = rise(open_, yaw, at, z0); b = Builder(rng); X, Y = L / 2, D / 2; holes = sorted([(door - .85, door + .85, .28, 1.72), (-X + .42, -X + 1.27, .62, 1.42)] + ([(X - 1.35, X - .45, .55, 1.50)] if L > 4.6 else []))
    # front wall, cut round the openings
    xs = [-X] + [v for h in holes for v in h[:2]] + [X]
    for i in range(0, len(xs), 2): b.panel((xs[i], -Y, 0), (xs[i + 1] - xs[i], 0, 0), (0, 0, H), 3, 4, fold=('b',) + (('l',) if i == 0 else ()) + (('r',) if i == len(xs) - 2 else ()))
    for x0, x1, z1, z2 in holes: b.panel((x0, -Y, 0), (x1 - x0, 0, 0), (0, 0, z1), 3, 2, fold=('b',)); b.panel((x0, -Y, z2), (x1 - x0, 0, 0), (0, 0, H - z2), 3, 2)
    for sg in (-1, 1): b.panel((sg * X, -Y, 0), (0, D, 0), (0, 0, H), 3, 4, fold=('l', 'r', 'b'))
    b.panel((-X, Y, 0), (L, 0, 0), (0, 0, H), 4, 4, fold=('l', 'r', 'b')); [b.panel((x - .28, -Y - .02, .012), (.56, 0, 0), (0, -.46, .02), 3, 3, .05, fold=('b',)) for x in np.linspace(-X + .55, X - .55, 4)]; [b.panel((sg * (X + .02), y - .25, .012), (0, .5, 0), (sg * .42, 0, .02), 3, 3, .05, fold=('b',)) for sg in (-1, 1) for y in (-Y * .5, Y * .5)]
    b.panel((-X + .1, -Y - .82, .30), (L - .2, 0, 0), (0, .80, 0), 12, 3, .06, fold=('t',)); [b.panel((x - .05, -Y - .80, 0), (.10, 0, 0), (0, 0, H + .06), 2, 5, .07) for x in np.linspace(-X + .18, X - .18, 5)]; [b.panel((x - .11, -Y - .86, 0), (.22, 0, 0), (0, 0, .30), 2, 2, .10) for x in np.linspace(-X + .18, X - .18, 5)]
    for x0, x1, z1, z2 in holes:      # frame and lattice
        fr = .055; [b.panel((x0, -Y - .03, z), (x1 - x0, 0, 0), (0, 0, fr), 2, 2, .06) for z in (z1, z2 - fr)]; [b.panel((x, -Y - .03, z1), (fr, 0, 0), (0, 0, z2 - z1), 2, 2, .06) for x in ((x0, x1 - fr) if x1 - x0 < 1.3 else (x0, (x0 + x1) / 2 - fr, (x0 + x1) / 2 + .004, x1 - fr))]; [b.panel((x - .008, -Y - .012, z1), (.016, 0, 0), (0, 0, z2 - z1), 2, 2, .02) for x in np.arange(x0 + .14, x1 - .06, .115)]; [b.panel((x0, -Y - .012, z - .008), (x1 - x0, 0, 0), (0, 0, .016), 2, 2, .02) for z in np.linspace(z1 + .1, z2 - .1, 9)]
    o1 = b.out('house', mats['wall'], pl, stain=.35); t = Builder(rng); thatch(t, rng, L, D, H - .05, 1.42 * (D / 2.9)); o2 = t.out('thatch', mats['straw'], pl, stain=.2); g = Builder(rng); [g.panel((x0, -Y + .015, z1), (x1 - x0, 0, 0), (0, 0, z2 - z1), 2, 2, .012) for x0, x1, z1, z2 in holes]; o3 = g.out('hanji', mats['thin'], pl)
    if glow and open_ > .6: l = bpy.data.lights.new('hearth', 'POINT'); l.energy = glow * open_; l.color = (1., .62, .30); l.shadow_soft_size = .25; o = bpy.data.objects.new('hearth', l); o.location = pl(np.array([[door * .6, -.1, 1.0]]))[0].tolist(); bpy.context.scene.collection.objects.link(o)
    return o1, o2, o3


# ---- hills, torn from the same sheet ---------------------------------------------------------------------------------------

def ridge(q, rng, y, x0, x1, base, amp, mat, name, open_=1., seed=1, z0=0., wave=26.):
    """A range of hills torn by hand: the torn edge is white and fibrous, the sheet itself darker behind it."""
    n = 900; x = np.linspace(x0, x1, n); r = np.random.default_rng(seed); f = lambda w, k: np.interp(x, np.arange(x0 - w, x1 + 2 * w, w), r.normal(0, k, len(np.arange(x0 - w, x1 + 2 * w, w)))); sm = lambda a, w: np.convolve(np.pad(a, w, 'edge'), np.hanning(2 * w + 1) / np.hanning(2 * w + 1).sum(), 'valid'); top = base + amp * sm(f(wave, 1.), 40) + amp * .38 * sm(f(wave * .4, 1.), 16) + .16 * sm(f(1.1, 1.), 3) + .05 * r.normal(0, 1, n); top = np.maximum(top, 1.2); m = 26; t = np.linspace(0, 1, m) ** .8; th = math.radians(90 * open_ - 6.); w = (.55 + .30 * sm(f(1.6, 1.), 3)) / np.maximum(top, 1.)
    h = top[:, None] * t[None]; bow = .5 * np.sin(np.linspace(0, 9, n))[:, None] * t[None] ** 2; P = np.stack([np.broadcast_to(x[:, None], h.shape), y + h * math.cos(th) + bow, z0 + h * math.sin(th)], -1); torn = ss(1 - 1.0 * w[:, None], 1 - .25 * w[:, None], t[None] + .02 * r.normal(0, 1, (n, m))); b = Builder(rng); b.grid(P, np.stack([P[..., 0], h], -1), torn * .95, .05); return b.out(name, mat, stain=.3)


# ---- the tree --------------------------------------------------------------------------------------------------------------

def tree(q, rng, at, mats, H=6.4, crown=(3.0, 2.3), lean=(.25, 0.), open_=1., fruit=46, yaw=0., low=2.0):
    """A persimmon tree after the leaves have gone: a stroke of ink that stood up, and the only colour in the picture."""
    c0 = np.array([lean[0] * H, lean[1] * H, H * .64]); A = nrm(rng.normal(0, 1, (900, 3))) * rng.random((900, 1)) ** (1 / 2.4) * [crown[0], crown[0] * .8, crown[1]] + c0; A = A[A[:, 2] > low]; tr = np.linspace(0, 1, 26)[:, None]; N = [np.array([0, 0, 0.])]; par = [-1]
    for u in tr[1:]: N.append(np.r_[c0[:2] * .8 * u ** 1.6 + .10 * np.sin(u * 7) * [1, .6], u[0] * H * .34]); par.append(len(N) - 2)
    N = [np.asarray(v, float) for v in N]; D, kill, st = 1.7, .24, .15
    for it in range(150):
        P = np.array(N); d, i = cKDTree(P).query(A); k = d < D
        if not k.any(): break
        g = np.zeros_like(P); np.add.at(g, i[k], nrm(A[k] - P[i[k]])); u = np.unique(i[k]); new = P[u] + nrm(nrm(g[u]) + rng.normal(0, .22, (len(u), 3)) + [0, 0, .06]) * st; dd = cKDTree(P).query(new)[0]; ok = dd > st * .45
        if not ok.any(): break
        for v, p_ in zip(new[ok], u[ok]): N.append(v); par.append(int(p_))
        d2 = cKDTree(np.array(N)).query(A)[0]; A = A[d2 > kill]
        if len(A) < 6: break
    P = np.array(N); par = np.array(par); n = len(P); r = np.full(n, .010 ** 2.3); kids = np.zeros(n, int)
    for i in range(n - 1, 0, -1): r[par[i]] += r[i] * (1. if True else 0); kids[par[i]] += 1
    r = np.minimum(r ** (1 / 2.3), .26); r[:3] *= [1.5, 1.25, 1.1]; seg = np.arange(1, n); a, b_ = P[par[seg]], P[seg]; t = nrm(b_ - a); u = nrm(np.cross(t, np.array([.3, .8, .5]) + 0 * t)); v = np.cross(t, u); m = 7; an = np.arange(m) / m * 2 * np.pi; rough = 1 + .16 * rng.normal(0, 1, (len(seg), m)); ring = lambda c, rad, e: c[:, None] + (u[:, None] * np.cos(an)[None, :, None] + v[:, None] * np.sin(an)[None, :, None]) * (rad[:, None] * e)[..., None]; V = np.concatenate([ring(a - t * .012, np.minimum(r[par[seg]], r[seg] * 1.35), rough), ring(b_ + t * .012, r[seg], rough)], 1).reshape(-1, 3); i = np.arange(len(seg))[:, None] * 2 * m; j = np.arange(m)[None]; F = np.stack([i + j, i + (j + 1) % m, i + m + (j + 1) % m, i + m + j], -1).reshape(-1, 4); z0 = float(q.hill(np.array([at[0]]), np.array([at[1]]))[0]) - .05; pl = rise(open_, yaw, at, z0); o = mesh_obj('tree', pl(V), F, mats['inkwood']); dress(o, V[:, [0, 2, 1]] * [1, 1, 0], 0., .1, .6)
    tips = np.nonzero((kids == 0) & (P[:, 2] > low + .3))[0]; pick = []
    for i in rng.permutation(tips):
        if all(np.linalg.norm(P[i] - P[j]) > .42 for j in pick): pick.append(i)
        if len(pick) >= fruit: break
    for i in pick: persimmon(rng, pl(P[i:i + 1])[0], mats, k=float(np.clip(open_ * 1.6 - .5, .05, 1.)))
    print('tree', n, 'nodes', len(pick), 'persimmons', flush=True); return P, pick


def persimmon(rng, at, mats, k=1., R=.135):
    """Ripe fruit, a little squat, four soft lobes, its dry calyx on top."""
    a, e = np.linspace(0, 2 * np.pi, 40, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, 22); A, E = np.meshgrid(a, e, indexing='ij'); r = R * k * rng.uniform(.88, 1.12) * (1 + .035 * np.cos(4 * A) * np.cos(E)) * (1 - .10 * np.exp(-((E - np.pi / 2) / .5) ** 2)); f = .80; V = np.stack([r * np.cos(E) * np.cos(A), r * np.cos(E) * np.sin(A), r * f * np.sin(E)], -1); i = np.arange(40 * 22).reshape(40, 22); j = np.roll(i, -1, 0); F = np.stack([i[:, :-1], j[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 4); c = np.asarray(at, float) - [0, 0, R * k * .95]; mesh_obj('persimmon', V.reshape(-1, 3) + c, F, mats['fruit'])
    for q in range(4):
        w = q * np.pi / 2 + rng.uniform(-.2, .2); t = np.linspace(0, 1, 6); d = np.array([math.cos(w), math.sin(w), 0]); s_ = np.array([-d[1], d[0], 0]); L = R * k * .72; wd = L * .42 * np.interp(t, [0, .45, 1], [.55, 1., .05]); P0 = c + d * (t * L)[:, None] + np.array([0, 0, 1.]) * (R * k * f * (1.0 - .30 * t ** 2) + .012 + .05 * k * t ** 3 * rng.uniform(.2, 1.2))[:, None]; o = mesh_obj('calyx', np.concatenate([P0 - s_ * wd[:, None], P0 + s_ * wd[:, None]]), np.stack([np.arange(5), np.arange(1, 6), np.arange(7, 12), np.arange(6, 11)], 1), mats['inkwood']); dress(o, np.zeros((12, 3)), 0., .1, .6)


def materials(q, k='c'):
    P = lambda n, w, **kw: S.paper(q, n, k, white=w, **kw); M = dict(raw=P('raw', (.80, .735, .615), through=.45), gold=[P('gold1', (.86, .655, .285), through=.52, spec=.35), P('gold2', (.88, .720, .40), through=.52, spec=.35), P('gold3', (.80, .530, .185), through=.50, spec=.35)], wall=P('wallpaper', (.735, .655, .520), through=.10), straw=P('straw', (.80, .610, .315), through=.28), thin=P('hanji', (.93, .87, .74), through=.80), inkwood=P('inkwood', (.70, .62, .50), through=0.), far=P('hill1', (.60, .52, .36), through=.42), far2=P('hill2', (.66, .60, .48), through=.48), far3=P('hill3', (.74, .70, .60), through=.55), far4=P('hill4', (.80, .79, .74), through=.60))
    m, t, out = nodes('persimmon'); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=9., Detail=4.); g.set(n, 'Vector', ob); n2 = g.new('TexNoise', Scale=90., Detail=3.); g.set(n2, 'Vector', ob); c = g.mix(g.ramp(n.outputs[0], .3, .7), (.80, .150, .012, 1), (.88, .255, .022, 1)); c = g.mix(g.m('MULTIPLY', g.ramp(n2.outputs[0], .62, .72), .35), c, (.35, .07, .015, 1)); p = g.new('BsdfPrincipled', Roughness=.26, IOR=1.45); g.set(p, 'Base Color', c); g.set(p, 'Subsurface Weight', .55); g.set(p, 'Subsurface Radius', (.10, .030, .006)); g.set(p, 'Subsurface Scale', 1.); g.set(p, 'Coat Weight', .25); g.set(p, 'Coat Roughness', .18); t.links.new(p.outputs[0], out.inputs[0]); M['fruit'] = m; return M


def field(s, c, eye):
    """c: open, area, clear boxes, houses, trees, ridges. Everything stands on the sheet of the scene s."""
    q, rng = s.sh, np.random.default_rng(c.get('seed', 12)); M = materials(q, c.get('tile', 'c')); op = c.get('open', 1.); hill = lambda x, y: q.hill(np.asarray(x, float), np.asarray(y, float)); hs = c.get('houses', []); boxes = c.get('clear', [])
    def bare(x, y):
        k = np.zeros(len(x)); wob = .5 * np.sin(x * 1.3 + y * .7) + .4 * np.sin(x * .6 - y * 1.9)
        for x0, x1, y0, y1 in boxes: k = np.maximum(k, ss(-.7, .5, np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) + wob * .5))
        for h in hs: d = np.stack([x - h['at'][0], y - h['at'][1]], 1); a = math.radians(-h.get('yaw', 0.)); u = d @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); k = np.maximum(k, ((np.abs(u[:, 0]) < h.get('L', 5.2) / 2 + .8) & (u[:, 1] > -h.get('D', 2.9) / 2 - 3.2) & (u[:, 1] < h.get('D', 2.9) / 2 + .7)).astype(float))
        for x_, y_, r_ in c.get('spots', []): k = np.maximum(k, (np.hypot(x - x_, y - y_) < r_).astype(float))
        return k
    e_ = c.get('edge'); edge = (lambda x, y: np.min([np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)) for x0, x1, y0, y1 in boxes], 0)) if e_ and boxes else None      # how far a spot lies from the words
    for a in c.get('area', [[-20, 62, 104.5, 135.]]): rice(q, rng, M['gold'], a, bare, tuple(c.get('gap', (.40, .52))), op, tuple(c.get('wind', (.28, 200.))), eye, hill, edge=edge, raw=M['raw'] if e_ else None)
    if edge and c.get('flaps', 2600): x0, x1, y0, y1 = boxes[0]; flaps(q, rng, M['raw'], (x0 - 4.5, x1 + 4.5, y0, y1 + 4.5), edge, c.get('flaps', 2600), op, c.get('wind', (.28, 200.))[1], eye)
    for h in hs: house(q, rng, h['at'], h.get('yaw', 0.), M, **{k: v for k, v in h.items() if k not in ('at', 'yaw')}, open_=op)
    for t in c.get('trees', []): tree(q, rng, t['at'], M, **{k: v for k, v in t.items() if k != 'at'}, open_=op)
    for i, r in enumerate(c.get('ridges', [])): ridge(q, rng, mat=M[r.get('mat', 'far')], name=f'ridge{i}', open_=op, seed=30 + i, **{k: v for k, v in r.items() if k != 'mat'})
