"""Tailor a knit top: flat pattern pieces are sewn and draped on a posed body with Blender's cloth solver.

usage: python garment.py -- '{"actor": {...}, "pose": "read", "cut": {...}, "out": "x.npz"}'
Output: welded quad mesh, UV in millimetres of fabric (for stitches), plus a binding to body vertices.
"""
import bpy, sys, os, json, math, time, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import body as bd, poses

Z = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
CUT = dict(half=.265, length=.60, neck=.098, front=.098, back=.020, slope=.045, arm=.215, sleeve=.50, cuff=.115, band=.021, band_ease=.80, grid=.0095, tension=14., bend=.55, shear=6., mass=.32, ease_arm=.05)


def fcurves(id_):
    a = id_.animation_data.action
    return a.fcurves if hasattr(a, 'fcurves') else [f for l in a.layers for st in l.strips for b in st.channelbags for f in b.fcurves]


class Piece:
    def __init__(s): s.V, s.F, s.P, s.Q, s.S, s.kind = [], [], [], [], [], []     # start pos, rest pos, uv(mm), quads, seams
    n = property(lambda s: sum(len(v) for v in s.V))
    def add(s, start, flat, quads, kind): o = s.n; s.V.append(start); s.F.append(flat); s.Q.append(quads + o); s.kind.append(np.full(len(quads), kind)); return o


def gridq(nu, nv, wrap=False): return np.array([[i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + j + 1, i * nv + j + 1] for i in range(nu if wrap else nu - 1) for j in range(nv - 1)])


def pattern(P, c, R1):
    """Build front, back, sleeves and neckband around the body, already placed on the posed torso and bent arms."""
    G, o = P.fk({}); G1, o1 = P.fk(R1); sp = [P.j(k) for k in ('hips', 'spine_1', 'spine_2', 'spine_3')]; hy = np.array([o[k][1] for k in sp])
    def torso(p):
        y = np.interp(p[..., 1], hy + np.array([0, .03, .03, .03]), np.arange(4)); i = np.minimum(y.astype(int), 2); f = (y - i)[..., None]; T = lambda k: np.einsum('...ab,...b->...a', G1[np.array(sp)][k], p - o[np.array(sp)][k]) + o1[np.array(sp)][k]; return T(i) * (1 - f) + T(i + 1) * f
    g = c['grid']; W, nk = c['half'], c['neck']; ns, nn = max(int(round((W - nk) / g)), 4), int(round(2 * nk / g)); xs = np.r_[np.linspace(-W, -nk, ns + 1)[:-1], np.linspace(-nk, nk, nn + 1)[:-1], np.linspace(nk, W, ns + 1)]; nu = len(xs); nv = int(round(c['length'] / g)) + 1; na = int(round(c['arm'] / g)); pc = Piece()
    sh = o[[P.j('left_arm'), P.j('right_arm')]]; top = sh[:, 1].mean() + .075; cz = P.V[(~P.isHead) & (np.abs(P.V[:, 1] - (top - .25)) < .02) & (np.abs(P.V[:, 0]) < .14)][:, 2]; cz = (cz.min() + cz.max()) / 2; ids = {}
    for side, dep in (('f', c['front']), ('b', c['back'])):
        a = np.abs(xs); yt = np.where(a >= nk, -c['slope'] * (a - nk) / (W - nk), -dep * np.sqrt(np.clip(1 - (a / nk) ** 1.9, 0, 1))); v = np.linspace(0, 1, nv); ya = -c['slope'] - c['arm']; X = np.repeat(xs[:, None], nv, 1); Y = np.empty((nu, nv)); lo = nv - 1 - na
        Y[:, :lo + 1] = np.linspace(-c['length'], ya, lo + 1)[None]; t = np.linspace(0, 1, na + 1)[None]; Y[:, lo:] = ya + (yt[:, None] - ya) * t; flat = np.stack([X, Y, np.zeros_like(X)], -1); th = X / W * math.pi / 2; up = np.clip((Y - ya) / -ya, 0, 1); A, B = .205 * W / .27, (.150 - .075 * up ** 1.5) * W / .27; s = 1 if side == 'f' else -1
        st = np.stack([np.where(up > 0, A * np.sin(th) * (1 - up) + X * .80 * up, A * np.sin(th)), top + Y * .98 + .012 + c.get('lift', 0.), cz + s * (B * np.cos(th) + .012)], -1); q = gridq(nu, nv); st = torso(st); ids[side] = pc.add(st.reshape(-1, 3), flat.reshape(-1, 3), q if side == 'f' else q[:, ::-1], 0 if side == 'f' else 3) + np.arange(nu * nv).reshape(nu, nv)
    f, b = ids['f'], ids['b']; seams = []
    for i in (0, nu - 1): seams += list(zip(f[i, :lo + 1], b[i, :lo + 1]))
    for i in list(range(0, ns + 1)) + list(range(nu - 1 - ns, nu)): seams.append((f[i, -1], b[i, -1]))
    for sd, sg, col in (('left', 1, nu - 1), ('right', -1, 0)):
        nw, nl = 2 * na + 1, int(round(c['sleeve'] / g)) + 1; pa, pe, ph = (o[P.j(sd + k)] for k in ('_arm', '_elbow', '_hand')); L = np.linalg.norm(pe - pa) + np.linalg.norm(ph - pe); u = np.linspace(0, 1, nl); w = np.interp(u, [0, .75, 1], [c['arm'], (c['arm'] * .45 + c['cuff'] * .55) * 1.08, c['cuff']]); ph_ = np.linspace(0, 2 * np.pi, nw); X = np.repeat(np.linspace(-1, 1, nw)[:, None], nl, 1) * w[None]; Y = np.repeat(-u[None] * c['sleeve'], nw, 0); flat = np.stack([X, Y, np.zeros_like(X)], -1)
        pa, pe, ph = (o1[P.j(sd + k)] for k in ('_arm', '_elbow', '_hand')); s0 = c['ease_arm']; d = s0 + u * min(c['sleeve'], L - s0 + .02); Le = np.linalg.norm(pe - pa); a1, a2 = (pe - pa) / Le, (ph - pe) / np.linalg.norm(ph - pe); k_ = np.clip((d - Le + .05) / .10, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); ax = a1 * (1 - k_[:, None]) + a2 * k_[:, None]; ax /= np.linalg.norm(ax, axis=1, keepdims=True); C = np.empty((nl, 3)); C[0] = pa + a1 * d[0]
        for t in range(1, nl): C[t] = C[t - 1] + ax[t] * (d[t] - d[t - 1])
        C += np.interp(d, [Le, L], [0, 1])[:, None] * (ph - (pe + a2 * (L - Le)) + 0) ; j_ = np.argmin(np.abs(d - L)); C += np.clip((d - Le) / (L - Le), 0, 1.1)[:, None] * (ph - C[j_]); Ga = G1[P.j(sd + '_arm')]; ar = (o[P.j(sd + '_elbow')] - o[P.j(sd + '_arm')]); ar /= np.linalg.norm(ar); dn = np.array([0, -1., 0]); dn = dn - ar * (dn @ ar); fw = np.array([0, 0, 1.]); fw = fw - ar * (fw @ ar); dn, fw = Ga @ (dn / np.linalg.norm(dn)), Ga @ (fw / np.linalg.norm(fw)); Rt = np.stack([bd.between(a1, q_) for q_ in ax]); dn, fw = Rt @ dn, Rt @ fw
        r = np.maximum(w / np.pi, .040); st = C[None] + (np.cos(ph_)[:, None, None] * dn[None] + np.sin(ph_)[:, None, None] * fw[None]) * r[None, :, None]; q = gridq(nw, nl); I = pc.add(st.reshape(-1, 3), flat.reshape(-1, 3), q if sg > 0 else q[:, ::-1], 1) + np.arange(nw * nl).reshape(nw, nl)
        for k in range(na + 1): seams += [(I[k, 0], f[col, lo + k]), (I[nw - 1 - k, 0], b[col, lo + k])]
        seams += list(zip(I[0, 1:], I[-1, 1:])); ids[sd] = I
    ring = np.r_[f[ns:ns + nn + 1, -1], b[ns + 1:ns + nn, -1][::-1]]; pts = np.concatenate(pc.V)[ring]; fl = np.concatenate(pc.F); L = np.linalg.norm(np.diff(np.concatenate(pc.F)[f[ns:ns + nn + 1, -1]], axis=0), axis=1).sum() + np.linalg.norm(np.diff(fl[b[ns:ns + nn + 1, -1]], axis=0), axis=1).sum(); nb_ = max(int(round(c['band'] / g)) + 1, 3); m = len(ring); a = np.linspace(0, L * c['band_ease'], m + 1)
    flat = np.stack([np.repeat(a[:m, None], nb_, 1), np.repeat(np.linspace(0, c['band'], nb_)[None], m, 0), np.zeros((m, nb_))], -1); cen = pts.mean(0); st = pts[:, None] + np.linspace(0, 1, nb_)[None, :, None] * ((cen - pts) * np.array([.16, 0, .16]) + np.array([0, c['band'], 0]))[:, None]; q = gridq(m, nb_, True); R = pc.add(st.reshape(-1, 3), flat.reshape(-1, 3), q, 2) + np.arange(m * nb_).reshape(m, nb_); seams += list(zip(R[:, 0], ring))
    # the band closes on itself: give wrapped quads the right rest length by rolling it into a cylinder
    rr = L * c['band_ease'] / (2 * np.pi); F = np.concatenate(pc.F); t = a[:m] / rr; F[R.ravel()] = np.stack([np.repeat((rr * np.cos(t))[:, None], nb_, 1), flat[..., 1], np.repeat((rr * np.sin(t))[:, None], nb_, 1)], -1).reshape(-1, 3)
    uv = np.concatenate(pc.F)[:, :2] * 1000; uv[R.ravel()] = flat.reshape(-1, 3)[:, :2] * 1000; return np.concatenate(pc.V), F, uv, np.concatenate(pc.Q), np.concatenate(pc.kind), np.array(seams), R, (rr, L * c['band_ease'] * 1000), {sd: ids[sd][:, -1] for sd in ('left', 'right')}


def simulate(P, R1, c, frames=88):
    mixp = lambda t: {n: bd.rodr(bd.rlog(R1[n]) * (t if ('arm' in n or 'elbow' in n or 'hand' in n) else 1.)) for n in R1}      # arms start gently bent, then move into the pose
    t0_ = c.get('start', .38); V0, F, uv, Q, kind, S, band, br, cuffs = pattern(P, c, mixp(t0_)); G, o = P.fk(mixp(t0_)); fa, fb = 26, max(frames - 26, 40); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; last = None
    # collider: torso, arms, neck and hands in the final pose, starting slim so nothing begins inside the cloth
    y = P.V[:, 1]; keep = (y > .80) & (y < P.J[P.j('head')][1] + .02) & (P.w[[P.j(k) for k in ('head', 'left_eye', 'right_eye')]].sum(0) < .6); q = P.quads[keep[P.quads].all(1)]; ids = np.unique(q); inv = np.full(len(P.V), -1); inv[ids] = np.arange(len(ids)); X1 = P.verts(G, o)[ids]; qi = inv[q]; fn = np.cross(X1[qi[:, 2]] - X1[qi[:, 0]], X1[qi[:, 3]] - X1[qi[:, 1]]); N = np.zeros_like(X1)
    for k in range(4): np.add.at(N, qi[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); me = bpy.data.meshes.new('body'); me.from_pydata(Z(X1 - N * .012).tolist(), [], qi.tolist()); bo = bpy.data.objects.new('body', me); sc.collection.objects.link(bo); bo.shape_key_add(name='Basis'); sk = bo.shape_key_add(name='full'); sk.data.foreach_set('co', Z(X1).astype(np.float32).ravel()); sk.value = 0.; sk.keyframe_insert('value', frame=4); sk.value = 1.; sk.keyframe_insert('value', frame=fa); K = 8
    for k in range(1, K + 1):
        t = k / K; t = t * t * (3 - 2 * t); s2 = bo.shape_key_add(name=f'p{k}'); s2.data.foreach_set('co', Z(P.verts(*P.fk(mixp(t0_ + (1 - t0_) * t)))[ids]).astype(np.float32).ravel()); s2.value = 0.; s2.keyframe_insert('value', frame=fa + (fb - fa) * (k - 1) / K); s2.value = 1.; s2.keyframe_insert('value', frame=fa + (fb - fa) * k / K); prev = sk if k == 1 else bo.data.shape_keys.key_blocks[f'p{k-1}']; prev.value = 1.; prev.keyframe_insert('value', frame=fa + (fb - fa) * (k - 1) / K); prev.value = 0.; prev.keyframe_insert('value', frame=fa + (fb - fa) * k / K)
    for fc in fcurves(bo.data.shape_keys):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    cm = bo.modifiers.new('c', 'COLLISION'); bo.collision.thickness_outer = .004; bo.collision.cloth_friction = 12.; bo.collision.damping = .6
    me = bpy.data.meshes.new('g'); me.from_pydata(Z(V0).tolist(), [tuple(map(int, e)) for e in S], Q.tolist()); ob = bpy.data.objects.new('g', me); sc.collection.objects.link(ob); ob.shape_key_add(name='Basis'); rk = ob.shape_key_add(name='rest'); rk.data.foreach_set('co', F.astype(np.float32).ravel()); rk.value = 0.
    # ring targets: a circle around each wrist, carried by the forearm
    def rings(G_, o_):
        V = V0.copy()
        for sd, idx in cuffs.items():
            e, h = o_[P.j(sd + '_elbow')], o_[P.j(sd + '_hand')]; ax = (h - e) / np.linalg.norm(h - e); m = len(idx); a = np.linspace(0, 2 * np.pi, m); dn = np.array([0, -1., 0]); dn = dn - ax * (dn @ ax); dn /= np.linalg.norm(dn); fw = np.cross(ax, dn) * (-1 if sd == 'left' else 1); V[idx] = h - ax * c.get('cuff_back', .004) + (np.cos(a)[:, None] * dn + np.sin(a)[:, None] * fw) * (c['cuff'] / np.pi * .97)
        return V
    if c.get('pin', True):
        vg = ob.vertex_groups.new(name='pin'); vg.add([int(i) for r in cuffs.values() for i in r], 1., 'REPLACE'); W0 = rings(G, o); b0 = ob.data.shape_keys.key_blocks['Basis']; co = W0.copy(); b0.data.foreach_set('co', Z(co).astype(np.float32).ravel()); me.vertices.foreach_set('co', Z(co).astype(np.float32).ravel()); pv = None
        for k in range(1, K + 1):
            t = k / K; t = t * t * (3 - 2 * t); s2 = ob.shape_key_add(name=f'c{k}'); s2.data.foreach_set('co', Z(rings(*P.fk(mixp(t0_ + (1 - t0_) * t)))).astype(np.float32).ravel()); s2.value = 0.; s2.keyframe_insert('value', frame=fa + (fb - fa) * (k - 1) / K); s2.value = 1.; s2.keyframe_insert('value', frame=fa + (fb - fa) * k / K)
            if pv: pv.value = 1.; pv.keyframe_insert('value', frame=fa + (fb - fa) * (k - 1) / K); pv.value = 0.; pv.keyframe_insert('value', frame=fa + (fb - fa) * k / K)
            pv = s2
        for fc in fcurves(ob.data.shape_keys):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    cl = ob.modifiers.new('cloth', 'CLOTH'); s = cl.settings; s.quality = 7; s.mass = c['mass'] * .02; s.tension_stiffness = s.compression_stiffness = c['tension']; s.shear_stiffness = c['shear']; s.bending_stiffness = c['bend']; s.tension_damping = s.compression_damping = 6; s.shear_damping = 5; s.bending_damping = c.get('bdamp', .8); s.air_damping = 2.5; s.use_sewing_springs = True; s.sewing_force_max = 14.; s.rest_shape_key = rk; s.vertex_group_mass = 'pin' if c.get('pin', True) else ''; s.pin_stiffness = 1.; k = cl.collision_settings; k.collision_quality = 3; k.distance_min = .0035; k.use_self_collision = c.get('selfc', True); k.self_distance_min = .0035; k.self_friction = 5.
    cl.point_cache.frame_start, cl.point_cache.frame_end = 1, sc.frame_end; t0 = time.time()
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        if f % 12 == 0 or f == 1: ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); x = np.empty(len(V0) * 3, np.float32); ev.data.vertices.foreach_get('co', x); x = x.reshape(-1, 3); gap = np.linalg.norm(x[S[:, 0]] - x[S[:, 1]], axis=1); print(f, round(time.time() - t0, 1), 's gap mm', (np.percentile(gap, [50, 95, 100]) * 1000).round(1), 'speed', 0 if last is None else (np.percentile(np.linalg.norm(x - last, axis=1), 95) * 1000).round(1), flush=True); last = x.copy()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); x = np.empty(len(V0) * 3, np.float32); ev.data.vertices.foreach_get('co', x); x = x.reshape(-1, 3); X = np.stack([x[:, 0], x[:, 2], -x[:, 1]], 1).astype(np.float64); return X, uv, Q, kind, S, band, br


def weld(X, uv, Q, kind, S):
    """Close the seams and keep per-corner fabric coordinates."""
    n = len(X); p = np.arange(n)
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b in S: p[find(a)] = find(b)
    r = np.array([find(i) for i in range(n)]); u, inv = np.unique(r, return_inverse=True); cnt = np.bincount(inv); W = np.stack([np.bincount(inv, X[:, k]) / cnt for k in range(3)], 1); q = inv[Q]; ok = np.array([len(set(f)) == 4 for f in q.tolist()]); return W, q[ok], uv[Q][ok], kind[ok]


def press(X, q, body, it=30, gap=.0045):
    """Iron the drape: Taubin smoothing drops short wrinkles without shrinking, then clear the body again."""
    e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; e = np.unique(np.sort(e, 1), axis=0); e = np.r_[e, e[:, ::-1]]; dg = np.bincount(e[:, 0], minlength=len(X)); L = lambda Y: np.stack([np.bincount(e[:, 0], Y[e[:, 1], k], minlength=len(Y)) for k in range(3)], 1) / dg[:, None] - Y; cnt = {}
    for a, b in np.sort(np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]], 1).tolist(): cnt[(a, b)] = cnt.get((a, b), 0) + 1
    rim = np.zeros(len(X), bool); rim[[v for k, n in cnt.items() if n == 1 for v in k]] = True; B, N = body; kd = cKDTree(B)
    for i in range(it):
        for lam in (.5, -.52): D = L(X); D[rim] = 0; X = X + lam * D
        if i % 6 == 5 or i == it - 1: d, j = kd.query(X, k=4); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); p = (B[j] * w[..., None]).sum(1); n = (N[j] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True); h = ((X - p) * n).sum(1); X = X + n * (np.clip(gap - h, 0, .02) * (d[:, 0] < .06))[:, None]
    return X


if __name__ == '__main__':
    a = json.loads(sys.argv[sys.argv.index('--') + 1]); A = a['actor']; P = bd.Person(A['body'], A['h2b'], A['base'], np.load(A['shape'])); c = {**CUT, **a.get('cut', {})}; R1 = poses.POSES[a['pose']](P); X, uv, Q, kind, S, band, br = simulate(P, R1, c, a.get('frames', 88)); q0 = Q.copy(); W, q, cuv, kd = weld(X, uv, Q, kind, S); raw = W.copy()
    if c.get('press', 26): import headmesh as hm; G, o = P.fk(R1); B = P.verts(G, o); W = press(W, q, (B, hm.normals(B, P.quads)), c.get('press', 26))
    # unwrap the last column of the neckband
    k = kd == 2; u = cuv[k]; wrap = (u[..., 0].max(1) - u[..., 0].min(1)) > br[1] / 2; u[..., 0] = np.where(wrap[:, None] & (u[..., 0] < br[1] / 2), u[..., 0] + br[1], u[..., 0]); cuv[k] = u; np.savez_compressed(a['out'], V=W, quads=q, uv=cuv, kind=kd, pose=a['pose'], cut=json.dumps(c), raw=raw); print('saved', W.shape, q.shape)
