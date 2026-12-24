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


def blood_film(name='bloodfilm', tone=1., spec=.42):
    """Blood standing on paper: half a millimetre is already almost black; what one sees is mostly the sky in it."""
    m, t, out = nodes(name); g = G(t); d = g.attr('deep').outputs['Fac']; tc = g.new('NewGeometry'); n = g.new('TexNoise', Scale=2.3, Detail=4., Roughness=.55); g.set(n, 'Vector', tc.outputs['Position']); bp = g.new('Bump', Strength=.06, Distance=.04, Height=n.outputs[0]); k_ = lambda r, g_, b: (min(r * tone, .42), g_ * tone, b * tone, 1); c = g.mix(g.ramp(d, .004, .05), k_(.140, .0024, .0022), k_(.070, .0011, .0013)); c = g.mix(g.ramp(d, .04, .22), c, k_(.021, .0004, .0006)); p = g.new('BsdfPrincipled', Roughness=.045, IOR=1.36); g.set(p, 'Base Color', c); g.set(p, 'Specular IOR Level', spec); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def blood_skin(name='blood', glow=1.):
    """Whole blood: a mirror-smooth wet skin over a red that is scarlet where a millimetre of light gets through and nearly black where it is deep."""
    m, t, out = nodes(name); g = G(t); d = g.attr('deep').outputs['Fac']; tc = g.new('NewGeometry'); n = g.new('TexNoise', Scale=1.7, Detail=3., Roughness=.5); g.set(n, 'Vector', tc.outputs['Position']); bp = g.new('Bump', Strength=.10, Distance=.05, Height=n.outputs[0])
    c = g.mix(g.ramp(d, .02, .40), (.250, .0058, .0046, 1), (.118, .0024, .0023, 1)); c = g.mix(g.ramp(d, .25, 1.9), c, (.040, .0008, .0010, 1)); p = g.new('BsdfPrincipled', Roughness=.018, IOR=1.38); g.set(p, 'Base Color', c); g.set(p, 'Specular IOR Level', .44); g.set(p, 'Specular Tint', (1., .82, .78, 1)); g.set(p, 'Normal', bp.outputs[0]); g.set(p, 'Subsurface Weight', g.m('ADD', .05, g.m('MULTIPLY', g.ramp(d, .7, .05), .14))); g.set(p, 'Subsurface Radius', (.34, .014, .010)); g.set(p, 'Subsurface Scale', 1.)
    tr = g.new('BsdfTranslucent'); g.set(tr, 'Color', (.21 * glow, .0034, .0026, 1)); mx = g.new('MixShader'); g.set(mx, 0, g.ramp(d, .45, .04, 0., .17)); g.set(mx, 1, p.outputs[0]); g.set(mx, 2, tr.outputs[0]); t.links.new(mx.outputs[0], out.inputs[0]); return m


class Stain:
    """What a simulated splash leaves on the letter. Large pools still stand on the paper; small drops have already been drunk by it."""
    def __init__(s, npz, at, turn=0., step=.018, scale=S.K, soak=.62, lc=1.84, height=1., minvol=.35, pool=.38, stand=.055, touch=None):
        """npz: 'I1/last.npz' = the settled splash; every earlier moment in the same folder adds the paper it touched on its way.
        soak: mm the wet edge has crept past the splash. stand: mm of liquid below which the paper has already drunk it. touch=(x, y, ax, ay): slide the stain along (ax, ay) until its wet edge just reaches (x, y)."""
        import glob, os; ca, sa = np.cos(np.radians(turn)), np.sin(np.radians(turn)); s.step = step; f = sorted(glob.glob(os.path.dirname(npz) + '/0*.npz')); w = 15.5 * scale; s.x = np.arange(-w, w, step); s.y = s.x.copy(); n = len(s.x); key = f"{os.path.dirname(npz)}/foot_{turn:.0f}_{step * 1000:.0f}_{len(f)}.npz"
        if os.path.exists(key): z = np.load(key); U, T = z['U'], z['T']; d = float(z['d'])
        else:
            U = np.zeros((n, n), np.float32)
            def lay(X, V, tau, d, zmax): k = X[:, 2] < zmax; P = X[k, :2] + V[k, :2] * tau; P = np.stack([P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca], 1) * scale; q = ((P + w) / step).astype(int); g = (q >= 0).all(1) & (q < n).all(1); return cv2.GaussianBlur(np.bincount(q[g, 1] * n + q[g, 0], minlength=n * n).reshape(n, n).astype(np.float32) * d ** 3 / (step / scale) ** 2, (0, 0), .55 * d * scale / step)
            for a in f:
                z = np.load(a); X, V, d = z['X'], z['V'].astype(np.float32), float(z['d'])
                for tau in (-.10, -.05, 0., .05, .10): U = np.maximum(U, lay(X, V, tau, d, 1.6 * d))
            T = lay(X, V, 0., d, 1.2); np.savez(key, U=U, T=T, d=d)
        m = ((U > .22 * d) | (T > .16 * d)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))); cell = (step / scale) ** 2; n_, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); vol = np.bincount(lab.ravel(), (T * cell).ravel(), n_); area = st[:, 4] * cell; vol[0] = 0; big = vol > minvol; big[0] = False; need = np.sqrt(np.maximum(vol, 1e-6) / .060 / np.pi) - np.sqrt(area / np.pi); ring = np.where(big, soak, np.clip(need * .8, .02, .30))
        D, Lb = cv2.distanceTransformWithLabels((m == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(m); of = np.zeros(Lb.max() + 1, int); of[Lb[ys, xs]] = lab[ys, xs]; s.near = of[Lb]; Di = cv2.distanceTransform(m, cv2.DIST_L2, 5); s.d = ((Di - D) * step).astype(np.float32); s.ring = cv2.GaussianBlur(ring[s.near].astype(np.float32), (0, 0), 2.); s.room = np.clip((s.ring / .62) ** 1.6 * .62, .035, .75); s.T = T
        # after a second the ridges of the splash have sunk into one low pool: spread the liquid inside the wet outline
        B = big[lab]; B[0] = False; sg = pool * scale / step; q = max(1, int(sg / 6)); lo = lambda a: cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA), (0, 0), sg / q), (n, n), interpolation=cv2.INTER_LINEAR); W = B.astype(np.float32); th = lo(T * W) / np.maximum(lo(W), 1e-3) * W; film = cv2.GaussianBlur(th, (0, 0), 2.) > stand; film &= B; film[0] = film[-1] = False; film[:, 0] = film[:, -1] = False; k = cv2.morphologyEx(film.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); nf, lf, sf, _ = cv2.connectedComponentsWithStats(k, connectivity=4); film = (sf[:, 4] * cell > .25)[lf] & (lf > 0); u = settle(film, step, lc); e = (u / (u + (.16 * scale) ** 2)) ** .5; s.h = (e * np.maximum(cv2.GaussianBlur(th, (0, 0), sg * .5), stand) * scale * height).astype(np.float32); s.m = film; s.film = film
        s.x = s.x + at[0]; s.y = s.y + at[1]
        if touch: tx, ty, ax, ay = touch; q = np.hypot(ax, ay); ax, ay = ax / q, ay / q; r = np.arange(0, 30, step); v = s.red(tx + ax * r, ty + ay * r); hit = r[np.argmax(v > 0)] if (v > 0).any() else 0.; s.x = s.x - ax * hit; s.y = s.y - ay * hit
        s.X, s.Y = (a.astype(np.float32) for a in np.meshgrid(s.x, s.y)); print('stain', n, 'pools', int(big.sum()), 'spots', n_ - 1 - int(big.sum()), 'film', s.h.max().round(3), 'm', flush=True)
    def at(s, M, x, y, out): u, v = (np.asarray(x) - s.x[0]) / s.step, (np.asarray(y) - s.y[0]) / s.step; o = S.remap(M, u, v, cv2.INTER_LINEAR, cv2.BORDER_REPLICATE); return np.where((u < 0) | (v < 0) | (u > len(s.x) - 1) | (v > len(s.y) - 1), out, o)
    def red(s, x, y): return s.at(s.d, x, y, -40.) / S.K + s.at(s.ring, x, y, 0.)
    def roomy(s, x, y): return s.at(s.room, x, y, .1)
    mesh = Film.mesh


class Flood(Film):
    """The drop has run all the way round him and stopped: a red lake with one dry island in it. Same interface as Stain."""
    def __init__(s, at, hole=1.2, out=15., height=.17, rag=.24, step=.022, seed=3, soak=.30, lc=1.84, gap=None):
        """hole, out: radius of the island and of the lake (m). gap = (compass angle, half width): a side where the red has not closed yet."""
        ax, ay = at; f3 = lambda X, Y, k, o, sd: F.fbm(np.stack([X, Y, np.full_like(X, .3)], -1).reshape(-1, 3).astype(np.float64), k, o, sd, .5).reshape(X.shape)
        def field(X, Y):
            r = np.hypot(X - ax, Y - ay); i = r - hole + rag * f3(X, Y, .85, 3, seed) + .10 * f3(X, Y, 3.2, 3, seed + 1); o = out - r + 2.6 * f3(X, Y, .11, 3, seed + 2) + .5 * f3(X, Y, .6, 3, seed + 3); v = np.minimum(i, o)
            if gap: a = (np.degrees(np.arctan2(Y - ay, X - ax)) - gap[0] + 180) % 360 - 180; v = np.minimum(v, np.radians(np.abs(a) - gap[1]) * r + .35 * f3(X, Y, .5, 3, seed + 4))
            return cv2.GaussianBlur(v.astype(np.float32), (0, 0), .075 / step)      # surface tension rounds every corner of the front
        Film.__init__(s, (ax - out - 3, ax + out + 3, ay - out - 3, ay + out + 3), step, field, height, lc=lc, pad=.2, power=.42); s.ring = np.full(s.d.shape, soak, np.float32); s.room = np.full(s.d.shape, .42, np.float32); s.film = s.m; print('flood', s.d.shape, 'thickest', float(s.h.max().round(3)), flush=True)
    at = Stain.at; red = Stain.red; roomy = Stain.roomy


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
