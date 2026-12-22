"""Finishing work on a draped garment: V-necks, ribs, plackets, a shirt collar, buttons, a name tag. Metres; fabric UV in mm."""
import bpy, os, sys, json, math, numpy as np
from scipy.spatial import Delaunay, cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm, fabric
from actor import G, nodes

nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


class Surf:
    """One pattern piece on the body, addressed by fabric millimetres."""
    def __init__(s, q, uv):
        k = np.c_[q.reshape(-1), np.round(uv.reshape(-1, 2) * 20)].astype(np.int64); _, i = np.unique(k, axis=0, return_index=True); s.vid, s.uv = q.reshape(-1)[i], uv.reshape(-1, 2)[i]; s.t = Delaunay(s.uv); s.kd = cKDTree(s.uv)
    def at(s, p):
        p = np.atleast_2d(np.asarray(p, float)); f = s.t.find_simplex(p); T = s.t.transform[f]; b = np.einsum('nij,nj->ni', T[:, :2], p - T[:, 2]); w = np.c_[b, 1 - b.sum(1)]; ids = s.vid[s.t.simplices[f]]; bad = f < 0
        if bad.any(): n = s.kd.query(p[bad])[1]; ids[bad] = s.vid[n][:, None]; w[bad] = [1., 0, 0]
        return ids, w


class Tailor:
    """Collects finished parts: rest positions, skin weights and look."""
    def __init__(s, d, X, W):
        s.X, s.W, s.q, s.uv, s.kind, s.cut = X, W, d['quads'], d['uv'], d['kind'], json.loads(str(d['cut'])); s.N = hm.normals(X, s.q); s.parts = []; s.f, s.b = Surf(s.q[s.kind == 0], s.uv[s.kind == 0]), Surf(s.q[s.kind == 3], s.uv[s.kind == 3]); lf = X[s.q].mean(1)[:, 0] > 0; s.sl = {n: Surf(s.q[(s.kind == 1) & m], s.uv[(s.kind == 1) & m]) for n, m in (('left', lf), ('right', ~lf))}
    def put(s, name, X, W, q, uv, mat, sub=1, solid=0., smooth=True): s.parts.append(dict(name=name, X=X, W=W, q=q, uv=uv, mat=mat, sub=sub, solid=solid))
    def lift(s, h, it=0, X=None):
        """Offset copy of the garment surface, optionally relaxed so a thicker cloth bridges small folds."""
        Y = s.X + s.N * h; e = np.r_[s.q[:, [0, 1]], s.q[:, [1, 2]], s.q[:, [2, 3]], s.q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; dg = np.maximum(np.bincount(e[:, 0], minlength=len(Y)), 1)
        for _ in range(it): Y = .5 * Y + .5 * np.stack([np.bincount(e[:, 0], Y[e[:, 1], k], minlength=len(Y)) for k in range(3)], 1) / dg[:, None]
        if it: d = ((Y - s.X) * s.N).sum(1); Y = Y + s.N * np.clip(h * .8 - d, 0, None)[:, None]
        return Y
    def faces(s, name, keep, Y, mat, sub=2, solid=0.):
        q = s.q[keep]; ids = np.unique(q); inv = np.full(len(s.X), -1); inv[ids] = np.arange(len(ids)); s.put(name, Y[ids], s.W[:, ids], inv[q], s.uv[keep], mat, sub, solid)
    def strip(s, name, surf, c, width, thick, mat, Y=None, lift=.0004, nx=9, du=2.5, side=0., sub=1):
        """A band sewn along curve c (fabric mm). UV: along, across, both in mm."""
        Y = s.X if Y is None else Y; c = np.asarray(c, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = max(int(L[-1] / du), 4) + 1; l = np.linspace(0, L[-1], n); c = np.c_[np.interp(l, L, c[:, 0]), np.interp(l, L, c[:, 1])]
        for _ in range(3): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        t = nrm(np.gradient(c, axis=0)); m = np.c_[-t[:, 1], t[:, 0]]; x = np.linspace(-1, 1, nx); x = np.sign(x) * np.abs(x) ** .7; h = lift + thick * np.clip(1 - np.abs(x) ** 8, 0, 1) ** .5; h[[0, -1]] = -.0008; p = c[:, None] + m[:, None] * (x[None, :, None] * width / 2 + side); ids, w = surf.at(p.reshape(-1, 2)); N = nrm((s.N[ids] * w[..., None]).sum(1)); P = (Y[ids] * w[..., None]).sum(1) + N * np.tile(h, n)[:, None]
        q = np.array([[i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1] for i in range(n - 1) for j in range(nx - 1)]); uv = np.stack([np.repeat(l[:, None], nx, 1), np.repeat((x * width / 2)[None], n, 0)], -1).reshape(-1, 2); a, b = P[q[:, 1]] - P[q[:, 0]], P[q[:, 3]] - P[q[:, 0]]
        if (np.cross(a, b) * N[q[:, 0]]).sum() < 0: q = q[:, ::-1]
        s.put(name, P, np.einsum('jnk,nk->jn', s.W[:, ids], w), q, uv[q], mat, sub)
    def spot(s, surf, p, Y=None):
        """Rigid frame on the cloth: origin, right, up, normal, weights."""
        Y = s.X if Y is None else Y; ids, w = surf.at(np.array([p, [p[0] + 6, p[1]], [p[0], p[1] + 6]])); P = (Y[ids] * w[..., None]).sum(1); r = nrm(P[1] - P[0]); n = nrm((s.N[ids[0]] * w[0][:, None]).sum(0)); r = nrm(r - n * (r @ n)); return P[0], r, np.cross(n, r), n, np.einsum('jk,k->j', s.W[:, ids[0]], w[0])
    def button(s, name, surf, p, Y, rad, mat, lift=.0030, holes=True):
        o, r, u, n, w = s.spot(surf, p, Y); a = np.linspace(0, 2 * np.pi, 41)[:-1]; pr = np.array([(0, .55), (.45, .55), (.62, .60), (.78, 1.), (.93, 1.), (1., .72), (1., .1), (.9, 0)]) * [rad, rad * .34]; P = np.concatenate([o + n * lift + (np.outer(np.cos(a) * x, r) + np.outer(np.sin(a) * x, u)) + n * z for x, z in pr]); q = np.array([[i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j] for i in range(len(pr) - 1) for j in range(40)]); uv = np.stack([np.concatenate([np.cos(a) * x for x, _ in pr]), np.concatenate([np.sin(a) * x for x, _ in pr])], -1) / rad; s.put(name, P, np.repeat(w[:, None], len(P), 1), q[:, ::-1], uv[q[:, ::-1]], mat, 1)
    def plate(s, name, surf, p, Y, w_, h_, t_, mat, lift=.0025):
        o, r, u, n, w = s.spot(surf, p, Y); u = nrm(np.array([0, 1., 0]) * .6 + u * .4 - n * (n @ (np.array([0, 1., 0]) * .6 + u * .4))); r = np.cross(u, n); x = np.array([-1, -.985, .985, 1]) * w_ / 2; y = np.array([-1, -.94, .94, 1]) * h_ / 2; z = lambda i, j: 0. if i in (0, 3) or j in (0, 3) else t_; P = np.array([o + n * (lift + z(i, j)) + r * x[i] + u * y[j] for i in range(4) for j in range(4)]); q = np.array([[i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1] for i in range(3) for j in range(3)]); uv = np.array([[x[i] / w_ + .5, y[j] / h_ + .5] for i in range(4) for j in range(4)]); s.put(name, P, np.repeat(w[:, None], 16, 1), q, uv[q], mat, 0)


def collar(t, neck_skin, neck_n, axis, Y, mat, nk, df, db, open_=13., stand=(33., 27.), leaf=(47., 76.), m=97, k=13, seed=1):
    """Shirt collar: a stand around the neck and a leaf that folds over it and settles on whatever it covers."""
    x0 = np.linspace(open_, nk, 40)[:, None]; yc = lambda x, d: -d * np.sqrt(np.clip(1 - (np.abs(x) / nk) ** 1.9, 0, 1)); F = np.c_[x0, yc(x0, df)]; B = np.c_[np.linspace(nk, -nk, 60)[:, None], yc(np.linspace(nk, -nk, 60)[:, None], db)]
    P, W = [], []
    for sf, c in ((t.f, F), (t.b, B[1:-1]), (t.f, (F * [-1, 1])[::-1])): ids, w = sf.at(c); P.append((t.X[ids] * w[..., None]).sum(1)); W.append(np.einsum('jnk,nk->jn', t.W[:, ids], w))
    P, W = np.concatenate(P), np.concatenate(W, 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = np.linspace(0, 1, m); B0 = np.stack([np.interp(f * L[-1], L, P[:, i]) for i in range(3)], 1); Wb = np.stack([np.interp(f * L[-1], L, w) for w in W])
    for _ in range(6): B0[1:-1] = (B0[:-2] + 2 * B0[1:-1] + B0[2:]) / 4
    cen = B0.mean(0); back = np.sin(np.pi * f) ** 1.5; rad = B0 - cen; out = nrm(rad - axis * (rad @ axis)[:, None]); hs = (stand[1] + (stand[0] - stand[1]) * back) * .001; kd = cKDTree(neck_skin)
    def clear(X, g):
        d, i = kd.query(X); h = ((X - neck_skin[i]) * neck_n[i]).sum(1); return X + neck_n[i] * np.clip(g - h, 0, None)[:, None]
    ns = 6; edge = np.exp(-np.minimum(f, 1 - f) / .06); S = [B0 - axis * .003]
    for r in np.linspace(0, 1, ns)[1:]: S.append(clear(B0 + axis * (hs * r)[:, None] - out * (.004 * r) + out * (edge * .010 * r)[:, None] + np.c_[np.sign(.5 - f) * edge * .007 * r, 0 * f, 0 * f], .0055))
    S = np.stack(S, 1); T = S[:, -1]; ll = (leaf[0] + (leaf[1] - leaf[0]) * np.clip(1 - np.minimum(f, 1 - f) / .30, 0, 1) ** 1.6) * .001; th = np.radians(48 - 8 * edge); sp = np.c_[np.sign(.5 - f), 0 * f, 0 * f]; dr = nrm(-axis * np.cos(th)[:, None] + out * np.sin(th)[:, None] + sp * (.36 * np.clip(1 - np.minimum(f, 1 - f) / .16, 0, 1))[:, None]); v = np.linspace(0, 1, k); fold = T + out * .0026 + axis * .0004; Lf = fold[:, None] + dr[:, None] * (ll[:, None] * v[None])[..., None]; Lf[:, 0] = fold
    # settle: distance constraints, weight, and contact with the layers below
    M = Lf.reshape(-1, 3).copy(); idx = np.arange(m * k).reshape(m, k); E = np.r_[np.c_[idx[:-1].ravel(), idx[1:].ravel()], np.c_[idx[:, :-1].ravel(), idx[:, 1:].ravel()], np.c_[idx[:-1, :-1].ravel(), idx[1:, 1:].ravel()], np.c_[idx[1:, :-1].ravel(), idx[:-1, 1:].ravel()]]; Eb = np.r_[np.c_[idx[:-2].ravel(), idx[2:].ravel()], np.c_[idx[:, :-2].ravel(), idx[:, 2:].ravel()]]; r0, rb = (np.linalg.norm(M[e[:, 0]] - M[e[:, 1]], axis=1) for e in (E, Eb)); free = np.ones(len(M)); free[idx[:, 0]] = 0; ko = cKDTree(Y); sd = T - S[:, 0]; vel = np.zeros_like(M); down = np.array([0, -1., 0])
    for it in range(260):
        p = M.copy(); M = M + (vel * .92 + down * .00018) * free[:, None]
        for _ in range(5):
            for e, r, st in ((E, r0, .5), (Eb, rb, .16)):
                a, b = e[:, 0], e[:, 1]; d = M[b] - M[a]; l = np.linalg.norm(d, axis=1); c = d * ((l - r) / np.maximum(l, 1e-9) * st)[:, None]; wa, wb = free[a], free[b]; s_ = np.maximum(wa + wb, 1e-9); D = np.stack([np.bincount(a, c[:, i] * wa / s_, minlength=len(M)) - np.bincount(b, c[:, i] * wb / s_, minlength=len(M)) for i in range(3)], 1); cn = np.bincount(a, wa, minlength=len(M)) + np.bincount(b, wb, minlength=len(M)); M = M + D / np.maximum(cn, 1)[:, None] * 3.2 * free[:, None]
        d, i = ko.query(M, k=3); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); q_ = (Y[i] * w[..., None]).sum(1); n_ = nrm((t.N[i] * w[..., None]).sum(1)); h = ((M - q_) * n_).sum(1); near = d[:, 0] < .03; M = M + n_ * (np.clip(.0021 - h, 0, .004) * near * free)[:, None]; R = M.reshape(m, k, 3); g = ((R - S[:, :1]) * out[:, None]).sum(-1) - ((S[:, 2:3] - S[:, :1]) * out[:, None]).sum(-1); R = R + out[:, None] * (np.clip(.0016 - g, 0, .003) * free.reshape(m, k))[..., None]; M = R.reshape(-1, 3); vel = np.clip(M - p, -.002, .002)
    q = lambda a, b: np.array([[i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1] for i in range(a - 1) for j in range(b - 1)]); A = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))] * 1000; Ws = lambda n: np.repeat(Wb.mean(1)[:, None], n, 1); uvS = np.stack([np.repeat(A[:, None], ns, 1), np.repeat(np.linspace(0, 30, ns)[None], m, 0)], -1).reshape(-1, 2); de = np.minimum((1 - v)[None] * ll[:, None] * 1000, np.minimum(A, A[-1] - A)[:, None]); uvL = np.stack([np.repeat(A[:, None], k, 1), de], -1).reshape(-1, 2); qs, ql = q(m, ns), q(m, k)
    t.put('stand', S.reshape(-1, 3), Ws(m * ns), qs, uvS[qs], mat, 1, .0012); t.put('leaf', M, Ws(m * k), ql, uvL[ql], mat, 2, .0011)


# ---------------------------------------------------------------- looks
def rib(name, col, pitch=2.7, depth=.0011, rough=.88):
    """Rib stitch: ridges run across the band; u is the distance along it in mm."""
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['UV']); u, v = sp.outputs[0], sp.outputs[1]; w = g.m('ABSOLUTE', g.m('SINE', g.m('MULTIPLY', u, math.pi / pitch))); w = g.m('POWER', w, .6); st = g.m('ABSOLUTE', g.m('SINE', g.m('ADD', g.m('MULTIPLY', v, math.pi / 1.9), g.m('MULTIPLY', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', u, pitch)), .5)), 5.)))); H = g.m('MULTIPLY', w, g.m('ADD', .72, g.m('MULTIPLY', g.m('POWER', st, .5), .28))); n = g.new('TexNoise', Scale=.9, Detail=3.); g.set(n, 'Vector', tc.outputs['UV'])
    c = g.mix(g.ramp(H, 0., .8), (*[x * .22 for x in col], 1), (*col, 1)); c = g.mix(g.m('MULTIPLY', g.ramp(n.outputs[0], .4, .75), .10), c, (*[min(1, x * 1.8) for x in col], 1)); b = g.new('BsdfPrincipled'); bp = g.new('Bump', Strength=1., Distance=1., Height=g.m('MULTIPLY', H, depth)); [g.set(b, k, x) for k, x in (('Base Color', c), ('Roughness', rough), ('Sheen Weight', .3), ('Sheen Roughness', .45), ('Specular IOR Level', .25), ('Normal', bp.outputs[0]))]; t.links.new(b.outputs[0], out.inputs[0]); return m


def cotton(name, col=(.78, .785, .79), weave=.30, stitch=None, soft=.5, rough=.78):
    """Shirting or jersey. stitch: distance of the top-stitch from the edge (v, mm)."""
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); sp = g.new('SeparateXYZ'); g.set(sp, 0, tc.outputs['UV']); u, v = sp.outputs[0], sp.outputs[1]; wv = g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', u, 2 * math.pi / weave)), g.m('SINE', g.m('MULTIPLY', v, 2 * math.pi / weave))); n = g.new('TexNoise', Scale=.10, Detail=5., Roughness=.6); g.set(n, 'Vector', tc.outputs['UV']); H = g.m('ADD', g.m('MULTIPLY', wv, .000035), g.m('MULTIPLY', n.outputs[0], .0011 * soft)); c = g.mix(g.ramp(n.outputs[0], .3, .7), (*[x * .94 for x in col], 1), (*col, 1))
    if stitch: d = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('ABSOLUTE', v), stitch)); line = g.ramp(d, .1, .75, 1., 0.); dash = g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', u, 2.3)), .5)), .30, .42, 1., 0.); H = g.m('ADD', H, g.m('ADD', g.m('MULTIPLY', line, -.00035), g.m('MULTIPLY', g.m('MULTIPLY', dash, g.ramp(d, .05, .35, 1., 0.)), .00055))); c = g.mix(g.m('MULTIPLY', line, .22), c, (*[x * .55 for x in col], 1))
    b = g.new('BsdfPrincipled'); bp = g.new('Bump', Strength=1., Distance=1., Height=H); [g.set(b, k, x) for k, x in (('Base Color', c), ('Roughness', rough), ('Sheen Weight', .12), ('Specular IOR Level', .3), ('Normal', bp.outputs[0]))]; tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', c); mx = g.new('MixShader'); g.set(mx, 0, .14); g.set(mx, 1, b.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


def button_mat(name, col, rough=.25):
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); h = None
    for x, y in ((.2, .2), (-.2, .2), (.2, -.2), (-.2, -.2)): d = g.new('VectorMath', {'operation': 'DISTANCE'}); g.set(d, 0, tc.outputs['UV']); g.set(d, 1, (x, y, 0)); r = g.ramp(d.outputs['Value'], .075, .10); h = r if h is None else g.m('MINIMUM', h, r)
    n = g.new('TexNoise', Scale=3., Detail=2.); g.set(n, 'Vector', tc.outputs['UV']); c = g.mix(n.outputs[0], (*[x * .8 for x in col], 1), (*[min(1, x * 1.15) for x in col], 1)); c = g.mix(h, (*[x * .12 for x in col], 1), c); b = g.new('BsdfPrincipled'); bp = g.new('Bump', Strength=1., Distance=1., Height=g.m('MULTIPLY', h, .0009)); [g.set(b, k, x) for k, x in (('Base Color', c), ('Roughness', rough), ('Normal', bp.outputs[0]), ('Coat Weight', .3))]; t.links.new(b.outputs[0], out.inputs[0]); return m


def tag_mat(text, font, path):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('L', (1280, 340), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, 210); gap = 60; ws = [d.textlength(ch, font=f) for ch in text]; x = (1280 - sum(ws) - gap * (len(text) - 1)) / 2
    for ch, w in zip(text, ws): d.text((x, 170), ch, 255, font=f, anchor='lm'); x += w + gap
    im.save(path); m, t, out = nodes('tag'); g = G(t); i = g.img(path, True); b = g.new('BsdfPrincipled'); c = g.mix(i.outputs[0], (.006, .010, .028, 1), (.80, .80, .78, 1)); bp = g.new('Bump', Strength=1., Distance=1., Height=g.m('MULTIPLY', i.outputs[0], -.0003)); [g.set(b, k, x) for k, x in (('Base Color', c), ('Roughness', .22), ('Normal', bp.outputs[0]), ('Coat Weight', .4))]; t.links.new(b.outputs[0], out.inputs[0]); return m


def ribs_and_edges(t, nk, deep, shoulder, wid, thick, mat, Y, bow=.92, back_drop=12.):
    """V-neck: left and right edges and the back neck, as ribbed bands. Returns the opening half-width at height y."""
    sy = lambda x: -t.cut['slope'] * 1000 * np.clip((np.abs(x) - t.cut['neck'] * 1000) / ((t.cut['half'] - t.cut['neck']) * 1000), 0, 1); top = nk + shoulder; xv = lambda y: top * np.clip(1 - np.clip(-y, 0, None) / deep, 0, 1) ** bow; y = np.linspace(sy(top), -deep, 60)
    for sg, lf in ((1, .0004), (-1, .0012)): c = np.c_[sg * (xv(y) + wid * .30), y]; t.strip(f'v{sg}', t.f, c, wid, thick, mat, Y, lf)
    x = np.linspace(-top - wid * .30, top + wid * .30, 70); db = t.cut['back'] * 1000 + back_drop; t.strip('nape', t.b, np.c_[x, sy(top) - db * np.sqrt(np.clip(1 - (x / (top + wid * .31)) ** 2, 0, 1))], wid, thick, mat, Y); return xv, (lambda x: sy(top) - db * np.sqrt(np.clip(1 - (x / (top + wid * .31)) ** 2, 0, 1)))


def uniform(t, P, ctx):
    """School uniform: white shirt, navy V-neck knit vest, name tag."""
    c = t.cut; nk, W, arm, sl = c['neck'] * 1000, c['half'] * 1000, c['arm'] * 1000, c['slope'] * 1000; white = cotton('shirt'); st = cotton('shirt_stitched', stitch=5.); navy = (.0125, .0185, .038); kn = fabric.material('vest', ctx['tile'], (8.6, 9.0), navy, .00050, rough=.9, sheen=.35, melange=.16); rb = rib('vest_rib', navy, 2.2, .0009); cen = t.uv.mean(1); t.faces('shirt', t.kind != 2, t.X, white, 2, .0007)
    Y = t.lift(.0034, 5); body = (t.kind == 0) | (t.kind == 3); wid = 24.; xv, yb = ribs_and_edges(t, nk, 168., 12., wid, .0020, rb, Y); xa = lambda y: 208 + (W - 208) * ss(.25, 1., np.clip((-y - sl) / arm, 0, 1)); x, y = cen[:, 0], cen[:, 1]; under = y < -(sl + arm); keep = body & (under | (np.abs(x) < xa(y) - 3)) & np.where(t.kind == 0, (np.abs(x) > xv(y) + 1) | (y < -168.), y < yb(x) - 1); t.faces('vest', keep, Y, kn, 2, .0022)
    for sg in (1, -1):
        for n, sf in (('f', t.f), ('b', t.b)): yy = np.linspace(-sl * .55, -(sl + arm) - 6, 60); t.strip(f'arm{n}{sg}', sf, np.c_[sg * (xa(yy) - 8), yy], 20., .0020, rb, Y)
    t.strip('placket', t.f, np.c_[np.zeros(60), np.linspace(-c['front'] * 1000 - 1, -300, 60)], 33., .0007, st, None, .0004); pearl = button_mat('pearl', (.74, .73, .70)); [t.button(f'b{i}', t.f, (0., yy), None, .0055, pearl, .0016) for i, yy in enumerate((-c['front'] * 1000 - 24, -c['front'] * 1000 - 104))]
    for sd, sg in (('left', 1), ('right', -1)): yy = -c['sleeve'] * 1000 + 26; w = c['cuff'] * 1000; t.strip('cuff_' + sd, t.sl[sd], np.c_[np.linspace(-w, w, 80), np.full(80, yy)], 54., .0009, st, None, .0005)
    collar(t, ctx['skin'], ctx['skin_n'], ctx['axis'], Y, st, nk, c['front'] * 1000, c['back'] * 1000); t.plate('tag', t.f, (102., -172.), Y, .064, .0165, .0018, tag_mat(ctx.get('name', '한윤슬'), ctx['font'], ctx['tmp'] + '/tag.png'), .0042)


def cardigan(t, P, ctx):
    """Soft knit cardigan over a white tee."""
    c = t.cut; nk = c['neck'] * 1000; col = ctx['col']; kn = fabric.material('cardigan', ctx['tile'], ctx['size'], col, ctx['depth']); rb = rib('cardigan_rib', col, 3.6, .0016); tee = cotton('tee', (.80, .79, .77), .55, soft=.35, rough=.85); cen = t.uv.mean(1); x, y = cen[:, 0], cen[:, 1]; Y = t.lift(.0016); deep = 236.; wid = 31.; xv, yb = ribs_and_edges(t, nk, deep, 15., wid, .0030, rb, Y, .86, 14.)
    fr, bk = t.kind == 0, t.kind == 3; keep = (fr & ((np.abs(x) > xv(y) + 2) | (y < -deep))) | (bk & (y < yb(x) - 2)) | (t.kind == 1); t.faces('cardigan', keep, Y, kn, 2, .0026); inn = t.X - t.N * .0016; t.faces('tee', (fr & (np.abs(x) < xv(y) + 34) & (y > -deep - 40)) | (bk & (y > yb(x) - 30)), inn, tee, 2, .0008); sy = -c['slope'] * 0
    yy = np.linspace(-c['front'] * 1000 - 1, -c['front'] * 1000 - 1, 2); xs = np.linspace(-nk, nk, 70); t.strip('tee_neck', t.f, np.c_[xs, -c['front'] * 1000 * np.sqrt(np.clip(1 - (np.abs(xs) / nk) ** 1.9, 0, 1)) - 6], 15., .0007, rib('tee_rib', (.80, .79, .77), 1.5, .00035), inn, .0006); t.strip('front', t.f, np.c_[np.full(40, 1.5), np.linspace(-deep + 8, -c['length'] * 1000 + 12, 40)], wid, .0030, rb, Y, .0012); horn = button_mat('horn', (.16, .085, .045), .3); [t.button(f'b{i}', t.f, (1.5, yb_), Y, .0095, horn, .0046) for i, yb_ in enumerate((-deep - 6, -deep - 84, -deep - 162))]
    for sd in ('left', 'right'): w = c['cuff'] * 1000; t.strip('cuff_' + sd, t.sl[sd], np.c_[np.linspace(-w, w, 80), np.full(80, -c['sleeve'] * 1000 + 24)], 50., .0026, rb, Y, .0004)


OUTFITS = dict(uniform=uniform, cardigan=cardigan)
