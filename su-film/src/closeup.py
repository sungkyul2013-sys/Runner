"""Close-ups at true size: the letter in real (photoscanned) hands, with the sleeves of the uniform. Metres; the letter lies in its own
frame (origin = the last full stop, x right, y up the page, z out of the paper) until `Page` bends it and puts it into the world."""
import bpy, os, sys, math, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree
import sheet as S, scanhand as H
from actor import mesh_obj, set_co, set_attr, Z
R0 = H.R0; nrm = H.nrm; ss = H.ss; rad = math.radians


def true_size(): S.K = .001; S.UM = 1e-6


class Page:
    """A folded and refolded sheet held in the air. bend: how it hangs (all angles small, so heights add up)."""
    def __init__(s, sh, M, arch=.010, sag=.006, foldx=9., foldy=11., curl=.004, seed=4):
        s.sh, s.M = sh, np.array(M); x, y = sh.w(np.array([0., S.W_, 74.]), np.array([0., S.H_, 98.])).T; s.x0, s.x1, s.fx = x; s.y1, s.y0, s.fy = y; s.arch, s.sag, s.ax, s.ay, s.curl = arch, sag, math.tan(rad(foldx) / 2), math.tan(rad(foldy) / 2), curl
    def bend(s, x, y):
        u = (x - (s.x0 + s.x1) / 2) / (s.x1 - s.x0) * 2; v = (y - (s.y0 + s.y1) / 2) / (s.y1 - s.y0) * 2; r = .0022; a = np.sqrt((x - s.fx) ** 2 + r * r) - r; b = np.sqrt((y - s.fy) ** 2 + r * r) - r; return s.arch * (1 - u * u) - s.sag * v * v * np.sign(-v) * .5 + s.ax * a * (1 - .35 * ss(0, 1, v)) - s.ay * b + s.curl * (np.clip(np.abs(u) - .55, 0, 1) ** 2 * 4.9 * np.sign(u + .2 * v) * np.abs(v))
    def __call__(s, X, Y, z): P = np.stack([X, Y, z + s.bend(X, Y)], -1); Q = P @ s.M[:3, :3].T + s.M[:3, 3]; return Q[..., 0].astype(np.float32), Q[..., 1].astype(np.float32), Q[..., 2].astype(np.float32)
    def at(s, x, y):
        """World position and frame (right, up, normal) of the paper's middle at a point on the page."""
        f = lambda a, b: np.array([a, b, float(s.sh.hill(np.array([a]), np.array([b]))[0]) + float(s.bend(np.array(a), np.array(b)))]); e = .004; p = f(x, y); dx = nrm(f(x + e, y) - f(x - e, y)); dy = nrm(f(x, y + e) - f(x, y - e)); n = nrm(np.cross(dx, dy)); R = s.M[:3, :3]; return R @ p + s.M[:3, 3], np.stack([R @ dx, R @ nrm(np.cross(n, dx)), R @ n], 1)
    def mesh(s, mat, step=.00016, k='a', **kw): return S.ground(s.sh, S.square((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2, s.x1 - s.x0, s.y1 - s.y0, step), mat, 'letter', k, place=s, **kw)


class Held:
    """A scanned hand gripping something thin: `pose` from scanhand; put(point, normal, direction) lays thumb on the front and fingers behind."""
    def __init__(s, which='grip', pose=None, fingers=('thumb', 'index'), gap=.0002, right=False, mud=.35, name='hand', size=1., base=None, seed=0):
        s.h = h = H.Hand(which); s.P = pose or h.pinch(base or {}, fingers=fingers, gap=gap); X = h.pose(s.P); s.flip = bool(right) == bool(h.left); s.X = X * size; F = h.F
        if s.flip: s.X = s.X * [-1, 1, 1]; F = F[:, ::-1]
        s.F = F; s.size = size; N = s.normals = h.normals(X) * ([-1, 1, 1] if s.flip else 1); pd = {f: h.pad(f, X)[2] for f in ('thumb', 'index', 'middle')}; s.pads = {f: (s.X[i].mean(0), nrm(N[i].mean(0))) for f, i in pd.items()}; tj = h.joints[0] * size * ([-1, 1, 1] if s.flip else 1)
        # direction the thumb points in, after the pose: from its end joint to its tip
        k = (h.own == 0) & (np.abs(h.D[0] - h.reach[0][0]) < 2.); s.tdir = nrm(s.X[h.tips[0]] - s.X[k].mean(0)); s.name, s.mud = name, mud
        w = h.wrist * size * ([-1, 1, 1] if s.flip else 1); fw = h.frame[1] * ([-1, 1, 1] if s.flip else 1); up = h.frame[2] * ([-1, 1, 1] if s.flip else 1); s.wrist = (w, fw, up)
    def put(s, p, n, d, tilt=0., roll=0., slide=0., swing=0.):
        """p: point between the pads; n: from the fingers to the thumb; d: where the thumb points along the surface."""
        a, na = s.pads['thumb']; b, nb = s.pads['index']; m = nrm(nb - na); e = nrm(s.tdir - m * (s.tdir @ m)); A = np.stack([e, np.cross(m, e), m], 1); n = nrm(np.asarray(n, float)); d = np.asarray(d, float); d = nrm(d - n * (d @ n)); B = np.stack([d, np.cross(n, d), n], 1); c, q = math.cos(rad(roll)), math.sin(rad(roll)); B = B @ np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); t = rad(tilt); B = B @ np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); g = rad(swing) * (1 if s.flip else -1); B = B @ np.array([[1., 0, 0], [0, math.cos(g), -math.sin(g)], [0, math.sin(g), math.cos(g)]]); R = B @ A.T; s.R, s.t = R, np.asarray(p, float) - R @ ((a + b) / 2) + B[:, 0] * slide; s.W = s.X @ R.T + s.t; return s
    def press(s, surf, front=.0004, stiff=.0022):
        """Skin gives way at the paper: whatever lies beyond the sheet on the thumb's side or on the fingers' side is flattened against it."""
        own = s.h.own; d, up = surf(s.W); near = np.abs(d) < .012; th = own == 0; k = near & th & (d < front) & (d > -.006); s.W[k] += up[k] * (front - d[k])[:, None]; k = near & ~th & (d > -front) & (d < .006); s.W[k] -= up[k] * (d[k] + front)[:, None]; return s
    def build(s, base=(.385, .222, .150), red=.55, sub=1):
        import soldiers2; h = s.h; n = len(s.W); o = mesh_obj(s.name, s.W, s.F, soldiers2.skin(s.name + 'skin', base, s.mud, red, True)); N = h.normals(h.smooth(h.pose(s.P), 10)); fw, up = h.frame[1], h.frame[2]; dors = -(N @ up); r = (np.abs(h.nuv[:, 0]) ** 4 + np.abs(h.nuv[:, 1] * 2 - 1) ** 3.4) ** .27
        for k, v in dict(kn=np.full(n, .05), dors=dors, nu=np.where(h.nail > 0, h.nuv[:, 0], 9.), nv=np.where(h.nail > 0, h.nuv[:, 1], 9.), ten=np.full(n, .05), tm=np.zeros(n), amp=np.zeros(n), low=.42 * ss(.012, .11, h.cav) * (r > 1.02) + .16 * ss(.25, 1.1, h.cav2)).items(): set_attr(o, k, v.astype(np.float32))
        if sub: m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = sub
        s.o = o; return o


def sleeve(hand, src='uni3/a3.npz', who='north', side='left', over=.018, length=.34, turn=0., wide=1., mat=None, name='sleeve'):
    """The end of a real sleeve (from the dressed man in the crater), put over the cut of the scanned wrist."""
    import soldiers2, body, uniform2; Q = json.load(open(R0 + '/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); d = np.load(R0 + '/work/' + src if os.path.exists(R0 + '/work/' + src) else src); X, T, uv, pid, names = (d[f'{who}_jacket_{k}'] for k in ('X', 'T', 'uv', 'pid', 'names')); o = d[who + '_o']; e, w = o[p.j(side + '_elbow')].astype(float), o[p.j(side + '_hand')].astype(float); L = np.linalg.norm(w - e); ax = (w - e) / L; pi = [i for i, q in enumerate(names) if 'sleeve' in str(q)]; pi = min(pi, key=lambda i: np.linalg.norm(X[np.unique(T[pid == i])] - (e + w) / 2, axis=1).mean()); f = T[pid == pi].astype(int); u = uv[pid == pi]; c = f.ravel(); q = u.reshape(-1, 2).astype(float); t = (X[c] - e) @ ax; g = (t > -.02) & (t < L * .9); a = np.linalg.lstsq(np.c_[q[g], np.ones(g.sum())], t[g], rcond=None)[0][:2]; m = int(np.abs(a).argmax()); sg = np.sign(a[m]); hem = np.full(len(X), 9.); np.minimum.at(hem, c, (q[:, m] * sg).max() - q[:, m] * sg); k = hem[f].max(1) < length; f, u = f[k], u[k]; ids = np.unique(f); inv = np.full(len(X), -1); inv[ids] = np.arange(len(ids)); P = X[ids].astype(float); hd = hem[ids]; b = P[hd < .012].mean(0); up = nrm(np.cross(ax, [0, 1., 0])); A = np.stack([up, np.cross(ax, up), ax], 1); q = (P - b) @ A
    # straighten what is left of the bend at the elbow so the cloth runs along the forearm
    zs = np.linspace(q[:, 2].min(), 0, 24); cs = np.array([q[np.abs(q[:, 2] - z) < .018].mean(0)[:2] if (np.abs(q[:, 2] - z) < .018).sum() > 6 else [0, 0] for z in zs]); q[:, 0] -= np.interp(q[:, 2], zs, cs[:, 0]); q[:, 1] -= np.interp(q[:, 2], zs, cs[:, 1]); q[:, :2] *= wide
    wp, fw, upv = hand.wrist; fw = hand.R @ fw; upv = hand.R @ upv; wp = hand.R @ wp + hand.t; rt = nrm(np.cross(fw, upv)); c_, s_ = math.cos(rad(turn)), math.sin(rad(turn)); B = np.stack([rt * c_ + upv * s_, -rt * s_ + upv * c_, fw], 1); return q @ B.T + wp + fw * over, inv[f], u, str(names[pi])
