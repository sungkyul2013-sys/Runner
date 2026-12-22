"""Hair for the CG head: scalp hair, loose strands, brows, lashes and peach fuzz. Rest pose in mm, y-up."""
import bpy, os, sys, math, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm, fields as F
from actor import Z, G, nodes, kabsch, set_attr
import groom

C0 = np.array([0., 310., 15.])
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def hair_material(name, melanin=.93, red=.35, rough=.28, radial=.36, rnd=.10, ior=1.55):
    m, t, out = nodes(name); g = G(t); b = g.new('BsdfHairPrincipled', {'parametrization': 'MELANIN'})
    for k, v in (('Melanin', melanin), ('Melanin Redness', red), ('Roughness', rough), ('Radial Roughness', radial), ('IOR', ior), ('Random Color', rnd), ('Random Roughness', .15)):
        if k in b.inputs: g.set(b, k, v)
    t.links.new(b.outputs[0], out.inputs[0]); return m


class Strands:
    """N strands of K points as one Blender curves object."""
    def __init__(s, name, P, rad, mat, taper=.75, coll=None):
        s.N, s.K = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([s.K] * s.N); s.c = c; s.o = bpy.data.objects.new(name, c); (coll or bpy.context.scene.collection).objects.link(s.o); c.materials.append(mat)
        u = np.linspace(0, 1, s.K); r = np.asarray(rad)[:, None] * (1 - taper * u[None] ** 2.2) * .001; a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', r.astype(np.float32).ravel()); s.set(P)
    def set(s, P): s.c.position_data.foreach_set('vector', Z(np.asarray(P) * .001).astype(np.float32).ravel()); s.o.data.update_tag()


class Bound:
    """Short hairs that ride on skin triangles."""
    def __init__(s, H, tri, bary, P, S0):
        s.t, s.b = tri, bary; s.R0, s.r0 = s.frame(S0); s.L = np.einsum('nij,nkj->nki', s.R0.transpose(0, 2, 1), P - s.r0[:, None])
    def frame(s, S):
        a, b, c = (S[s.t[:, i]] for i in range(3)); r = a * s.b[:, :1] + b * s.b[:, 1:2] + c * s.b[:, 2:]; x = nrm(b - a); n = nrm(np.cross(b - a, c - a)); return np.stack([x, n, np.cross(x, n)], 2), r
    def pose(s, S): R, r = s.frame(S); return np.einsum('nij,nkj->nki', R, s.L) + r[:, None]


class Hair:
    def __init__(s, H, cfg, coll=None):
        rng = np.random.default_rng(cfg.get('seed', 3)); s.H = H; S0 = H.S0 * 1000; canon = H.M @ np.load(cfg['canon'])['V'].astype(np.float64) * 1000; N0 = H.N0; q = H.q; tri = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; s.tri = tri; T3 = S0[tri]; tc = T3.mean(1); tn = N0[tri[:, 0]]
        gv = lambda n: H.M @ H.g[n]; ear = gv('ears')[tri].mean(1) > .3; sock = (gv('mouth_sock') + gv('eye_sockets'))[tri].mean(1) > .2; lips = (gv('upper_lip') + gv('lower_lip'))[tri].mean(1) > .3; s.items = []; D = cfg.get('density', 1.)
        black = hair_material('hair', cfg.get('melanin', .93), cfg.get('redness', .35)); browm = hair_material('brow', .90, .35, .35); fuzz = hair_material('fuzz', .10, .3, .45, .5, .2)
        # ------ surface lookup in front view
        fr = (N0[:, 2] > .12) & (S0[:, 2] > 55); fk = np.nonzero(fr)[0]; ft = cKDTree(S0[fk][:, :2]); tf = np.nonzero((tn[:, 2] > .1) & (tc[:, 2] > 50) & ~sock)[0]; tt = cKDTree(tc[tf][:, :2])
        def surf(xy): d, i = ft.query(xy, k=4); w = 1 / (d + .05); w /= w.sum(1, keepdims=True); return np.c_[xy, (S0[fk[i]][:, :, 2] * w).sum(1)], nrm((N0[fk[i]] * w[..., None]).sum(1))
        def bind(P):
            """Bind strands to the nearest front triangle of their root."""
            _, i = tt.query(P[:, 0, :2]); t = tri[tf[i]]; a, b, c = (S0[t[:, k]] for k in range(3)); v0, v1, v2 = b - a, c - a, P[:, 0] - a; d00, d01, d11, d20, d21 = (np.einsum('ij,ij->i', x, y) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))); de = d00 * d11 - d01 ** 2; v = (d11 * d20 - d01 * d21) / de; w = (d00 * d21 - d01 * d20) / de; return Bound(H, t, np.c_[1 - v - w, v, w], P, S0)
        # ------ eyebrows
        bx = np.array([[8.5, 311.6], [17, 315.8], [29.5, 318.6], [42.5, 316.6], [54.5, 309.6]]) + np.array(cfg.get('brow_shift', [0, 0])); fc = cKDTree(canon[fk][:, :2]); bi = fc.query(bx, k=6)[1]; bx = bx + (S0[fk][bi] - canon[fk][bi]).mean(1)[:, :2] + np.array(cfg.get('brow_lift', [[0, 0]] * 5)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(bx, axis=0), axis=1))]; L /= L[-1]; cx, cy = CubicSpline(L, bx[:, 0]), CubicSpline(L, bx[:, 1]); half = PchipInterpolator([0, .12, .45, .72, 1], np.array([2.6, 3.9, 3.7, 2.4, .7]) * cfg.get('brow_thick', 1.))
        P = []
        for sg in (1, -1):
            n = int(430 * cfg.get('brow_density', 1.)); u = np.clip(rng.beta(1.12, 1.18, n), .003, .997); v = np.clip(rng.normal(0, .47, n), -1.15, 1.15); tx, ty = cx(u, 1), cy(u, 1); tl = np.hypot(tx, ty); tx, ty = tx / tl, ty / tl; x, y = cx(u) - ty * v * half(u), cy(u) + tx * v * half(u)
            ang = np.interp(u, [0, .1, .25, .5, .8, 1], [78, 58, 34, 20, 6, -4]) - v * np.interp(u, [0, .2, .5, 1], [4, 16, 24, 10]) + rng.normal(0, 11, n) + rng.choice([0., 1.], n, p=[.93, .07]) * rng.normal(0, 26, n); ln = np.interp(u, [0, .1, .4, .75, 1], [5.2, 7.2, 8.6, 6.8, 4.2]) * rng.uniform(.46, 1.16, n); a = np.radians(ang) + np.arctan2(ty, tx); bend = rng.normal(-.30, .22, n)
            K = 8; pts = [np.c_[x, y]]
            for k in range(1, K): aa = a + bend * (k / K) * 1.6; pts.append(pts[-1] + np.c_[np.cos(aa), np.sin(aa)] * (ln / (K - 1))[:, None])
            pts = np.stack(pts, 1); f = pts.reshape(-1, 2).copy(); sp, nn = surf(f); lift = (np.linspace(0, 1, K) ** .8)[None] * rng.uniform(.35, 1.35, n)[:, None]; sp = (sp + nn * lift.reshape(-1, 1)).reshape(n, K, 3); sp[:, 0] -= nn.reshape(n, K, 3)[:, 0] * .3
            if sg < 0: sp = sp.copy(); sp[..., 0] *= -1
            P.append(sp)
        P = np.concatenate(P); s.add('brows', bind(P), P, rng.uniform(.026, .044, len(P)), browm, .80, coll)
        # ------ peach fuzz
        n_t = np.clip((tc[:, 2] - 25) / 30, 0, 1) * (~ear) * (~sock) * (~lips) * (tc[:, 1] > 185); fp, ti, bc = F.blue_points(T3, n_t.astype(float), cfg.get('fuzz_spacing', .85), rng, 3.); nn = N0[tri[ti, 0]]; down = np.array([0, -1., 0]) + np.c_[np.sign(fp[:, 0]) * .75, np.zeros(len(fp)), np.zeros(len(fp))]; fo = fp[:, 1] > 318; down[fo] = np.c_[np.sign(fp[fo, 0]) * .7, np.full(fo.sum(), .55), np.zeros(fo.sum())]
        tg = nrm(down - nn * np.einsum('ij,ij->i', down, nn)[:, None] + rng.normal(0, .28, fp.shape)); jaw = ss(40, 58, np.abs(fp[:, 0])); ln = rng.uniform(.7, 1.9, len(fp)) * (1 + 1.3 * jaw); u = np.linspace(0, 1, 4); P = fp[:, None] + (tg[:, None] * u[None, :, None] * .93 + nn[:, None] * (.42 * u - .16 * u ** 2)[None, :, None]) * ln[:, None, None]; s.add('fuzz', Bound(H, tri[ti], bc, P, S0), P, rng.uniform(.0065, .0105, len(P)), fuzz, .8, coll)
        # ------ lashes are rebuilt from the lids every frame
        E = {}
        for a in H.q: pass
        s._lids(rng, browm, coll, cfg)
        # ------ scalp hair
        st = cfg.get('style', 'lowtie'); sc = s.scalp = groom.Scalp(S0, N0, canon, tri, ear, sock, groom.LINES[st]); set_attr(H.skin, 'scalp', sc.vdens); s.cfg = cfg; s.head = [(Strands(nm, P_, r_, black, tp, coll), P_, nm) for nm, P_, r_, tp in groom.STYLES[st](sc, cfg, rng)]; s.style = st
        s.ref = np.unique(tri[sc.ok & (sc.edge > 8)])[::7]
    def add(s, name, b, P, r, mat, taper, coll): s.items.append((Strands(name, P, r, mat, taper, coll), b))
    # ---------------- lashes
    def _lids(s, rng, mat, coll, cfg):
        H = s.H; g = H.g; base = np.load(cfg['base']); Q = base['quads'][base['tile'] == 1001]; e = set()
        for i in range(4): a, b = Q[:, i], Q[:, (i + 1) % 4]; e |= set(map(tuple, np.sort(np.c_[a, b], 1).tolist()))
        nb = {}
        for a, b in e: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
        s.lash = []; V = H.V0
        for sd, sg in (('left', 1), ('right', -1)):
            k = (g['eyelid_shrinkwrap'] > .5) & (V[:, 0] * sg > 0); lp = max(hm.loops([x for x in e if k[x[0]] and k[x[1]]]), key=lambda t: len(t[0]))[0]; X = V[lp]; i0 = int(np.argmin(X[:, 0] * sg)); lp = lp[i0:] + lp[:i0]; X = V[lp]; i1 = int(np.argmax(X[:, 0] * sg)); A, B = lp[:i1 + 1], [lp[0]] + lp[i1:][::-1]
            up, lo = (A, B) if V[A][:, 1].mean() > V[B][:, 1].mean() else (B, A); c = H.eyes[sd]['c']; out = {}
            for v in lp: w = [x for x in nb[v] if x not in lp]; out[v] = max(w, key=lambda x: np.linalg.norm(V[x] - c)) if w else v
            for nm, ch, n, l0 in (('up', up, 105, (4.6, 7.6, 8.2, 6.6)), ('lo', lo, 70, (2.2, 3.2, 4.2, 3.6))):
                u = np.sort(np.clip((np.arange(n) + rng.uniform(-.5, .5, n)) / n, 0, 1)) * (.93 if nm == 'up' else .84) + (.05 if nm == 'up' else .12); ln = np.interp(u, [0, .35, .72, 1], l0) * rng.uniform(.52, 1.14, n); clump = np.round(u * (n / 3.1) + rng.uniform(-.45, .45, n)); 
                s.lash.append(dict(sd=sd, sg=sg, kind=nm, ch=np.array(ch), out=np.array([out[v] for v in ch]), u=u, ln=ln, clump=clump, j=rng.normal(0, 1, (n, 4)), row=rng.uniform(0, 1, n)))
        s.lashcfg = dict(clump=cfg.get('lash_clump', .35)); P = s._lash_pose(H.V0); s.lash_s = Strands('lashes', P, rng.uniform(.036, .052, len(P)), mat, .88, coll)
    def _lash_pose(s, V, wet=None):
        H = s.H; S = H.M @ V; out = []; cl = s.lashcfg['clump'] if wet is None else wet
        for L in s.lash:
            e = H.eyes[L['sd']]; c = e.get('pos', e['c']); I, O = S[H.back[L['ch']]], S[H.back[L['out']]]; t = np.linspace(0, 1, len(I)); f = lambda A: CubicSpline(t, A)(L['u']); inn, ou = f(I), f(O); root = inn + (ou - inn) * (.55 + .5 * L['row'])[:, None]; tang = nrm(CubicSpline(t, I)(L['u'], 1)); r = nrm(root - c); top = nrm(np.cross(r, tang)); top *= np.sign(top[:, 1:2] + 1e-9); lat = tang * np.sign((tang[:, 0] * L['sg'])[:, None] + 1e-9)
            j = L['j']; spl = (L['u'] - .38)[:, None] + .055 * j[:, 2:3]; K = 9; ln = L['ln'][:, None]; p = [root * 1000]; dn = L['kind'] == 'lo'
            for k in range(1, K):
                w = k / (K - 1)
                if dn: d = r * (.80 - .25 * w) + top * (-.62 + .28 * w) + lat * (spl * 1.0 + .10 * j[:, :1])
                else: d = r * (.96 - .22 * w) + top * (-.42 + 1.02 * w + .07 * j[:, 1:2]) + lat * (spl * (1.05 + .35 * w) + .10 * j[:, :1])
                p.append(p[-1] + nrm(d) * ln / (K - 1))
            P = np.stack(p, 1)
            for q in np.unique(L['clump']):          # neighbours lean together, more when wet
                m = L['clump'] == q
                if m.sum() > 1: P[m] += (P[m].mean(0, keepdims=True) - P[m]) * (cl * np.linspace(0, 1, K) ** 1.3)[None, :, None]
            out.append(P)
        return np.concatenate(out)
    def pose(s, V, wet=None, down=None):
        """down: direction hair falls, in the performer's frame (lagging gravity). Loose strands are re-hung for it."""
        S = s.H.M @ V * 1000
        for st, b in s.items: st.set(b.pose(S))
        s.lash_s.set(s._lash_pose(V, wet))
        if hasattr(s, 'head'):
            R, t = kabsch(s.H.S0[s.ref] * 1000, S[s.ref]); s.R, s.t = R, t
            loose = {n: P for n, P, *_ in groom.framing(s.scalp, s.cfg, R.T @ (np.asarray(down) / np.linalg.norm(down)))} if down is not None and s.style == 'lowtie' else {}
            for st, P, nm in s.head: st.set(loose.get(nm, P) @ R.T + t)


def attach(H, cfg, V):
    h = Hair(H, cfg, H.coll); h.pose(V); bpy.context.scene.cycles_curves.shape = 'RIBBONS'; return h
