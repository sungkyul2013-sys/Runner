"""Earth that has been dug by a shell, not modelled. Photographed soils are wrapped round any surface at their true size, their real
relief is real geometry along the surface normal, and on top of that the ground is an aggregate: crumbs on lumps on clods, stones,
roots. Metres, z up."""
import bpy, os, sys, math, numpy as np, cv2
from mathutils import Matrix, Vector
from numba import njit, prange
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fields as F, sheet as S
from actor import G, nodes, mesh_obj
from scene2 import A, ss, rad
TEX = A + '/polyhaven/tex'
SIZE = dict(brown_mud_03=1.3, farm_soil=2.0, burned_ground_01=1.0, stony_dirt_path=2.2, brown_mud_rocks_01=1.3, dirt=2.0, excavated_soil_wall=2.0, brown_mud_dry=1.95, muddy_tracks=2.1, withered_grass=2.3)      # true width of the photographed patch


@njit(cache=True)
def _h(x, y, z, s):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) * 2246822519) & 0xffffffff; return (h ^ (h >> 13)) & 0xffffffff


@njit(parallel=True, fastmath=True, cache=True)
def worley(P, scale, seed):
    """For every point: distance to the nearest and second nearest seed (in cells) and the nearest one's own random number."""
    n = len(P); O = np.empty((n, 3), np.float32)
    for i in prange(n):
        x, y, z = P[i, 0] * scale, P[i, 1] * scale, P[i, 2] * scale; a, b, c = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); f1 = f2 = 1e9; w = 0
        for u in range(a - 1, a + 2):
            for v in range(b - 1, b + 2):
                for t in range(c - 1, c + 2):
                    h = _h(u, v, t, seed); d = (u + (h & 1023) / 1023. - x) ** 2 + (v + ((h >> 10) & 1023) / 1023. - y) ** 2 + (t + ((h >> 20) & 1023) / 1023. - z) ** 2
                    if d < f1: f2 = f1; f1 = d; w = h
                    elif d < f2: f2 = d
        O[i, 0] = math.sqrt(f1); O[i, 1] = math.sqrt(f2); O[i, 2] = (_h(w & 0xffff, w >> 16, 7, seed) & 0xffff) / 65535.
    return O


fbm = lambda P, wave, octv=4, seed=0, gain=.5: F.fbm(np.ascontiguousarray(np.asarray(P, np.float64).reshape(-1, 3)), 1. / wave, octv, seed, gain).astype(np.float32)
_G = {}


def relief(tex):
    """The photographed height, 0 at the median, about +-1 at its extremes."""
    if tex not in _G: I = cv2.imread(f'{TEX}/{tex}/Displacement.jpg', 0).astype(np.float32); I = cv2.resize(I, (2048, 2048), interpolation=cv2.INTER_AREA) if I.shape[0] > 2048 else I; a, m, b = np.percentile(I, [1, 50, 99]); _G[tex] = (I - m) / max(b - m, m - a, 1e-3)
    return _G[tex]


def wrap(I, u, v):
    h, w = I.shape; n = u.size; m = -(-n // 4096) * 4096; q = lambda a: np.pad(a.astype(np.float32), (0, m - n)).reshape(-1, 4096); return cv2.remap(I, q(np.mod(u * w, w)), q(np.mod((1 - np.mod(v, 1.)) * h, h)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).ravel()[:n]


def tri_w(N, k=5.): w = np.abs(N) ** k; return (w / np.maximum(w.sum(-1, keepdims=True), 1e-9)).astype(np.float32)


def tri(tex, P, W, size=None, off=0.):
    """The photographed relief seen from three sides; the shader below reads the pictures the same way."""
    I = relief(tex); s = size or SIZE[tex]; x, y, z = (P[:, i] / s + off for i in range(3)); return W[:, 0] * wrap(I, y, z) + W[:, 1] * wrap(I, x, z) + W[:, 2] * wrap(I, x, y)


LUMPS = ((.21, .036, .26), (.088, .0165, .42), (.036, .0074, .62), (.0145, .0032, .85), (.0062, .0014, .95))        # spacing, height, share of cells that hold a lump


def crumble(P, N, seed=0, lumps=LUMPS, k=1., least=0.):
    """An aggregate: lumps of every size pressed into one another. Returns the height along the normal, 0..1 inside a lump, a number per lump."""
    n = len(P); h = np.zeros(n, np.float32); rise = np.zeros(n, np.float32); own = np.zeros(n, np.float32); W = P + np.stack([fbm(P, .16, 3, seed + 60 + i) for i in range(3)], -1) * .020 + np.stack([fbm(P, .030, 2, seed + 70 + i) for i in range(3)], -1) * .0045; tot = 0.
    for i, (d, a, share) in enumerate(lumps):
        if d < least: break
        w = worley(np.ascontiguousarray(W.astype(np.float64)), 1. / d, seed + i * 7); f1, f2, r = w[:, 0], w[:, 1], w[:, 2]; r2 = np.mod(r * 7.13, 1.); rad_ = .36 + .42 * r2; on = r < share; q = np.clip(1 - (f1 / rad_) ** 2, 0, 1) * on; b = q ** .72 * (.40 + .80 * np.mod(r * 3.71, 1.)); crack = np.clip((f2 - f1) / .16, 0, 1); b = b * (.55 + .45 * crack); h += a * b; rise = np.maximum(rise * .72, b) if i else b; own = np.where(q > .02, r2, own)
    return h * k, np.clip(rise, 0, 1), own


def spade(P, along, seed=0, w=.185, h=.26):
    """A wall cut by hand: one flat facet per stroke, each a little deeper and a little differently tilted than the next."""
    t = P @ along; z = P[:, 2] + .035 * fbm(P, .8, 2, seed + 31); r = np.floor(z / h); f = lambda a, b, k: np.mod(np.sin(a * 127.1 + b * 311.7 + k * 74.7 + seed) * 43758.5453, 1.); q = t / w + f(r, 0., 1.) + .10 * fbm(P, .35, 2, seed + 33); c = np.floor(q); x, y = q - c - .5, z / h - r - .5; d = (f(r, c, 2.) - .5) * .020 + x * (f(r, c, 3.) - .5) * .034 + y * (.012 + .030 * f(r, c, 4.)); e = np.minimum(np.minimum(.5 - np.abs(x), (.5 - np.abs(y)) * h / w), .08) / .08; return (d * (.35 + .65 * e)).astype(np.float32)


def skin(P, N, seed=0, wall='brown_mud_rocks_01', top='burned_ground_01', amp=(.020, .011), mix=None, lumps=LUMPS, k=1., least=0., mid=1., cut=None, cuts=1., honest=False, lean=None, squash=None):
    """Give a smooth surface the body of earth. mix: 0 = freshly torn soil, 1 = the scorched old surface. Returns moved points and attributes."""
    Pt = P if squash is None else P * np.asarray(squash)      # a wall seen along its length: the photographs are drawn out that way, so the pebbles look round again
    W = tri_w(N if lean is None else N * lean / np.maximum(np.linalg.norm(N * lean, axis=1, keepdims=True), 1e-9)); n = len(P); mix = np.zeros(n, np.float32) if mix is None else mix; big = mid * (.050 * fbm(P, .75, 4, seed + 3) + .020 * np.abs(fbm(P, .26, 3, seed + 4))); h, rise, own = crumble(P, N, seed, lumps, 1., least); a, b = tri(wall, Pt, W), tri(top, Pt, W, off=.37); loose = np.clip(.62 + 1.15 * fbm(P, .55, 4, seed + 21, .55) + .55 * fbm(P, .12, 3, seed + 22), .10, 1.12); h = h * loose; rise = rise * (.35 + .65 * np.clip(loose, 0, 1)); m = np.clip(mix * 1.6 - .3 + .35 * (b - a) + .5 * fbm(P, .42, 3, seed + 8), 0, 1); m = m * m * (3 - 2 * m); d = big + h * k * (1 - .62 * m) + amp[0] * a * (1 - m) + amp[1] * b * m; ck = worley(np.ascontiguousarray((P + .02 * np.stack([fbm(P, .07, 3, seed + 80 + i) for i in range(3)], -1)).astype(np.float64)), 1. / .13, seed + 90); cr = np.clip(1 - (ck[:, 1] - ck[:, 0]) / .055, 0, 1) * np.clip(1.25 - 1.5 * loose, 0, 1) * (1 - m); d = d - .009 * mid * cr; d = d if cut is None else d + cuts * spade(P, cut, seed) * (1 - m) * np.clip(1.35 - 1.1 * loose, 0, 1); rise = np.where(cr > .05, rise * (1 - .8 * cr), rise + .16 * (1 - np.clip(loose, 0, 1))); 
    if honest: q = np.clip(1.5 * k * loose, 0, 1) * (1 - .6 * m); rise = 1 - (1 - np.clip(rise, 0, 1)) * q; own = .5 + (own - .5) * q      # a lump is shaded only as far as it really stands out
    return P + N * d[:, None], dict(p0=Pt, tw=W, mixed=m, rise=np.clip(rise, 0, 1), own=own.astype(np.float32))


def soil(name='earth', wall='brown_mud_rocks_01', top='burned_ground_01', tint=(1.12, .90, .70), toptint=(.62, .56, .50), bump=.55, amp=(.020, .011), wet=1., dust=1., gain=1., crisp=0.):
    """Dry earth scatters light in all directions and hardly shines; only where water stands does it darken and gleam."""
    m, t, out = nodes(name); g = G(t); p0 = g.attr('p0').outputs['Vector']; tw = g.attr('tw').outputs['Vector']; X, W = g.new('SeparateXYZ'), g.new('SeparateXYZ'); g.set(X, 0, p0); g.set(W, 0, tw)
    def pic(tex, k, data, off=0.):
        s_ = SIZE[tex]; acc = None
        for i, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
            cb = g.new('CombineXYZ'); g.set(cb, 0, g.m('ADD', g.m('DIVIDE', X.outputs[a], s_), off)); g.set(cb, 1, g.m('ADD', g.m('DIVIDE', X.outputs[b], s_), off)); n = g.img(f'{TEX}/{tex}/{k}.jpg', data, 'Linear', 'REPEAT', cb.outputs[0]); v = g.new('VectorMath', {'operation': 'SCALE'}); g.set(v, 0, n.outputs[0]); g.set(v, 'Scale', W.outputs[i])
            if acc is None: acc = v.outputs[0]
            else: q = g.new('VectorMath', {'operation': 'ADD'}); g.set(q, 0, acc); g.set(q, 1, v.outputs[0]); acc = q.outputs[0]
        return acc
    def slope(tex, off=0.):
        s_ = SIZE[tex]; acc = None
        for i, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
            cb = g.new('CombineXYZ'); g.set(cb, 0, g.m('ADD', g.m('DIVIDE', X.outputs[a], s_), off)); g.set(cb, 1, g.m('ADD', g.m('DIVIDE', X.outputs[b], s_), off)); n = g.img(f'{TEX}/{tex}/nor_gl.jpg', True, 'Linear', 'REPEAT', cb.outputs[0]); q = g.new('SeparateColor'); g.set(q, 0, n.outputs[0]); v = g.new('CombineXYZ'); g.set(v, a, g.m('MULTIPLY', g.m('SUBTRACT', q.outputs[0], .5), g.m('MULTIPLY', W.outputs[i], 2.))); g.set(v, b, g.m('MULTIPLY', g.m('SUBTRACT', q.outputs[1], .5), g.m('MULTIPLY', W.outputs[i], 2.)))
            if acc is None: acc = v.outputs[0]
            else: q = g.new('VectorMath', {'operation': 'ADD'}); g.set(q, 0, acc); g.set(q, 1, v.outputs[0]); acc = q.outputs[0]
        return acc
    def bw(c): b = g.new('RGBToBW'); g.set(b, 0, c); return b.outputs[0]
    def nz(wave, det=5., rough=.6, off=0.): v = g.new('VectorMath', {'operation': 'ADD'}); g.set(v, 0, p0); v.inputs[1].default_value = (off, off * .7, off * .3); n = g.new('TexNoise', Scale=1. / wave, Detail=det, Roughness=rough); g.set(n, 'Vector', v.outputs[0]); return n.outputs[0]
    mixed, rise, own, humus, damp, soot = (g.attr(k).outputs['Fac'] for k in ('mixed', 'rise', 'own', 'humus', 'damp', 'soot')); a, b = pic(wall, 'Diffuse', False), pic(top, 'Diffuse', False, .37); ha, hb = bw(pic(wall, 'Displacement', True)), bw(pic(top, 'Displacement', True, .37)); n1, n2, n3 = nz(1.1), nz(.17, 6., .65, 4.), nz(.012, 3., .6, 9.)
    c4 = lambda *v: (*[float(q) * gain for q in v], 1); c1 = lambda *v: (*map(float, v), 1)
    # subsoil: weathered granite, ochre to umber; every lump a shade of its own
    A_ = g.mix(1., a, c4(*tint), 'MULTIPLY'); lum = bw(A_); ochre = g.mix(g.ramp(lum, .02, .26), c4(.060, .040, .024), c4(.330, .232, .138)); A_ = g.mix(g.m('MULTIPLY', g.ramp(n1, .30, .70), .70), A_, ochre); A_ = g.mix(humus, A_, g.mix(1., A_, c1(.40, .355, .32), 'MULTIPLY')); B_ = g.mix(1., b, c4(*toptint), 'MULTIPLY'); c = g.mix(mixed, A_, B_)
    c = g.mix(1., c, g.mix(own, c1(.72, .70, .68), c1(1.24, 1.22, 1.18)), 'MULTIPLY'); c = g.mix(1., c, g.mix(g.ramp(rise, .02, .55), c1(.42, .39, .37), c1(1.08, 1.08, 1.08)), 'MULTIPLY'); c = g.mix(1., c, g.mix(n2, c1(.78, .77, .76), c1(1.22, 1.22, 1.21)), 'MULTIPLY')
    if crisp: ao = g.mix(mixed, pic(wall, 'AO', True), pic(top, 'AO', True, .37)); c = g.mix(.80, c, g.mix(1., ao, (.38, .36, .34, 1), 'LIGHTEN'), 'MULTIPLY')
    # quartz and mica grains, dust lying on whatever faces the sky
    c = g.mix(g.m('MULTIPLY', g.ramp(n3, .665, .70), .55), c, c4(.42, .36, .28)); geo = g.new('NewGeometry'); up = g.new('SeparateXYZ'); g.set(up, 0, geo.outputs['Normal']); c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', g.ramp(up.outputs[2], .35, .98), g.ramp(g.m('ADD', n2, g.m('MULTIPLY', rise, .4)), .42, .92)), .34 * dust), c, c4(.300, .232, .160))
    c = g.mix(g.m('MULTIPLY', soot, .62), c, c1(.020, .018, .017)); w = g.ramp(g.m('ADD', g.m('MULTIPLY', damp, wet), g.m('MULTIPLY', g.m('SUBTRACT', n1, .5), .45)), .30, .95); c = g.mix(w, c, g.mix(1., c, c1(.36, .32, .29), 'MULTIPLY'))
    bp = g.new('Bump', Distance=1., Strength=bump); g.set(bp, 'Height', g.m('ADD', g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', ha, g.m('SUBTRACT', 1., mixed)), 2.2 * amp[0]), g.m('MULTIPLY', g.m('MULTIPLY', hb, mixed), 2.2 * amp[1])), g.m('MULTIPLY', n3, .0022))); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Diffuse Roughness', 1.) if 'Diffuse Roughness' in p.inputs else None; g.set(p, 'Roughness', g.m('SUBTRACT', .97, g.m('MULTIPLY', w, .60))); g.set(p, 'Specular IOR Level', g.m('ADD', .10, g.m('MULTIPLY', w, .34))); 
    if crisp:
        mx = g.new('Mix', {'data_type': 'VECTOR'}); g.set(mx, 0, mixed); mx.inputs[4], mx.inputs[5]; t.links.new(slope(wall), mx.inputs[4]); t.links.new(slope(top, .37), mx.inputs[5]); sc = g.new('VectorMath', {'operation': 'SCALE'}); g.set(sc, 0, mx.outputs[1]); g.set(sc, 'Scale', crisp); ad = g.new('VectorMath', {'operation': 'ADD'}); g.set(ad, 0, geo.outputs['Normal']); g.set(ad, 1, sc.outputs[0]); no = g.new('VectorMath', {'operation': 'NORMALIZE'}); g.set(no, 0, ad.outputs[0]); g.set(bp, 'Normal', no.outputs[0])
    g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def attach(o, at, keep=None):
    """Per-vertex attributes for the shader; names the material asks for and nobody gave are zero."""
    me = o.data; n = len(me.vertices)
    for k in ('p0', 'tw'): a = me.attributes.new(k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', (at[k] if keep is None else at[k][keep]).astype(np.float32).ravel())
    for k in ('mixed', 'rise', 'own', 'humus', 'damp', 'soot'):
        v = at.get(k); v = np.zeros(n, np.float32) if v is None else (v if keep is None else v[keep]); a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype(np.float32))


# ---- loose things ---------------------------------------------------------------------------------------------------

def lump(seed, size, level, mat, name='lump', **kw):
    """A clod of the same earth. It is crumbly all the way down because it is built of crumbs."""
    from props import ico; r = np.random.default_rng(seed); V, T = ico(level); n = r.normal(0, 1, (11, 3)); n /= np.linalg.norm(n, axis=1)[:, None]; d = r.uniform(.66, 1.0, 11); c = V @ n.T; q = np.minimum(np.where(c > .06, d / np.maximum(c, .06), 9.).min(1), 1.2); q = q * (1 + .20 * fbm(V, .9, 3, seed)); P = V * q[:, None] * np.r_[1, r.uniform(.62, .95, 2)] * size * .5; P = P * (1 + 0.); o = mesh_obj('tmp', P, T, mat); N = np.empty(len(P) * 3, np.float32); o.data.vertices.foreach_get('normal', N); N = N.reshape(-1, 3).astype(np.float64); bpy.data.objects.remove(o); k = size / .16; e = size * math.pi / 2 / 2 ** level * 1.6; off = r.uniform(-9, 9, 3); Q, at = skin(P + off, N, seed, lumps=[(a, b * min(1., 1.4 * size / (a * 2.2)), s) for a, b, s in LUMPS if a < size * .62], amp=(.020 * min(1, k), .011 * min(1, k)), least=e, mid=.45 * min(1, k), **kw); o = mesh_obj(name, Q - off, T, mat); attach(o, at); return o


def strew(kinds, P, N, size, seed=0, sink=.28, tilt=1., name='strewn'):
    """Thousands of copies through one instancer per kind. size: metres; kinds: objects of unit size 1 (scaled) as (object, its width)."""
    r = np.random.default_rng(seed); n = len(P); which = r.integers(len(kinds), size=n); a = r.normal(0, 1, (n, 3)); u = N * (1 - tilt) + a / np.linalg.norm(a, axis=1)[:, None] * tilt; u /= np.linalg.norm(u, axis=1)[:, None]; b = np.cross(u, r.normal(0, 1, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; c = np.cross(u, b); C = P + N * (size * (.5 - sink))[:, None]
    for i, (o, w) in enumerate(kinds):
        k = np.nonzero(which == i)[0]
        if not len(k): o.hide_render = True; continue
        h = (size[k] / w / 2)[:, None]; V = np.stack([C[k] - b[k] * h - c[k] * h, C[k] + b[k] * h - c[k] * h, C[k] + b[k] * h + c[k] * h, C[k] - b[k] * h + c[k] * h], 1).reshape(-1, 3); par = mesh_obj(f'{name}{i}', V, np.arange(len(k) * 4).reshape(-1, 4), None, smooth=False); o.parent = par; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix(); par.instance_type = 'FACES'; par.use_instance_faces_scale = True; par.instance_faces_scale = 1.; par.show_instancer_for_render = False


def roots(P, N, seed=0, mat=None, length=(.05, .38), radius=(.0004, .0036), fork=.55):
    """Torn roots hanging out of the upper earth."""
    r = np.random.default_rng(seed); C, R = [], []
    def grow(p, d, L, w, lvl):
        m = max(6, int(L / .012)); q = [p]; v = d / np.linalg.norm(d); cur = r.normal(0, 1, 3)
        for i in range(m - 1): cur = .82 * cur + .57 * r.normal(0, 1, 3); v = v + cur * .16 + np.array([0, 0, -.055 * (1 + 2 * i / m)]); v /= np.linalg.norm(v); q.append(q[-1] + v * L / m)
        q = np.array(q); u = np.linspace(0, 1, m); C.append(q); R.append(np.maximum(w * (1 - u) ** .7 * (1 + .18 * np.sin(u * 23 + r.uniform(0, 6))), .00018))
        if lvl < 3:
            for _ in range(r.poisson(fork * L / .06)): i = int(r.uniform(.15, .9) * m); e = v * .4 + r.normal(0, 1, 3); grow(q[min(i, m - 1)], e, L * r.uniform(.2, .55), w * (1 - u[min(i, m - 1)]) ** .7 * r.uniform(.3, .6) + .0001, lvl + 1)
    for p, n in zip(P, N): L = np.exp(r.uniform(np.log(length[0]), np.log(length[1]))); w = np.exp(r.uniform(np.log(radius[0]), np.log(radius[1]))) * (L / length[1]) ** .3; grow(p - n * .012, n * .9 + r.normal(0, .45, 3) + [0, 0, -.15], L, w, 1)
    if mat is None: mat, t, out = nodes('root'); g = G(t); tc = g.new('TexCoord'); nn = g.new('TexNoise', Scale=90., Detail=4.); g.set(nn, 'Vector', tc.outputs['Object']); p_ = g.new('BsdfPrincipled', Roughness=.85); g.set(p_, 'Base Color', g.mix(nn.outputs[0], (.050, .032, .020, 1), (.225, .160, .100, 1))); g.set(p_, 'Specular IOR Level', .2); t.links.new(p_.outputs[0], out.inputs[0])
    cu = bpy.data.hair_curves.new('roots'); cu.add_curves([len(c) for c in C]); cu.position_data.foreach_set('vector', np.concatenate(C).astype(np.float32).ravel()); a = cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(R).astype(np.float32)); cu.materials.append(mat); o = bpy.data.objects.new('roots', cu); bpy.context.scene.collection.objects.link(o); return o


def stones(ids=('namaqualand_stones_01', 'rock_07', 'rock_09', 'stone_01'), tone=(.62, .55, .47), dirt=.62):
    """Photoscanned stones, each cut loose, centred and given back as (object, width). Earth clings to them."""
    from scene3 import prop; out = []
    for i in ids:
        E, L = prop(i, Matrix()); bpy.context.view_layer.update()
        for o in L:
            if o.type != 'MESH': continue
            me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); M = np.array(o.matrix_world); V = V @ M[:3, :3].T; c = (V.min(0) + V.max(0)) / 2; V = V - c; me.vertices.foreach_set('co', V.ravel()); me.update(); o.parent = None; o.matrix_world = Matrix(); o.matrix_basis = Matrix(); w = float(np.sort(np.ptp(V, axis=0))[1:].mean()); out.append((o, w))
            for m in me.materials:
                if not m or m.get('earthy'): continue
                g = G(m.node_tree)
                for q in [q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED']:
                    if not q.inputs['Base Color'].is_linked: continue
                    l = q.inputs['Base Color'].links[0].from_socket; tc = g.new('TexCoord'); nn = g.new('TexNoise', Scale=2.6 / w, Detail=7., Roughness=.68); g.set(nn, 'Vector', tc.outputs['Object']); b = g.new('RGBToBW'); g.set(b, 0, l); c_ = g.mix(1., l, (*tone, 1), 'MULTIPLY'); c_ = g.mix(g.m('MULTIPLY', g.ramp(g.m('SUBTRACT', nn.outputs[0], g.m('MULTIPLY', b.outputs[0], .30)), .30, .56), dirt), c_, (.128, .090, .056, 1)); g.set(q, 'Base Color', c_); g.set(q, 'Roughness', .92); g.set(q, 'Specular IOR Level', .16)
                m['earthy'] = 1
    return out
