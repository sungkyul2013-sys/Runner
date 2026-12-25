"""Visitors to the letter world: a pencil sharpened with a knife, clods of trench earth, standing fibres,
and a sky of paper with two men behind it. Letter-world sizes: one millimetre of the real thing = sheet.K metres."""
import bpy, os, sys, math, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S, fields as F
from actor import G, nodes, mesh_obj, set_attr

A = '/tmp/claude-0/s/673020358756/scratchpad/assets'; TEX = A + '/polyhaven/tex'
ss, rad = S.ss, math.radians


def fbm(P, wave, octaves=4, seed=0, gain=.5): P = np.asarray(P, np.float64); return F.fbm(np.ascontiguousarray(P.reshape(-1, 3)), 1. / wave, octaves, seed, gain).reshape(P.shape[:-1])


# ---- the pencil ----------------------------------------------------------------------------------------------------

def pencil_shape(seed=4, length=34., nt=900, ns=2200, lead=1.05, flat=3.45):
    """Every surface is found the way a knife finds it: planes cut from a lacquered hexagon of cedar with a lead in the middle.
    Returns points (mm, tip at the origin, body along +z), quads and what the knife exposed at each point."""
    r = np.random.default_rng(seed); th = np.linspace(0, 2 * np.pi, nt, endpoint=False); s = np.r_[np.linspace(0, 11.5, int(ns * .74), endpoint=False), np.linspace(11.5, length, ns - int(ns * .74))]; T, Z = np.meshgrid(th, s)
    q = np.mod(T + np.pi / 6, np.pi / 3) - np.pi / 6; hexa = flat / np.cos(q); hexa = -.10 * np.log(np.exp(-hexa / .10) + math.exp(-3.86 / .10))         # rounded corners
    cut = np.full(T.shape, 99.); which = np.zeros(T.shape, int)
    def plane(phi, r0, al, k, bow=0.):
        nonlocal cut, which
        c = np.cos(T - phi); d = np.where(c > .08, (r0 + np.maximum(Z, 0) * math.tan(rad(al)) + bow * np.sin(np.clip(Z / 9., 0, 1) * np.pi)) / np.maximum(c, .08), 99.); m = d < cut; cut = np.where(m, d, cut); which = np.where(m, k, which)
    n = 9; [plane(2 * np.pi * i / n + r.normal(0, .16), .62 + r.normal(0, .10), 16.5 + r.normal(0, 1.7), i + 1, r.normal(-.10, .10)) for i in range(n)]
    n = 7; [plane(2 * np.pi * i / n + .3 + r.normal(0, .22), .40 + r.normal(0, .07), 21. + r.normal(0, 2.0), i + 20) for i in range(n)]
    R = np.minimum(hexa, cut); P0 = np.stack([R * np.cos(T), R * np.sin(T), Z], -1)
    # lacquer chips away along the knife's edge; cedar tears in long thin steps; lead takes fine scratches
    edge = cut - hexa; chip = .16 + .34 * np.clip(fbm(P0 * [1, 1, .55], .85, 4, 3), -1, 1) + .10 * fbm(P0, .22, 3, 5); lac = ss(-.012, .012, edge - np.maximum(chip, .015)); R = R + .055 * lac; isl = ss(.03, -.03, R - lead)
    # cedar: growth layers half a millimetre to a millimetre apart that run along the pencil, hard dark lines standing a hair proud; straight silky fibre; a few slivers lifted by the blade; faint chatter across each cut
    wood = (1 - isl) * (1 - lac); rc = P0[..., 0] * .83 + P0[..., 1] * .56 + .16 * fbm(P0 * [.5, .5, .022], 1.6, 3, 21) + .030 * fbm(P0 * [1, 1, .03], .30, 3, 22); wdt = 1. + .30 * fbm(P0 * [.25, .25, .004], 1.2, 2, 23); ph = np.mod(rc / (.78 * wdt) + 40., 1.); late = ss(.52, .90, ph) * ss(1., .955, ph)
    fib = fbm(P0 * [1, 1, .011], .070, 4, 7); sl = fbm(P0 * [1, 1, .035], .42, 3, 9); lift = ss(.60, .68, sl) * (.55 + .45 * fbm(P0 * [1, 1, .02], .11, 2, 10)); chat = np.sin((Z * 1.0 + .35 * np.cos(T * 3 + which)) * 2 * np.pi / (.55 + .10 * ((which * 37 % 11) / 11.))) * (.4 + .6 * np.clip(fbm(P0, 2.2, 2, 24) + .3, 0, 1))
    R = R + wood * (.0075 * fib + .012 * late + .014 * lift + .0022 * chat); R = R + isl * (.0040 * fbm(P0 * [1, 1, .05], .055, 3, 11) + .0055 * fbm(P0 * [1, 1, .5], .42, 3, 12)) + lac * (.006 * fbm(P0, .5, 3, 14) - .05 * ss(.52, .70, fbm(P0, 1.6, 4, 15)))
    # the point is worn to a slanted flat by writing
    w = .30 + .42 * (R * np.cos(T - 2.2)) + .03 * fbm(P0, .16, 3, 17); Zz = np.maximum(Z, w * (R < 1.4) + Z * (R >= 1.4)); P = np.stack([R * np.cos(T), R * np.sin(T), Zz], -1); k = 12; cap = [P[0] * [1 - i / k, 1 - i / k, 1] for i in range(1, k + 1)]; C = np.array(cap); C[..., 2] = .30 + .42 * (C[..., 0] * math.cos(2.2) + C[..., 1] * math.sin(2.2)) + .012 * fbm(C, .10, 3, 18); P = np.concatenate([C[::-1], P]); ex = lambda a, v: np.concatenate([np.full((k, nt), v), a])
    ny = len(P); i = np.arange(ny * nt).reshape(ny, nt); j = np.roll(i, -1, 1); Q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); P[..., 2] -= P[..., 2].min(); return P.reshape(-1, 3), Q, dict(lead=ex(ss(.02, -.02, R - lead), 1.).ravel(), lac=ex(lac, 0.).ravel(), facet=ex((which * 7919 % 97) / 97., 0.).ravel(), up=ex(Z, 0.).ravel(), wear=ex(np.clip(edge, 0, 3), 0.).ravel(), late=ex(late, 0.).ravel(), sliver=ex(lift * wood, 0.).ravel())


def pencil_material(wet=1.4):
    """Lacquer, cedar and graphite in one solid, separated where the knife went through them."""
    m, t, out = nodes('pencil'); g = G(t); at = lambda n: g.attr(n).outputs['Fac']; po = g.attr('own').outputs['Vector']; lead, lac, up, facet, wear = (at(k) for k in ('lead', 'lac', 'up', 'facet', 'wear'))
    def st(v): q = g.new('VectorMath', {'operation': 'MULTIPLY'}); g.set(q, 0, po); q.inputs[1].default_value = v; return q.outputs[0]
    def noise(v, scale, det=6., rough=.6): n = g.new('TexNoise', Scale=scale, Detail=det, Roughness=rough); g.set(n, 'Vector', st(v)); return n.outputs[0]
    grain = noise((1, 1, .010), 13.); pore = noise((1, 1, .030), 30., 3.); fine = noise((1, 1, 1), 30., 5.); big = noise((1, 1, .4), .7, 5.); late, sliver = at('late'), at('sliver'); band = noise((.8, .8, .010), .9, 2.)
    ced = g.mix(g.ramp(band, .35, .65), (.545, .300, .158, 1), (.640, .392, .222, 1)); ced = g.mix(g.m('MULTIPLY', late, .62), ced, (.300, .128, .056, 1)); ced = g.mix(g.m('MULTIPLY', g.ramp(grain, .42, .70), .30), ced, (.385, .185, .088, 1)); ced = g.mix(g.m('MULTIPLY', g.ramp(pore, .63, .74), .42), ced, (.215, .090, .042, 1)); ced = g.mix(g.m('MULTIPLY', facet, .12), ced, (.70, .47, .29, 1)); ced = g.mix(g.m('MULTIPLY', sliver, .35), ced, (.74, .53, .35, 1)); dirt = g.m('MULTIPLY', g.ramp(big, .48, .70), .34); ced = g.mix(dirt, ced, (.20, .135, .090, 1)); near = g.ramp(up, 6.0, 2.7); ced = g.mix(g.m('MULTIPLY', near, g.m('ADD', .20, g.m('MULTIPLY', g.ramp(noise((1, 1, .06), 11., 4.), .42, .66), .50))), ced, (.062, .055, .052, 1))
    lq = g.mix(g.ramp(big, .3, .7), (.0075, .036, .025, 1), (.0135, .056, .037, 1)); sc = noise((1, 1, .05), 5.5, 8., .75); lq = g.mix(g.m('MULTIPLY', g.ramp(sc, .60, .70), .55), lq, (.085, .115, .085, 1)); lq = g.mix(g.m('MULTIPLY', g.ramp(wear, .75, .05), .5), lq, (.10, .085, .055, 1))
    gr = g.mix(g.ramp(noise((1, 1, .05), 14.), .35, .7), (.030, .030, .033, 1), (.062, .062, .067, 1)); col = g.mix(lac, ced, lq); col = g.mix(lead, col, gr)
    ro = g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', 1., lac), g.m('SUBTRACT', .60, g.m('MULTIPLY', late, .14))), g.m('MULTIPLY', lac, g.ramp(sc, .45, .72, .16, .46))); dry = g.ramp(noise((1, 1, 1), 7.), .35, .65, .34, .52); wt = g.m('MULTIPLY', g.ramp(g.m('ADD', up, g.m('MULTIPLY', g.m('SUBTRACT', big, .5), 1.6)), wet, wet - .5), .9); lr = g.m('ADD', g.m('MULTIPLY', dry, g.m('SUBTRACT', 1., wt)), g.m('MULTIPLY', wt, .10)); ro = g.m('ADD', g.m('MULTIPLY', ro, g.m('SUBTRACT', 1., lead)), g.m('MULTIPLY', lead, lr))
    p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', col); g.set(p, 'Roughness', ro); g.set(p, 'Metallic', g.m('MULTIPLY', lead, .62)); h = g.m('ADD', g.m('MULTIPLY', grain, g.m('MULTIPLY', g.m('SUBTRACT', 1., lac), g.m('SUBTRACT', 1., g.m('MULTIPLY', lead, .55)))), g.m('MULTIPLY', fine, .07)); b = g.new('Bump', Distance=.014 * S.K, Strength=.6); g.set(b, 'Height', h); g.set(p, 'Normal', b.outputs[0]); g.set(p, 'Subsurface Weight', g.m('MULTIPLY', g.m('MULTIPLY', g.m('SUBTRACT', 1., lead), g.m('SUBTRACT', 1., lac)), .25)); g.set(p, 'Specular IOR Level', .42); g.set(p, 'Subsurface Radius', (.20 * S.K, .09 * S.K, .045 * S.K)); g.set(p, 'Subsurface Scale', 1.); g.set(p, 'Coat Weight', g.m('MULTIPLY', lac, .5)); g.set(p, 'Coat Roughness', .12); t.links.new(p.outputs[0], out.inputs[0]); return m


def pencil(tip, lean=52., tilt=38., roll=0., k=S.K, name='pencil', **kw):
    """Stand the pencil on its point. lean: compass direction the body leans to (0 = +x); tilt: degrees from upright."""
    P, Q, a = pencil_shape(**kw); o = mesh_obj(name, P * k, Q, pencil_material()); [set_attr(o, n, v) for n, v in a.items()]; q = o.data.attributes.new('own', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', P.astype(np.float32).ravel()); M = Matrix.Translation(Vector(tip)) @ Matrix.Rotation(rad(lean), 4, 'Z') @ Matrix.Rotation(rad(tilt), 4, 'Y') @ Matrix.Rotation(rad(roll), 4, 'Z'); B = np.array(M); W = P * k @ B[:3, :3].T + B[:3, 3]; M = Matrix.Translation((0, 0, float(tip[2] - W[:, 2].min()))) @ M; o.matrix_world = M; return o


# ---- earth ---------------------------------------------------------------------------------------------------------

def soil(name='soil', tex='brown_mud_03', size=1.6, tone=(1., .92, .84), dark=.55, wet=.0, disp=.05):
    """Photographed earth wrapped around any shape from three sides."""
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); mp = g.new('Mapping'); g.set(mp, 'Vector', tc.outputs['Object']); mp.inputs['Scale'].default_value = (1 / size,) * 3
    def im(k, data):
        n = g.img(f'{TEX}/{tex}/{k}.jpg', data, 'Linear', 'REPEAT', mp.outputs[0]); n.projection = 'BOX'; n.projection_blend = .35; return n.outputs[0]
    d = im('Diffuse', False); h = im('Displacement', True); r = im('Rough', True); n = g.new('TexNoise', Scale=.9 / size, Detail=6., Roughness=.65); g.set(n, 'Vector', tc.outputs['Object']); c = g.mix(1., d, (*[dark * q for q in tone], 1), 'MULTIPLY'); c = g.mix(g.m('MULTIPLY', g.ramp(n.outputs[0], .40, .66), .5), c, (.16, .115, .075, 1), 'MULTIPLY'); c = g.mix(g.m('MULTIPLY', g.ramp(h, .55, .85), .25), c, (.30, .235, .165, 1)); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('MULTIPLY', r, 1. - .55 * wet)); g.set(p, 'Specular IOR Level', .35); b = g.new('Bump', Distance=disp * size, Strength=.9); g.set(b, 'Height', h); g.set(p, 'Normal', b.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def ico(level):
    from mathutils import Matrix as Mx; import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=level, radius=1.); V = np.array([v.co for v in b.verts]); T = np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); return V, T


def clod(seed, level=6, planes=14):
    """A lump torn out of the ground: broken along flat faces, crumbly on every one of them."""
    r = np.random.default_rng(seed); V, T = ico(level); n = r.normal(0, 1, (planes, 3)); n /= np.linalg.norm(n, axis=1)[:, None]; d = r.uniform(.62, 1.02, planes); c = V @ n.T; q = np.where(c > .06, d / np.maximum(c, .06), 9.).min(1); q = np.minimum(q, 1.25); q = q + .115 * fbm(V * q[:, None], .75, 5, seed) + .050 * fbm(V * q[:, None], .22, 5, seed + 1) + .020 * np.abs(fbm(V * q[:, None], .07, 4, seed + 2)); P = V * q[:, None] * np.r_[1, r.uniform(.62, .92, 2)]; return P, T


class Earth:
    """Falling earth: a handful of lumps, seen again and again at every size and angle."""
    def __init__(s, mat, seed=3, kinds=5): s.big = [clod(seed + i, 6) for i in range(kinds)]; s.sml = [clod(seed + 40 + i, 3, 10) for i in range(7)]; s.mat = mat; s.r = np.random.default_rng(seed); s.data = {}
    def mesh(s, small, i):
        k = (small, i)
        if k not in s.data: P, T = (s.sml if small else s.big)[i]; o = mesh_obj(f'lump{int(small)}_{i}', P, T, s.mat); bpy.context.scene.collection.objects.unlink(o); s.data[k] = o.data
        return s.data[k]
    def put(s, at, size, rot=None, kind=None):
        small = size < .16; L = s.sml if small else s.big; i = int(s.r.integers(len(L))) if kind is None else kind; o = bpy.data.objects.new('lump', s.mesh(small, i)); e = s.r.uniform(0, 6.28, 3) if rot is None else rot; o.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(e[0], 4, 'Z') @ Matrix.Rotation(e[1], 4, 'X') @ Matrix.Rotation(e[2], 4, 'Y') @ Matrix.Scale(size, 4); bpy.context.scene.collection.objects.link(o); return o
    def grains(s, P, size, streak=None, name='grains'):
        """Thousands of crumbs in one mesh. streak: velocity * shutter, so that fast grains smear as they do on film."""
        V, T = ico(1); n = len(P); r = s.r; q = V[None] * r.uniform(.6, 1.2, (n, len(V), 1)) * (size[:, None, None] * r.uniform(.6, 1.2, (n, 1, 3))); a = r.uniform(0, 6.28, n); c, d = np.cos(a), np.sin(a); q = np.stack([q[..., 0] * c[:, None] - q[..., 1] * d[:, None], q[..., 0] * d[:, None] + q[..., 1] * c[:, None], q[..., 2]], -1)
        if streak is not None: u = streak / np.maximum(np.linalg.norm(streak, axis=1), 1e-9)[:, None]; q = q + np.sign((q * u[:, None]).sum(-1))[..., None] * streak[:, None] * .5
        return mesh_obj(name, (q + P[:, None]).reshape(-1, 3), (T[None] + len(V) * np.arange(n)[:, None, None]).reshape(-1, 3), s.mat, smooth=False)


# ---- fibres that stand up like a field -------------------------------------------------------------------------------

def reeds(sh, rng, n, eye, arc, r0, r1, height=(1.05, .22), radius=.0065, wind=(.35, 0.), far=26., clear=(), m=9, k='a', ears=False):
    """Fibres of the paper standing on end. arc: heading and half angle. wind: lean and its compass direction (radians); clear: (x, y, r) spots trodden flat."""
    u = rng.random(n); r = r0 * np.sqrt(np.expm1(u * np.log1p((r1 / r0) ** 2))); a = arc[0] + rng.uniform(-arc[1], arc[1], n); x, y = eye[0] + r * np.cos(a), eye[1] + r * np.sin(a); keep = np.ones(n, bool)
    for cx, cy, cr in clear: keep &= np.hypot(x - cx, y - cy) > cr * rng.uniform(.7, 1.15, n)
    x, y, r = x[keep], y[keep], r[keep]; n = len(x); P0 = np.stack([x, y, np.zeros(n)], -1); patch = fbm(P0, 9., 3, 4); H = np.clip(rng.normal(height[0], height[1], n) * (1 + .28 * patch), .25, 1.9); t = np.linspace(0, 1, m); gust = fbm(P0 + [13., 7., 0], 7., 3, 8); L = np.clip(rng.normal(wind[0], .16, n) + .55 * gust, -.3, 1.25); d = wind[1] + rng.normal(0, .55, n) + .5 * fbm(P0, 15., 2, 9); el = np.pi / 2 - L[:, None] * t[None] ** 1.25 * 1.15 - rng.normal(0, .10, n)[:, None]; dd = d[:, None] + rng.normal(0, .35, n)[:, None] * t; st = (H / (m - 1))[:, None]; dx, dy, dz = np.cos(el) * np.cos(dd) * st, np.cos(el) * np.sin(dd) * st, np.sin(el) * st; z = sh.z(x, y, k) - .02; P = np.stack([x[:, None] + np.cumsum(dx, 1), y[:, None] + np.cumsum(dy, 1), z[:, None] + np.cumsum(dz, 1)], -1); wide = np.maximum(1., r / far); R = radius * np.exp(rng.normal(0, .35, n)) * wide; tp = np.interp(t, [0, .3, .8, 1], [1.05, 1., .62, .16]) if not ears else np.interp(t, [0, .55, .70, .80, .93, 1], [.75, .62, 1.0, 2.7, 2.2, .25]); ink = np.repeat(ss(-.10, .05, sh.ink(x, y))[:, None], m, 1); return P, R[:, None] * tp[None], rng.random(n), ink


# ---- the sky is the other half of the letter --------------------------------------------------------------------------

def silhouettes(width=2400, height=1100, seed=2):
    """Two soldiers in profile, heads bent towards each other over the page. Returns coverage 0..1 (a hard shadow; blur it with distance)."""
    import json, cv2, body, acts; P = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); M = np.zeros((height, width), np.uint8); return p, M


def veil_image(path, mask, sh, glow=(.5, .46), spread=.30, blur=14., tint=(1., .86, .62), dark=(.10, .085, .070), size=None):
    """What one sees from inside: daylight through pulp, with the shadow of whatever stands behind it."""
    import cv2; h, w = mask.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); q = np.hypot((X / w - glow[0]), (Y / h - glow[1]) * h / w); light = .28 + .95 * np.exp(-(q / spread) ** 2); t = sh.tile('a')[0]; f = cv2.resize(t, (int(w * .8), int(w * .8)), interpolation=cv2.INTER_AREA); f = np.tile(f, (2, 2))[:h, :w]; f = (f - f.mean()) / f.std(); cl = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (h // 12, w // 12)).astype(np.float32), (0, 0), 2.); cl = cv2.resize(cl / cl.std(), (w, h), interpolation=cv2.INTER_CUBIC); m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), blur); m2 = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), blur * 4); m = .72 * m + .28 * m2; I = light * (1 + .055 * f + .10 * cl); a = np.array(tint, np.float32); b = np.array(dark, np.float32); out = I[..., None] * (a * (1 - m[..., None]) + b * m[..., None]); cv2.imwrite(path, out[..., ::-1].astype(np.float32)); return out


if __name__ == '__main__':
    P, Q, a = pencil_shape(nt=300, ns=700); print(len(P), P.min(0).round(2), P.max(0).round(2), {k: (round(float(v.min()), 2), round(float(v.max()), 2), round(float(v.mean()), 3)) for k, v in a.items()})
