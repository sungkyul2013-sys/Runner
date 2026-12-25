"""What the boy wears on his back and head: steel helmet, belt and braces, haversack, water bottle. Everything is hung on the simulated clothes
by gravity and contact, and kept clear of the man who holds him."""
import bpy, os, json, math, numpy as np
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree
from actor import G, nodes, mesh_obj, set_attr, Z
import soldiers2 as S2, soldiers as old, uniform2, fields as F, headmesh as hm
from body import rot, ex, ey, ez
from inkman import nrm
R0 = S2.R0; ss = S2.ss; CANTEEN = '868f3470bcc546f3b187ebcfb41432c0'


def world(R, t): M = np.eye(4); M[:3, :3] = np.stack([Z(R[:, 0]), Z(R[:, 1]), Z(R[:, 2])], 1); M[:3, 3] = Z(t); return Matrix(M.tolist())
def other(s): return 'north' if s.south else 'south'
def cloth_pts(d, who, q=('jacket', 'trousers')): return np.concatenate([d[f'{who}_{k}_X'].astype(float) for k in q])


def other_head(s):
    """The other man's face and skull (pair frame) with outward normals."""
    b = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); w = other(s); H = s.p.head(s.face_(b, w) if s.Fc is None else np.load(R0 + '/work/uni2/' + S2.FACES)[w].astype(float), s.d[w + '_G'], s.d[w + '_o']); return H, hm.normals(H, b['quads'])


# ---- steel ------------------------------------------------------------------------------------------------------------

def shell_paint(name='m1'):
    """Olive paint with sand in it over drawn steel: rubbed on the crown, chipped to primer and rust at the rim, mud dried in runs."""
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=14., Detail=9., Roughness=.66); g.set(n, 'Vector', ob); f = g.new('TexNoise', Scale=1500., Detail=2.); g.set(f, 'Vector', ob); w = g.new('TexNoise', Scale=60., Detail=7., Roughness=.7); g.set(w, 'Vector', ob); q = g.new('SeparateXYZ'); g.set(q, 0, ob); rim = g.attr('rim').outputs['Fac']; up = g.new('SeparateXYZ'); g.set(up, 0, g.new('NewGeometry').outputs['Normal'])
    c = g.mix(g.ramp(n.outputs[0], .32, .68), (.030, .032, .017, 1), (.058, .058, .033, 1)); c = g.mix(g.m('MULTIPLY', g.ramp(g.m('ADD', up.outputs[2], g.m('MULTIPLY', g.m('SUBTRACT', w.outputs[0], .5), 1.6)), .62, 1.05), .45), c, (.090, .087, .058, 1)); e = g.m('ADD', g.m('MULTIPLY', rim, .50), g.m('MULTIPLY', w.outputs[0], .80)); primer = g.ramp(e, .74, .78); bare = g.ramp(e, .82, .86); c = g.mix(primer, c, (.060, .026, .016, 1)); c = g.mix(bare, c, (.100, .066, .046, 1)); mm, thin, mc, mh, wet = S2.mud_layer(g, ob, g.m('ADD', .30, g.m('MULTIPLY', rim, .10))); dust = g.m('MULTIPLY', g.ramp(g.m('ADD', n.outputs[0], g.m('MULTIPLY', w.outputs[0], .35)), .56, .86), .55); c = g.mix(dust, c, (.150, .112, .074, 1)); c = g.mix(g.m('MULTIPLY', thin, .55), c, mc); c = g.mix(mm, c, mc)
    H = g.m('ADD', g.m('MULTIPLY', f.outputs[0], .00016), g.m('ADD', g.m('MULTIPLY', primer, -.00012), g.m('ADD', g.m('MULTIPLY', n.outputs[0], .0006), mh))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Metallic', g.m('MULTIPLY', bare, .55)); g.set(p, 'Roughness', g.m('ADD', .50, g.m('MULTIPLY', g.m('MAXIMUM', mm, dust), .38))); g.set(p, 'Specular IOR Level', .42); g.set(p, 'Normal', g.new('Bump', Strength=1., Distance=1., Height=H).outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


STRAP = False      # the loose chin strap: seen edge-on it is only a wire hanging in the air


class Helmet:
    """M1 shell, fitted on his head: two fingers above the brow, tipped away from the other man until it does not touch him."""
    K = .0102

    def __init__(s, man, pitch=-3., rolls=np.arange(-3., -24., -1.5), lift=.030, need=.0045):
        s.man = man; parts, new, pm, st = old.helmet(); s.parts = parts; sh = max((q for q in parts if 'patrone' not in q[3] and 'band' not in q[3]), key=lambda q: q[2].prod()); s.sh = sh; v = sh[1]; c = np.array([(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].max()]); s.loc = lambda v: np.stack([v[:, 0] - c[0], v[:, 2] - c[2], -(v[:, 1] - c[1])], 1) * s.K
        k = man.p.j('head'); A, a = man.G[k], man.J[k]; hv = np.unique(man.p.quads[man.p.isHead[man.p.quads].all(1)]); Lh = (man.V[hv] - a) @ A; top = Lh[:, 1].max(); up = Lh[Lh[:, 1] > top - .10]; zc = (up[:, 2].max() + up[:, 2].min()) / 2; s.A, s.a = A, a; me = sh[0].data; fs = [tuple(p.vertices) for p in me.polygons]; L = s.loc(v); P = np.concatenate([L] + [L[[f[i] for f in fs if len(f) > i]] * .5 + L[[f[(i + 1) % len(f)] for f in fs if len(f) > i]] * .5 for i in range(4)] + [np.array([L[list(f)].mean(0) for f in fs])]); H, N = other_head(man) if man.d else (np.full((1, 3), 9.), np.array([[0, 1., 0]])); T = cKDTree(H); piv = np.array([0, top - .085, zc]); best = None
        for sh_x in (0., .004, .008, .012):
            for r in rolls:
                R = rot(ez, r) @ rot(ex, pitch); Q = (P + [0, top + lift, zc] - piv) @ R.T + piv + [sh_x, 0, 0]; W = Q @ A.T + a; d, i = T.query(W); sg = np.where(((W - H[i]) * N[i]).sum(1) < 0, -1, 1); q = float((d * sg).min()); cost = abs(r - rolls[0]) * .0006 + sh_x * .5 - 1.5 * min(q - need, 0) * 10
                if best is None or cost < best[0]: best = (cost, r, sh_x, q, R)
        _, r, sx, q, R = best; s.R = R; s.off = lambda L: (L + [0, top + lift, zc] - piv) @ R.T + piv + [sx, 0, 0]; print('helmet tipped', r, 'shifted', sx, 'clear of his face by mm', round(q * 1000, 1), flush=True); s.inv = lambda X: ((X - [sx, 0, 0] - piv) @ R + piv - [0, top + lift, zc]); s.build(st)
    def build(s, st):
        man = s.man
        for o, v, e, nm, n in s.parts:
            L = s.loc(v)
            if o is s.sh[0]: rim = ss(-.108, -.150, L[:, 1] - .020 * L[:, 2] / .13)
            elif STRAP and ('band_r' in nm or 'verschluss' in nm): rim = None
            else: bpy.data.objects.remove(o); continue
            W = s.off(L) @ s.A.T + s.a
            if rim is None:                                                   # the chin strap hangs straight down from its loop
                t0 = s.off(s.loc(np.array([[11.4, -.2, -4.2]])))[0] @ s.A.T + s.a; Rw = s.A @ s.R; d = Rw @ np.array([0, -1., 0]); g = np.array([0, -1., 0]); ax = np.cross(d, g); an = math.asin(min(np.linalg.norm(ax), 1.)); W = (W - t0) @ rot(ax / max(np.linalg.norm(ax), 1e-9), math.degrees(an) * .85 + 1e-6).T + t0
            me = o.data; o.parent = man.M; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4); me.vertices.foreach_set('co', Z(W).astype(np.float32).ravel()); me.update(); me.materials.clear(); me.materials.append(shell_paint() if rim is not None else S2.webbing('chin', (.120, .108, .062))); [setattr(p, 'use_smooth', True) for p in me.polygons]; o.modifiers.new('s', 'SUBSURF').render_levels = 3 if rim is not None else 1
            if rim is not None: set_attr(o, 'rim', rim)
            else: set_attr(o, 'low', np.zeros(len(W))); set_attr(o, 'stitch', np.zeros(len(W)))
            man.o.append(o)
    def under(s, C):
        """Hair under the steel: strands that start inside are not needed; the others stay inside the liner until they come out below the rim."""
        L = s.inv((C.reshape(-1, 3) - s.a) @ s.A).reshape(C.shape); rim = lambda q: -.152 + .020 * q[..., 2] / .13; keep = L[:, 0, 1] < rim(L[:, 0]) + .016; q = np.sqrt((L[..., 0] / .104) ** 2 + (L[..., 2] / .124) ** 2); f = np.where((L[..., 1] > rim(L) - .004) & (q > 1), 1 / q, 1.); L[..., 0] *= f; L[..., 2] *= f; return (s.off(L.reshape(-1, 3)) @ s.A.T + s.a).reshape(C.shape), keep


# ---- web gear ---------------------------------------------------------------------------------------------------------

def press(P, N, H, thick):
    """A strap under a hand sinks into the cloth: how far each point has to give way."""
    if not len(H): return np.zeros(len(P))
    T = cKDTree(H); out = np.zeros(len(P))
    for i, L in enumerate(T.query_ball_point(P + N * .004, .022)):
        if L: q = H[L] - P[i]; h = q @ N[i]; lat = np.linalg.norm(q - np.outer(h, N[i]), axis=1); k = (lat < .019) & (h > -.012); out[i] = min(0., float(h[k].min()) - thick - .0006) if k.any() else 0.
    k = np.exp(-np.linspace(-2, 2, 9) ** 2); out = np.minimum(out, np.convolve(np.pad(np.array([out[max(0, i - 3):i + 4].min() for i in range(len(out))]), 4, 'edge'), k / k.sum(), 'valid')); return np.maximum(out, -.010)


def hands_of(s):
    w = other(s); own = s.p.own; k = np.array(['hand' in q or 'elbow' in q for q in own]); return s.d[w + '_V'][k].astype(float)


def over(P, N, C, half=.018, lift=.0018, rounds=3, reach=.012):
    """Taut webbing lies on top of the folds: every point of the strap is raised until no cloth sticks out under its width."""
    T = cKDTree(C); P = P.copy(); ker = np.exp(-np.linspace(-2, 2, 11) ** 2); ker /= ker.sum()
    for _ in range(rounds):
        t = nrm(np.gradient(P, axis=0)); b = np.cross(N, t); h = np.full(len(P), -.02)
        for i, L in enumerate(T.query_ball_point(P, half * 1.5)):
            if L: q = C[L] - P[i]; k = (np.abs(q @ b[i]) < half) & (np.abs(q @ t[i]) < .009) & (np.abs(q @ N[i]) < reach); h[i] = float((q[k] @ N[i]).max()) if k.any() else -.02
        up = np.maximum(h + lift, 0.); up = np.array([up[max(0, i - 4):i + 5].max() for i in range(len(up))]); P = P + N * np.convolve(np.pad(up, 5, 'edge'), ker, 'valid')[:, None]
    return P


def taut(P, N, H, thick=.0032, rounds=900, side=.02):
    """Webbing under tension: it runs straight from high point to high point, never sinks into a fold, and stays under a hand that lies on it."""
    X = P.copy(); t = nrm(np.gradient(P, axis=0)); B = nrm(np.cross(N, t)); roof = np.full(len(P), 9.)
    if len(H):
        for i, L in enumerate(cKDTree(H).query_ball_point(P, .035)):
            if L: q = H[L] - P[i]; h = q @ N[i]; k = (np.linalg.norm(q - np.outer(h, N[i]), axis=1) < .020) & (h > -.015); roof[i] = max(0., float(h[k].min()) - thick) if k.any() else 9.
        roof = np.array([roof[max(0, i - 2):i + 3].min() for i in range(len(roof))])
    for _ in range(rounds):
        X[1:-1] = .5 * (X[:-2] + X[2:]); d = P - X; h = (d * N).sum(1); g = np.where(h > 0, h, np.where(-h > roof, h + roof, 0.)); X += N * g[:, None] + B * (side * (d * B).sum(1))[:, None]; X[0], X[-1] = P[0], P[-1]
    return X


def calm(N, sig):
    k = np.exp(-.5 * (np.arange(-3 * sig, 3 * sig + 1) / sig) ** 2); k /= k.sum(); n = len(k) // 2; return nrm(np.stack([np.convolve(np.r_[np.repeat(N[:1, j], n), N[:, j], np.repeat(N[-1:, j], n)], k, 'valid') for j in range(3)], 1))


def brace_path(s, sg, J_, H):
    """From the belt over the shoulder and down the chest: laid on the cloth, pulled tight, raised over every fold, pressed flat where a hand lies on it."""
    fl = s.flat['jacket']; y0 = uniform2.WEAR['south']['belt'] + .022; a = np.linspace(0, 1, 120); xy = np.c_[sg * (-.045 + .155 * ss(0, .95, a)), y0 + (1.452 - y0) * a]; P, N = fl('back', xy); xf = np.c_[sg * np.linspace(.112, .090, 64), np.linspace(1.452, y0 + .02, 64)]; Pf, Nf = fl('frontL' if sg > 0 else 'frontR', xf); P, N = S2.smooth_path(np.r_[P, Pf], np.r_[N, Nf], 4, .0012); lf = .0016 + .0022 * (sg > 0)
    N = calm(N, 13); k = 14; e = P[0].copy(); e[1] -= .012; e = e + N[k] * max(0., (P[k] - e) @ N[k] + .003); w = np.linspace(0, 1, k + 1)[:, None]; P[:k + 1] = e * (1 - w) + P[k] * w; N[:k] = N[k]      # the end hangs straight from the belt
    P = taut(P, N, H); P = over(P, N, J_, lift=lf); P = P + N * press(P, N, H, .0016)[:, None]; P = over(P, N, J_, lift=.0006, rounds=1); P = np.c_[tuple(np.convolve(np.r_[[P[0, j]] * 3, P[:, j], [P[-1, j]] * 3], np.array([1, 3, 6, 7, 6, 3, 1]) / 27., 'valid') for j in range(3))]; return P, calm(N, 4)


def webstrap(s, name, C, N, width, thick, mat, H, cloth=None, cols=17):
    """A woven strap that gives way under every single finger lying on it (each finger on top of the strap, never through it); the cloth beneath gives way with it."""
    T = nrm(np.gradient(C, axis=0)); B = nrm(np.cross(T, N)); N = nrm(np.cross(B, T)); n = len(C); u = np.linspace(-1, 1, cols); G = C[:, None] + B[:, None] * (u * width / 2)[None, :, None]; top = thick / 2 * (1.12 - .10 * np.exp(-(u / .5) ** 2) - .9 * np.clip(np.abs(u) - .93, 0, 1) / .07); push = np.zeros((n, cols))
    if len(H):
        flat = G.reshape(-1, 3); Nf = np.repeat(N, cols, 0)
        for i, L in enumerate(cKDTree(H).query_ball_point(flat + Nf * .002, .019)):
            if L:
                q = H[L] - flat[i]; h = q @ Nf[i]; k = np.linalg.norm(q - np.outer(h, Nf[i]), axis=1) < .0048
                if k.any(): push.flat[i] = min(0., float(h[k].min()) - top[i % cols] - .0007)
        from scipy.ndimage import gaussian_filter, minimum_filter; push = np.minimum(push, gaussian_filter(minimum_filter(push, (3, 3)), (2.2, 1.1))); print(name, 'gives way under the hand by up to', round(-push.min() * 1000, 1), 'mm', flush=True)
    up, lo = G + N[:, None] * (top[None] + push)[..., None], G + N[:, None] * (push - top[None])[..., None]; V = np.concatenate([up, lo[:, ::-1]], 1); k = V.shape[1]; i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)[:, ::-1]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.stack([np.repeat(l[:, None], k, 1), np.broadcast_to(np.r_[u, u[::-1]][None] * width / 2, (n, k))], -1).reshape(-1, 2); o = mesh_obj(name, Z(V.reshape(-1, 3)), f, mat, U[f].reshape(-1, 2)); set_attr(o, 'stitch', np.zeros(n * k))
    if cloth is not None and len(H):
        me = cloth.data; W = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', W); W = W.reshape(-1, 3).astype(float); Y = np.c_[W[:, 0], W[:, 2], -W[:, 1]]; a, b = G.reshape(-1, 3).min(0) - .02, G.reshape(-1, 3).max(0) + .02; I = np.nonzero(((Y > a) & (Y < b)).all(1))[0]; q, j_ = cKDTree(G.reshape(-1, 3)).query(Y[I], distance_upper_bound=.016); ok = np.isfinite(q); I, j_ = I[ok], j_[ok]; r = Y[I] - G.reshape(-1, 3)[j_]; h = (r * np.repeat(N, cols, 0)[j_]).sum(1); lat = np.linalg.norm(r - h[:, None] * np.repeat(N, cols, 0)[j_], axis=1); lim = push.ravel()[j_] - top[j_ % cols] - .0005; d = np.where((lat < .0035) & (push.ravel()[j_] < -.0002) & (h < .010), np.minimum(lim - h, 0.), 0.); Y[I] += np.repeat(N, cols, 0)[j_] * d[:, None]; W = np.c_[Y[:, 0], -Y[:, 2], Y[:, 1]].astype(np.float32); me.vertices.foreach_set('co', W.ravel()); me.update(); print(name, 'cloth beneath gives way', int((d < 0).sum()), 'points, most', round(-d.min() * 1000, 1), 'mm', flush=True)
    return o


def braces(s):
    """Straps from the belt over the shoulders, crossing low on the back; the hands that hold him lie on them."""
    y0 = uniform2.WEAR['south']['belt'] + .022; m = S2.webbing('brace', (.150, .135, .080), .0026, .25); H = hands_of(s); J_ = s.d[s.who + '_jacket_X'].astype(float)
    for sg in (1, -1): P, N = brace_path(s, sg, J_, H); o = webstrap(s, f'{s.who}_brace{sg}', P, N, .036, .0026, m, H, next((q for q in s.o if q.name.startswith(f'{s.who}_jacket')), None)); set_attr(o, 'low', np.full(len(o.data.vertices), .05)); s.o.append(o)
    s.brace_at = y0


def frame(c, up, n): Y = nrm(up - n * (up @ n)); X = np.cross(Y, n); return np.stack([X, Y, n], 1)


def hang(R, o, P, h, w, least=0.):
    """Leans a thing hung at o (frame R: across, up, out) against what is behind it: P = points of the clothes."""
    q = (P - o) @ R; k = (np.abs(q[:, 0]) < w) & (q[:, 1] < -.060) & (q[:, 1] > -h) & (q[:, 2] > -.20); a = np.percentile(np.degrees(np.arctan2(q[k, 2], -q[k, 1])), 98.5) if k.any() else 0.; g = np.degrees(np.arctan2(-(R.T @ np.array([0, -1., 0]))[2], -(R.T @ np.array([0, -1., 0]))[1])); t = max(a, -g, least); return R @ rot(ex, -t), t


def gear(s, pack=R0 + '/work/bagpack/h1.npz', side=.035):
    """Belt with what is left of its pouches, haversack in the small of the back, bottle on the right hip."""
    C, N, up = s.hoop(uniform2.WEAR['south']['belt'], 10, .004); n_ = len(C); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[C, C[:1]], axis=0), axis=1))]; tot = l[-1]; T = nrm(np.roll(C, -1, 0) - np.roll(C, 1, 0)); m = S2.webbing('belt', (.150, .135, .078)); o = S2.ribbon(s.who + '_belt', np.r_[C, C[:2]], np.r_[N, N[:2]], .057, .0032, m); set_attr(o, 'low', np.full(len(o.data.vertices), .12)); s.o.append(o); lat = s.G[s.p.j('hips')][:, 0]; kb = int(np.argmin(N @ s.G[s.p.j('hips')][:, 2])); sgn = np.sign(T[kb] @ lat)
    def at(x): L = (l[kb] + sgn * x) % tot; k = int(np.clip(np.searchsorted(l, L), 0, n_)) % n_; return C[k], nrm(N[k - 3 if k > 3 else k] + N[k] + N[(k + 3) % n_])
    J = cloth_pts(s.d, s.who); them = cKDTree(np.r_[cloth_pts(s.d, other(s)), s.d[other(s) + '_V'].astype(float)]); pm = S2.webbing('pouch', (.135, .122, .070), .0022, .35); rng = np.random.default_rng(8)
    for i in range(10):
        x = (i + .5) / 10 * tot - tot / 2; c, n = at(x)
        if side - .20 < x < side + .20 or -.34 < x < -.10 or them.query(c + n * .024)[0] < .034: continue
        R = frame(c, up, n); s.pouch(c - R[:, 1] * .008, R[:, 0], R[:, 1], n, pm, rng, i)
    # haversack
    z = np.load(pack); c, n = at(side); n = nrm(n); R = frame(c, up, n); o_ = c - R[:, 1] * .027 + n * .0030; R, t = hang(R, o_, J, .235, .145); print('haversack leans', round(t, 1), flush=True); ink = (.122, .108, .062); cv = S2.webbing('canvas', ink, .0011, .16); s.pack = (R, o_)
    B, L_ = z['body'], z['flap']
    for nm, V, Q, uv, sm in (('pack', B, z['bodyF'], z['bodyuv'], z['bodyseam']), ('lid', L_, z['flapF'], z['flapuv'], z['flapseam'])):
        ob = mesh_obj(s.who + '_' + nm, Z(V @ R.T + o_), Q, cv, uv); set_attr(ob, 'stitch', (np.exp(-((sm - .0065) / .0011) ** 2) + np.exp(-((sm - .0015) / .0016) ** 2) * .5).clip(0, 1)); set_attr(ob, 'low', np.clip(.02 + .20 * ss(-.13, -.23, V[:, 1]), 0, 1)); nm == 'lid' and [setattr(q, k, v) for q in [ob.modifiers.new('t', 'SOLIDIFY')] for k, v in (('thickness', .0016), ('offset', 1.))]; ob.modifiers.new('s', 'SUBSURF').render_levels = 1; s.o.append(ob)
    A = np.r_[B, L_]; sx = float(z['sx']); mid = np.array([-.105, .045]); sm_ = S2.webbing('packstrap', (.140, .125, .072), .0026, .30)
    for sg in (1, -1):
        K = A[np.abs(A[:, 0] - sg * sx) < .011]; q = K[:, [1, 2]] - mid; an, rd = np.degrees(np.arctan2(q[:, 0], q[:, 1])), np.hypot(*q.T); g_ = np.linspace(112, -118, 190); e = np.array([rd[np.abs(an - a) < 5].max(initial=0.) for a in g_]); e = np.where(e > 0, e, e[e > 0].min()); ker = np.exp(-np.linspace(-2, 2, 13) ** 2); ker /= ker.sum(); e = np.maximum(np.convolve(np.pad(e, 6, 'edge'), ker, 'valid'), e * .985); P = np.stack([np.full(len(g_), sg * sx) + .0012 * np.sin(np.linspace(0, 5, len(g_)) + sg), mid[0] + e * np.sin(np.radians(g_)), mid[1] + e * np.cos(np.radians(g_))], 1); Np = nrm(np.cross(np.gradient(P, axis=0), [1., 0, 0])); Np = Np * np.sign((Np * (P - [0, *mid])).sum(1).mean()); P, Np = S2.smooth_path(P, Np, 3, .0024); ob = S2.ribbon(f'{s.who}_ps{sg}', Z0(P, R, o_), Np @ R.T, .025, .0024, sm_); set_attr(ob, 'low', np.full(len(ob.data.vertices), .16)); s.o.append(ob)
        kb_ = int(np.argmin(np.abs(P[:, 1] + .118 - .006 * sg))); buckle(s, P[kb_] @ R.T + o_, Np[kb_] @ R.T, nrm(P[kb_ - 3] - P[kb_ + 3]) @ R.T); tail = P[kb_ - 2:kb_ + 34] + Np[kb_ - 2:kb_ + 34] * (.0030 + .0095 * np.linspace(0, 1, 36) ** 2)[:, None] + np.outer(np.linspace(0, 1, 36) ** 2 * .006 * sg, [1., 0, 0]); ob = S2.ribbon(f'{s.who}_pt{sg}', Z0(tail, R, o_), Np[kb_ - 2:kb_ + 34] @ R.T, .0245, .0022, sm_); set_attr(ob, 'low', np.full(len(ob.data.vertices), .2)); s.o.append(ob)
        top = P[int(np.argmin(np.abs(P[:, 2] - .010) + 9 * (P[:, 1] < -.05)))]; w = top @ R.T + o_; cb, nb = at(side + sg * sx); lp = np.stack([w + nb * .001, (w + cb + nb * .010) / 2 + nb * .002, cb + nb * .0062, cb + up * .024 + nb * .0060, cb + up * .034 + nb * .001]); u = np.linspace(0, 1, 40); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))]; lp = np.stack([np.interp(u * k[-1], k, lp[:, j]) for j in range(3)], 1); lp, ln = S2.smooth_path(lp, np.repeat(nb[None], 40, 0), 3, .0008); ob = S2.ribbon(f'{s.who}_pl{sg}', lp, ln, .025, .0024, sm_); set_attr(ob, 'low', np.full(len(ob.data.vertices), .12)); s.o.append(ob)
    # water bottle
    import trench; c, n = at(side - .245); R = frame(c, up, n); o2 = c + R[:, 1] * .004 + n * .0050; R, t = hang(R, o2, J, .225, .070); print('bottle leans', round(t, 1), flush=True); E, ms = trench.gltf(CANTEEN, Matrix.Identity(4), .238, .62, name='bottle'); base = E.matrix_world.copy(); E.parent = s.M; E.matrix_parent_inverse = Matrix.Identity(4); M = np.eye(4); M[:3, :3] = np.stack([Z(R[:, 0]), Z(-R[:, 2]), Z(R[:, 1])], 1); d_ = .5 * .238 * .27; M[:3, 3] = Z(o2 - R[:, 1] * .215 + R[:, 2] * d_); E.matrix_basis = Matrix(M.tolist()) @ base


def Z0(P, R, o): return P @ R.T + o


def buckle(s, c, n, t):
    """Pressed brass frame with a bar, dull and scratched."""
    b = np.cross(n, t); a = np.linspace(0, 2 * np.pi, 64, endpoint=False); P = lambda w, h, e: np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * w, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * h], 1); q = P(.0165, .0125, .30); L = np.r_[q, q[:1], q[1:2]]; X = c + n * .0042 + np.outer(L[:, 0], b) + np.outer(L[:, 1], t); o = old.tube(X, .0014, 'buckle', S2.brass()); s.o.append(o); X = c + n * .0040 + np.outer(np.linspace(-.016, .016, 12), b); o = old.tube(X, .0012, 'bar', S2.brass()); s.o.append(o)
