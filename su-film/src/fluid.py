"""Liquids on the letter: a film of blood or ink that stands on the paper with a rounded edge, and a drop in the air.
The height of the film solves the balance of gravity and surface tension inside its outline (capillary length 2.3 mm for blood)."""
import bpy, os, sys, numpy as np, cv2, scipy.sparse as sp, scipy.sparse.linalg as sl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, fields as F
from actor import G, nodes, mesh_obj, set_attr


def settle(mask, step, lc):
    """(laplace - 1/lc^2) u = -1 inside the mask, u = 0 outside."""
    ny, nx = mask.shape; idx = np.full(mask.shape, -1); n = int(mask.sum()); idx[mask] = np.arange(n); y, x = np.nonzero(mask); a = step * step; D = np.full(n, 4 + a / lc ** 2); R, C = [], []
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): j = idx[np.clip(y + dy, 0, ny - 1), np.clip(x + dx, 0, nx - 1)]; k = j >= 0; R.append(np.nonzero(k)[0]); C.append(j[k])
    r, q = np.concatenate(R), np.concatenate(C); M = sp.csr_matrix((np.r_[-np.ones(len(r)), D], (np.r_[r, np.arange(n)], np.r_[q, np.arange(n)])), (n, n)); dg = 1 / D; u, info = sl.cg(M, np.full(n, a), rtol=2e-4, maxiter=1500, M=sp.diags(dg)); o = np.zeros(mask.shape, np.float32); o[mask] = u; return o


class Film:
    """field(X, Y) > 0 is where the liquid stands. height: metres at the deepest point."""
    def __init__(s, box, step, field, height, lc=1.84, pad=1.2, power=.62):
        x0, x1, y0, y1 = box; s.step = step; s.x = np.arange(x0 - pad, x1 + pad, step); s.y = np.arange(y0 - pad, y1 + pad, step); X, Y = np.meshgrid(s.x, s.y); s.X, s.Y = X.astype(np.float32), Y.astype(np.float32); f = field(s.X, s.Y); m = f > 0; m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False; u = settle(m, step, lc); s.h = (u / max(u.max(), 1e-9)) ** power * height; s.m = m; d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5); s.d = (d * step).astype(np.float32)
    def dist(s, x, y, out=-50.):
        """Signed distance to the edge in metres, positive under the liquid."""
        u, v = (np.asarray(x) - s.x[0]) / s.step, (np.asarray(y) - s.y[0]) / s.step; return S.remap(s.d, u, v, cv2.INTER_LINEAR, cv2.BORDER_REPLICATE) - np.hypot(np.maximum(np.maximum(-u, u - len(s.x) + 1), 0), np.maximum(np.maximum(-v, v - len(s.y) + 1), 0)) * s.step
    def mesh(s, sheet, mat, name='film', fine=1, ripple=.0, dent=None):
        """The skin of the liquid, cut exactly at its edge and lying on the paper there."""
        X, Y = s.X, s.Y; h = s.h; base = cv2.GaussianBlur(sheet.hill(X, Y).astype(np.float32), (0, 0), .12 / s.step)
        if dent is not None: base = base + dent(X, Y)
        e = cv2.GaussianBlur(h, (0, 0), 1.2); z = base + e - .010 + 5. * S.UM; k = cv2.dilate(s.m.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0; o = S.surface(name, X, Y, z, mat, [('deep', e / S.K)], k); o.modifiers.new('s', 'SUBSURF').render_levels = 1 if fine > 1 else 0; return o


def cloud(name, npz, at, turn=0., tilt=(0., 0.), scale=S.K, mat=None, cells=.42, smooth=14, keep=None, box=None):
    """Skin of a simulated liquid (blood.py) as a mesh in the world. at: where its origin goes; keep(X): choose particles."""
    import blood as B; from skimage.measure import marching_cubes; from mathutils.bvhtree import BVHTree; from mathutils import Vector; import scipy.sparse as sps
    z = np.load(npz); X, d = z['X'].astype(np.float32), float(z['d']); X = X if keep is None else X[keep(X)]; V_, F_, n0 = [], [], 0
    # work in clusters so that far satellites do not blow up the grid
    from scipy.spatial import cKDTree; from scipy.sparse.csgraph import connected_components as cc; q = np.unique(np.floor(X / (4 * d)).astype(int), axis=0); t = cKDTree(q); pr = t.query_pairs(1.8, output_type='ndarray'); lab = cc(sps.coo_matrix((np.ones(len(pr)), pr.T), (len(q),) * 2), False)[1]; own = lab[t.query(np.floor(X / (4 * d)))[1]]
    for c in np.unique(own):
        Y = X[own == c]
        if len(Y) < 3: continue
        G_, o, s_ = B.surface(Y, d, cells * d)
        if G_.max() < .5: continue
        v, f, _, _ = marching_cubes(G_, .5); V_.append(v[:, ::-1] * s_ + o); F_.append(f[:, ::-1] + n0); n0 += len(v)
    v, f = np.concatenate(V_).astype(np.float64), np.concatenate(F_).astype(np.int64); a, b = f.ravel(), np.roll(f, -1, 1).ravel(); W = sps.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (len(v),) * 2).tocsr(); W.data[:] = 1.; W = sps.diags(1 / np.asarray(W.sum(1)).ravel()) @ W
    for k in range(smooth): v = v + .52 * (W @ v - v); v = v - .54 * (W @ v - v)
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]; n = np.cross(e1, e2); N = np.zeros_like(v); [np.add.at(N, f[:, k], n) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; vol = (np.einsum('ij,ij->i', v[f[:, 0]], n)).sum() / 6
    if vol < 0: f = f[:, ::-1]; N = -N
    bv = BVHTree.FromPolygons([Vector(q) for q in v], f.tolist()); th = np.array([(lambda h: h[3] if h[0] is not None else .0)(bv.ray_cast(Vector(p - m * 1e-3), Vector(-m), 9.)) for p, m in zip(v, N)]); th = np.clip(th, 0, 6.)
    for _ in range(6): th = .4 * th + .6 * (W @ th)
    ca, sa = np.cos(np.radians(turn)), np.sin(np.radians(turn)); tx, ty = np.radians(tilt); R = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]) @ np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]]) @ np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]]); P = v @ R.T * scale + np.asarray(at, float); o = mesh_obj(name, P, f, mat or blood_skin()); set_attr(o, 'deep', th.astype(np.float32)); print('liquid', name, len(v), 'verts, deepest', th.max().round(2), 'mm', flush=True); return o


def blood_skin(name='blood', glow=1.):
    """Whole blood: a mirror-smooth wet skin over a red that is scarlet where a millimetre of light gets through and nearly black where it is deep."""
    m, t, out = nodes(name); g = G(t); d = g.attr('deep').outputs['Fac']; tc = g.new('NewGeometry'); n = g.new('TexNoise', Scale=1.7, Detail=3., Roughness=.5); g.set(n, 'Vector', tc.outputs['Position']); bp = g.new('Bump', Strength=.10, Distance=.05, Height=n.outputs[0])
    c = g.mix(g.ramp(d, .02, .50), (.44, .0125, .0095, 1), (.185, .0042, .0040, 1)); c = g.mix(g.ramp(d, .35, 1.9), c, (.050, .0010, .0014, 1)); p = g.new('BsdfPrincipled', Roughness=.018, IOR=1.38); g.set(p, 'Base Color', c); g.set(p, 'Specular IOR Level', .5); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Subsurface Weight', g.m('ADD', .25, g.m('MULTIPLY', g.ramp(d, .9, .05), .6))); g.set(p, 'Subsurface Radius', (.34, .014, .010)); g.set(p, 'Subsurface Scale', 1.)
    tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', (.52 * glow, .0105, .0075, 1)); mx = g.new('MixShader'); g.set(mx, 0, g.ramp(d, .55, .04, 0., .34)); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


class Stain:
    """What a simulated splash leaves on the letter. Large pools still stand on the paper; small drops have already been drunk by it."""
    def __init__(s, npz, at, turn=0., step=.018, scale=S.K, soak=.62, lc=1.84, height=None, minvol=.35, zcut=1.2, more=()):
        z = np.load(npz); X, d = z['X'], float(z['d']); X = X[X[:, 2] < zcut]; ca, sa = np.cos(np.radians(turn)), np.sin(np.radians(turn)); P = np.stack([X[:, 0] * ca - X[:, 1] * sa, X[:, 0] * sa + X[:, 1] * ca], 1) * scale + np.asarray(at[:2]); lo, hi = np.percentile(P, .02, axis=0) - 1.6, np.percentile(P, 99.98, axis=0) + 1.6; s.step = step; s.x, s.y = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step); nx, ny = len(s.x), len(s.y)
        T = np.zeros((ny, nx), np.float32); i = ((P - lo) / step).astype(int); k = (i[:, 0] > 0) & (i[:, 1] > 0) & (i[:, 0] < nx) & (i[:, 1] < ny); np.add.at(T, (i[k, 1], i[k, 0]), d ** 3); cell = (step / scale) ** 2; T = cv2.GaussianBlur(T / cell, (0, 0), .62 * d * scale / step); m = T > .16 * d; m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); vol = np.bincount(lab.ravel(), (T * cell).ravel(), n); area = st[:, 4] * cell; vol[0] = 0; big = vol > minvol; big[0] = False; need = np.sqrt(np.maximum(vol, 1e-6) / .060 / np.pi) - np.sqrt(area / np.pi); ring = np.clip(need * .45, .035, soak); ring[~big] = np.clip(need[~big] * .8, .02, .30)
        # the small ones are round, a little ragged, darker at the rim; the pool keeps its spines
        D, L = cv2.distanceTransformWithLabels((m == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(m); of = np.zeros(L.max() + 1, int); of[L[ys, xs]] = lab[ys, xs]; s.near = of[L]; Di = cv2.distanceTransform(m, cv2.DIST_L2, 5); s.d = ((Di - D) * step).astype(np.float32); s.ring = cv2.GaussianBlur(ring[s.near].astype(np.float32), (0, 0), 2.); s.room = np.clip(s.ring / soak, .06, 1.); s.T = T
        film = big[lab]; film[0] = film[-1] = False; film[:, 0] = film[:, -1] = False; u = settle(film, step, lc); tm = float((T * film).sum() / max(film.sum(), 1)) * scale; q = (u / max(u.max(), 1e-9)) ** .60; s.h = q * (height or tm / max(q[film].mean(), 1e-6)); s.m = film; s.X, s.Y = (a.astype(np.float32) for a in np.meshgrid(s.x, s.y)); print('stain', nx, ny, 'pools', int(big.sum()), 'spots', n - 1 - int(big.sum()), 'film', s.h.max().round(3), 'm', flush=True)
    def at(s, M, x, y, out): u, v = (np.asarray(x) - s.x[0]) / s.step, (np.asarray(y) - s.y[0]) / s.step; o = S.remap(M, u, v, cv2.INTER_LINEAR, cv2.BORDER_REPLICATE); return np.where((u < 0) | (v < 0) | (u > len(s.x) - 1) | (v > len(s.y) - 1), out, o)
    def red(s, x, y): return s.at(s.d, x, y, -40.) / S.K + s.at(s.ring, x, y, 0.)
    def roomy(s, x, y): return s.at(s.room, x, y, .1)
    mesh = Film.mesh


def blobs(L, seed=1, rough=.10, wave=1.6, spikes=0.):
    """Outline of a splashed drop: merged discs with a restless edge."""
    def f(X, Y):
        v = np.zeros(X.shape, np.float32)
        for x, y, r, *q in L:
            dx, dy = X - x, Y - y
            if q: a, e = np.radians(q[0]), q[1]; dx, dy = (dx * np.cos(a) + dy * np.sin(a)) / e, (-dx * np.sin(a) + dy * np.cos(a)) * e ** .5
            d = np.hypot(dx, dy); w = r / np.maximum(d, 1e-3)
            if r > 1.5: P = np.stack([np.cos(np.arctan2(dy, dx)) * 2.2, np.sin(np.arctan2(dy, dx)) * 2.2, np.full(X.shape, seed * 1.7)], -1).reshape(-1, 3).astype(np.float64); n = F.fbm(P, 1.1, 4, seed, .55).reshape(X.shape); w = w * (1 + rough * n + spikes * np.maximum(n - .25, 0) ** 1.5)
            v += w ** 4
        return v - 1.
    return f


def drop(name, c, r, seed=2, squash=.95, wob=.018):
    """A falling drop, still trembling."""
    n, m = 220, 160; u, v = np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, np.pi, m); U, V = np.meshgrid(u, v); cz = np.cos(V); R = r * (1 + wob * (1.5 * cz ** 2 - .5) + wob * .7 * (2.5 * cz ** 3 - 1.5 * cz) + .006 * np.sin(2 * U + 1) * np.sin(V) ** 2); P = np.stack([R * np.sin(V) * np.cos(U), R * np.sin(V) * np.sin(U), R * cz * squash], -1).reshape(-1, 3) + np.asarray(c); i = np.arange(n * m).reshape(m, n); j = np.roll(i, -1, 1); q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); return mesh_obj(name, P, q, ruby('ruby_' + name, r))


def ruby(name, r, through=.20):
    """Blood in the air: light still finds its way through the rim, the heart is almost black."""
    m, t, out = nodes(name); g = G(t); gl = g.new('BsdfRefraction', IOR=1.36, Roughness=.0); g.set(gl, 'Color', (1, 1, 1, 1)); ab = g.new('VolumeAbsorption', Density=9.5 / (2 * r)); ab.inputs['Color'].default_value = (1 + np.log(through) / 9.5, .0, .0, 1); gs = g.new('BsdfAnisotropic', Roughness=.012); g.set(gs, 'Color', (1, 1, 1, 1)); fr = g.new('Fresnel', IOR=1.36); body = g.new('BsdfDiffuse'); g.set(body, 'Color', (.105, .0016, .0016, 1)); a = g.new('MixShader'); g.set(a, 0, .34); g.set(a, 1, gl.outputs[0]); g.set(a, 2, body.outputs[0]); tint = g.new('BsdfRefraction', IOR=1.36, Roughness=.0); b = g.new('MixShader'); g.set(b, 0, fr.outputs[0]); g.set(b, 1, a.outputs[0]); g.set(b, 2, gs.outputs[0]); t.links.new(b.outputs[0], out.inputs[0]); t.links.new(ab.outputs[0], out.inputs[1]); return m
