"""The letter as a real sheet of cheap 1950s pulp paper, carried folded in a breast pocket for nine months.

One millimetre of paper is 0.8 m of ground, so the man is as tall as a full stop is wide. At that size paper is unmistakable:
straight creases, worn folds, ruled lines, ink that has crept along single fibres. Under low light the creases are mountains.
Positions are in the man's metres: origin at the last full stop, x to the right of the page, y towards its top, z up."""
import bpy, os, sys, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes, mesh_obj, set_attr

K = .8                                                      # metres of ground per millimetre of paper
UM = K / 1000.                                              # metres of ground per micrometre
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))
W_, H_ = 148., 196.                                         # sheet, mm


def facets(rng, pts, amp, X, Y):
    """Crumpled sheet: straight creases between random corners, flat in between."""
    from scipy.interpolate import LinearNDInterpolator
    f = LinearNDInterpolator(pts, rng.normal(0, amp, len(pts)), 0.); return f(X, Y).astype(np.float32)


def corners(rng, x0, x1, y0, y1, d, jit=.48):
    gx, gy = np.meshgrid(np.arange(x0 - 2 * d, x1 + 2.5 * d, d), np.arange(y0 - 2 * d, y1 + 2.5 * d, d * .87)); gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * d / 2; return np.c_[(gx + rng.uniform(-jit, jit, gx.shape) * d).ravel(), (gy + rng.uniform(-jit, jit, gx.shape) * d).ravel()]


def remap(I, u, v, mode=cv2.INTER_LINEAR, border=cv2.BORDER_REPLICATE):
    """Sample an image at any number of positions (OpenCV stops at 32767 a side)."""
    sh = np.shape(u); u = np.asarray(u, np.float32).ravel(); v = np.asarray(v, np.float32).ravel(); n = u.size; m = int(np.ceil(n / 4096)) * 4096; q = lambda a: np.pad(a, (0, m - n)).reshape(-1, 4096); return cv2.remap(I, q(u), q(v), mode, borderMode=border).ravel()[:n].reshape(sh)


class Sheet:
    def __init__(s, folder, pulp, seed=11, crumple=1., fold=1., cockle=1., curl=0., pencil=False, ppm=16., rule=9.17, cache=None, crisp=0., small=1.):
        z = np.load(folder + '/l53.npz'); s.dots, s.ip = z['dots'], float(z['ppm']); s.o = s.dots[-1, :2].copy(); s.tail = z['tail']; s.path = z['path']; s.first_added = int(z['first_added']); s.glyph = json.loads(str(z['glyph'])); s.gp = ppm; s.seed = seed; s.rule = rule; s.pulp = pulp
        dt = lambda q: ((cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~q).astype(np.uint8), cv2.DIST_L2, 5)) / s.ip).astype(np.float32); m = cv2.imread(folder + '/l53_ink.png', 0) > 127; s.S = dt(m); s.P = dt(cv2.imread(folder + '/l53_pencil.png', 0) > 127) if pencil else None; when = cv2.imread(folder + '/l53_when.png', -1); s.when = when.astype(np.float32) / 65535.
        if pencil: from scipy.ndimage import distance_transform_edt as edt; q = cv2.resize(cv2.imread(folder + '/l53_pencil.png', 0), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) > 100; w = cv2.resize(s.when, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_NEAREST); q &= w > 0; i = edt(~q, return_distances=False, return_indices=True); w = w[i[0], i[1]]; a = s.first_added / float(z['n']); w = (w - a) / (1 - a); s.lt = cv2.resize(np.clip(w, 0, 1).astype(np.float32), (s.S.shape[1], s.S.shape[0]), interpolation=cv2.INTER_LINEAR)
        s.crisp, s.small = crisp, small; s.relief(crumple, fold, cockle, curl)
        s.tiles = {}
    # ---- shape of the sheet, in millimetres of paper ---------------------------------------------------------------
    def relief(s, crumple, fold, cockle, curl):
        rng = np.random.default_rng(s.seed); nx, ny = int(W_ * s.gp), int(H_ * s.gp); f = 4 if s.crisp == 0 else 1; X, Y = np.meshgrid((np.arange(nx // f) + .5) * f / s.gp, (np.arange(ny // f) + .5) * f / s.gp); X, Y = X.astype(np.float32), Y.astype(np.float32)
        noise = lambda wave, k: cv2.resize(np.random.default_rng(s.seed * 31 + k).normal(0, 1, (int(H_ / wave) + 4, int(W_ / wave) + 4)).astype(np.float32), (X.shape[1], X.shape[0]), interpolation=cv2.INTER_CUBIC)
        big = facets(rng, corners(rng, 0, W_, 0, H_, 30.), 1.25, X, Y); mid = facets(rng, corners(rng, 0, W_, 0, H_, 12.5), .74, X, Y); sml = facets(rng, corners(rng, 0, W_, 0, H_, 5.2), .25, X, Y); tny = facets(rng, corners(rng, 0, W_, 0, H_, 2.1), .062, X, Y); where = ss(-.7, 1.1, noise(26., 1)); near = ss(-.4, 1.2, noise(17., 2)); cr, sm = s.crisp, s.small; h = big + mid * (.50 + .75 * where) * (1 + .35 * (sm - 1)) + sml * (.25 + .95 * near) * sm + tny * (.10 + 1.0 * near * where) * sm
        up = lambda a: cv2.resize(a, (nx, ny), interpolation=cv2.INTER_LINEAR); h = up(h); soft = cv2.GaussianBlur(h, (0, 0), (.42 - .30 * cr) * s.gp); sharp = cv2.GaussianBlur(h, (0, 0), (.075 - .035 * cr) * s.gp); k = up(ss(-1.1, .5, noise(19., 3))); h = (soft + (sharp - soft) * (.35 + .65 * k)) * crumple
        X, Y = np.meshgrid((np.arange(nx) + .5) / s.gp, (np.arange(ny) + .5) / s.gp); X, Y = X.astype(np.float32), Y.astype(np.float32); wob = up(noise(9., 4)) * .10; fx, fy = 74., 98.; dx, dy = np.abs(X - fx + wob), np.abs(Y - fy + wob); r = .16; a, b = np.sqrt(dx * dx + r * r) - r, np.sqrt(dy * dy + r * r) - r
        # folded in half, then in half again: the second crease turns over at the first
        side = 1 - .72 * ss(-26, 26, Y - fy); h = h + fold * (.36 * b * np.exp(-b / 34.) + .27 * side * a * np.exp(-a / 30.)); h = h + cockle * (.55 * up(noise(48., 5)) + .16 * up(noise(21., 6)) + .020 * up(noise(3.2, 7)))
        if curl: e = np.minimum(np.minimum(X, W_ - X), np.minimum(Y, H_ - Y)); h = h + curl * np.exp(-e / 13.) * (1 + .5 * up(noise(40., 8)))
        s.H = h; g = cv2.GaussianBlur(h, (0, 0), .10 * s.gp); lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3)) * s.gp ** 2 / 4.; line = np.exp(-(np.minimum(dx, dy) / .30) ** 2) * fold; s.C = np.clip(np.maximum(ss(.045, .42, cv2.GaussianBlur(lap, (0, 0), .06 * s.gp)), line * (.70 + .3 * k)), 0, 1).astype(np.float32); s.fold_line = np.minimum(dx, dy).astype(np.float32)
        s.stain = (.5 * up(noise(33., 9)) + .35 * up(noise(12., 10)) + .2 * up(noise(5., 11))).astype(np.float32)
        t = up(noise(44., 12)) + .25 * up(noise(9., 13)); s.tide = (np.exp(-((t - .85) / .045) ** 2) * ss(.2, .9, t)).astype(np.float32)          # the edge where sweat once dried
    def mm(s, x, y): return np.asarray(x) / K + s.o[0], -np.asarray(y) / K + s.o[1]
    def w(s, x, y): return np.stack([(np.asarray(x) - s.o[0]) * K, -(np.asarray(y) - s.o[1]) * K], -1)
    calm = ()                                               # (x, y, radius, strength): places where the sheet lies flat
    def hill(s, x, y):
        X, Y = s.mm(x, y); h = remap(s.H, X * s.gp - .5, Y * s.gp - .5, cv2.INTER_CUBIC) * K
        for a, b, r, k in s.calm: w = k * (1 - ss(.35 * r, r, np.hypot(np.asarray(x) - a, np.asarray(y) - b))); X0, Y0 = s.mm(a, b); h0 = float(remap(s.H, np.array([X0 * s.gp - .5]), np.array([Y0 * s.gp - .5]), cv2.INTER_CUBIC)[0]) * K; h = h * (1 - w) + h0 * w
        return h
    def map(s, I, x, y): X, Y = s.mm(x, y); p = s.ip if I.shape[0] > H_ * s.gp * 1.5 else s.gp; return remap(I, X * p - .5, Y * p - .5)
    def ink(s, x, y): return s.map(s.S, x, y)               # signed distance to the pen strokes, mm of paper, positive inside
    # ---- the pulp itself -------------------------------------------------------------------------------------------
    def tile(s, k):
        if k not in s.tiles: d = f'{s.pulp}/{k}'; z = np.load(d + '/pulp.npz'); h = (cv2.imread(d + '/pulp_h.png', -1).astype(np.float32) / 65535. - .5) * 90.; i = cv2.imread(d + '/pulp_i.png', -1).astype(np.float32) / 65535.; s.tiles[k] = (h, float(z['size']), float(z['ppm']), i)
        return s.tiles[k]
    def pulp_h(s, x, y, k='a', what=0):
        """Relief of the fibres in micrometres."""
        t = s.tile(k); X, Y = s.mm(x, y); n = t[0].shape[0]; return remap(t[what], np.mod(X, t[1]) * t[2] - .5, np.mod(Y, t[1]) * t[2] - .5, cv2.INTER_LINEAR, cv2.BORDER_WRAP)
    def z(s, x, y, k='a', fine=1., step=None):
        """Ground height. step: spacing of the samples, so that detail too small for the mesh is left to the shader."""
        h = s.hill(x, y); d = s.ink(x, y); q = s.pulp_h(x, y, k); f = np.float32(fine)
        if step is not None: px = K / s.tile(k)[2]; f = f * (1 - ss(1.3, 3.2, np.asarray(step) / px))
        return h + (q * f - 26. * ss(-.05, .22, d)) * UM


# ---- ground meshes -----------------------------------------------------------------------------------------------

def surface(name, X, Y, Z, mat, attrs=(), hide=None, flip=False, cells=None, keep=None):
    """Quads over a (rows, columns) field of points; attrs: (name, values)."""
    if min(Z.shape) > 8 and cells is None:      # detail at the Nyquist limit of the mesh would show as a dotted grid under raking light
        Z = np.array(Z, np.float32); Q = Z.copy(); Q[1:-1] = .25 * Z[:-2] + .5 * Z[1:-1] + .25 * Z[2:]; Z = Q.copy(); Z[:, 1:-1] = .25 * Q[:, :-2] + .5 * Q[:, 1:-1] + .25 * Q[:, 2:]
    ny, nx = X.shape; i = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    if hide is not None: k = hide.reshape(-1); q = q[~k[q].any(1)]
    if keep is not None: q = q[keep.reshape(-1)] if hide is None else q[keep.reshape(-1)[~hide.reshape(-1)[np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)].any(1)]]
    if cells is not None: k = cells.reshape(-1); q = q[(k[q] == k[q[:, :1]]).all(1)]      # separate tiles: nothing bridges two of them
    V = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32); a, b, c = V[q[0, 0]], V[q[0, 1]], V[q[0, 2]]; q = q[:, ::-1] if (flip if cells is not None else (np.cross(b - a, c - a)[2] < 0) != flip) else q
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32)); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
    for k, v in attrs: t = me.attributes.new(k, 'FLOAT', 'POINT'); t.data.foreach_set('value', np.ascontiguousarray(v, np.float32).ravel())
    me.materials.append(mat); o = bpy.data.objects.new(name, me); o.shadow_terminator_geometry_offset = .4; o.shadow_terminator_shading_offset = .10; bpy.context.scene.collection.objects.link(o); return o


def fan(eye, heading, half, r0, r1, da, H=1.6, squash=5.):
    """Points on rings around the viewer, spaced like the pixels that look at them."""
    r = [r0]
    while r[-1] < r1: q = r[-1]; r.append(q * (1 + da * min(max(1., .42 * q / H), squash)))
    r = np.array(r); a = np.arange(heading - half, heading + half + da, da); R, A = np.meshgrid(r, a, indexing='ij'); st = np.maximum(R * da, np.gradient(r)[:, None] * .6); return (eye[0] + R * np.cos(A)).astype(np.float32), (eye[1] + R * np.sin(A)).astype(np.float32), st.astype(np.float32)


def square(cx, cy, w, h, step): X, Y = np.meshgrid(np.arange(cx - w / 2, cx + w / 2 + step, step), np.arange(cy - h / 2, cy + h / 2 + step, step)); return X.astype(np.float32), Y.astype(np.float32), np.full(X.shape, step, np.float32)


def vec(o, n, v): a = o.data.attributes.new(n, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.reshape(-1, 3).astype(np.float32).ravel())


def ground(s, pts, mat, name='sheet', k='a', extra=(), fine=1., lift=None, trim=True, place=None, vecs=(), cells=None, keep=None):
    """pts: points on the sheet. lift(x, y): added height; place(x, y, z): moves the finished points anywhere in space."""
    X, Y, st = pts; z = s.z(X, Y, k, fine, st); z = z if lift is None else z + lift(X, Y); px = K / s.tile(k)[2]; mx, my = s.mm(X, Y); ei = .15 * K; gi = np.stack([s.ink(X + ei, Y) - s.ink(X - ei, Y), s.ink(X, Y + ei) - s.ink(X, Y - ei), np.zeros_like(X)], -1); gi = gi / np.maximum(np.linalg.norm(gi, axis=-1, keepdims=True), 1e-6); at = [('ink', s.ink(X, Y)), ('crease', s.map(s.C, X, Y)), ('stain', s.map(s.stain, X, Y)), ('tide', s.map(s.tide, X, Y)), ('lod', ss(1.0, 3.2, st / px))]
    if s.P is not None: at += [('lead', s.map(s.P, X, Y)), ('leadt', s.map(s.lt, X, Y))]
    hide = None
    if trim: e = np.minimum(np.minimum(mx, W_ - mx), np.minimum(my, H_ - my)) + .22 * np.sin(mx * 1.7) * np.sin(my * 1.3); hide = e < 0
    at = at + [(a, f(X, Y)) for a, f in extra]; PX, PY, PZ = (X, Y, z) if place is None else place(X, Y, z); o = surface(name, PX, PY, PZ, mat, at, hide if hide is not None and hide.any() else None, flip=place is not None and getattr(place, 'flip', False), cells=cells, keep=keep); vec(o, 'inkg', gi); [vec(o, n, f(X, Y)) for n, f in vecs]; a = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.stack([X, Y, np.zeros_like(X)], -1).astype(np.float32).ravel()); return o


# ---- what the paper is made of -------------------------------------------------------------------------------------

def along(g, dr, name):
    """How well the fibre under this point leads away from the edge described by attribute `name` (0 = runs beside it, 1 = straight out)."""
    v = g.new('SeparateXYZ'); g.set(v, 0, g.attr(name).outputs['Vector']); an = g.m('MULTIPLY', dr, math.pi); d = g.m('ADD', g.m('MULTIPLY', g.m('COSINE', an), v.outputs[0]), g.m('MULTIPLY', g.m('SINE', an), g.m('MULTIPLY', v.outputs[1], -1.))); return g.m('POWER', g.m('ABSOLUTE', d), 3.)


def paper_nodes(g, s, k='a', white=(.725, .660, .545), rule=(.30, .36, .50), aged=1., second=True, back=None):
    """Colour, height and masks shared by the sheet and by everything cut out of it. Returns a dict of sockets."""
    t = s.tile(k); size = t[1] * K; po = g.attr('at').outputs['Vector']; off = (-s.o[0] * K, s.o[1] * K, 0.); mp = g.new('VectorMath', {'operation': 'SUBTRACT'}); g.set(mp, 0, po); mp.inputs[1].default_value = off
    uv = g.new('VectorMath', {'operation': 'MULTIPLY'}); g.set(uv, 0, mp.outputs[0]); uv.inputs[1].default_value = (1 / size, 1 / size, 0.); d = f'{s.pulp}/{k}'; m = g.img(d + '/pulp_m.png', True, 'Linear', 'REPEAT', uv.outputs[0]); dr = g.img(d + '/pulp_d.png', True, 'Closest', 'REPEAT', uv.outputs[0]).outputs[0]; h = g.img(d + '/pulp_h.png', True, 'Linear', 'REPEAT', uv.outputs[0]); i = g.img(d + '/pulp_i.png', True, 'Linear', 'REPEAT', uv.outputs[0]); sp = g.new('SeparateColor'); g.set(sp, 0, m.outputs[0]); tint, mass, fleck = sp.outputs[0], sp.outputs[1], sp.outputs[2]; own = i.outputs[0]; hh = h.outputs[0]
    xyz = g.new('SeparateXYZ'); g.set(xyz, 0, mp.outputs[0]); my = g.m('DIVIDE', g.m('MULTIPLY', xyz.outputs[1], -1.), K)      # mm down the page
    crease, stain, tide = (g.attr(q).outputs['Fac'] for q in ('crease', 'stain', 'tide')); w = np.array(white); c4 = lambda v: (*[float(min(1, max(0, q))) for q in v], 1)
    base = g.mix(g.ramp(tint, .18, .88), c4(w * (.74, .69, .60)), c4(w * (1.10, 1.115, 1.15))); base = g.mix(g.m('MULTIPLY', g.ramp(mass, .30, .72), .22), base, c4(w * (.80, .74, .62))); base = g.mix(g.m('MULTIPLY', g.ramp(stain, .15, 1.6), .55 * aged), base, c4(w * (.70, .57, .39))); base = g.mix(g.m('MULTIPLY', tide, .42 * aged), base, c4(w * (.55, .40, .24))); base = g.mix(g.m('MULTIPLY', g.ramp(fleck, .30, .75), .75), base, c4(w * (.33, .23, .13)))
    # broken fibres along a crease are pale and rough, with grime in the deepest part
    base = g.mix(g.m('MULTIPLY', g.ramp(crease, .45, 1.), .42), base, c4(w * (1.16, 1.18, 1.23))); base = g.mix(g.m('MULTIPLY', g.ramp(g.m('ADD', crease, g.m('MULTIPLY', g.m('SUBTRACT', .5, hh), 1.3)), 1.05, 1.5), .45 * aged), base, c4(w * (.40, .31, .21)))
    ru = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('ADD', g.m('DIVIDE', g.m('SUBTRACT', my, 43.6), s.rule), .5)), .5)); wear = g.ramp(g.m('ADD', g.m('MULTIPLY', hh, .9), g.m('MULTIPLY', own, .5)), .42, .78); line = g.m('MULTIPLY', g.m('MULTIPLY', g.ramp(ru, .0125, .0070), g.m('ADD', .35, g.m('MULTIPLY', wear, .65))), .74); base = g.mix(line, base, c4(np.array(rule) * .9), 'MULTIPLY')
    # ink: it creeps past the stroke along single fibres and cracks away on the creases
    sd = g.attr('ink').outputs['Fac']; reach = g.m('MULTIPLY', g.m('MULTIPLY', g.m('POWER', own, 3.), .46), g.m('ADD', .06, g.m('MULTIPLY', along(g, dr, 'inkg'), .94))); core = g.ramp(g.m('ADD', sd, g.m('MULTIPLY', g.m('SUBTRACT', own, .35), .05)), -.018, .030); creep = g.ramp(g.m('ADD', sd, reach), .0, .10); flake = g.ramp(g.m('ADD', g.m('POWER', crease, 3.), g.m('MULTIPLY', g.m('SUBTRACT', hh, .5), .9)), 1.34, .98); core = g.m('MULTIPLY', core, flake); creep = g.m('MULTIPLY', creep, flake); pool = g.ramp(sd, .0, .55); halo = g.ramp(sd, -.75, .0)
    base = g.mix(g.m('MULTIPLY', halo, .20), base, c4(w * (.62, .60, .60))); col = g.mix(g.m('MULTIPLY', creep, .90), base, (.018, .021, .036, 1)); drag = g.new('TexNoise', Scale=1., Detail=4., Roughness=.6); q = g.new('VectorMath', {'operation': 'MULTIPLY'}); g.set(q, 0, po); q.inputs[1].default_value = (.72 / K, 2.08 / K, .8 / K); g.set(drag, 'Vector', q.outputs[0]); body = g.mix(g.ramp(g.m('ADD', drag.outputs[0], g.m('MULTIPLY', g.m('SUBTRACT', hh, .5), .7)), .42, .74), (.0034, .0040, .0078, 1), (.0150, .0175, .0300, 1)); rim = g.m('MULTIPLY', g.ramp(sd, .20, .04), g.ramp(sd, -.02, .05)); body = g.mix(g.m('MULTIPLY', rim, .7), body, (.0026, .0030, .0056, 1)); col = g.mix(core, col, body)
    met = None; wetk = None
    if s.P is not None:
        pd = g.attr('lead').outputs['Fac']; when = g.attr('leadt').outputs['Fac']; now = g.new('Value'); now.name = 'lead_now'; now.outputs[0].default_value = 1.; done = g.ramp(g.m('SUBTRACT', now.outputs[0], when), -.002, .012); press = g.ramp(pd, -.10, .55); top = g.m('ADD', g.m('MULTIPLY', hh, 1.25), g.m('MULTIPLY', own, .22)); grain = g.ramp(g.m('ADD', top, g.m('MULTIPLY', press, .72)), .86, 1.14); edge = g.ramp(g.m('ADD', pd, g.m('MULTIPLY', g.m('SUBTRACT', hh, .5), .5)), -.12, .10); lead = g.m('MULTIPLY', g.m('MULTIPLY', grain, edge), done); smear = g.m('MULTIPLY', g.m('MULTIPLY', g.ramp(pd, -.9, .3), .20), done); col = g.mix(smear, col, (.16, .155, .15, 1)); col = g.mix(g.m('MULTIPLY', lead, .96), col, g.mix(own, (.046, .046, .051, 1), (.120, .120, .130, 1))); met = lead
    if back is not None:
        rear = g.m('ABSOLUTE', g.m('SUBTRACT', g.new('NewGeometry').outputs['Backfacing'], g.attr('rear').outputs['Fac'])); ghost = g.m('MULTIPLY', g.m('ADD', core, g.m('MULTIPLY', creep, .25)), g.ramp(g.m('ADD', g.m('MULTIPLY', own, .6), g.m('MULTIPLY', mass, .5)), .30, .85, .35, 1.)); plain = g.mix(g.m('MULTIPLY', ghost, back), base, c4(w * (.46, .44, .47))); col = g.mix(rear, col, plain); full = core; core = g.m('MULTIPLY', core, g.m('SUBTRACT', 1., rear)); creep = g.m('MULTIPLY', creep, g.m('SUBTRACT', 1., rear)); met = g.m('MULTIPLY', met, g.m('SUBTRACT', 1., rear)) if met is not None else None
    else: full = core
    return dict(full=full, met=met, col=col, ink=core, creep=creep, h=hh, tint=tint, own=own, crease=crease, pos=po, mass=mass, uv=uv.outputs[0], pool=pool, sd=sd, dr=dr)


def finish_paper(g, t, out, q, col, wet=None, sss=0., through=.30, bump=1., rough=.86, k='a', s=None, spec=.28, extra_h=None, halo=0.):
    """Surface: diffuse fibres with a little gloss, light coming through from behind, relief too fine for the mesh."""
    lod = g.attr('lod').outputs['Fac']; b = g.new('Bump', Distance=90. * UM * bump); g.set(b, 'Height', q['h'] if extra_h is None else extra_h); g.set(b, 'Strength', g.m('ADD', .30, g.m('MULTIPLY', lod, .60))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', col); g.set(p, 'Normal', b.outputs[0]); r = g.m('SUBTRACT', rough, g.m('MULTIPLY', q['ink'], .30)); g.set(p, 'Specular IOR Level', g.m('MULTIPLY', spec, g.m('SUBTRACT', 1., g.m('MULTIPLY', q['ink'], .72)))); g.set(p, 'Sheen Weight', g.m('MULTIPLY', .06, g.m('SUBTRACT', 1., q['ink']))); g.set(p, 'Sheen Roughness', .5)
    if wet is not None: r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., wet)), g.m('MULTIPLY', wet, .30))
    if q.get('met') is not None: r = g.m('SUBTRACT', r, g.m('MULTIPLY', q['met'], .42)); g.set(p, 'Metallic', g.m('MULTIPLY', q['met'], .55))
    g.set(p, 'Roughness', r)
    if sss: g.set(p, 'Subsurface Weight', sss); g.set(p, 'Subsurface Radius', (.065 * K, .050 * K, .0325 * K)); g.set(p, 'Subsurface Scale', 1.)
    sh = p.outputs[0]
    if through: tr = g.new('BsdfTranslucent')
    # held against the light every sheet is cloudy: pulp settles in flocks, a few millimetres to a few centimetres wide
    if through: n1 = g.new('TexNoise', Scale=.084 / K, Detail=2.5, Roughness=.55); g.set(n1, 'Vector', q['pos']); n2 = g.new('TexNoise', Scale=.336 / K, Detail=3., Roughness=.6); g.set(n2, 'Vector', q['pos']); cl = g.m('ADD', g.m('MULTIPLY', n1.outputs[0], .55), g.m('MULTIPLY', n2.outputs[0], .45)); cl = g.m('MULTIPLY', g.ramp(cl, .34, .66, .70, 1.16), g.ramp(q['mass'], .25, .80, 1.10, .84)); tc_ = g.new('VectorMath', {'operation': 'SCALE'}); g.set(tc_, 0, g.mix(.5, col, (.97, .74, .50, 1), 'MULTIPLY')); tc_.inputs['Scale'].default_value = 1.; t.links.new(cl, tc_.inputs['Scale']); g.set(tr, 'Color', tc_.outputs[0]); g.set(tr, 'Normal', b.outputs[0]); tb = tr
    if through and halo: rf = g.new('BsdfRefraction', Roughness=.70, IOR=1.0005); g.set(rf, 'Color', (1., .84, .62, 1)); tb = g.new('MixShader'); g.set(tb, 0, g.m('MULTIPLY', halo, g.m('SUBTRACT', 1., q.get('full', q['ink'])))); g.set(tb, 1, tr.outputs[0]); g.set(tb, 2, rf.outputs[0])      # paper scatters mostly forward: brighter towards the sun behind it
    if through: mx = g.new('MixShader'); f = g.m('MULTIPLY', g.m('SUBTRACT', 1., g.m('MULTIPLY', q.get('full', q['ink']), .9)), through); f = f if wet is None else g.m('MULTIPLY', f, g.m('SUBTRACT', 1., g.m('MULTIPLY', wet, .8))); g.set(mx, 0, f); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tb.outputs[0]); sh = mx.outputs[0]
    t.links.new(sh, out.inputs[0]); return p


def paper(s, name='paper', k='a', soak=False, **kw):
    """soak: the sheet also drinks blood; attribute `red` is the signed distance to the wet edge in mm, positive inside."""
    f = {q: kw.pop(q) for q in ('sss', 'through', 'bump', 'rough', 'spec', 'halo') if q in kw}; m, t, out = nodes(name); g = G(t); q = paper_nodes(g, s, k, **kw); col, wet = q['col'], None
    if soak: rd = g.attr('red').outputs['Fac']; room = g.attr('room').outputs['Fac']; reach = g.m('MULTIPLY', room, g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', g.m('POWER', q['own'], 3.), 1.05), g.m('ADD', .06, g.m('MULTIPLY', along(g, q['dr'], 'redg'), .94))), g.m('ADD', g.m('MULTIPLY', q['own'], .10), g.m('MULTIPLY', g.m('SUBTRACT', q['h'], .5), -.22)))); front = g.m('ADD', rd, reach); wet = g.ramp(front, .0, .16); deep = g.ramp(front, .1, 2.0); serum = g.ramp(front, -.85, .05); col = g.mix(g.m('MULTIPLY', serum, .30), col, (.74, .47, .33, 1), 'MULTIPLY'); red = g.mix(deep, (.205, .0060, .0046, 1), (.088, .0017, .0016, 1)); red = g.mix(g.m('MULTIPLY', g.m('SUBTRACT', 1., q['mass']), .50), red, (.036, .0009, .0011, 1)); col = g.mix(g.m('MULTIPLY', wet, .97), col, g.mix(q['ink'], red, (.006, .0008, .0010, 1)))
    finish_paper(g, t, out, q, col, wet=wet, k=k, s=s, **f); return m


def liquid(name, kind='blood'):
    """The film standing on the paper. Its colour follows its thickness: scarlet where it thins out, nearly black where it is deep."""
    m, t, out = nodes(name); g = G(t); d = g.attr('deep').outputs['Fac']; p = g.new('BsdfPrincipled', Roughness=.035 if kind == 'blood' else .05, IOR=1.36); g.set(p, 'Specular IOR Level', .5)
    if kind == 'blood': c = g.mix(g.ramp(d, .0, .16), (.245, .0064, .0042, 1), (.135, .0024, .0019, 1)); c = g.mix(g.ramp(d, .10, .70), c, (.048, .0010, .0009, 1)); g.set(p, 'Specular Tint', (1., .50, .44, 1)); g.set(p, 'Subsurface Weight', .10); g.set(p, 'Subsurface Radius', (.30, .010, .008)); g.set(p, 'Specular IOR Level', .42)
    else: c = g.mix(g.ramp(d, 0., .10), (.012, .014, .024, 1), (.0022, .0026, .0050, 1))
    g.set(p, 'Base Color', c); t.links.new(p.outputs[0], out.inputs[0]); return m


# ---- fibres that stand clear of the surface --------------------------------------------------------------------------

def loose(s, rng, n, eye, rmax, near=3., arc=None, m=14, length=(.26, .62), rad=(2.3, .38), lift=.075, curl=.62, k='a', mask=None):
    """The fuzz of worn paper: hair-thin fibres held at one or both ends. rad in micrometres of paper. Returns points, radii, tone, ink."""
    u = rng.random(n); r = near * np.sqrt(np.expm1(u * np.log1p((rmax / near) ** 2))); a = rng.uniform(-np.pi, np.pi, n) if arc is None else arc[0] + rng.uniform(-arc[1], arc[1], n); x, y = eye[0] + r * np.cos(a), eye[1] + r * np.sin(a)
    if mask is not None: q = rng.random(n) < mask(x, y); x, y, r = x[q], y[q], r[q]; n = len(x)
    L = np.clip(length[0] * np.exp(rng.normal(0, length[1], n)), .10, 3.2) * K; t = np.linspace(0, 1, m); th = rng.uniform(0, 2 * np.pi, n); k1, k2 = rng.normal(0, curl, (2, n)); H = th[:, None] + k1[:, None] * t + k2[:, None] * np.sin(3.1 * t + th[:, None]) * .7; st = L[:, None] / (m - 1); X = x[:, None] + np.cumsum(np.cos(H) * st, 1); Y = y[:, None] + np.cumsum(np.sin(H) * st, 1)
    both = rng.random(n) < .55; arch = np.where(both[:, None], np.sin(np.pi * t)[None], t[None] ** 1.3 * (1 - .35 * t[None] ** 3)); up = np.abs(rng.normal(0, lift, n)) * L * .42; Z = s.z(X, Y, k) + arch * up[:, None] + rad[0] * UM * .5; R = np.clip(rad[0] * np.exp(rng.normal(0, rad[1], n)), 1.3, 6.5) * UM; tp = np.clip(np.minimum(t * 12 + .5, (1 - t) * 6 + .30), 0, 1); ink = ss(-.10, .05, s.ink(X, Y)); return np.stack([X, Y, Z], -1), R[:, None] * tp[None], rng.random(n), ink


def fibre(name='fibre', white=(.745, .680, .560)):
    m, t, out = nodes(name); g = G(t); tone, ink = g.attr('tone').outputs['Fac'], g.attr('ink').outputs['Fac']; w = np.array(white); col = g.mix(tone, (*(w * .74), 1), (*np.minimum(w * 1.15, 1), 1)); col = g.mix(ink, col, (.012, .014, .024, 1)); col = g.mix(g.attr('redf').outputs['Fac'], col, (.088, .0036, .0034, 1)); p = g.new('BsdfPrincipled', Roughness=.42); g.set(p, 'Base Color', col); g.set(p, 'Specular IOR Level', .45); tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', col); mx = g.new('MixShader'); g.set(mx, 0, .38); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def strands(name, d, mat, more=()):
    P, R, tone, ink = d; n, m = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([m] * n); c.position_data.foreach_set('vector', np.ascontiguousarray(P, np.float32).ravel())
    for k, v in (('radius', R), ('tone', np.broadcast_to(tone[:, None], (n, m))), ('ink', ink), *more): a = c.attributes.get(k) or c.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.ascontiguousarray(v, np.float32).ravel())
    c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o


def crumbs(s, rng, n, eye, rmax, mat, near=3., size=(28., .6), k='a'):
    """Dust and broken bits of pulp lying on the sheet (size in micrometres)."""
    u = rng.random(n); r = near * np.sqrt(np.expm1(u * np.log1p((rmax / near) ** 2))); a = rng.uniform(-np.pi, np.pi, n); x, y = eye[0] + r * np.cos(a), eye[1] + r * np.sin(a); z = s.z(x, y, k); q = (1 + 5 ** .5) / 2; I = np.array([(-1, q, 0), (1, q, 0), (-1, -q, 0), (1, -q, 0), (0, -1, q), (0, 1, q), (0, -1, -q), (0, 1, -q), (q, 0, -1), (q, 0, 1), (-q, 0, -1), (-q, 0, 1)], float); I /= np.linalg.norm(I[0]); F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    from scipy.spatial.transform import Rotation as Rn
    Q = Rn.random(n, random_state=int(rng.integers(1 << 30))).as_matrix(); e = np.clip(size[0] * np.exp(rng.normal(0, size[1], n)), 6, 160) * UM / 2; V = I[None] * rng.uniform(.6, 1.15, (n, 12, 1)) * (e[:, None] * rng.uniform(.5, 1.2, (n, 3)))[:, None]; V = np.einsum('nij,nkj->nki', Q, V) + np.stack([x, y, z + e * .5], -1)[:, None]; o = mesh_obj('crumbs', V.reshape(-1, 3), (F[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3), mat, smooth=False); set_attr(o, 'tone', np.repeat(rng.random(n), 12)); set_attr(o, 'ink', np.zeros(n * 12)); return o


if __name__ == '__main__':
    s = Sheet(sys.argv[1], sys.argv[2]); a = (s.H - s.H.min()) / np.ptp(s.H); gy, gx = np.gradient(s.H * s.gp); n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = np.array([.86, -.32, .40]); L /= np.linalg.norm(L); sh = np.clip(n @ L, 0, 1); i = cv2.resize(ss(-.05, .05, s.S), (sh.shape[1], sh.shape[0]), interpolation=cv2.INTER_AREA); sh = sh * (1 - .9 * i); cv2.imwrite(sys.argv[3], cv2.resize((np.clip(sh * 1.5, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA)); cv2.imwrite(sys.argv[3].replace('.jpg', '_c.jpg'), cv2.resize((s.C * 255).astype(np.uint8), None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA)); print('relief mm', s.H.min(), s.H.max(), s.H.std())
