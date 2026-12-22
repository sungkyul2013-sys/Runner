"""Hair for the CG head: scalp hair, loose strands, brows, lashes and peach fuzz. Rest pose in mm, y-up."""
import bpy, os, sys, math, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import headmesh as hm, fields as F
from actor import Z, G, nodes, kabsch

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
        rng = np.random.default_rng(cfg.get('seed', 3)); s.H = H; S0 = H.S0 * 1000; N0 = H.N0; q = H.q; tri = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; s.tri = tri; T3 = S0[tri]; tc = T3.mean(1); tn = N0[tri[:, 0]]
        gv = lambda n: H.M @ H.g[n]; ear = gv('ears')[tri].mean(1) > .3; sock = (gv('mouth_sock') + gv('eye_sockets'))[tri].mean(1) > .2; lips = (gv('upper_lip') + gv('lower_lip'))[tri].mean(1) > .3; s.items = []; D = cfg.get('density', 1.)
        black = hair_material('hair', cfg.get('melanin', .93), cfg.get('redness', .35)); browm = hair_material('brow', .90, .35, .35); fuzz = hair_material('fuzz', .10, .3, .45, .5, .2)
        # ------ surface lookup in front view
        fr = (N0[:, 2] > .12) & (S0[:, 2] > 55); fk = np.nonzero(fr)[0]; ft = cKDTree(S0[fk][:, :2]); tf = np.nonzero((tn[:, 2] > .1) & (tc[:, 2] > 50) & ~sock)[0]; tt = cKDTree(tc[tf][:, :2])
        def surf(xy): d, i = ft.query(xy, k=4); w = 1 / (d + .05); w /= w.sum(1, keepdims=True); return np.c_[xy, (S0[fk[i]][:, :, 2] * w).sum(1)], nrm((N0[fk[i]] * w[..., None]).sum(1))
        def bind(P):
            """Bind strands to the nearest front triangle of their root."""
            _, i = tt.query(P[:, 0, :2]); t = tri[tf[i]]; a, b, c = (S0[t[:, k]] for k in range(3)); v0, v1, v2 = b - a, c - a, P[:, 0] - a; d00, d01, d11, d20, d21 = (np.einsum('ij,ij->i', x, y) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))); de = d00 * d11 - d01 ** 2; v = (d11 * d20 - d01 * d21) / de; w = (d00 * d21 - d01 * d20) / de; return Bound(H, t, np.c_[1 - v - w, v, w], P, S0)
        # ------ eyebrows
        bx = np.array([[8.5, 311.6], [17, 315.8], [29.5, 318.6], [42.5, 316.6], [54.5, 309.6]]) + np.array(cfg.get('brow_shift', [0, 0])); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(bx, axis=0), axis=1))]; L /= L[-1]; cx, cy = CubicSpline(L, bx[:, 0]), CubicSpline(L, bx[:, 1]); half = PchipInterpolator([0, .12, .45, .72, 1], np.array([2.6, 3.9, 3.7, 2.4, .7]) * cfg.get('brow_thick', 1.))
        P = []
        for sg in (1, -1):
            n = int(430 * cfg.get('brow_density', 1.)); u = np.clip(rng.beta(1.12, 1.18, n), .003, .997); v = np.clip(rng.normal(0, .47, n), -1.15, 1.15); tx, ty = cx(u, 1), cy(u, 1); tl = np.hypot(tx, ty); tx, ty = tx / tl, ty / tl; x, y = cx(u) - ty * v * half(u), cy(u) + tx * v * half(u)
            ang = np.interp(u, [0, .1, .25, .5, .8, 1], [78, 58, 34, 20, 6, -4]) - v * np.interp(u, [0, .2, .5, 1], [4, 16, 24, 10]) + rng.normal(0, 8, n); ln = np.interp(u, [0, .1, .4, .75, 1], [5.2, 7.2, 8.6, 6.8, 4.2]) * rng.uniform(.62, 1.12, n); a = np.radians(ang) + np.arctan2(ty, tx); bend = rng.normal(-.30, .22, n)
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
        if cfg.get('style', 'tied') == 'tied': s._tied(rng, black, coll, cfg, S0, N0, tri, T3, tc, tn, ear, D)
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
                u = np.sort(np.clip((np.arange(n) + rng.uniform(-.5, .5, n)) / n, 0, 1)) * (.93 if nm == 'up' else .84) + (.05 if nm == 'up' else .12); ln = np.interp(u, [0, .35, .72, 1], l0) * rng.uniform(.72, 1.1, n); clump = np.round(u * (n / 3.4) + rng.uniform(-.2, .2, n)); 
                s.lash.append(dict(sd=sd, sg=sg, kind=nm, ch=np.array(ch), out=np.array([out[v] for v in ch]), u=u, ln=ln, clump=clump, j=rng.normal(0, 1, (n, 4)), row=rng.uniform(0, 1, n)))
        s.lashcfg = dict(clump=cfg.get('lash_clump', .35)); P = s._lash_pose(H.V0); s.lash_s = Strands('lashes', P, rng.uniform(.036, .052, len(P)), mat, .88, coll)
    def _lash_pose(s, V, wet=None):
        H = s.H; S = H.M @ V; out = []; cl = s.lashcfg['clump'] if wet is None else wet
        for L in s.lash:
            e = H.eyes[L['sd']]; c = e.get('pos', e['c']); I, O = S[H.back[L['ch']]], S[H.back[L['out']]]; t = np.linspace(0, 1, len(I)); f = lambda A: CubicSpline(t, A)(L['u']); inn, ou = f(I), f(O); root = inn + (ou - inn) * (.55 + .5 * L['row'])[:, None]; tang = nrm(CubicSpline(t, I)(L['u'], 1)); r = nrm(root - c); top = nrm(np.cross(r, tang)); top *= np.sign(top[:, 1:2] + 1e-9); lat = tang * np.sign((tang[:, 0] * L['sg'])[:, None] + 1e-9)
            j = L['j']; spl = (L['u'] - .38)[:, None]; K = 9; ln = L['ln'][:, None]; p = [root * 1000]; dn = L['kind'] == 'lo'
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
    # ---------------- hair tied low at the back, parted on her left
    def _tied(s, rng, mat, coll, cfg, S0, N0, tri, T3, tc, tn, ear, D):
        al = lambda d: np.degrees(np.arctan2(d[..., 0], d[..., 2])); el = lambda d: np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))
        line = PchipInterpolator([0, 20, 35, 48, 60, 70, 78, 86, 100, 115, 135, 180], np.array([30, 27.5, 23, 15.5, 4, -13, -15, -4, -4, -20, -33, -40]) + cfg.get('hairline', 0.)); sk = (~ear) & (tc[:, 1] > 215); dt = nrm(tc - C0); edge = el(dt) - line(np.abs(al(dt))) ; w = np.where(sk, ss(-.8, 5.5, edge), 0.)
        vs = np.unique(tri[sk & (edge > -14)]); dv = S0[vs] - C0; rv = np.linalg.norm(dv, axis=1); kt = cKDTree(dv / rv[:, None])
        def rad(d): dd, i = kt.query(d, k=6, workers=4); ww = 1 / (dd + 1e-3) ** 2; return (rv[i] * ww).sum(-1) / ww.sum(-1)
        n_target = int(cfg.get('scalp', 42000) * D); area = (np.linalg.norm(np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]), axis=1) / 2 * w).sum(); pts, ti, _ = F.blue_points(T3, w, math.sqrt(area / n_target) * 1.05, rng, 3.); d0 = nrm(pts - C0); n = len(pts); a0, e0 = al(d0), el(d0); hl = el(d0) - line(np.abs(a0)); K = 26; u = np.linspace(0, 1, K)
        part = cfg.get('part', 9.); sg = np.where(pts[:, 0] > part, 1., -1.); back = ss(75, 135, np.abs(a0))[:, None]; T = nrm(np.array([[0, -.36, -.93]])); w1 = nrm(np.c_[sg * .93, np.full(n, .20), np.full(n, .22)]); w2 = nrm(np.c_[sg * .70, np.full(n, -.12), np.full(n, -.70)])
        lowf = ss(15, -12, e0)[:, None] * (1 - back); d1 = nrm(d0 * (.95 - .45 * lowf) + w1 * (.55 - .10 * back) * (1 - .55 * back) + np.array([0, .22, 0]) * lowf); d2 = nrm(d0 * .25 + w2 * (1 - .75 * back) + T * .75 * back)
        b = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3], 1); dr = b[None, :, 0:1] * d0[:, None] + b[None, :, 1:2] * d1[:, None] + b[None, :, 2:3] * d2[:, None] + b[None, :, 3:4] * T[:, None]; dr = nrm(dr)
        # locks: neighbours share direction noise and lean together
        for cnt, amp, pull in ((170, .040, .30), (900, .020, .38), (4200, .008, .30)):
            ci = rng.choice(n, min(cnt, n // 3), replace=False); _, k = cKDTree(d0[ci]).query(d0); f = (u ** .8)[None, :, None]; dr = dr + (dr[ci][k] - dr) * pull * f; ph = rng.normal(0, 1, (len(ci), 3, 3)); wv = sum(ph[:, j][:, None] * np.sin((j + 1) * 2.1 * u + rng.uniform(0, 6, (len(ci), 1)))[..., None] for j in range(3)); dr = dr + wv[k] * amp * (u * (1 - .55 * u))[None, :, None]
        dr = nrm(dr + rng.normal(0, .0035, (n, 1, 3)) * u[None, :, None]); R = rad(dr.reshape(-1, 3)).reshape(n, K); vol = cfg.get('volume', 1.); ex = rng.exponential(1., n); lift = (1.2 + 5.5 * np.sin(np.pi * np.clip(u * 1.05, 0, 1)) ** .8)[None] * vol + (np.clip(ex, 0, 4) * 1.5)[:, None] * np.sin(np.pi * u)[None]; near = ss(9, 0, hl)[:, None]; lift = lift * (1 - .45 * near) * ss(0, .16, u)[None] + .1
        P = C0 + dr * (R + lift)[..., None]; P[:, 0] = pts - N0[tri[ti, 0]] * .6; s.head_items = [('scalp', P, rng.uniform(.036, .050, n) * cfg.get('thick', 1.) * (1 - .35 * near[:, 0]), .55)]
        # baby hairs along the hairline
        nb = int(1500 * D); wb = np.where(sk, np.exp(-((edge - 1.0) / 3.4) ** 2), 0) * (np.abs(al(dt)) < 84); bp, bi, _ = F.blue_points(T3, wb, 1.0, rng, 3.); bi = bi[:nb * 3]; bp = bp[:nb * 3]; sel = rng.random(len(bp)) < min(1, nb / len(bp)); bp, bi = bp[sel], bi[sel]; m = len(bp); near_i = cKDTree(d0).query(nrm(bp - C0))[1]; flow = nrm(P[near_i, 6] - P[near_i, 0]); nn = N0[tri[bi, 0]]; flow = nrm(flow + rng.normal(0, .33, (m, 3)) + np.array([0, .10, 0])); flow = nrm(flow - nn * (np.einsum('ij,ij->i', flow, nn)[:, None] - .10)); ln = rng.gamma(2.6, 4.2, m).clip(3, 34); kk = 10; uu = np.linspace(0, 1, kk); side = np.cross(nn, flow); bend = rng.normal(0, .55, m)
        B = bp[:, None] + flow[:, None] * (uu[None, :, None] * ln[:, None, None]) + side[:, None] * ((uu ** 2)[None] * (bend * ln)[:, None] * .45)[..., None] + nn[:, None] * ((uu * (1 - .4 * uu))[None] * (ln * rng.uniform(.03, .20, m))[:, None])[..., None]; s.head_items.append(('baby', B, rng.uniform(.018, .034, m), .85))
        # flyaways
        nf = int(420 * D); i = rng.choice(np.nonzero(hl > 3)[0], nf); Pf = P[i].copy(); amp = rng.gamma(1.6, 3.6, nf).clip(1, 26); nd = nrm(rng.normal(0, 1, (nf, 3)) + d0[i] * 1.8); wob = np.sin(np.outer(rng.uniform(1.5, 4.5, nf), u) + rng.uniform(0, 6, (nf, 1))); Pf = Pf + nd[:, None] * (amp[:, None] * np.sin(np.pi * u ** .8)[None] * (.75 + .35 * wob))[..., None]; Pf[:, 0] = P[i][:, 0]; s.head_items.append(('fly', Pf, rng.uniform(.024, .036, nf), .7))
        # loose locks that fell out of the tie, in front of the ears
        LK = []; LR = []
        for sd, a_, ln, cnt, fw, cu in cfg.get('locks', [(1, 50, 150, 70, 6, .8), (1, 57, 118, 34, 3, -.5), (-1, 52, 168, 85, 7, 1.), (-1, 44, 120, 22, 11, .6), (-1, 62, 95, 26, 1, -.4)]):
            e_ = float(line(a_)) + 5.; c = nrm(np.array([math.sin(math.radians(a_)) * sd * math.cos(math.radians(e_)), math.sin(math.radians(e_)), math.cos(math.radians(a_)) * math.cos(math.radians(e_))])); dd = nrm(c + rng.normal(0, .022, (cnt, 3))); r0 = C0 + dd * rad(dd)[:, None]; kk = 26; uu = np.linspace(0, 1, kk); lnn = ln * rng.uniform(.70, 1.06, cnt)
            outv = np.array([sd * 1., 0, .35]); path = np.stack([outv[0] * (13 * np.sin(np.pi * uu * .62) - 5 * uu ** 2 + cu * 5 * np.sin(uu * 7.) * uu), -(uu ** 1.12), .35 * 13 * np.sin(np.pi * uu * .6) + fw * uu + cu * 4 * np.sin(uu * 5.2 + 1.) * uu], 1); p = r0[:, None] + np.stack([np.broadcast_to(path[:, 0], (cnt, kk)), path[:, 1][None] * lnn[:, None], np.broadcast_to(path[:, 2], (cnt, kk))], -1); p[:, :, 0] -= sd * 0; mid = p.mean(0, keepdims=True); pull = (.62 * uu ** .7)[None, :, None]; p = p + (mid - p) * pull; ph = rng.uniform(0, 6, (cnt, 3)); am = rng.gamma(1.5, 1.1, (cnt, 3)); p = p + (np.sin(uu[None, :, None] * rng.uniform(3, 9, (cnt, 1, 3)) + ph[:, None]) * am[:, None] * (uu ** 1.2)[None, :, None])
            # keep clear of the cheek
            dq = p.reshape(-1, 3) - C0; LK.append(p); LR.append(rng.uniform(.034, .048, cnt))
        sv = np.nonzero(S0[:, 1] > 180)[0]; st = cKDTree(S0[sv]); p = np.concatenate(LK); f = p.reshape(-1, 3)
        for _ in range(3): dd, i = st.query(f); dep = np.einsum('ij,ij->i', f - S0[sv[i]], N0[sv[i]]); push = np.clip(1.2 - dep, 0, 12); f = f + N0[sv[i]] * push[:, None]
        p2 = f.reshape(p.shape); p2[:, 0] = p[:, 0]; s.head_items.append(('locks', p2, np.concatenate(LR), .6)); s.ref = np.unique(tri[sk & (edge > 8)])[::7]; s.head = [(Strands(nm, P_, r_, mat, tp, coll), P_) for nm, P_, r_, tp in s.head_items]
    def pose(s, V, wet=None):
        S = s.H.M @ V * 1000
        for st, b in s.items: st.set(b.pose(S))
        s.lash_s.set(s._lash_pose(V, wet))
        if hasattr(s, 'head'):
            R, t = kabsch(s.H.S0[s.ref] * 1000, S[s.ref]); s.R, s.t = R, t
            for st, P in s.head: st.set(P @ R.T + t)


def attach(H, cfg, V):
    h = Hair(H, cfg, H.coll); h.pose(V); bpy.context.scene.cycles_curves.shape = 'RIBBONS'; return h
